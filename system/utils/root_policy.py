"""Shared root, privacy, and local-runtime policy for Beats PM Kit."""

from __future__ import annotations

from pathlib import Path


PUBLIC_ROOT_FILES = {
    ".antigravityignore",
    ".cursorignore",
    ".editorconfig",
    ".gitattributes",
    ".gitignore",
    ".nvmrc",
    ".python-version",
    "AGENTS.md",
    "ANTIGRAVITY.md",
    "CHATGPT.md",
    "CLAUDE.md",
    "CODEX_COMMANDS.md",
    "COWORK.md",
    "GEMINI.md",
    "OBSIDIAN.md",
    "README.md",
    "START-HERE-FTUE.md",
    "VERSION",
    "install.sh",
}

LOCAL_ONLY_ROOT_FILES = {
    ".cursorrules",
    ".cursorrules 2",
    ".initialized",
    ".mcp.json",
    "ACTION_PLAN.md",
    "BRAIN_DUMP.md",
    "CODEX_PROMPT.md",
    "CONVENTIONS.md",
    "DECISION_LOG.md",
    "SESSION_MEMORY.md",
    "SETTINGS.md",
    "STATUS.md",
    "requirements.txt",
    "task.md",
    "walkthrough.md",
    "implementation_plan.md",
}

DEPRECATED_ROOT_FILES = {
    ".gitkeep",
    "KERNEL.md",
    "debug_vacuum.py",
    "temp_copy.py",
}

PRIVATE_WORKSPACE_ROOTS = {
    "0. Incoming",
    "1. Company",
    "2. Products",
    "3. Meetings",
    "4. People",
    "5. Trackers",
    "6. Resources",
    "9. SOPs",
    "7. Partners",
    "8. Clients",
}

OPTIONAL_WORKSPACE_ROOTS: set[str] = set()

ALLOWED_SKELETON_GITKEEPS = {
    "0. Incoming/.gitkeep",
    "0. Incoming/archive/.gitkeep",
    "0. Incoming/staging/.gitkeep",
    "1. Company/.gitkeep",
    "2. Products/.gitkeep",
    "3. Meetings/.gitkeep",
    "3. Meetings/chat-transcripts/.gitkeep",
    "3. Meetings/daily-briefs/.gitkeep",
    "3. Meetings/reports/chat-runs/.gitkeep",
    "3. Meetings/summaries/.gitkeep",
    "3. Meetings/transcripts/.gitkeep",
    "3. Meetings/weekly-digests/.gitkeep",
    "4. People/.gitkeep",
    "5. Trackers/.gitkeep",
    "5. Trackers/archive/.gitkeep",
    "5. Trackers/tasks/.gitkeep",
    "6. Resources/.gitkeep",
    "9. SOPs/.gitkeep",
    "7. Partners/.gitkeep",
    "8. Clients/.gitkeep",
}

GENERATED_RUNTIME_DIRS = {
    ".beats",
    ".claude",
    ".cline",
    ".codex",
    ".context",
    ".continue",
    ".copilot",
    ".cursor",
    ".gemini",
    ".kilocode",
    ".kiro",
    ".obsidian",
    ".switchboard",
    ".trae",
    ".vscode",
    ".windsurf",
    ".zed",
}

LOCAL_RUNTIME_PREFIXES = {
    ".github/agents/",
    ".github/skills/",
    ".github/copilot-instructions.md",
    ".omx/",
    ".opencode/",
    "_agent",
    "_agents",
    "_omp/",
    "Capti" "os/",
    "Task-Master/",
    "cockpit/",
    "digests/",
    "mailbox/",
    "node_modules/",
    "orca-runs/",
    "out/",
    "reference/",
    "screenshots/",
    "system/qa/",
    "temp_browser_profile/",
}

LOCAL_RUNTIME_EXACT_PATHS = {
    ".mcp.json",
    ".cursorrules",
    ".cursorrules 2",
    "CODEX_PROMPT.md",
    "CONVENTIONS.md",
    "system/config.json",
    "system/scripts/build_executive_brief.py",
    "system/scripts/build_social_listening_brief.py",
    "system/scripts/muse_orca_relay.py",
    "system/scripts/upload_dpr_to_notebooklm.py",
    "temp_token.txt",
}

ALLOWED_TRACKED_ROOT_DIRS = {
    ".agent",
    ".github",
    ".githooks",
    ".omp",
    "packs",
    "system",
    *PRIVATE_WORKSPACE_ROOTS,
}

ALLOWED_ROOT_DIRS = {
    *ALLOWED_TRACKED_ROOT_DIRS,
    ".beats",
    ".git",
    *OPTIONAL_WORKSPACE_ROOTS,
    *GENERATED_RUNTIME_DIRS,
}

LOCAL_CACHE_PATHS = {
    ".DS_Store",
    "system/content_index.json",
    "system/context_cache.json",
}

ROOT_CLEANUP_ARCHIVE = Path("0. Incoming") / "root-cleanup"


def normalize_path(path: str | Path) -> str:
    """Normalize a repo-relative path for policy checks."""
    normalized = str(path).replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized.lstrip("/")


def top_level(path: str | Path) -> str:
    """Return the first repo-relative path segment."""
    return normalize_path(path).split("/", 1)[0]


def generated_or_local_prefixes() -> tuple[str, ...]:
    """Return path prefixes that must never be tracked."""
    prefixes = {f"{name}/" for name in GENERATED_RUNTIME_DIRS}
    prefixes.update(LOCAL_RUNTIME_PREFIXES)
    return tuple(sorted(prefixes))


def is_private_workspace_content(path: str | Path) -> bool:
    """True when a path is private workspace content rather than core skeleton."""
    normalized = normalize_path(path)
    root = top_level(normalized)
    if root not in PRIVATE_WORKSPACE_ROOTS:
        return False
    return normalized not in ALLOWED_SKELETON_GITKEEPS


def is_forbidden_tracked_path(path: str | Path) -> bool:
    """True when a path should not be part of the public repo."""
    normalized = normalize_path(path)
    if normalized in LOCAL_RUNTIME_EXACT_PATHS:
        return True
    if is_private_workspace_content(normalized):
        return True
    if any(
        normalized == prefix.rstrip("/") or normalized.startswith(prefix)
        for prefix in generated_or_local_prefixes()
    ):
        return True
    if "/" not in normalized:
        return normalized not in PUBLIC_ROOT_FILES
    return top_level(normalized) not in ALLOWED_TRACKED_ROOT_DIRS
