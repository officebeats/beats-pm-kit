#!/usr/bin/env python3
"""Fail when tracked content exposes PII, secrets, or local runtime state."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from system.utils.root_policy import (
    ALLOWED_SKELETON_GITKEEPS,
    ALLOWED_TRACKED_ROOT_DIRS,
    LOCAL_RUNTIME_EXACT_PATHS,
    PRIVATE_WORKSPACE_ROOTS,
    PUBLIC_ROOT_FILES,
    generated_or_local_prefixes,
)
MAX_FINDINGS = 200
MAX_TEXT_BYTES = 2_000_000
FORBIDDEN_PATH_PREFIXES = generated_or_local_prefixes()
FORBIDDEN_EXACT_PATHS = LOCAL_RUNTIME_EXACT_PATHS

ALLOW_EMAIL_DOMAINS = {
    "example.com",
    "example.org",
    "example.net",
    "acme.com",
    "acmeworkflows.com",
    "company.com",
    "yourcompany.com",
    "domain.com",
    "test.com",
}

ALLOW_EMAIL_ADDRESSES = {
    "firstname.lastname@gmail.com",
    "randomnickname123@gmail.com",
    "cutesurfer@yahoo.com",
    "officebeats" "@gmail.com",
    "officebeats" "@users.noreply.github.com",
    "3427081+officebeats" "@users.noreply.github.com",
    "noreply" "@officebeats.dev",
    "noreply" "@github.com",
    "pm-agent" "@example.com",
    "noreply" "@anthropic.com",
}


@dataclass(frozen=True)
class Finding:
    location: str
    rule: str
    sample: str


PRIVATE_ORG_TERMS = (
    "autono" "mize",
    "solve" "ntum",
    "know" "tion",
    "r" "source",
    "high" "mark",
    "digital" "api",
    "mcg" "health",
    "ascen" "sion",
    "route" "health",
    "route" r"\s+" "health",
    "capti" "os",
    "capti" "o",
    "capti" "os" "partners",
    "feed" "x",
    "howl" "ett",
    "agqu" "est",
    "sau" "der",
    "black" "slate",
    "slate" "infra",
    "van" r"\s+" "gilder",
    "red" r"\s+" "river" r"\s+" "grain",
    "roth" r"\s+" "grains",
    "triple" r"\s+" "crown",
    "loan" "pro",
    "agvi" "sion",
    "kay" "lor",
)
PRIVATE_ORG_RE = re.compile(r"\b(?:" + "|".join(PRIVATE_ORG_TERMS) + r")\b", re.I)
PRIVATE_IDENTITY_TERMS = (
    "ernesto" "rodriguez",
    "ernesto" r"\s+" "rodriguez",
    "rodriguez" r"\." "ernesto",
    "ahmed" r"\s+" "mujovic",
    "mark" r"\s+" "persaud",
    "kieran" r"\s+" "bendle",
    "david" r"\s+" "pelsoci",
    "kim" r"\s+" "fuerst",
)
PRIVATE_IDENTITY_RE = re.compile(r"\b(?:" + "|".join(PRIVATE_IDENTITY_TERMS) + r")\b", re.I)
ALLOW_COMMIT_EMAILS = {
    "officebeats" "@gmail.com",
    "officebeats" "@users.noreply.github.com",
    "3427081+officebeats" "@users.noreply.github.com",
    "noreply" "@officebeats.dev",
    "noreply" "@github.com",
    "pm-agent" "@example.com",
    "noreply" "@anthropic.com",
}
USER_DIR = "Users"
LOCAL_USER_PATH_RE = re.compile(
    r"(?:"
    + r"[A-Za-z]:[\\/]"
    + USER_DIR
    + r"[\\/][^\\/\s\"'<>]+|/"
    + USER_DIR
    + r"/[^/\s\"'<>]+|\\"
    + USER_DIR
    + r"\\[^\\\s\"'<>]+)"
)


CONTENT_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "private-atlassian-url",
        re.compile(r"https?://[A-Za-z0-9.-]*atlassian\.net[^\s\)\]\}\"'<>]*", re.I),
    ),
    (
        "private-sharepoint-onedrive-url",
        re.compile(r"https?://[A-Za-z0-9.-]*(?:sharepoint\.com|1drv\.ms|onedrive\.live\.com)[^\s\)\]\}\"'<>]*", re.I),
    ),
    (
        "private-organization-name",
        PRIVATE_ORG_RE,
    ),
    (
        "private-personal-identity",
        PRIVATE_IDENTITY_RE,
    ),
    (
        "local-user-path",
        LOCAL_USER_PATH_RE,
    ),
    (
        "local-account-name",
        re.compile(r"\b" + "admin" + "-beats" + r"\b", re.I),
    ),
    (
        "private-key",
        re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----"),
    ),
    (
        "api-token",
        re.compile(r"\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{20,}|AIza[0-9A-Za-z_-]{20,})\b", re.I),
    ),
    (
        "jwt-token",
        re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    ),
    (
        "bearer-token",
        re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{30,}\b", re.I),
    ),
    (
        "phone-like-value",
        re.compile(r"(?<!\d)(?:\+?1[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]\d{3}[-.\s]\d{4}(?!\d)"),
    ),
)

EMAIL_RE = re.compile(r"(?<![\w.-])[\w.+-]{2,64}@([A-Za-z0-9.-]+\.[A-Za-z]{2,})(?![\w.-])")


def run_git(args: list[str], *, input_bytes: bytes | None = None) -> bytes:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        input=input_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        stderr = result.stderr.decode("utf-8", errors="replace")
        raise RuntimeError(f"git {' '.join(args)} failed: {stderr}")
    return result.stdout


def decode_path(raw: bytes) -> str:
    return raw.decode("utf-8", errors="replace").replace("\\", "/")


def iter_tree_paths() -> list[str]:
    raw = run_git(["ls-files", "-z"])
    return [decode_path(part) for part in raw.split(b"\0") if part]


def iter_all_object_paths() -> list[tuple[str, str]]:
    raw = run_git(["rev-list", "--objects", "--all"])
    records: list[tuple[str, str]] = []
    for line in raw.splitlines():
        if b" " not in line:
            continue
        object_id, path = line.split(b" ", 1)
        records.append((object_id.decode("ascii"), decode_path(path)))
    return records


def batch_object_info(object_ids: list[str]) -> dict[str, tuple[str, int]]:
    if not object_ids:
        return {}
    input_bytes = ("\n".join(object_ids) + "\n").encode("ascii")
    raw = run_git(["cat-file", "--batch-check=%(objectname) %(objecttype) %(objectsize)"], input_bytes=input_bytes)
    info: dict[str, tuple[str, int]] = {}
    for line in raw.splitlines():
        parts = line.decode("ascii", errors="replace").split()
        if len(parts) != 3:
            continue
        object_id, object_type, size = parts
        try:
            info[object_id] = (object_type, int(size))
        except ValueError:
            continue
    return info


def batch_object_data(object_ids: list[str]) -> dict[str, bytes]:
    if not object_ids:
        return {}
    input_bytes = ("\n".join(object_ids) + "\n").encode("ascii")
    raw = run_git(["cat-file", "--batch"], input_bytes=input_bytes)
    data: dict[str, bytes] = {}
    offset = 0
    while offset < len(raw):
        header_end = raw.find(b"\n", offset)
        if header_end == -1:
            break
        header = raw[offset:header_end].decode("ascii", errors="replace").split()
        if len(header) < 3:
            break
        object_id, object_type, size_text = header[:3]
        try:
            size = int(size_text)
        except ValueError:
            break
        start = header_end + 1
        end = start + size
        if object_type == "blob":
            data[object_id] = raw[start:end]
        offset = end + 1
    return data


def path_findings(path: str, ref: str | None = None) -> list[Finding]:
    normalized = path.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    normalized = normalized.lstrip("/")
    location = f"{ref}:{normalized}" if ref else normalized
    findings: list[Finding] = []

    root = normalized.split("/", 1)[0]
    if root in PRIVATE_WORKSPACE_ROOTS and normalized not in ALLOWED_SKELETON_GITKEEPS:
        findings.append(Finding(location, "private-workspace-content", normalized))

    if normalized in FORBIDDEN_EXACT_PATHS:
        findings.append(Finding(location, "local-runtime-path", normalized))

    if LOCAL_USER_PATH_RE.search(normalized):
        findings.append(Finding(location, "local-user-path", normalized))

    for prefix in FORBIDDEN_PATH_PREFIXES:
        if normalized == prefix.rstrip("/") or normalized.startswith(prefix):
            findings.append(Finding(location, "generated-or-local-runtime-path", normalized))
            break

    historical = bool(ref and (ref.startswith("commits:") or ref == "all-refs"))
    historical_relocated = {"WATCHDOG.md", "WATCHDOG.yml", "AGENT_FLOW.md", "CHANGELOG.md"} if historical else set()
    if "/" not in normalized and normalized not in PUBLIC_ROOT_FILES and normalized not in historical_relocated and normalized not in FORBIDDEN_EXACT_PATHS:
        findings.append(Finding(location, "unapproved-root-file", normalized))
    elif "/" in normalized and root not in ALLOWED_TRACKED_ROOT_DIRS and not any(
        normalized == prefix.rstrip("/") or normalized.startswith(prefix)
        for prefix in FORBIDDEN_PATH_PREFIXES
    ):
        findings.append(Finding(location, "unapproved-root-directory", normalized))

    return findings

def is_text(data: bytes) -> bool:
    if b"\0" in data[:4096]:
        return False
    return True


def safe_text(data: bytes) -> str | None:
    if len(data) > MAX_TEXT_BYTES or not is_text(data):
        return None
    return data.decode("utf-8", errors="replace")


def line_for_match(text: str, start: int) -> tuple[int, str]:
    line_no = text.count("\n", 0, start) + 1
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", start)
    if line_end == -1:
        line_end = len(text)
    sample = text[line_start:line_end].strip()
    if len(sample) > 160:
        sample = sample[:157] + "..."
    return line_no, sample


def email_findings(text: str, location: str) -> list[Finding]:
    findings: list[Finding] = []
    for match in EMAIL_RE.finditer(text):
        address = match.group(0).lower()
        domain = match.group(1).lower()
        if address in ALLOW_EMAIL_ADDRESSES:
            continue
        if domain in ALLOW_EMAIL_DOMAINS or domain.endswith(".example"):
            continue
        line_no, sample = line_for_match(text, match.start())
        findings.append(Finding(f"{location}:{line_no}", "email-address", sample))
    return findings


def content_findings(text: str, location: str) -> list[Finding]:
    findings = email_findings(text, location)
    for rule, pattern in CONTENT_RULES:
        for match in pattern.finditer(text):
            if rule == "local-user-path" and any(
                placeholder in match.group(0).lower()
                for placeholder in (
                    "username",
                    "yourname",
                    "<user>",
                    "{user}",
                    "{id}",
                    "$user",
                    "[redacted-user]",
                )
            ):
                continue
            if rule == "phone-like-value" and "555" in match.group(0):
                continue
            line_no, sample = line_for_match(text, match.start())
            findings.append(Finding(f"{location}:{line_no}", rule, sample))
    return findings


def read_worktree_file(path: str) -> bytes:
    return (ROOT / path).read_bytes()


def scan_tree() -> list[Finding]:
    findings: list[Finding] = []
    for path in iter_tree_paths():
        if not (ROOT / path).exists():
            continue
        findings.extend(path_findings(path))
        if len(findings) >= MAX_FINDINGS:
            return findings
        try:
            text = safe_text(read_worktree_file(path))
        except FileNotFoundError:
            continue
        except OSError as exc:
            findings.append(Finding(path, "unreadable-file", str(exc)))
            continue
        if text is None:
            continue
        findings.extend(content_findings(text, path))
        if len(findings) >= MAX_FINDINGS:
            return findings
    return findings

def scan_staged() -> list[Finding]:
    """Scan files currently staged in the Git index using batched object reads."""
    findings: list[Finding] = []
    raw = run_git(["ls-files", "--stage", "-z"])
    diff_raw = run_git(["diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR"])
    staged_paths = {decode_path(part) for part in diff_raw.split(b"\0") if part}
    if not staged_paths:
        return findings
    blob_to_path: dict[str, str] = {}
    for entry in raw.split(b"\0"):
        if not entry or b"\t" not in entry:
            continue
        meta, raw_path = entry.split(b"\t", 1)
        path = decode_path(raw_path)
        if path not in staged_paths:
            continue
        findings.extend(path_findings(path, "staged"))
        if len(findings) >= MAX_FINDINGS:
            return findings
        parts = meta.decode("utf-8", errors="replace").split()
        if len(parts) >= 2:
            blob_to_path.setdefault(parts[1], path)
    for oid, data in batch_object_data(list(blob_to_path.keys())).items():
        text = safe_text(data)
        if text is None:
            continue
        findings.extend(content_findings(text, f"staged:{blob_to_path[oid]}"))
        if len(findings) >= MAX_FINDINGS:
            return findings
    return findings


def check_git_ident() -> list[Finding]:
    """Verify active git author and committer identities do not expose private org or personal PII."""
    findings: list[Finding] = []
    for var_name in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):
        ident = decode_path(run_git(["var", var_name])).strip()
        match = re.match(r"^(?P<name>.*?)\s+<(?P<email>[^>]+)>", ident)
        if not match:
            continue
        name = match.group("name").strip()
        email = match.group("email").strip().lower()
        if email not in ALLOW_COMMIT_EMAILS and not any(
            email.endswith(f"@{dom}") for dom in ALLOW_EMAIL_DOMAINS
        ):
            findings.append(Finding(var_name, "non-public-git-email", f"{name} <{email}>"))
        if PRIVATE_ORG_RE.search(name) or PRIVATE_IDENTITY_RE.search(name):
            findings.append(Finding(var_name, "private-git-author-name", f"{name} <{email}>"))
    return findings


def scan_commits(rev_spec: str, *, not_remote: str | None = None) -> list[Finding]:
    """Scan commit metadata and blobs across a commit range or ref."""
    findings: list[Finding] = []
    rev_args = [rev_spec]
    if not_remote:
        rev_args.extend(["--not", f"--remotes={not_remote}"])
    log_raw = decode_path(
        run_git(["log", *rev_args, "--format=%H%x00%an%x00%ae%x00%cn%x00%ce%x00%B%x1e"])
    )
    for entry in log_raw.split("\x1e"):
        entry = entry.strip()
        if not entry:
            continue
        parts = entry.split("\x00", 5)
        if len(parts) < 6:
            continue
        sha, an, ae, cn, ce, msg = parts
        short = sha[:7]
        for label, name, email in (("author", an, ae.lower()), ("committer", cn, ce.lower())):
            if email not in ALLOW_COMMIT_EMAILS and not any(
                email.endswith(f"@{dom}") for dom in ALLOW_EMAIL_DOMAINS
            ):
                findings.append(Finding(f"commit:{short}:{label}", "non-public-git-email", f"{name} <{email}>"))
            if PRIVATE_ORG_RE.search(name) or PRIVATE_IDENTITY_RE.search(name):
                findings.append(Finding(f"commit:{short}:{label}", "private-git-author-name", f"{name} <{email}>"))
        findings.extend(content_findings(msg, f"commit:{short}:message"))

    raw = run_git(["rev-list", "--objects", *rev_args])
    object_paths: list[tuple[str, str]] = []
    for line in decode_path(raw).splitlines():
        parts = line.split(" ", 1)
        if len(parts) == 2 and parts[1]:
            object_paths.append((parts[0], parts[1]))
    object_info = batch_object_info([oid for oid, _ in object_paths])
    seen_blobs: dict[str, str] = {}
    for oid, path in object_paths:
        otype, _ = object_info.get(oid, ("", 0))
        if otype != "blob":
            continue
        if len(findings) < MAX_FINDINGS:
            findings.extend(path_findings(path, f"commits:{rev_spec}"))
        seen_blobs.setdefault(oid, path)
    blob_ids = [
        oid
        for oid, (otype, size) in object_info.items()
        if oid in seen_blobs and otype == "blob" and size <= MAX_TEXT_BYTES
    ]
    for oid, data in batch_object_data(blob_ids).items():
        if len(findings) >= MAX_FINDINGS:
            break
        text = safe_text(data)
        if text is None:
            continue
        findings.extend(content_findings(text, f"commits:{seen_blobs[oid]}"))
    return findings


def scan_all_refs() -> list[Finding]:
    """Scan every reachable commit.

    Path-policy findings and content findings are capped independently so a
    flood of historical path violations can never starve the content scan
    (PII, secrets, private-org terms) — the check that actually matters.
    """
    path_results: list[Finding] = []
    content_results: list[Finding] = []
    object_paths = iter_all_object_paths()
    object_info = batch_object_info([object_id for object_id, _path in object_paths])
    seen_blobs: dict[str, str] = {}

    for object_id, path in object_paths:
        object_type, _size = object_info.get(object_id, ("", 0))
        if object_type != "blob":
            continue
        if len(path_results) < MAX_FINDINGS:
            path_results.extend(path_findings(path, "all-refs"))
        seen_blobs.setdefault(object_id, path)

    blob_ids = [
        object_id
        for object_id, (object_type, size) in object_info.items()
        if object_id in seen_blobs and object_type == "blob" and size <= MAX_TEXT_BYTES
    ]

    for object_id, data in batch_object_data(blob_ids).items():
        if len(content_results) >= MAX_FINDINGS:
            break
        text = safe_text(data)
        if text is None:
            continue
        content_results.extend(content_findings(text, f"all-refs:{seen_blobs[object_id]}"))
    return path_results + content_results


def print_findings(findings: list[Finding]) -> None:
    print("Privacy guard failed. Findings:")
    for finding in findings[:MAX_FINDINGS]:
        print(f"  - {finding.location} [{finding.rule}] {finding.sample}")
    if len(findings) > MAX_FINDINGS:
        print(f"  ... and {len(findings) - MAX_FINDINGS} more")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan tracked content for PII, secrets, and runtime leaks")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--tree", action="store_true", help="Scan the current tracked tree")
    group.add_argument("--staged", action="store_true", help="Scan staged index files")
    group.add_argument("--commits", metavar="REV_SPEC", help="Scan commit metadata and blobs in REV_SPEC")
    group.add_argument("--all-refs", action="store_true", help="Scan every reachable commit")
    parser.add_argument("--not-remote", metavar="REMOTE", help="Exclude commits already on REMOTE when using --commits")
    parser.add_argument("--check-ident", action="store_true", help="Also verify active git author/committer identity")
    args = parser.parse_args(argv)

    if args.all_refs:
        findings = scan_all_refs()
        scope = "all reachable commits"
    elif args.commits:
        findings = scan_commits(args.commits, not_remote=args.not_remote)
        scope = f"commits ({args.commits})"
    elif args.staged:
        findings = scan_staged()
        scope = "staged index"
    else:
        findings = scan_tree()
        scope = "current tracked tree"

    if args.check_ident:
        findings.extend(check_git_ident())

    if findings:
        print_findings(findings)
        return 1
    print(f"Privacy guard passed for {scope}.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
