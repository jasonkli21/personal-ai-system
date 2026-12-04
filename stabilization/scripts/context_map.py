"""Find PAS code, tests, and likely change impact without loading application code."""

import argparse
import ast
import json
import re
import subprocess
import sys
from fnmatch import fnmatchcase
from pathlib import Path

import tomllib
from inventory import context_layer, local_git, resolve_revision

IMPACT_DEPTH = 3
BACKEND_SETUP = "backend/tests/conftest.py"
ROOT = Path(__file__).resolve().parents[2]
FIELDS = (
    "summary",
    "entrypoints",
    "paths",
    "tests",
    "contracts",
    "depends_on",
    "checks",
    "invariant",
)
LAYERS = ("evaluation", "history", "generated")


def load_registry(root=ROOT):
    with (root / "stabilization/context-map.toml").open("rb") as registry:
        return tomllib.load(registry)["capabilities"]


def matches(path, pattern):
    if pattern.endswith("/"):
        return path.startswith(pattern)
    return path == pattern or fnmatchcase(path, pattern)


def path_patterns(capability):
    return [
        *[target.partition("::")[0] for target in capability["entrypoints"]],
        *capability["paths"],
        *capability["tests"],
        *capability["contracts"],
    ]


def tracked_paths(root):
    return sorted(
        set(
            local_git(root, "ls-files", "-z")
            .decode("utf-8", "surrogateescape")
            .split("\0")
        )
        - {""}
    )


def named_paths(capability):
    return {
        target.partition("::")[0]
        for target in (*capability["entrypoints"], *capability["contracts"])
    } | set(capability.get("anchors", [])) | set(capability["tests"])


def scope(registry, tracked, task=None, layers=(), *, all_layers=False, focused=False):
    layers = set(layers) | {"default"}
    patterns, named = [], set()
    if task:
        selected = registry[task]
        layers.add(task)  # The evaluation route explicitly includes its own tree.
        owners = [task] if focused else [task, *selected["depends_on"]]
        for name in owners:
            capability = registry[name]
            patterns.extend(path_patterns(capability))
            named.update(named_paths(capability))
        if "backend-test-focused" in selected["checks"]:
            named.add(BACKEND_SETUP)
    return [
        path for path in tracked
        if path in named or (
            (all_layers or context_layer(path) in layers)
            and (not task or any(matches(path, pattern) for pattern in patterns))
        )
    ]


def python_declaration(blob, symbol):
    declarations = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    body = ast.parse(blob).body
    owners, _, member = symbol.rpartition(".")
    if owners:
        for owner in owners.split("."):
            match = next(
                (node for node in body if isinstance(node, ast.ClassDef) and node.name == owner),
                None,
            )
            if match is None:
                return None
            body = match.body
    return next(
        (node for node in body if isinstance(node, declarations) and node.name == member), None
    )


def entrypoint_exists(blob, path, symbol):
    if path.endswith(".py"):
        return python_declaration(blob, symbol) is not None
    if path.endswith((".ts", ".tsx")):
        # This recognizes standalone exported declarations, not arbitrary TS syntax.
        source = re.sub(r"/\*.*?\*/", "", blob.decode("utf-8"), flags=re.DOTALL)
        return bool(re.search(
            rf"^export\s+(?:default\s+)?(?:async\s+)?"
            rf"(?:function|class|const|type|interface|enum)\s+{re.escape(symbol)}\b",
            source,
            re.MULTILINE,
        ))
    return False


def validate(root, registry):
    tracked = set(tracked_paths(root))
    makefile = local_git(root, "show", ":Makefile").decode("utf-8")
    targets = set(re.findall(r"^([a-z][a-z0-9-]*):", makefile, re.MULTILINE))
    errors = []
    for name, capability in sorted(registry.items()):
        if not re.fullmatch(r"[a-z][a-z0-9-]*", name) or set(capability) - {"anchors"} != set(FIELDS):
            errors.append(f"{name}: invalid capability ID or fields")
            continue
        for field, value in capability.items():
            if field in {"summary", "invariant"}:
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"{name}: {field} requires text")
            elif (
                not isinstance(value, list)
                or (not value and field not in {"depends_on", "anchors"})
                or not all(isinstance(item, str) and item.strip() for item in value)
                or len(value) != len(set(value))
            ):
                errors.append(f"{name}: {field} requires distinct nonblank strings")
        if any(error.startswith(f"{name}:") for error in errors):
            continue
        for dependency in capability["depends_on"]:
            if dependency == name or dependency not in registry:
                errors.append(f"{name}: invalid dependency {dependency}")
        for field in ("paths", "tests"):
            for pattern in capability[field]:
                if not any(matches(path, pattern) for path in tracked):
                    errors.append(f"{name}: missing {field} pattern {pattern}")
        for field in ("entrypoints", "contracts"):
            for target in capability[field]:
                path, separator, symbol = target.partition("::")
                if path not in tracked:
                    errors.append(f"{name}: untracked {field} path {path}")
                elif separator and (
                    not symbol
                    or not entrypoint_exists(local_git(root, "show", f":{path}"), path, symbol)
                ):
                    errors.append(f"{name}: missing entrypoint symbol {target}")
        for path in capability.get("anchors", []):
            if path not in tracked:
                errors.append(f"{name}: untracked shared anchor {path}")
        for target in capability["checks"]:
            if target not in targets:
                errors.append(f"{name}: unknown Make target {target}")
        if (
            "backend-test-focused" in capability["checks"]
            and not backend_test_args(capability, tracked)
        ):
            errors.append(f"{name}: backend-test-focused needs a collected test file route")
    return errors


