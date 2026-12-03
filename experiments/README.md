# Experiments

Use this area for isolated, reproducible work on memory extraction, retrieval, ranking, context policies, and evaluation datasets.

Each experiment should eventually include its hypothesis, configuration, results, and a comparison against a baseline.

- [Matched memory/context replay](memory/README.md#matched-context-comparison) uses `make memory-context-utility-check`.
- [Matched reasoning strategy comparison](../docs/reasoning-engine/evidence/2026-12-03-strategy-comparison-remediation.md) uses `make reasoning-strategy-comparison-check`.

Run `python3 stabilization/scripts/context_map.py show ID` with
`memory-context-utility` or `strategy-comparison` to find the verifier and its tests.
