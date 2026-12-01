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


def scope(registry, tracked, task=None, layers=(), *, all_layers=False):
    layers = set(layers) | {"default"}
    patterns = []
    if task:
        selected = registry[task]
        layers.add(task)  # The evaluation route explicitly includes its own tree.
        for capability in [
            selected,
            *[registry[name] for name in selected["depends_on"]],
        ]:
            patterns.extend(path_patterns(capability))
    return [
        path
        for path in tracked
        if (all_layers or context_layer(path) in layers)
        and (not task or any(matches(path, pattern) for pattern in patterns))
    ]


def entrypoint_exists(blob, path, symbol):
    if path.endswith(".py"):
        return any(
            isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == symbol
            for node in ast.parse(blob).body
        )
    return bool(re.search(rf"\b{re.escape(symbol)}\b", blob.decode("utf-8")))


def validate(root, registry):
    tracked = set(tracked_paths(root))
    makefile = local_git(root, "show", ":Makefile").decode("utf-8")
    targets = set(re.findall(r"^([a-z][a-z0-9-]*):", makefile, re.MULTILINE))
    errors = []
    for name, capability in sorted(registry.items()):
        if not re.fullmatch(r"[a-z][a-z0-9-]*", name) or set(capability) != set(FIELDS):
            errors.append(f"{name}: invalid capability ID or fields")
            continue
        for field, value in capability.items():
            if field in {"summary", "invariant"}:
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"{name}: {field} requires text")
            elif (
                not isinstance(value, list)
                or (not value and field != "depends_on")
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
                path, _, symbol = target.partition("::")
                if path not in tracked:
                    errors.append(f"{name}: untracked {field} path {path}")
                elif symbol and not entrypoint_exists(
                    local_git(root, "show", f":{path}"), path, symbol
                ):
                    errors.append(f"{name}: missing entrypoint symbol {target}")
        for target in capability["checks"]:
            if target not in targets:
                errors.append(f"{name}: unknown Make target {target}")
    return errors


def routes(registry, task):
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
    return {"id": task, **capability, "related": related}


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
    dependents = {
        name
        for name, capability in registry.items()
        if affected.intersection(capability["depends_on"])
    }
    return {
        "base": base,
        "head": head,
        "changes": changes,
        "unmapped": sorted(unmapped),
        "capabilities": sorted(affected),
        "dependent_capabilities": sorted(dependents - affected),
        "contracts": sorted(
            {p for name in affected for p in registry[name]["contracts"]}
        ),
        "checks": sorted({p for name in affected for p in registry[name]["checks"]}),
    }


def print_route(route):
    print(f"{route['id']} — {route['summary']}")
    for label, field in (
        ("Start", "entrypoints"),
        ("Search", "paths"),
        ("Tests", "tests"),
        ("Read", "contracts"),
        ("Make targets", "checks"),
    ):
        print(f"{label}: {', '.join(route[field])}")
    print(f"Invariant: {route['invariant']}")
    for dependency in route["related"]:
        print(
            f"Also inspect {dependency['id']}: {dependency['entrypoint']} — {dependency['summary']}"
        )


def print_impact(result):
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
        "contracts",
        "checks",
        "unmapped",
    ):
        print(f"{key.capitalize()}: {', '.join(result[key]) or 'none'}")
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
    show.add_argument("--json", action="store_true")
    search = modes.add_parser("scope", help="list tracked paths for targeted search")
    search.add_argument("task", nargs="?", choices=sorted(registry))
    search.add_argument("--null", action="store_true")
    search.add_argument("--all", action="store_true", help="include every layer")
    for layer, flag in zip(LAYERS, ("eval", "history", "generated"), strict=True):
        search.add_argument(f"--include-{flag}", dest=layer, action="store_true")
    compare = modes.add_parser(
        "impact", help="compare two commits and show likely affected owners"
    )
    compare.add_argument("--base", required=True)
    compare.add_argument("--head", default="HEAD")
    compare.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.mode == "list":
            for name in sorted(registry):
                print(f"{name:<14} {registry[name]['summary']}")
        elif args.mode == "show":
            result = routes(registry, args.task)
            if args.json:
                print(json.dumps(result, sort_keys=True))
            else:
                print_route(result)
        elif args.mode == "scope":
            layers = [layer for layer in LAYERS if getattr(args, layer)]
            paths = scope(
                registry, tracked_paths(ROOT), args.task, layers, all_layers=args.all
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
                print_impact(result)
    except (subprocess.CalledProcessError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