def routes(registry, task, tracked=()):
    capability = registry[task]
    related = []
    for name in capability["depends_on"]:
        dependency = registry[name]
        related.append(
            {
                "id": name,
                "summary": dependency["summary"],
                "entrypoint": dependency["entrypoints"][0],
            }
        )
    verification = verification_candidates(registry, [task], tracked)[task]
    return {"id": task, **capability, "related": related, "verification": verification}


def changes_between(root, base, head):
    changes = local_git(
        root,
        "diff",
        "--no-ext-diff",
        "--no-textconv",
        "--name-status",
        "-z",
        "--find-renames",
        base,
        head,
        "--",
    )
    fields = iter(changes.decode("utf-8", "surrogateescape").split("\0")[:-1])
    rows = []
    for status in fields:
        path = next(fields)
        paths = [path, next(fields)] if status.startswith(("R", "C")) else [path]
        rows.append((status, paths))
    return sorted(rows, key=lambda row: (row[1], row[0]))


def backend_test_args(capability, tracked):
    tests = capability["tests"]
    return [
        path.removeprefix("backend/")
        for path in sorted(tracked, key=lambda path: (path not in tests, path))
        if path.startswith("backend/tests/")
        and Path(path).match("test_*.py")
        and any(matches(path, pattern) for pattern in tests)
    ]


def verification_candidates(registry, names, tracked):
    return {
        name: {
            "contracts": registry[name]["contracts"],
            "checks": registry[name]["checks"],
            "backend_test_args": backend_test_args(registry[name], tracked)
            if "backend-test-focused" in registry[name]["checks"] else [],
        }
        for name in sorted(names)
    }


def impact(root, registry, base, head):
    base, head = (resolve_revision(root, ref) for ref in (base, head))
    patterns = {
        name: path_patterns(capability) for name, capability in registry.items()
    }
    affected, unmapped = set(), set()
    changes = []
    for status, paths in changes_between(root, base, head):
        owners = {}
        for path in paths:
            owners[path] = sorted(
                name
                for name, globs in patterns.items()
                if any(matches(path, glob) for glob in globs)
            )
            affected.update(owners[path])
            if not owners[path]:
                unmapped.add(path)
        changes.append({"status": status, "paths": owners})
    def consumers(names):
        return {
            name for name, capability in registry.items()
            if names.intersection(capability["depends_on"])
        }

    immediate = consumers(affected) - affected
    visited, frontier = affected | immediate, immediate
    for _ in range(1, IMPACT_DEPTH):
        frontier = consumers(frontier) - visited
        visited.update(frontier)
    downstream = visited - affected
    tracked = tracked_paths(root)
    return {
        "base": base,
        "head": head,
        "changes": changes,
        "unmapped": sorted(unmapped),
        "capabilities": sorted(affected),
        "dependent_capabilities": sorted(immediate),
        "transitive_capabilities": sorted(downstream - immediate),
        "downstream_depth": IMPACT_DEPTH,
        "downstream_truncated": bool(consumers(frontier) - visited),
        "direct_verification": verification_candidates(registry, affected, tracked),
        "downstream_verification": verification_candidates(registry, downstream, tracked),
        "manual_review": sorted({
            path for change in changes for path in change["paths"]
            if change["status"].startswith(("D", "R", "C")) or path in unmapped
            or path == BACKEND_SETUP or path.startswith((".github/", "stabilization/"))
            or Path(path).name in {"Makefile", ".gitignore", "pyproject.toml", "package.json"}
            or context_layer(path) == "generated"
        }),
        "contracts": sorted(
            {p for name in affected for p in registry[name]["contracts"]}
        ),
        "checks": sorted({p for name in affected for p in registry[name]["checks"]}),
    }


