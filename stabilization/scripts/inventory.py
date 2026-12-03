"""Compare fixed baselines with task source; requires Python >=3.12 for domain syntax."""

import argparse
import ast
import hashlib
import json
import os
import subprocess
from collections import Counter
from pathlib import Path, PurePosixPath

PROJECTS = Path(__file__).resolve().parents[3]
REPOSITORIES = (
    "personal-ai-system",
    "shopping-assistant",
    "personal-finance",
    "personal-travel-app",
    "health-app",
)
BASELINES = {
    "personal-ai-system": "c029194156c570ec55f8173af969702f0265e57b",
    "shopping-assistant": "2268b944ffa8fe5c2e6f2787c88dea616160e398",
    "personal-finance": "495c21186b68215bf110ab6ab3115cd67190cc67",
    "personal-travel-app": "09584976d46c67c97a19c72d173b2ee88dbcb31c",
    "health-app": "7fb84c76217c772b2bce6715744b8294afafa771",
}
EXCLUDED_USER_FILES = (
    "docs/phase-11-independent-review-2026-10-07.md",
    "docs/phase-12-independent-review-2026-10-07.md",
    "docs/phase-13-independent-review-2026-10-07.md",
    "docs/phase-14-independent-review-2026-10-07.md",
    "docs/phase-15-independent-review-2026-10-07.md",
    "docs/phase-17r-independent-review-2026-10-08.md",
    "docs/personal-ai-chapter-2/litellm-routing-review-handoff-2026-10-08.md",
    "docs/planning/phase-8-independent-review-handoff.md",
    "docs/planning/phase-9-independent-review-handoff.md",
    "docs/shopping-assistant-maintainability-review-handoff.md",
    "docs/reviews/phase-9-independent-review.md",
    "frontend/pnpm-workspace.yaml",
)


def git(root: Path, *arguments: str) -> bytes:
    return subprocess.check_output(["git", *arguments], cwd=root)


def category(name: str) -> str:
    if (
        name.endswith(("generated.ts", "schema.d.ts", "task_wire.py"))
        or name == "packages/api-types/src/index.ts"
        or (name.endswith("task_control.py") and "/contracts/" not in name)
    ):
        return "generated_contract"
    if name.startswith("docs/") or name.endswith(".md"):
        return "documentation"
    if "lock" in Path(name).name or name.endswith((".tsbuildinfo", ".lock")):
        return "lock_or_build"
    if name.endswith(".json") or "/fixtures/" in name:
        return "data_or_contract"
    if any(part in {"tests", "test", "e2e"} for part in Path(name).parts):
        return "tests"
    if name.endswith((".py", ".tsx", ".ts")) and any(
        part in {"src", "app", "components", "lib"} for part in Path(name).parts
    ):
        return "production"
    return "configuration_or_tooling"


