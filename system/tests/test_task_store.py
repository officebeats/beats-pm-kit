import tempfile
import unittest
from pathlib import Path

from system.scripts import task_store


class TestTaskStore(unittest.TestCase):
    def make_root(self) -> Path:
        root = Path(tempfile.mkdtemp())
        (root / "5. Trackers" / "tasks").mkdir(parents=True)
        return root

    def test_rebuilds_readable_task_master_from_task_notes(self):
        root = self.make_root()
        path = root / "5. Trackers" / "tasks" / "confirm-beta-customer-list.md"
        path.write_text(
            """---
title: Confirm beta customer list
task_id: BPM-0123
status: next
owner: Product
due: 2026-07-24
---

# Confirm beta customer list

## Summary

Confirm the launch cohort.
""",
            encoding="utf-8",
        )

        output = task_store.rebuild_task_master(root)
        text = output.read_text(encoding="utf-8")

        self.assertIn("title: Task Master", text)
        self.assertIn("# Task Master", text)
        self.assertIn("[[confirm-beta-customer-list\\|Confirm beta customer list]]", text)
        self.assertNotIn("BPM-0123", text)

    def test_parses_legacy_id_heading_without_renaming_file(self):
        root = self.make_root()
        path = root / "5. Trackers" / "tasks" / "PLAN-014.md"
        path.write_text(
            "# PLAN-014 — Review recommendation work\n\n> **Status:** Active\n> **Owner:** Owner\n",
            encoding="utf-8",
        )

        task = task_store.parse_task(path)

        self.assertIsNotNone(task)
        self.assertEqual(task.task_id, "PLAN-014")
        self.assertEqual(task.title, "Review recommendation work")
        self.assertEqual(task.path.name, "PLAN-014.md")

    def test_human_filename_collision_gets_stable_suffix(self):
        root = self.make_root()
        tasks = root / "5. Trackers" / "tasks"
        (tasks / "confirm-beta-customer-list.md").write_text("existing", encoding="utf-8")

        path = task_store.unique_task_path(root, "Confirm beta customer list")

        self.assertEqual(path.name, "confirm-beta-customer-list-2.md")

    def test_round_trips_workstream_and_inferred_fields(self):
        root = self.make_root()
        path = root / "5. Trackers" / "tasks" / "confirm-beta-customer-list.md"
        record = task_store.TaskRecord(
            task_id="BPM-0123",
            title="Confirm beta customer list",
            path=path,
            workstream="Search beta",
            source_refs=["3. Meetings/transcripts/granola/launch.md"],
            inferred_fields=["owner", "due"],
        )
        path.write_text(
            task_store.render_task(
                record,
                summary="Confirm the cohort.",
                context="Granola and Teams both mention the launch cohort.",
                next_action="Confirm owner",
                source="Triangulated evidence",
            ),
            encoding="utf-8",
        )

        parsed = task_store.parse_task(path)

        self.assertIsNotNone(parsed)
        self.assertEqual(parsed.workstream, "Search beta")
        self.assertEqual(parsed.inferred_fields, ["owner", "due"])

    def test_apostrophe_title_round_trips_without_compounding_escapes(self):
        root = self.make_root()
        path = root / "5. Trackers" / "tasks" / "review-peters-weekly-report.md"
        record = task_store.TaskRecord(
            task_id="P1-008",
            title="Review Peter's Weekly Report",
            path=path,
        )
        render_kwargs = dict(
            summary="Review the report.",
            context="Weekly report review with Peter.",
            next_action="Review report",
            source="Test fixture",
        )
        path.write_text(task_store.render_task(record, **render_kwargs), encoding="utf-8")

        for _ in range(3):
            parsed = task_store.parse_task(path)
            self.assertIsNotNone(parsed)
            self.assertEqual(parsed.title, "Review Peter's Weekly Report")
            path.write_text(task_store.render_task(parsed, **render_kwargs), encoding="utf-8")

        text = path.read_text(encoding="utf-8")
        self.assertIn("Review Peter''s Weekly Report", text)
        self.assertNotIn("''''", text)

    def test_descriptive_task_id_and_flexible_resolution(self):
        root = self.make_root()
        tasks_dir = root / "5. Trackers" / "tasks"
        descriptive_id = task_store.make_descriptive_task_id("Join Nate daily internal team call", prefix="PROP", number=1)
        self.assertEqual(descriptive_id, "prop-001-join-nate-daily-internal-team")

        task_path = tasks_dir / f"{descriptive_id}.md"
        record = task_store.TaskRecord(
            task_id=descriptive_id,
            title="Join Nate daily internal team call",
            path=task_path,
        )
        task_path.write_text(task_store.render_task(record, summary="Call summary", context="Context", next_action="Action", source="Notes"), encoding="utf-8")

        # Test resolution by full ID, short ID, slug, and filename stem
        by_full = task_store.task_by_id(root, "prop-001-join-nate-daily-internal-team")
        self.assertIsNotNone(by_full)
        self.assertEqual(by_full.title, "Join Nate daily internal team call")

        by_short = task_store.task_by_id(root, "prop-001")
        self.assertIsNotNone(by_short)
        self.assertEqual(by_short.title, "Join Nate daily internal team call")

        by_slug = task_store.task_by_id(root, "join-nate-daily")
        self.assertIsNotNone(by_slug)
        self.assertEqual(by_slug.title, "Join Nate daily internal team call")

    def test_rebuild_writes_followups_hub_with_open_tasks_only(self):
        root = self.make_root()
        tasks = root / "5. Trackers" / "tasks"
        (tasks / "open-task.md").write_text(
            """---
title: Chase the vendor reply
task_id: BPM-0200
status: next
owner: Product
due: 2026-07-24
---

# Chase the vendor reply
""",
            encoding="utf-8",
        )
        (tasks / "closed-task.md").write_text(
            """---
title: Finished paperwork
task_id: BPM-0201
status: done
owner: Product
---

# Finished paperwork
""",
            encoding="utf-8",
        )

        task_store.rebuild_task_master(root)

        hub = root / "5. Trackers" / "follow-ups" / "index.md"
        text = hub.read_text(encoding="utf-8")
        self.assertIn("title: Follow-ups", text)
        self.assertIn("Chase the vendor reply", text)
        self.assertNotIn("Finished paperwork", text)


if __name__ == "__main__":
    unittest.main()