def entrypoint_location(root, target):
    path, _, symbol = target.partition("::")
    if not symbol or not path.endswith(".py"):
        return target
    node = python_declaration((root / path).read_bytes(), symbol)
    if node is None:
        return f"{target} (declaration missing)"
    start = min((item.lineno for item in node.decorator_list), default=node.lineno)
    return f"{target} (lines {start}-{node.end_lineno})"


def print_route(route, locations=False):
    print(f"{route['id']} — {route['summary']}")
    for label, field in (
        ("Start", "entrypoints"),
        ("Search", "paths"),
        ("Tests", "tests"),
        ("Shared anchors", "anchors"),
        ("Read", "contracts"),
        ("Make targets", "checks"),
    ):
        targets = route.get(field, [])
        if locations and field == "entrypoints":
            targets = [entrypoint_location(ROOT, target) for target in targets]
        print(f"{label}: {', '.join(targets)}")
    args = route["verification"]["backend_test_args"]
    if args:
        print(f"Start tests: make backend-test-focused BACKEND_TEST_ARGS={args[0]}")
    print(f"Invariant: {route['invariant']}")
    for dependency in route["related"]:
        target = dependency["entrypoint"]
        if locations:
            target = entrypoint_location(ROOT, target)
        print(f"Also inspect {dependency['id']}: {target} — {dependency['summary']}")


def print_impact(result, expanded=False):
    print(f"{result['base']} .. {result['head']}")
    for change in result["changes"]:
        details = " -> ".join(
            f"{json.dumps(path)} [{', '.join(owners) or 'unmapped'}]"
            for path, owners in change["paths"].items()
        )
        print(f"{change['status']} {details}")
    for key in (
        "capabilities",
        "dependent_capabilities",
        "transitive_capabilities",
        "manual_review",
        "contracts",
        "checks",
        "unmapped",
    ):
        print(f"{key.capitalize()}: {', '.join(result[key]) or 'none'}")
    for key in ("direct_verification", "downstream_verification"):
        for name, candidate in result[key].items():
            print(f"{name} ({key.split('_')[0]}): {', '.join(candidate['checks'])}")
            args = candidate["backend_test_args"]
            if args:
                print(f"  make backend-test-focused BACKEND_TEST_ARGS={args[0]}")
            if expanded:
                for path in candidate["contracts"] + args:
                    print(f"  {path}")
    print(f"Downstream depth: {result['downstream_depth']}; truncated: {result['downstream_truncated']}")
    print(
        "Review unmapped paths and use the full verification requirements for the change."
    )


def main():
    registry = load_registry()
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    modes.add_parser("list", help="list capability IDs")
    show = modes.add_parser("show", help="show implementation, contracts and tests")
    show.add_argument("task", choices=sorted(registry))
    output = show.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true")
    output.add_argument("--locations", action="store_true", help="show Python declaration ranges")
    search = modes.add_parser("scope", help="list tracked paths for targeted search")
    search.add_argument("task", nargs="?", choices=sorted(registry))
    search.add_argument("--focused", action="store_true", help="omit neighbor subtrees")
    search.add_argument("--null", action="store_true")
    search.add_argument("--all", action="store_true", help="include every layer")
    for layer, flag in zip(LAYERS, ("eval", "history", "generated"), strict=True):
        search.add_argument(f"--include-{flag}", dest=layer, action="store_true")
    compare = modes.add_parser(
        "impact", help="compare two commits and show likely affected owners"
    )
    compare.add_argument("--base", required=True)
    compare.add_argument("--head", default="HEAD")
    compare.add_argument("--expanded", action="store_true")
    compare.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.mode == "list":
            for name in sorted(registry):
                print(f"{name:<14} {registry[name]['summary']}")
        elif args.mode == "show":
            result = routes(registry, args.task, tracked_paths(ROOT))
            if args.json:
                print(json.dumps(result, sort_keys=True))
            else:
                print_route(result, locations=args.locations)
        elif args.mode == "scope":
            layers = [layer for layer in LAYERS if getattr(args, layer)]
            paths = scope(
                registry, tracked_paths(ROOT), args.task, layers, all_layers=args.all, focused=args.focused
            )
            for path in paths:
                if args.null:
                    sys.stdout.buffer.write(
                        path.encode("utf-8", "surrogateescape") + b"\0"
                    )
                else:
                    print(path)
        else:
            result = impact(ROOT, registry, args.base, args.head)
            if args.json:
                print(json.dumps(result, sort_keys=True))
            else:
                print_impact(result, args.expanded)
    except (subprocess.CalledProcessError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