def inventory(root: Path, names: list[str], *, baseline: bool) -> dict:
    rows = []
    for name in names:
        data = (
            git(root, "show", f"{BASELINES[root.name]}:{name}")
            if baseline
            else (root / name).read_bytes()
        )
        rows.append(
            {
                "path": name,
                "bytes": len(data),
                "nonblank_lines": sum(bool(line.strip()) for line in data.splitlines()),
                "category": category(name),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )
    return {
        kind: sorted(
            (row for row in rows if row["category"] == kind),
            key=lambda row: row["bytes"],
            reverse=True,
        )[:15]
        for kind in {row["category"] for row in rows}
    }


CORE = "backend/src/personal_ai/"
CODE = {".py", ".ts", ".tsx", ".js", ".mjs", ".css", ".sql"}
GENERATED_CONTRACTS = {
    "docs/platform-independence/consumer-v1.openapi.json",
}


def local_git(root: Path, *arguments: str, input_bytes: bytes | None = None) -> bytes:
    # Missing objects in a partial clone are a local error, not an implicit fetch.
    return subprocess.run(
        ["git", *arguments],
        cwd=root,
        input=input_bytes,
        capture_output=True,
        check=True,
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"},
    ).stdout


def resolve_revision(root: Path, ref: str) -> str:
    return (
        local_git(
            root, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"
        )
        .decode()
        .strip()
    )


def pas_historical_category(name: str) -> str:
    """Comparable with the original PAS path/byte inventory."""
    path = PurePosixPath(name)
    if (
        name.startswith(("docs/", "stabilization/archive/"))
        or path.suffix == ".md"
        or name == "LICENSE"
    ):
        return "documentation/history"
    if {"tests", "test"} & set(path.parts) or path.match("test_*.py"):
        return "tests"
    if name.startswith((CORE + "evaluation/", "backend/evaluation/", "experiments/")):
        return "evaluation/experiments"
    if path.name in {"uv.lock", "pnpm-lock.yaml"}:
        return "dependency locks"
    if (
        path.suffix in CODE
        and name.startswith(
            (
                "backend/src/",
                "frontend/src/",
                "adapters/",
                "sdk/python/src/",
                "integrations/chatgpt_sites/",
            )
        )
        and "fixtures" not in path.parts
    ):
        return "product implementation"
    if name.startswith(("reference-apps/", "examples/", "sdk/contract-probes/")):
        return "examples/reference apps"
    return "other"


def context_layer(name: str) -> str:
    """Trees omitted from default search. Deeper routes can still name any tracked path."""
    if name.startswith((CORE + "evaluation/", "backend/evaluation/", "experiments/")):
        return "evaluation"
    if name.startswith(
        (
            "docs/history/",
            "docs/personal-ai-chapter-2/",
            "docs/releases/",
            "docs/phase-",
            "docs/hxe-",
            "docs/platform-independence/pi-",
            "docs/memory/evidence/context-utility/",
            "docs/reasoning-engine/evidence/strategy-comparison/",
            "stabilization/archive/",
        )
    ):
        return "history"
    if name.endswith(".json") and name.startswith(
        ("docs/memory/", "docs/context-inference-integration/evidence/")
    ):
        return "history"
    if name in GENERATED_CONTRACTS or PurePosixPath(name).name in {
        "uv.lock",
        "pnpm-lock.yaml",
    }:
        return "generated"
    return "default"


def pas_category(name: str) -> str:
    path = PurePosixPath(name)
    parts = set(path.parts)
    if name in GENERATED_CONTRACTS:
        return "generated contracts"
    if path.name in {"uv.lock", "pnpm-lock.yaml"}:
        return "dependency locks"
    if context_layer(name) == "evaluation":
        return "evaluation code" if path.suffix in CODE else "evaluation data"
    if name.startswith("docs/") or path.suffix == ".md" or name == "LICENSE":
        return "history/plans" if context_layer(name) == "history" else "docs/evidence"
    if name.startswith(
        (CORE + "persistence/migrations/", CORE + "persistence/migrations_py/")
    ):
        return "migrations"
    if "fixtures" in parts:
        return "test/optional fixtures"
    if {"tests", "test"} & parts or path.match("test_*.py"):
        return "tests/support"
    if name.startswith(("reference-apps/", "examples/", "adapters/", "integrations/")):
        return "optional packages/examples"
    if path.suffix in CODE and name.startswith(
        (CORE, "frontend/src/", "sdk/python/src/")
    ):
        return "handwritten product source"
    return "tooling/config/resources"


def git_blobs(root: Path, oids: list[str]):
    """Read only named Git blobs, in one process even for a large tree."""
    output = local_git(
        root,
        "cat-file",
        "--batch",
        input_bytes="".join(f"{oid}\n" for oid in oids).encode(),
    )
    offset = 0
    for oid in oids:
        end = output.index(b"\n", offset)
        blob, kind, size = output[offset:end].decode().split()
        if blob != oid or kind != "blob":
            raise ValueError(f"unexpected Git object: {blob} {kind}")
        offset = end + 1 + int(size)
        yield output[end + 1 : offset]
        if output[offset : offset + 1] != b"\n":
            raise ValueError(f"incomplete Git object: {blob}")
        offset += 1


def text_format(mode: str, data: bytes) -> str:
    if mode == "120000":
        return "symlink"
    if mode == "160000":
        return "submodule"
    if data.startswith(b"version https://git-lfs.github.com/spec/v1\noid sha256:"):
        return "LFS pointer"
    if b"\0" not in data:
        try:
            data.decode("utf-8")
            return "text"
        except UnicodeDecodeError:
            pass
    return "binary"


def pas_inventory(root: Path, ref: str, *, paths: bool = False) -> dict:
    commit = resolve_revision(root, ref)
    tree = local_git(root, "rev-parse", f"{commit}^{{tree}}").decode().strip()
    entries = []
    for entry in local_git(root, "ls-tree", "-rlz", commit).split(b"\0"):
        if entry:
            header, name = entry.split(b"\t", 1)
            mode, kind, oid, size = header.decode().split()
            entries.append(
                (name.decode("utf-8", "surrogateescape"), mode, kind, oid, size)
            )
    blobs = git_blobs(root, [oid for _, _, kind, oid, _ in entries if kind == "blob"])
    groupings = ("historical_category", "category", "area", "format")
    groups = {key: {} for key in groupings}
    totals = Counter()
    rows = []
    for path, mode, kind, oid, size in entries:
        data = next(blobs) if kind == "blob" else b""
        if size != "-" and len(data) != int(size):
            raise ValueError(f"incomplete Git tree entry: {path}")
        format_name = text_format(mode, data)
        lines = data.splitlines() if format_name == "text" else ()
        measures = {
            "files": 1,
            "bytes": len(data),
            "lines": len(lines),
            "nonblank_lines": sum(bool(line.strip()) for line in lines),
        }
        row = {
            "path": path,
            "mode": mode,
            "oid": oid,
            "format": format_name,
            "historical_category": pas_historical_category(path),
            "category": pas_category(path),
            "area": path.partition("/")[0] if "/" in path else "(root)",
            **measures,
        }
        rows.append(row)
        totals.update(measures)
        for key in groupings:
            groups[key].setdefault(row[key], Counter()).update(measures)
    report = {"commit": commit, "tree": tree, "total": totals, **groups}
    if paths:
        report["paths"] = rows
    return report


def cli() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pas",
        metavar="REV",
        nargs="?",
        const="HEAD",
        help="read only tracked PAS content at REV (default HEAD)",
    )
    parser.add_argument(
        "--paths", action="store_true", help="include path-level PAS rows"
    )
    args = parser.parse_args()
    if args.pas is None:
        if args.paths:
            parser.error("--paths requires --pas")
        main()
        return
    try:
        report = pas_inventory(
            Path(__file__).resolve().parents[2], args.pas, paths=args.paths
        )
    except (subprocess.CalledProcessError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, sort_keys=True))


