# Evaluation and frozen inputs

For implementation tasks, start with the owning runtime or test suite in the
[code map](../codemap.md). Open an evaluation runner, scorer, corpus or receipt
when the task needs its behavior or source identity. The [current state](../current-state.md)
owns release and promotion decisions.

| Area | Entry point and verification |
| --- | --- |
| Context planning | [Context planner runner](../../backend/src/personal_ai/evaluation/context_planner.py) and [planning evaluator](../../backend/src/personal_ai/evaluation/planning.py). Use `make context-plan-eval` for the context scenarios. The core evaluation probe exercises the portable planning freeze. Historical runtime replay has separate prerequisites. |
| Matched memory/context development comparison | [Experiment and replay](../../experiments/memory/README.md#matched-context-comparison). Covers A–D scripted contracts and retains every paired row. Real-model utility and independent holdout remain gated. |
| Offline information handling | [Runner](../../backend/src/personal_ai/evaluation/offline_information_handling.py), [contract](../../backend/src/personal_ai/evaluation/offline_information_contracts.py), [scorer](../../backend/src/personal_ai/evaluation/offline_information_scoring.py) and [sealed inputs](../../backend/src/personal_ai/evaluation/fixtures/offline_information_handling/). `make offline-benchmark-check` includes a native fence and installed core-only and Reading Logbook runs. |
| Reasoning | [Development conformance and historical replay](../../backend/scripts/replay_adaptive_history.py), [sealed experiment runner](../../backend/src/personal_ai/evaluation/reasoning_adaptive/runner.py) and [conformance records](../../backend/evaluation/). Use `make reasoning-adaptive-conformance` for current-source conformance. |
| Memory | [Longitudinal study and source lock](../../backend/src/personal_ai/evaluation/memory_longitudinal/study.py), [memory fixtures](../../backend/src/personal_ai/evaluation/fixtures/memory/) and [custody ADR](../decisions/0026-offline-memory-research-custody.md). Use `make memory-research-check` for the offline contracts and `make memory-research-replay` with an existing sealed package. |
| System conformance | [Matrix and runner](../../backend/src/personal_ai/evaluation/verification/) and [historical release evidence](../personal-ai-chapter-2/README.md#current-and-future-boundaries). Receipts bind their tested revision and full tracked configuration. |
| Superseded reports | [History index](../history/README.md). Frozen fixtures, release receipts required by tests, and historical predecessors stay at their owning paths. |

## Package and source boundaries

Core wheel and sdist include `personal_ai.evaluation`. Core also imports a
reasoning fixture for the synthetic preview, longitudinal support for research
artifacts, and evaluation contracts from the Postgres experiment repositories.
Optional reference evaluations import the shared output helpers. Build and
install checks verify core-only and optional consumers separately.

Planning binds the recursive backend package and backend project metadata.
The offline information manifest binds Python and JSON in the core and Reading
Logbook package trees as well as protocol and case hashes. Adaptive conformance
and longitudinal research have their own pinned scope and predecessor chains.
Moves and comment-only changes can require a new identity. Use
`make source-contract-check` for the read-only planning, offline and historical
integrity comparison. The [release operator guide](../harness-excellence/release-operator-guide.md)
owns the broader matrix and prerequisites.
