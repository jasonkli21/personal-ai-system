"""Navigation checks run entirely against tracked test repositories and their Git objects."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from context_map import ROOT, impact, load_registry, scope, tracked_paths, validate
from inventory import local_git, pas_inventory, resolve_revision


class ContextMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()

    def test_registry_matches_tracked_paths_symbols_and_make_targets(self):
        self.assertEqual(validate(ROOT, self.registry), [])

    def test_default_search_keeps_authority_and_tests_in_scope(self):
        paths = scope(self.registry, tracked_paths(ROOT), "local-bridge")
        for path in (
            "backend/src/personal_ai/local_bridge/store.py",
            "backend/src/personal_ai/auth/dispatch_grants.py",
            "backend/src/personal_ai/persistence/postgres/auth.py",
            "backend/tests/test_chatgpt_bridge_transport.py",
            "backend/tests/test_application_plan_process_delivery.py",
        ):
            self.assertIn(path, paths)

    def test_evaluation_history_and_generated_layers_are_explicit(self):
        tracked = [
            "backend/src/personal_ai/evaluation/planning.py",
            "backend/src/personal_ai/context/assembler.py",
            "docs/history/README.md",
            "docs/platform-independence/consumer-v1.openapi.json",
        ]
        self.assertEqual(scope(self.registry, tracked), [tracked[1]])
        self.assertIn(tracked[0], scope(self.registry, tracked, "evaluation"))
        self.assertIn(
            tracked[0], scope(self.registry, tracked, "context", layers=["evaluation"])
        )
        self.assertNotIn(tracked[0], scope(self.registry, tracked, "context"))
        self.assertIn(tracked[2], scope(self.registry, tracked, layers=["history"]))
        self.assertIn(tracked[3], scope(self.registry, tracked, layers=["generated"]))
        self.assertEqual(scope(self.registry, tracked, all_layers=True), tracked)


class GitNavigationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        local_git(self.root, "init", "--quiet")
        local_git(self.root, "config", "user.name", "Navigation Test")
        local_git(self.root, "config", "user.email", "navigation@example.invalid")
        local_git(self.root, "config", "commit.gpgsign", "false")

    def write(self, name, body):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)

    def commit(self, message):
        local_git(self.root, "add", "--all")
        local_git(self.root, "commit", "--quiet", "-m", message)
        return resolve_revision(self.root, "HEAD")

    def test_impact_reports_both_sides_of_a_rename_and_unmapped_deletion(self):
        old = "backend/src/personal_ai/local_bridge/example.py"
        new = "backend/src/personal_ai/reasoning/renamed\tfile.py"
        removed = "unmapped/file.txt"
        self.write(old, b"def example():\n    pass\n")
        self.write(removed, b"old note\n")
        base = self.commit("base")
        (self.root / new).parent.mkdir(parents=True)
        (self.root / old).rename(self.root / new)
        (self.root / removed).unlink()
        head = self.commit("rename and delete")

        result = impact(self.root, load_registry(), base, head)
        self.assertEqual(result["capabilities"], ["local-bridge", "reasoning"])
        self.assertEqual(result["unmapped"], [removed])
        self.assertEqual(
            result["changes"],
            [
                {
                    "status": "R100",
                    "paths": {old: ["local-bridge"], new: ["reasoning"]},
                },
                {"status": "D", "paths": {removed: []}},
            ],
        )

    def test_inventory_uses_requested_commit_bytes_and_ignores_untracked_content(self):
        self.write(".gitignore", b"private.txt\n")
        self.write("tracked.md", b"# Title\n\nbody\n")
        self.write("image.bin", b"\x00\xff")
        base = self.commit("baseline")
        self.write("private.txt", b"untracked synthetic data")
        self.write("tracked.md", b"working tree edit")
        report = pas_inventory(self.root, base, paths=True)
        self.assertEqual(
            report["total"], {"files": 3, "bytes": 28, "lines": 4, "nonblank_lines": 3}
        )
        self.assertEqual(report["format"]["binary"]["bytes"], 2)
        self.assertNotIn("private.txt", {row["path"] for row in report["paths"]})
        self.assertNotIn("private.txt", tracked_paths(self.root))

    def test_git_options_are_not_accepted_as_revisions(self):
        self.write("tracked.md", b"x")
        self.commit("base")
        with self.assertRaises(subprocess.CalledProcessError):
            resolve_revision(self.root, "--help")


if __name__ == "__main__":
    unittest.main()
