import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
SYSTEM_DIR = ROOT_DIR / "system"
sys.path.insert(0, str(SYSTEM_DIR))

from scripts import quill_pull


class FakeBridge:
    """Deterministic stand-in for quill_pull.Bridge (no node process)."""

    TRANSCRIPT = (
        "[0s] Speaker 1:\nHello.\n\n"
        "[screenshot id=111]Shared architecture diagram.[/screenshot]\n\n"
        "[10s] Speaker 2:\nAgreed.\n\n"
        "[screenshot id=222]Attendee grid.[/screenshot]\n"
    )
    MINUTES = (
        '<minutes id="m-1" meeting_id="abc" url="quill://note/m-1">\n'
        "## Plan\n- Ship the slide.\n</minutes>"
    )
    PATHS = {"111": "C:/q/111.jpg", "222": "C:/q/222.jpg"}

    def __init__(self):
        self.calls = []

    def text_response(self, text):
        return {"result": {"content": [{"type": "text", "text": text}]}}

    def handle(self, method, params):
        self.calls.append((method, params))
        if method != "tools/call":
            return {"result": {}}
        name = params["name"]
        if name == "search_meetings":
            return self.text_response(
                '<ToolResponse><results count="1">'
                '<meeting id="abc" date="2026-09-17T16:29:12.024Z" duration="35min">'
                "<title>Acme Technical Architecture Review</title>"
                "</meeting></results></ToolResponse>"
            )
        if name == "get_meeting":
            return self.text_response(
                '<ToolResponse><meeting id="abc" date="2026-09-17T16:29:12.024Z" '
                'duration="35min" participants="me, and other speakers">'
                "<title>Acme Technical Architecture Review</title>"
                "</meeting></ToolResponse>"
            )
        if name == "get_minutes":
            return self.text_response(f"<ToolResponse>{self.MINUTES}</ToolResponse>")
        if name == "get_transcript":
            return self.text_response(
                f"<ToolResponse><transcript>{self.TRANSCRIPT}</transcript></ToolResponse>"
            )
        if name == "get_screenshot":
            lines = "".join(
                f"screenshot id={sid}: {self.PATHS[sid]}"
                for sid in params["arguments"]["ids"]
            )
class FakeClient:
    def __init__(self, bridge):
        self._bridge = bridge

    def start(self):
        pass

    def stop(self):
        pass

    def handshake(self, timeout=30):
        return {}

    def call(self, method, params=None, timeout=60):
        return self._bridge.handle(method, params or {})


def make_root(tmpdir):
    root = Path(tmpdir) / "vault"
    (root / "3. Meetings" / "transcripts" / "quill").mkdir(parents=True)
    (root / "5. Trackers" / "workstreams").mkdir(parents=True)
    (root / "5. Trackers" / "tasks").mkdir(parents=True)
    return root


JPG = (
    b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    + b"\x00" * 64
)
FAKE_SOURCES = {str(Path(path)): JPG for path in ("C:/q/111.jpg", "C:/q/222.jpg")}


