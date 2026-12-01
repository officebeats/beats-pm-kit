"""
Codex Adapter Regression Tests
==============================
Protects the Codex-specific adapter layer:
- explicit slash-command routing
- generated command index coverage
- workflow resolution via beats.py
"""

import sys
import tempfile
import unittest
from pathlib import Path
from argparse import Namespace


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
SYSTEM_DIR = ROOT_DIR / "system"
sys.path.insert(0, str(SYSTEM_DIR))

from scripts import beats, codex_doctor, sync_cli_adapters


class TestCodexAdapter(unittest.TestCase):
    """Regression tests for Codex-specific adapter behavior."""

    @classmethod
    def setUpClass(cls):
        generated_files = [
            ROOT_DIR / "AGENTS.md",
            ROOT_DIR / "CLAUDE.md",
            ROOT_DIR / "GEMINI.md",
            ROOT_DIR / "CODEX_COMMANDS.md",
        ]
        if any(not path.exists() for path in generated_files):
            sync_cli_adapters.main()

        cls.workflow_meta = sync_cli_adapters.get_workflow_descriptions()
        cls.command_catalog = sync_cli_adapters.get_command_catalog()
        cls.workflow_names = [name for name, _ in cls.workflow_meta]
        cls.command_index = (ROOT_DIR / "CODEX_COMMANDS.md").read_text(encoding="utf-8")
        cls.agents_md = (ROOT_DIR / "AGENTS.md").read_text(encoding="utf-8")

    def test_codex_command_index_exists(self):
        """Codex must have an explicit slash-command routing table."""
        self.assertTrue((ROOT_DIR / "CODEX_COMMANDS.md").exists(), "CODEX_COMMANDS.md missing")

    def test_codex_command_index_covers_all_workflows(self):
        """Every workflow must be represented in the generated Codex command index."""
        for workflow in self.workflow_names:
            with self.subTest(workflow=workflow):
                row_fragment = f"| `/{workflow}` | `.agent/workflows/{workflow}.md` |"
                self.assertIn(
                    row_fragment,
                    self.command_index,
                    f"Missing Codex command routing entry for /{workflow}",
                )

    def test_codex_command_index_count_matches_workflows(self):
        """The number of command rows should match the number of workflows."""
        command_rows = [
            line for line in self.command_index.splitlines()
            if line.startswith("| `/")
        ]
        self.assertEqual(
            len(command_rows),
            len(self.workflow_names),
            "CODEX_COMMANDS.md command count drifted from .agent/workflows",
        )

    def test_codex_command_index_marks_promoted_skills(self):
        """Promoted commands should advertise their native Codex skill adapters."""
        self.assertIn("Native skill `beats-day`", self.command_index)
        self.assertIn("Native skill `beats-track`", self.command_index)
        self.assertIn("Native skill `beats-boss`", self.command_index)
        self.assertIn("Native skill `beats-week`", self.command_index)

    def test_codex_command_index_keeps_update_dispatch_only(self):
        """Dangerous workflows should be available as guarded Codex skills."""
        self.assertIn("| `/update` | `.agent/workflows/update.md` | Deep | Guarded skill `beats-update` |", self.command_index)
        self.assertIn("| `/vacuum` | `.agent/workflows/vacuum.md` | Deep | Guarded skill `beats-vacuum` |", self.command_index)

    def test_agents_md_enforces_slash_command_dispatch(self):
        """AGENTS.md should tell Codex to treat leading /commands as workflow dispatch."""
        self.assertIn("## Runtime Selection", self.agents_md)
        self.assertIn("active runtime", self.agents_md)
        self.assertNotIn("Antigravity first", self.agents_md)
        self.assertNotIn("Codex second", self.agents_md)
        self.assertIn("## Slash Command Dispatch", self.agents_md)
        self.assertIn("If the user's message starts with `/command`:", self.agents_md)
        self.assertIn("Resolve it with `system/scripts/harness_registry.py`", self.agents_md)
        self.assertIn("no more than five directly relevant", self.agents_md)
        self.assertIn("If the command does not exist", self.agents_md)

    def test_agents_md_lists_every_promoted_command_from_the_registry(self):
        """The startup adapter must not drift from registry-backed native skills."""
        promoted = [
            item["name"]
            for item in self.command_catalog
            if item["codex_promotion"] == "skill"
        ]
        rendered = sync_cli_adapters.render_agents_md()
        for command in promoted:
            with self.subTest(command=command):
                self.assertIn(f"`/{command}`", rendered)

    def test_adapter_generation_is_idempotent(self):
        """Re-rendering an adapter must be deterministic and skip identical rewrites."""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "AGENTS.md"
            self.assertTrue(
                sync_cli_adapters.write_if_changed(target, sync_cli_adapters.render_agents_md())
            )
            self.assertFalse(
                sync_cli_adapters.write_if_changed(target, sync_cli_adapters.render_agents_md())
            )

    def test_beats_resolve_workflow_known_command(self):
        """beats.resolve_workflow should map /day to the workflow file."""
        resolved = beats.resolve_workflow("/day")
        self.assertIsNotNone(resolved)
        self.assertEqual(resolved, ROOT_DIR / ".agent" / "workflows" / "day.md")

    def test_beats_resolve_workflow_alias_command(self):
        """Aliases in the command registry should resolve to the canonical workflow."""
        resolved = beats.resolve_workflow("/status focus on blockers")
        self.assertIsNotNone(resolved)
        self.assertEqual(resolved, ROOT_DIR / ".agent" / "workflows" / "day.md")

    def test_beats_resolve_workflow_unknown_command(self):
        """Unknown slash commands should not resolve to an arbitrary workflow."""
        self.assertIsNone(beats.resolve_workflow("/does-not-exist"))

    def test_beats_collect_extra_args_supports_passthrough(self):
        """beats.py should support modern -- passthrough syntax for script args."""
        args = Namespace(args="", passthrough=["--", "--json"])
        self.assertEqual(beats.collect_extra_args(args), ["--json"])

    def test_beats_collect_extra_args_preserves_legacy_args(self):
        """beats.py should preserve legacy --args behavior."""
        args = Namespace(args="--json --count 3", passthrough=[])
        self.assertEqual(beats.collect_extra_args(args), ["--json", "--count", "3"])

    def test_beats_gateway_exposes_router_and_obsidian_health_scripts(self):
        """The universal gateway should expose deterministic router utilities."""
        self.assertIn("route", beats.SCRIPT_COMMANDS)
        self.assertIn("context-router", beats.SCRIPT_COMMANDS)
        self.assertIn("command-integrity", beats.SCRIPT_COMMANDS)
        self.assertIn("codex-doctor", beats.SCRIPT_COMMANDS)
        self.assertIn("codex-setup", beats.SCRIPT_COMMANDS)
        self.assertIn("obsidian", beats.SCRIPT_COMMANDS)
        self.assertIn("obsidian-mcp", beats.SCRIPT_COMMANDS)
        self.assertIn("personal-memory", beats.SCRIPT_COMMANDS)
        self.assertIn("system/scripts/pm_decision_router.py", beats.SCRIPT_COMMANDS["route"])
        self.assertIn("system/scripts/context_router.py", beats.SCRIPT_COMMANDS["context-router"])
        self.assertIn("system/scripts/command_integrity.py", beats.SCRIPT_COMMANDS["command-integrity"])
        self.assertIn("system/scripts/obsidian_mcp_health.py", beats.SCRIPT_COMMANDS["obsidian-mcp"])
        self.assertIn("system/scripts/personal_memory.py", beats.SCRIPT_COMMANDS["personal-memory"])

    def test_codex_doctor_uses_the_current_feature_inventory_contract(self):
        """Codex health checks should consume the same registry-backed inventory as release checks."""
        inventory = codex_doctor.collect_inventory(ROOT_DIR)
        visibility = codex_doctor._skill_visibility()

        self.assertNotIn("CODEX_PROMPT.md", codex_doctor.GENERATED_FILES)
        self.assertNotIn(".codex/rules.md", codex_doctor.GENERATED_FILES)
        self.assertIn("personal_memory", codex_doctor.run_checks())
        self.assertEqual(
            visibility["expected_count"],
            inventory["codex"]["promoted_skill_commands_count"],
        )
        self.assertEqual(visibility["temp_generation_count"], visibility["expected_count"])

    def test_desktop_surface_adapters_exist_and_point_at_agent_contract(self):
        """ChatGPT desktop and Claude Cowork entrypoints ship with the kit."""
        for name in ("CHATGPT.md", "COWORK.md"):
            path = ROOT_DIR / name
            self.assertTrue(path.exists(), f"{name} missing")
            self.assertIn(".agent/", path.read_text(encoding="utf-8"))

    def test_agents_md_points_at_local_settings_only_when_present(self):
        """SETTINGS.md/STATUS.md are user-local; the adapter must not dead-end a clean clone."""
        self.assertNotIn("Read `SETTINGS.md` and `STATUS.md` first", self.agents_md)
        self.assertIn("If `SETTINGS.md` or `STATUS.md` exist locally", self.agents_md)

    def test_antigravity_loads_obsidian_rule_conditionally(self):
        """The Obsidian/naming rule is a conditional load, not a startup load."""
        antigravity = (ROOT_DIR / "ANTIGRAVITY.md").read_text(encoding="utf-8")
        self.assertIn("OBSIDIAN_AND_NAMING_STANDARDS.md` only for", antigravity)


if __name__ == "__main__":
    unittest.main()
