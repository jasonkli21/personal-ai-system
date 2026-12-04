"""Navigation checks run entirely against tracked test repositories and their Git objects."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from context_map import (
    ROOT, entrypoint_exists, entrypoint_location, impact, load_registry, scope, tracked_paths, validate,
)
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

    def test_focused_authority_coverage(self):
        cases = {
            "auth": (
                "backend/tests/test_profile_consent.py",
                "backend/tests/test_context_authorization.py",
                "backend/tests/test_memory_disclosure_authorization.py",
            ),
            "inference": ("backend/tests/test_subscription_entitlements.py",),
            "strict-free": (
                "backend/src/personal_ai/routing/service.py",
                "backend/tests/test_inference_execution.py",
                "backend/tests/app_context_support/routed_gemini.py",
            ),
            "local-bridge": (
                "backend/tests/test_chatgpt_bridge_transport.py",
                "backend/tests/test_application_plan_process_delivery.py",
                "docs/context-inference-integration/evidence/2026-12-01-phase-6-remediation.md",
            ),
            "outbound-mcp": (
                "adapters/mcp_context/tests/test_native_host_isolation.py",
                "backend/tests/test_context_authorization.py",
                "docs/decisions/0031-recipient-bound-outbound-context-mcp.md",
            ),
            "applications": (
                "backend/tests/test_private_dispatch.py",
                "backend/tests/app_context_support/process_delivery.py",
                "docs/platform-independence/private-source-dispatch-v1.md",
            ),
            "chat": (
                "backend/src/personal_ai/api/chat_stream.py",
                "backend/tests/test_conversation_routes.py",
            ),
        }
        tracked = tracked_paths(ROOT)
        for task, required in cases.items():
            with self.subTest(task=task):
                focused = set(scope(self.registry, tracked, task, focused=True))
                expanded = set(scope(self.registry, tracked, task))
                self.assertTrue(set(required) <= focused <= expanded)
                self.assertIn("backend/tests/conftest.py", focused)

    def test_symbols_require_declarations(self):
        for blob in (
            b"// export const selected = 1",
            b"/*\nexport const selected = 1\n*/",
            b"const selected = 1",
        ):
            self.assertFalse(entrypoint_exists(blob, "client.ts", "selected"))
        self.assertTrue(entrypoint_exists(b"export async function selected() {}", "client.ts", "selected"))
        self.assertTrue(entrypoint_exists(b"async def selected(): pass", "worker.py", "selected"))
        self.assertFalse(entrypoint_exists(b"import selected", "worker.py", "selected"))
        service = b"class Service:\n    async def select(self): pass\n    fake = select\n"
        self.assertTrue(entrypoint_exists(service, "worker.py", "Service.select"))
        self.assertFalse(entrypoint_exists(service, "worker.py", "Other.select"))
        self.assertFalse(entrypoint_exists(service, "worker.py", "Service.fake"))

    def test_entrypoint_location_includes_decorator_and_requires_class_owner(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "worker.py").write_text(
                "class Service:\n    @decorator\n    def handle(self):\n        pass\n"
            )
            self.assertEqual(
                entrypoint_location(root, "worker.py::Service.handle"),
                "worker.py::Service.handle (lines 2-4)",
            )
            self.assertEqual(
                entrypoint_location(root, "worker.py::Other.handle"),
                "worker.py::Other.handle (declaration missing)",
            )

    def test_show_locations_keeps_related_authority_and_adds_its_range(self):
        command = ["python3", "stabilization/scripts/context_map.py", "show", "chat"]
        plain = subprocess.check_output(command, cwd=ROOT, text=True)
        located = subprocess.check_output([*command, "--locations"], cwd=ROOT, text=True)
        authority = "Also inspect auth: backend/src/personal_ai/auth/scope.py::RequestScope"
        self.assertIn(f"{authority} — ", plain)
        self.assertIn(f"{authority} (lines ", located)

    def test_focused_backend_check_requires_a_runnable_test_path(self):
        capability = {**self.registry["auth"], "tests": ["backend/tests/conftest.py"]}
        self.assertEqual(validate(ROOT, {"auth": {**capability, "depends_on": []}}), [
            "auth: backend-test-focused needs a collected test file route",
        ])

    def test_path_with_symbol_separator_requires_a_symbol(self):
        target = "backend/src/personal_ai/auth/scope.py::"
        capability = {**self.registry["auth"], "entrypoints": [target], "depends_on": []}
        self.assertEqual(validate(ROOT, {"auth": capability}), [
            f"auth: missing entrypoint symbol {target}",
        ])

    def test_experiment_routes_keep_named_witnesses_and_opt_in_raw_receipts(self):
        tracked = tracked_paths(ROOT)
        cases = {
            "memory-context-utility": (
                "experiments/memory/context_utility/artifact_profile.py",
                "experiments/memory/context_utility/test_controls.py",
                "docs/memory/evidence/context-utility/observations-v2.json",
            ),
            "strategy-comparison": (
                "experiments/reasoning/strategy_comparison/protocol-v1.json",
                "experiments/reasoning/strategy_comparison/test_comparison.py",
                "docs/reasoning-engine/evidence/strategy-comparison/source.json.gz",
            ),
        }
        for task, (owner, test, receipt) in cases.items():
            with self.subTest(task=task):
                focused = scope(self.registry, tracked, task, focused=True)
                self.assertIn(owner, focused)
                self.assertIn(test, focused)
                self.assertNotIn(receipt, focused)
                self.assertNotIn(receipt, scope(self.registry, tracked))
                self.assertNotIn(owner, scope(self.registry, tracked, "chat"))
                self.assertIn(receipt, scope(self.registry, tracked, task, layers=["history"]))

    def test_release_route_covers_trust_and_typed_sdk_checks(self):
        focused = scope(self.registry, tracked_paths(ROOT), "release-trust", focused=True)
        for owner in (
            "backend/scripts/release_profiles.py",
            "backend/scripts/release_preflight.py",
            "backend/scripts/source_free_sdk_probe.py",
            "backend/scripts/test_release_profiles.py",
            "backend/scripts/test_release_artifacts.py",
            "sdk/python/src/personal_ai_sdk/application_plan.py",
        ):
            self.assertIn(owner, focused)
        self.assertNotIn("backend/src/personal_ai/evaluation/context_planner.py", focused)

    def test_invalid_registry_reports_unknown_dependency_and_untracked_anchor(self):
        registry = {
            "auth": {
                **self.registry["auth"],
                "depends_on": ["missing"],
                "anchors": ["untracked-secret.txt"],
            }
        }
        self.assertEqual(validate(ROOT, registry), [
            "auth: invalid dependency missing",
            "auth: untracked shared anchor untracked-secret.txt",
        ])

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

    def test_auth_impact_includes_authority_consumers_and_runnable_selectors(self):
        auth = "backend/src/personal_ai/auth/scope.py"
        target = "backend/tests/test_private_dispatch.py"
        self.write(auth, b"original")
        self.write(target, b"test")
        base = self.commit("base")
        self.write(auth, b"changed")
        self.write(".github/workflows/quality.yml", b"changed")
        head = self.commit("authority change")
        registry = load_registry()
        result = impact(self.root, registry, base, head)
        self.assertEqual(result, impact(self.root, registry, base, head))
        self.assertIn("auth", result["direct_verification"])
        self.assertIn("outbound-mcp", result["dependent_capabilities"])
        self.assertIn("reasoning", result["transitive_capabilities"])
        self.assertIn("consumer-contract-check", result["downstream_verification"]["applications"]["checks"])
        self.assertIn("tests/test_private_dispatch.py", result["downstream_verification"]["applications"]["backend_test_args"])
        self.assertIn(".github/workflows/quality.yml", result["manual_review"])
        self.assertEqual(impact(self.root, registry, head, head)["downstream_verification"], {})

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
