import subprocess
import tempfile
from pathlib import Path
from unittest import mock
import unittest


from system.scripts import privacy_guard


class TestPrivacyGuardRealUse(unittest.TestCase):
    def test_private_workspace_and_generated_paths_are_blocked(self):
        workspace_rules = {finding.rule for finding in privacy_guard.path_findings("5. Trackers/TASK_MASTER.md")}
        generated_rules = {finding.rule for finding in privacy_guard.path_findings(".codex/skills/example/SKILL.md")}
        subfolder_gitkeep_rules = {
            finding.rule for finding in privacy_guard.path_findings("2. Products/client-alpha/.gitkeep")
        }
        root_file_rules = {finding.rule for finding in privacy_guard.path_findings("temp_token.txt")}
        qa_dir_rules = {finding.rule for finding in privacy_guard.path_findings("system/qa/run.py")}
        orca_runs_rules = {finding.rule for finding in privacy_guard.path_findings("orca-runs/run-1/summary.md")}

        self.assertIn("private-workspace-content", workspace_rules)
        self.assertIn("generated-or-local-runtime-path", generated_rules)
        self.assertIn("private-workspace-content", subfolder_gitkeep_rules)
        self.assertIn("local-runtime-path", root_file_rules)
        self.assertIn("generated-or-local-runtime-path", qa_dir_rules)
        self.assertIn("generated-or-local-runtime-path", orca_runs_rules)
        self.assertEqual(privacy_guard.path_findings("5. Trackers/.gitkeep"), [])
        self.assertEqual(privacy_guard.path_findings("6. Resources/.gitkeep"), [])
        self.assertEqual(privacy_guard.path_findings(".agent/ARCHITECTURE.md"), [])

    def test_content_rules_catch_email_and_local_path_without_static_pii(self):
        email_text = "Owner: " + "alex" + "@" + "privatecorp.invalid"
        path_text = "Local file: " + "/" + "Users/" + "alex/secret.md"
        org_text = "Client: " + "Capti" + "os and " + "Ascen" + "sion and " + "Route" + " Health"
        jwt_text = "eyJhbGciOiJIUzI1NiJ9" + "." + "eyJzdWIiOiIxMjM0NTY3ODkwIn0" + "." + "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
        sp_text = "https://tenant." + "sharepoint" + ".com/sites/internal"
        findings = privacy_guard.content_findings(
            "\n".join([email_text, path_text, org_text, jwt_text, sp_text]),
            "fixture.md",
        )
        rules = {finding.rule for finding in findings}

        self.assertIn("email-address", rules)
        self.assertIn("local-user-path", rules)
        self.assertIn("private-organization-name", rules)
        self.assertIn("jwt-token", rules)
        self.assertIn("private-sharepoint-onedrive-url", rules)

    def test_commits_mode_catches_dirty_parent_behind_clean_tip_and_clean_index(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = Path(tmpdir)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            readme = repo / "README.md"
            readme.write_text("Client: " + "Capti" + "os secret\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Leak Author",
                    "-c",
                    "user.email=leak@" + "privatecorp.invalid",
                    "commit",
                    "-q",
                    "-m",
                    "Dirty parent commit",
                ],
                cwd=repo,
                check=True,
            )
            # Now overwrite with a clean tip commit and leave index clean
            readme.write_text("# Clean Kit README\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=officebeats",
                    "-c",
                    "user.email=officebeats" + "@users.noreply.github.com",
                    "commit",
                    "-q",
                    "-m",
                    "Clean tip commit",
                ],
                cwd=repo,
                check=True,
            )
            with mock.patch.object(privacy_guard, "ROOT", repo):
                self.assertEqual(privacy_guard.scan_staged(), [])
                self.assertEqual(privacy_guard.scan_tree(), [])
                commit_findings = privacy_guard.scan_commits("HEAD")
                rules = {f.rule for f in commit_findings}
                self.assertIn("private-organization-name", rules)
                self.assertIn("non-public-git-email", rules)
                self.assertEqual(privacy_guard.main(["--commits", "HEAD"]), 1)

if __name__ == "__main__":
    unittest.main()