def main() -> None:
    report = {}
    for repository in REPOSITORIES:
        root = PROJECTS / repository
        tracked = git(root, "ls-files", "-z").decode().strip("\0").split("\0")
        untracked = (
            git(root, "ls-files", "--others", "--exclude-standard", "-z")
            .decode()
            .strip("\0")
            .split("\0")
        )
        current = sorted(
            name
            for name in set(tracked + untracked)
            if name
            and name not in EXCLUDED_USER_FILES
            and not name.startswith("stabilization/evidence/")
            and not name.startswith("stabilization/archive/")
            and (root / name).is_file()
        )
        baseline_names = (
            git(root, "ls-tree", "-r", "--name-only", BASELINES[repository])
            .decode()
            .splitlines()
        )
        baseline = inventory(root, baseline_names, baseline=True)
        changed = (
            git(root, "diff", "--name-only", BASELINES[repository])
            .decode()
            .splitlines()
        )
        semantic = {"ast_identical": [], "changed": []}
        for name in changed:
            if (
                name in baseline_names
                and name.endswith(".py")
                and (root / name).is_file()
            ):
                before = ast.dump(
                    ast.parse(git(root, "show", f"{BASELINES[root.name]}:{name}"))
                )
                after = ast.dump(ast.parse((root / name).read_bytes()))
                semantic["ast_identical" if before == after else "changed"].append(name)
        identity = {
            name: hashlib.sha256((root / name).read_bytes()).hexdigest()
            for name in current
            if name.startswith(
                (
                    "backend/",
                    "services/",
                    "apps/",
                    "migrations/",
                    "packages/",
                    "frontend/",
                )
            )
        }
        report[repository] = {
            "base_revision": BASELINES[repository],
            "branch": git(root, "branch", "--show-current").decode().strip(),
            "source_tree_sha256": hashlib.sha256(
                json.dumps(identity, sort_keys=True).encode()
            ).hexdigest(),
            "baseline": baseline,
            "current": inventory(root, current, baseline=False),
            "tracked_python_comparison": semantic,
            "preserved_user_files": [
                name for name in untracked if name in EXCLUDED_USER_FILES
            ],
        }
    destination = (
        PROJECTS
        / "personal-ai-system/stabilization/evidence/source-inventory.json"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(destination)


if __name__ == "__main__":
    cli()
