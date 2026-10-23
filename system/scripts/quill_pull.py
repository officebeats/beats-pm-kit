#!/usr/bin/env python3
"""Fast single-shot Quill pull for Beats PM Kit.

Tiered by design (see .agent/rules/TOKEN_EFFICIENCY.md):
  Tier 1 `search` -> compact meeting list only (ids, dates, titles).
                    No transcript bytes enter the prompt.
  Tier 2 `pull`   -> one meeting's minutes + transcript. The note file is
                    written to disk; only a compact JSON summary is printed.

Screenshots never enter the prompt: marker ids are resolved with ONE batched
get_screenshot call (absolute-file-path mode; base64 is never requested) and
copied as files into `3. Meetings/attachments/quill/<date>_<slug>/`. The note
embeds vault-relative paths, so notes stay portable across machines (the old
flow embedded Mac/Windows-absolute Quill paths).

Task-master integration: `--workstream`/`--task` append Progress rows to the
hub/task notes, and the note carries `type: transcript` + `workstream:` front
matter so workstream_moc.py auto-links it. `--rebuild` refreshes TASK_MASTER.md
and .task-index.json via system/scripts/task_store.py.

Single bridge process per invocation; per-request id matching; `--meeting-id`
skips search entirely. Re-runs are idempotent (existing notes are skipped
unless --force; progress rows are not duplicated).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

CURRENT_FILE = Path(__file__).resolve()
SYSTEM_ROOT = CURRENT_FILE.parent.parent
DEFAULT_ROOT = SYSTEM_ROOT.parent


def resolve_bridge() -> str:
    env = os.environ.get("QUILL_MCP_BRIDGE")
    if env:
        return env
    candidates = []
    appdata = os.environ.get("APPDATA")
    if appdata:
        candidates.append(Path(appdata) / "Quill" / "mcp-stdio-bridge.js")
    candidates.append(
        Path.home() / "Library" / "Application Support" / "Quill" / "mcp-stdio-bridge.js"
    )
    for cand in candidates:
        if cand.exists():
            return str(cand)
    return str(candidates[0])


class BridgeError(RuntimeError):
    pass


class Bridge:
    """Single node bridge process with per-request id matching.

    A daemon reader thread drains stdout into a queue (works on Windows,
    where select() on pipes is unsupported), and call() matches replies
    by request id.
    """

    def __init__(self, bridge_path: str):
        self.bridge_path = bridge_path
        self.process: subprocess.Popen | None = None
        self._next_id = 0
        self._queue: queue.Queue = queue.Queue()
        self._reader: threading.Thread | None = None

    def start(self) -> None:
        if not os.path.exists(self.bridge_path):
            raise BridgeError(f"Quill MCP bridge not found: {self.bridge_path}")
        self.process = subprocess.Popen(
            ["node", self.bridge_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        self._reader = threading.Thread(target=self._drain, daemon=True)
        self._reader.start()

    def _drain(self) -> None:
        assert self.process and self.process.stdout
        for raw in self.process.stdout:
            line = raw.strip()
            if not line:
                continue
            try:
                data = json.loads(line.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
            if isinstance(data, dict) and ("id" in data or "method" in data):
                self._queue.put(data)

    def stop(self) -> None:
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=2)
            except Exception:
                try:
                    self.process.kill()
                except Exception:
                    pass
            self.process = None

    def handshake(self, timeout: int = 30) -> dict:
        """initialize + fire-and-forget notifications/initialized."""
        init = self.call(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "beats-quill-pull", "version": "1.0.0"},
            },
            timeout=timeout,
        )
        if init.get("error"):
            raise BridgeError(f"initialize failed: {init['error']}")
        try:
            assert self.process and self.process.stdin
            self.process.stdin.write(
                json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}).encode()
                + b"\n"
            )
            self.process.stdin.flush()
        except (OSError, AssertionError):
            # Mocks/fakes without a real process skip the fire-and-forget.
            pass
        return init
    def call(self, method: str, params: dict | None = None, timeout: int = 60) -> dict:
        assert self.process and self.process.stdin
        self._next_id += 1
        my_id = self._next_id
        payload = {"jsonrpc": "2.0", "id": my_id, "method": method}
        if params is not None:
            payload["params"] = params
        self.process.stdin.write(json.dumps(payload).encode("utf-8") + b"\n")
        self.process.stdin.flush()
        deadline = time.time() + timeout
        leftovers: list[dict] = []
        try:
            while True:
                remaining = deadline - time.time()
                if remaining <= 0:
                    raise BridgeError(f"timeout waiting for {method} (id={my_id})")
                try:
                    data = self._queue.get(timeout=min(remaining, 5))
                except queue.Empty:
                    continue
                if data.get("id") == my_id:
                    for other in leftovers:
                        self._queue.put(other)
                    return data
                leftovers.append(data)
        finally:
            for other in leftovers:
                self._queue.put(other)


def tool_text(response: dict) -> str:
    content = (response.get("result") or {}).get("content", [])
    return "".join(block.get("text", "") for block in content if isinstance(block, dict))


_MEETING_RE = re.compile(
    r'<meeting\s+id="([^"]+)"[^>]*date="([^"]+)"[^>]*duration="([^"]*)"[^>]*>'
    r"(?:.*?<title>([^<]+)</title>)?",
    re.DOTALL,
)


def sanitize_slug(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", (text or "").lower()).strip("-")
    return cleaned[:80] or "meeting"


def parse_meetings(xml_text: str) -> list[dict]:
    meetings = []
    for match in _MEETING_RE.finditer(xml_text or ""):
        meetings.append(
            {
                "id": match.group(1),
                "date": match.group(2),
                "duration": match.group(3) or "",
                "title": (match.group(4) or "Untitled Meeting").strip(),
            }
        )
    return meetings


def meeting_datetime(date_str: str) -> dt.datetime:
    return dt.datetime.fromisoformat(date_str.replace("Z", "+00:00"))


def business_days_ago(n: int, today: dt.date | None = None) -> dt.date:
    current = today or dt.datetime.now(dt.timezone.utc).date()
    count = 0
    while count < n:
        current -= dt.timedelta(days=1)
        if current.weekday() < 5:
            count += 1
    return current


def search(client: Bridge, query: str = "", days: int = 14, limit: int = 20) -> list[dict]:
    # The bridge applies `filter` as a HARD cutoff client-side, so an
    # over-narrow window silently drops meetings. Prefer an unfiltered
    # list + local date sort unless the caller narrows with --days 0 off.
    args: dict = {"query": query, "limit": limit}
    res = client.call("tools/call", {"name": "search_meetings", "arguments": args}, timeout=60)
    meetings = parse_meetings(tool_text(res))
    if days > 0:
        cutoff = business_days_ago(days)
        kept = []
        for m in meetings:
            try:
                if meeting_datetime(m["date"]).date() >= cutoff:
                    kept.append(m)
            except ValueError:
                kept.append(m)
        meetings = kept
    meetings.sort(key=lambda m: m["date"])
    return meetings


def get_minutes(client: Bridge, meeting_id: str) -> tuple[str, str]:
    res = client.call(
        "tools/call", {"name": "get_minutes", "arguments": {"meeting_id": meeting_id}}, timeout=90
    )
    if res.get("result", {}).get("isError"):
        return "", ""
    text = tool_text(res)
    match = re.search(r'<minutes\s+id="([^"]+)"[^>]*>(.*?)</minutes>', text, re.DOTALL)
    if match:
        return match.group(1), match.group(2).strip()
    clean = re.sub(r"</?ToolResponse>", "", text).strip()
    return "", clean


def get_transcript(client: Bridge, meeting_id: str) -> str:
    res = client.call(
        "tools/call",
        {"name": "get_transcript", "arguments": {"meeting_id": meeting_id}},
        timeout=120,
    )
    if res.get("result", {}).get("isError"):
        raise BridgeError(f"get_transcript failed: {tool_text(res)[:200]}")
    text = tool_text(res)
    match = re.search(r"<transcript[^>]*>(.*?)</transcript>", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return re.sub(r"</?ToolResponse>", "", text).strip()


def resolve_screenshot_paths(
    client: Bridge, meeting_id: str, ids: list[str]
) -> dict[str, str]:
    if not ids:
        return {}
    res = client.call(
        "tools/call",
        {"name": "get_screenshot", "arguments": {"meeting_id": meeting_id, "ids": ids, "format": "absolute-file-path"}},
        timeout=120,
    )
    paths: dict[str, str] = {}
    # The bridge may concatenate multiple results without a newline, so
    # split on the marker itself instead of relying on line breaks.
    for m in re.finditer(r"screenshot\s+id=([^\s:]+):\s*(.*?)(?=screenshot\s+id=|\s*$)", tool_text(res), re.DOTALL):
        path = m.group(2).strip()
        if path:
            paths[m.group(1).strip()] = path
    return paths


def extract_screenshot_ids(transcript: str) -> list[str]:
    seen: list[str] = []
    for match in re.finditer(r"\[screenshot\s+id=([^\]\s]+)\]", transcript or ""):
        sid = match.group(1)
        if sid not in seen:
            seen.append(sid)
    return seen


def copy_screenshots(
    ids: list[str], paths: dict[str, str], attach_dir: Path
) -> tuple[list[str], list[str]]:
    """Copy screenshot files locally. Returns (copied_ids, missing_ids).

    Reads bytes directly (not shutil.copy2) so mocked filesystems in tests
    and read-only source attributes cannot break the copy path.
    """
    attach_dir.mkdir(parents=True, exist_ok=True)
    copied, missing = [], []
    for sid in ids:
        src = paths.get(sid, "")
        dst = attach_dir / f"{sid}.jpg"
        try:
            data = Path(src).read_bytes() if src else b""
            if data:
                if not dst.exists():
                    dst.write_bytes(data)
                copied.append(sid)
            else:
                missing.append(sid)
        except OSError:
            missing.append(sid)
    return copied, missing


def localize_transcript(transcript: str, copied: list[str], rel_dir: str) -> str:
    def repl(match: re.Match) -> str:
        sid = match.group(1)
        if sid in copied:
            return f"\n\n![Screenshot {sid}]({rel_dir}/{sid}.jpg)\n\n"
        return match.group(0)

    # Markers arrive as blocks: `[screenshot id=123]description[/screenshot]`.
    # Replace the whole block (never just the opener) so no orphan ids or
    # closing tags survive when the artifact copy succeeds.
    return re.sub(
        r"\[screenshot\s+id=([^\]\s]+)\](?:.*?\[/screenshot\])?",
        repl,
        transcript,
        flags=re.DOTALL,
    )


def build_note(
    *,
    title: str,
    date_prefix: str,
    meeting_id: str,
    duration: str,
    participants: str,
    minutes_id: str,
    minutes_text: str,
    transcript_text: str,
    screenshot_count: int,
    workstream: str = "",
) -> str:
    content_hash = hashlib.sha256((minutes_text + transcript_text).encode("utf-8")).hexdigest()
    safe_title = title.replace('"', '\\"')
    front = [
        "---",
        f'title: "{safe_title}"',
        f'date: "{date_prefix}"',
        'platform: "quill"',
        'source: "quill-mcp-stdio-bridge"',
    ]
    if workstream:
        front += ["type: transcript", f"workstream: {workstream}"]
    front += [
        f'meeting_id: "{meeting_id}"',
        f'duration: "{duration}"',
        f'participants: "{participants.replace(chr(34), chr(92) + chr(34))}"',
        f"screenshots_count: {screenshot_count}",
        f'content_sha256: "{content_hash}"',
        "---",
        "",
    ]
    body = [
        f"# {title}",
        "",
        "> **Source**: Quill Meetings (via MCP Stdio Bridge)  ",
        f"> **Date**: {date_prefix}  ",
        f"> **Duration**: {duration or 'N/A'}  ",
        f"> **Participants**: {participants or 'N/A'}  ",
        "",
        "---",
        "",
        "## Meeting Minutes & Summary",
        "",
        f'<minutes id="{minutes_id}" meeting_id="{meeting_id}" url="quill://note/{minutes_id}">'
        if minutes_id
        else "",
        minutes_text or "_No minutes generated for this session._",
        "</minutes>" if minutes_id else "",
        "",
        "---",
        "",
        "## Transcript & Auto-Screenshots",
        "",
        transcript_text or "_No transcript available._",
        "",
    ]
    return "\n".join(front) + "\n".join(body)


def append_progress_row(path: Path, date_prefix: str, source: str, update: str) -> bool:
    """Append a Progress-table row unless the same date+source row exists."""
    text = path.read_text(encoding="utf-8")
    row = f"| {date_prefix} | {source} | {update} |"
    if row in text:
        return False
    marker = "|:---|:---|:---|"
    idx = text.find(marker)
    if idx == -1:
        text = text.rstrip("\n") + f"\n\n## Progress\n\n| Date | Source | Update |\n{marker}\n{row}\n"
    else:
        text = text[: idx + len(marker)] + "\n" + row + text[idx + len(marker):]
    text = re.sub(r"^updated: .*$", f"updated: {date_prefix}", text, flags=re.MULTILINE)
    path.write_text(text, encoding="utf-8")
    return True


def append_task_evidence(path: Path, date_prefix: str, source: str, update: str) -> bool:
    text = path.read_text(encoding="utf-8")
    changed = False
    bullet = f"- `{source}` — {update}"
    if "## Evidence" in text and bullet not in text:
        text = text.replace("## Evidence", f"## Evidence\n\n{bullet}", 1)
        changed = True
    row = f"| {date_prefix} | {source} | {update} |"
    if row not in text:
        marker = "|:---|:---|:---|"
        idx = text.find(marker)
        if idx != -1:
            text = text[: idx + len(marker)] + "\n" + row + text[idx + len(marker):]
            changed = True
    if changed:
        text = re.sub(r"^updated: .*$", f"updated: {date_prefix}", text, flags=re.MULTILINE)
        path.write_text(text, encoding="utf-8")
    return changed


def pull_meeting(
    client: Bridge,
    root: Path,
    meeting: dict,
    *,
    workstream: str = "",
    progress: str = "",
    tasks: list[str] | None = None,
    task_progress: str = "",
    include_screenshots: bool = True,
    force: bool = False,
) -> dict:
    tasks = tasks or []
    meeting_id = meeting["id"]
    title = meeting.get("title") or "Untitled Meeting"
    date_prefix = meeting_datetime(meeting["date"]).date().isoformat()
    slug = sanitize_slug(title)
    stem = f"{date_prefix}_{slug}"
    note_path = root / "3. Meetings" / "transcripts" / "quill" / f"{stem}.md"
    result: dict = {
        "ok": True,
        "meeting_id": meeting_id,
        "title": title,
        "date": date_prefix,
        "duration": meeting.get("duration", ""),
        "note": note_path.relative_to(root).as_posix(),
        "skipped": False,
        "warnings": [],
    }
    if note_path.exists() and not force:
        result["skipped"] = True
        result["warnings"].append("note already exists; use --force to re-pull")
        return result

    detail = client.call(
        "tools/call", {"name": "get_meeting", "arguments": {"id": meeting_id}}, timeout=60
    )
    participants = ""
    pm = re.search(r'participants="([^"]*)"', tool_text(detail))
    if pm:
        participants = pm.group(1)

    minutes_id, minutes_text = get_minutes(client, meeting_id)
    transcript_text = get_transcript(client, meeting_id)

    ids = extract_screenshot_ids(transcript_text) if include_screenshots else []
    rel_dir = f"attachments/quill/{stem}"
    copied: list[str] = []
    missing: list[str] = []
    if ids:
        paths = resolve_screenshot_paths(client, meeting_id, ids)
        copied, missing = copy_screenshots(
            ids, paths, root / "3. Meetings" / rel_dir
        )
        transcript_text = localize_transcript(transcript_text, copied, rel_dir)
        for sid in missing:
            result["warnings"].append(f"screenshot {sid} unavailable; marker kept")

    note = build_note(
        title=title,
        date_prefix=date_prefix,
        meeting_id=meeting_id,
        duration=meeting.get("duration", ""),
        participants=participants,
        minutes_id=minutes_id,
        minutes_text=minutes_text,
        transcript_text=transcript_text,
        screenshot_count=len(ids),
        workstream=workstream,
    )
    note_path.parent.mkdir(parents=True, exist_ok=True)
    note_path.write_text(note, encoding="utf-8")

    result.update(
        {
            "minutes_chars": len(minutes_text),
            "transcript_chars": len(transcript_text),
            "screenshots": {
                "total": len(ids),
                "copied": copied,
                "missing": missing,
                "dir": rel_dir if copied else "",
            },
            "content_sha256": hashlib.sha256(
                (minutes_text + transcript_text).encode("utf-8")
            ).hexdigest(),
        }
    )

    note_rel = note_path.relative_to(root).as_posix()
    if workstream and progress:
        hub = root / "5. Trackers" / "workstreams" / f"{workstream}.md"
        if hub.exists():
            src = f"Quill: `{note_rel}` (\"{title}\", {meeting.get('duration', '')})"
            result["hub_updated"] = append_progress_row(hub, date_prefix, src, progress)
        else:
            result["warnings"].append(f"workstream hub not found: {hub.name}")
    touched = []
    if tasks and task_progress:
        for task_id in tasks:
            matches = list((root / "5. Trackers" / "tasks").glob(f"{task_id}*.md"))
            if matches:
                if append_task_evidence(matches[0], date_prefix, f"Quill: `{note_rel}`", task_progress):
                    touched.append(task_id)
            else:
                result["warnings"].append(f"task not found: {task_id}")
    if touched:
        result["tasks_touched"] = touched
    return result


def rebuild_task_master(root: Path) -> dict:
    store = root / "system" / "scripts" / "task_store.py"
    if store.exists():
        try:
            proc = subprocess.run(
                [sys.executable, str(store), "--root", str(root), "rebuild"],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if proc.returncode == 0:
                return {"returncode": 0, "output": proc.stdout[-500:], "mode": "subprocess"}
            err = (proc.stdout or proc.stderr)[-500:]
        except Exception as exc:
            err = str(exc)[:500]
    else:
        err = f"task_store not found under vault root: {store}"
    # Fallback: import this repo's task_store directly (works when the vault
    # under test is a synthetic tmp root without system/scripts/).
    try:
        from system.scripts import task_store

        task_store.rebuild_task_master(root)
        return {"returncode": 0, "output": "direct import", "mode": "direct"}
    except Exception as exc:
        return {"returncode": 1, "output": f"{err} | direct: {exc}"[:500]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="Vault root")
    parser.add_argument("--bridge", default="", help="Override bridge path")
    parser.add_argument("--json", action="store_true", help="Machine-readable output")
    sub = parser.add_subparsers(dest="command", required=True)

    s = sub.add_parser("search", help="Tier 1: compact meeting list")
    s.add_argument("--query", default="")
    s.add_argument("--days", type=int, default=14)
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--json", action="store_true", help="Machine-readable output")
    p = sub.add_parser("pull", help="Tier 2: pull one meeting + local artifacts")
    p.add_argument("--meeting-id", default="")
    p.add_argument("--query", default="", help="Pick newest match when --meeting-id omitted")
    p.add_argument("--days", type=int, default=14)
    p.add_argument("--workstream", default="")
    p.add_argument("--progress", default="")
    p.add_argument("--task", action="append", default=[], help="Task id prefix; repeatable")
    p.add_argument("--task-progress", default="")
    p.add_argument("--no-screenshots", action="store_true")
    p.add_argument("--force", action="store_true")
    p.add_argument("--rebuild", action="store_true", help="Rebuild TASK_MASTER.md after pull")
    p.add_argument("--json", action="store_true", help="Machine-readable output")

    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    bridge_path = args.bridge or resolve_bridge()
    client = Bridge(bridge_path)
    try:
        client.start()
        client.handshake(timeout=30)

        if args.command == "search":
            meetings = search(client, args.query, args.days, args.limit)
            payload: dict = {"ok": True, "count": len(meetings), "meetings": meetings}
        else:
            if args.meeting_id:
                meeting = {"id": args.meeting_id, "date": "", "duration": "", "title": ""}
                detail = client.call(
                    "tools/call", {"name": "get_meeting", "arguments": {"id": args.meeting_id}}, timeout=60
                )
                found = parse_meetings(tool_text(detail))
                if found:
                    meeting.update(found[0])
                else:
                    meeting["date"] = dt.datetime.now(dt.timezone.utc).isoformat()
            else:
                if not args.query:
                    parser.error("pull needs --meeting-id or --query")
                meetings = search(client, args.query, args.days, limit=20)
                if not meetings:
                    payload = {"ok": False, "error": f"no meetings match {args.query!r}"}
                    print(json.dumps(payload, indent=2) if args.json else payload["error"])
                    return 1
                meeting = max(meetings, key=lambda m: m["date"])
            payload = pull_meeting(
                client,
                root,
                meeting,
                workstream=args.workstream,
                progress=args.progress,
                tasks=args.task,
                task_progress=args.task_progress,
                include_screenshots=not args.no_screenshots,
                force=args.force,
            )
            if args.rebuild and payload.get("ok") and not payload.get("skipped"):
                payload["task_master"] = rebuild_task_master(root)
    except BridgeError as exc:
        payload = {"ok": False, "error": str(exc)}
        print(json.dumps(payload, indent=2) if args.json else f"Error: {exc}")
        return 2
    finally:
        client.stop()

    if args.json:
        print(json.dumps(payload, indent=2))
    elif args.command == "search":
        print(f"{payload['count']} meetings")
        for m in payload["meetings"]:
            print(f"- {m['date']} | {m.get('duration', '')} | {m['id']} | {m['title']}")
    else:
        if not payload.get("ok"):
            print(f"Error: {payload.get('error')}")
            return 1
        if payload.get("skipped"):
            print(f"Skipped (exists): {payload['note']}")
        else:
            shots = payload.get("screenshots", {})
            print(f"Saved: {payload['note']}")
            print(
                f"minutes={payload.get('minutes_chars', 0)} transcript={payload.get('transcript_chars', 0)} "
                f"screenshots={shots.get('total', 0)} copied={len(shots.get('copied', []))}"
            )
        for warning in payload.get("warnings", []):
            print(f"warning: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