class TestQuillPull(unittest.TestCase):
    def run_pull(self, root, **kwargs):
        bridge = FakeBridge()

        def fake_read_bytes(self):
            key = str(self)
            if key in FAKE_SOURCES:
                return FAKE_SOURCES[key]
            return real_read_bytes(self)

        real_read_bytes = Path.read_bytes
        with patch.object(
            quill_pull, "resolve_screenshot_paths",
            side_effect=lambda client, mid, ids: {i: FakeBridge.PATHS[i] for i in ids},
        ), patch.object(Path, "read_bytes", fake_read_bytes):
            meeting = {
                "id": "abc",
                "date": "2026-09-17T16:29:12.024Z",
                "duration": "35min",
                "title": "Acme Technical Architecture Review",
            }
            return quill_pull.pull_meeting(FakeClient(bridge), root, meeting, **kwargs)

    def test_search_returns_compact_meeting_list(self):
        bridge = FakeBridge()
        meetings = quill_pull.search(FakeClient(bridge), "Acme", days=30)
        self.assertEqual(len(meetings), 1)
        self.assertEqual(meetings[0]["id"], "abc")
        self.assertEqual(meetings[0]["title"], "Acme Technical Architecture Review")

    def test_pull_writes_note_and_local_artifacts(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = make_root(tmpdir)
            result = self.run_pull(root)
            note = root / result["note"]
            self.assertTrue(note.exists())
            text = note.read_text(encoding="utf-8")
            self.assertIn('meeting_id: "abc"', text)
            self.assertIn("screenshots_count: 2", text)
            # No absolute Quill paths and no unresolved markers leak into the note.
            self.assertNotIn("C:/q/", text)
            self.assertNotIn("[screenshot id=", text)
            self.assertEqual(text.count("attachments/quill/2026-09-17_acme-technical-architecture-review/"), 2)
            for sid in ("111", "222"):
                artifact = (
                    root / "3. Meetings" / "attachments" / "quill"
                    / "2026-09-17_acme-technical-architecture-review" / f"{sid}.jpg"
                )
                self.assertTrue(artifact.exists())
                self.assertEqual(artifact.read_bytes(), JPG)
            self.assertEqual(result["screenshots"]["copied"], ["111", "222"])
            self.assertEqual(result["screenshots"]["missing"], [])

    def test_pull_missing_screenshot_keeps_marker_and_warns(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = make_root(tmpdir)
            bridge = FakeBridge()
            with patch.object(
                quill_pull, "resolve_screenshot_paths", return_value={}
            ):
                meeting = {
                    "id": "abc",
                    "date": "2026-09-17T16:29:12.024Z",
                    "duration": "35min",
                    "title": "Acme Technical Architecture Review",
                }
                result = quill_pull.pull_meeting(FakeClient(bridge), root, meeting)
            note = (root / result["note"]).read_text(encoding="utf-8")
            self.assertIn("[screenshot id=111]", note)
            self.assertTrue(any("unavailable" in w for w in result["warnings"]))

    def test_pull_is_idempotent_without_force(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = make_root(tmpdir)
            first = self.run_pull(root)
            second = self.run_pull(root)
            self.assertFalse(first["skipped"])
            self.assertTrue(second["skipped"])
            forced = self.run_pull(root, force=True)
            self.assertFalse(forced["skipped"])

    def test_pull_tags_note_for_workstream_moc(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = make_root(tmpdir)
            result = self.run_pull(root, workstream="acme-tactical-pm")
            text = (root / result["note"]).read_text(encoding="utf-8")
            self.assertIn("type: transcript", text)
            self.assertIn("workstream: acme-tactical-pm", text)

    def test_pull_appends_hub_and_task_progress_once(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = make_root(tmpdir)
            hub = root / "5. Trackers" / "workstreams" / "acme-tactical-pm.md"
            hub.write_text(
                "# Acme\n\n## Progress\n\n| Date | Source | Update |\n"
                "|:---|:---|:---|\n| 2026-09-15 | Outlook | Planned. |\n",
                encoding="utf-8",
            )
            task = root / "5. Trackers" / "tasks" / "acm-001-scope-platform-with-jordan.md"
            task.write_text(
                "---\ntitle: T\ntask_id: acm-001-scope-platform-with-jordan\n"
                "status: open\nupdated: 2026-09-15\n---\n\n# T\n\n## Evidence\n\n## Progress\n\n"
                "| Date | Source | Update |\n|:---|:---|:---|\n",
                encoding="utf-8",
            )
            self.run_pull(
                root,
                workstream="acme-tactical-pm",
                progress="Planning session held.",
                tasks=["acm-001"],
                task_progress="Scope confirmed.",
            )
            hub_text = hub.read_text(encoding="utf-8")
            self.assertEqual(hub_text.count("Planning session held."), 1)
            task_text = task.read_text(encoding="utf-8")
            self.assertEqual(task_text.count("Scope confirmed."), 2)  # evidence + row
            # Second run must not duplicate rows.
            self.run_pull(
                root,
                workstream="acme-tactical-pm",
                progress="Planning session held.",
                tasks=["acm-001"],
                task_progress="Scope confirmed.",
                force=True,
            )
            self.assertEqual(hub.read_text(encoding="utf-8").count("Planning session held."), 1)

    def test_end_to_end_cli_pull_then_task_master_rebuild(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = make_root(tmpdir)
            hub = root / "5. Trackers" / "workstreams" / "acme-tactical-pm.md"
            hub.write_text("# Acme\n\n## Progress\n\n| Date | Source | Update |\n|:---|:---|:---|\n", encoding="utf-8")
            task = root / "5. Trackers" / "tasks" / "acm-001-scope-platform-with-jordan.md"
            task.write_text(
                "---\ntitle: Scope Platform\ntask_id: acm-001-scope-platform-with-jordan\n"
                "status: open\nlane: this_week\nworkstream: acme-tactical-pm\n"
                "created: 2026-09-15\nupdated: 2026-09-15\nsource_refs:\n  - SETTINGS.md\n"
                "priority: next\ndue: 2026-09-18\nowner: Alex Rivera\n---\n\n# Scope\n\n## Progress\n\n"
                "| Date | Source | Update |\n|:---|:---|:---|\n",
                encoding="utf-8",
            )
            (root / "5. Trackers" / "TASK_MASTER.md").write_text(
                "---\ntitle: Task Master\n---\n\n# Task Master\n", encoding="utf-8"
            )
            with patch.object(quill_pull, "Bridge") as mock_bridge, patch.object(
                quill_pull, "resolve_screenshot_paths", return_value={}
            ):
                mock_bridge.return_value = FakeClient(FakeBridge())
                rc = quill_pull.main([
                    "--root", str(root),
                    "pull",
                    "--meeting-id", "abc",
                    "--workstream", "acme-tactical-pm",
                    "--progress", "Planning session held.",
                    "--task", "acm-001",
                    "--task-progress", "Scope confirmed.",
                    "--rebuild",
                ])
            self.assertEqual(rc, 0)
            master = (root / "5. Trackers" / "TASK_MASTER.md").read_text(encoding="utf-8")
            self.assertIn("acm-001-scope-platform-with-jordan", master)


if __name__ == "__main__":
    unittest.main()
