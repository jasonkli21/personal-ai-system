# Code map

Use the [task router](README.md) for contracts and the
[capability map](../stabilization/context-map.toml) for implementation,
test owners and adjacent authority. Commands run from the repository root
with Git and Python 3.11 or later.

```sh
make context-map
python3 stabilization/scripts/context_map.py show outbound-mcp
python3 stabilization/scripts/context_map.py scope outbound-mcp --focused
python3 stabilization/scripts/context_map.py impact --base origin/main
make inventory
```

## Reading a route

Start with the named symbols, owning contract and focused tests. Add
`--locations` to `show` for Python declaration line ranges in the working tree. Inspect the
listed neighbors when changing authorization, persistence, disclosure or
dispatch. A test pattern is a discovery aid. For a concrete test, use
`make backend-test-focused BACKEND_TEST_ARGS=tests/test_context_authorization.py`,
with paths relative to `backend/`. Use the
[release operator guide](harness-excellence/release-operator-guide.md) for
verification prerequisites.

`scope` lists tracked paths for the capability and its immediate neighbors.
Use `--focused` for the owner and its named shared authority anchors. Named
entry points, contracts and exact test files remain visible across layers. Omit the capability
for a repository-wide view. Add `--include-eval`,
`--include-history`, or `--include-generated` for those layers, or `--all` to
open every layer within the selected scope. Use `scope --all` or ordinary
`git grep` to search the full tracked checkout. The explicit `evaluation`
route includes evaluation files and the [frozen inputs guide](verification/evaluation.md)
explains when they are required. Use `memory-context-utility`,
`strategy-comparison` and `release-trust` for focused verification. Add
`--include-history` to the experiment scope when looking up raw receipts. Use
`scope --null` for scripts processing paths.

## Reviewing changes

`impact` compares two committed trees. `--head` defaults to `HEAD`. The
report includes both sides of renames, paths flagged for manual review, and
downstream capabilities up to three dependency hops. Use `--expanded` for
per-capability contract paths and backend test candidates, or `--json` for the
same data in scripts. Backend focused checks require a locked backend virtual
environment and paths relative to `backend/`. Multiple owners are intentional for shared modules. Use `--json` with `show` or
`impact` for structured output. The results are a lower bound for review.
Follow imports and current contracts to choose the full set of required checks.

`make context-check` validates the map against tracked files, symbols and
Make targets. Update the map alongside a change to those entry points.
`python3 stabilization/scripts/inventory.py --pas REV --paths` inventories
the named committed tree, including bytes and physical lines by category.
Omit `--paths` for summary metrics. The [history index](history/README.md)
describes retention and retrieving archived files.
