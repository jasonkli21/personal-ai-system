# Memory experiments

The canonical read, rank, pack and lifecycle implementations remain under
`backend/src/personal_ai/memory`; this directory is not a second runtime.

Run `make memory-eval memory-lifecycle-eval memory-optimization-eval`.
The original baseline is frozen in
`backend/src/personal_ai/evaluation/fixtures/memory/memory-baseline-v1.json`.
The paired runner uses 20 synthetic fixture families and the same admitted corpus,
worker, retriever and shared builder for fixed, compact and consolidated variants.
It includes maintenance and query embedding calls, jobs, CPU/time, serialized bytes,
claim support, duplicate context and complete dependency coverage. Native database,
index, provider quota, downstream quality and authority-confusion measurements
remain missing rather than being imputed from fakes.

Promotion requires zero false-memory/scope/invalidation/conflict regression, full
source support, no recall regression, at least 5% aggregate token savings, and
observed downstream quality plus native Postgres resources. No coverage is promoted.
Exact pgvector remains the baseline; no ANN, lexical/hybrid generator or model
adjudicator is installed. Bounded semantic clusters are proposals, not merge proof.

The existing source-fallback boundary fixture now uses a 57-token cap (fixture v2)
so fallback still executes after shorter v2 views. A separate regression proves the
compact view fits at the previous 58-token cap. Historical pre-change observations
remain intact in the original baseline and Git revision.

Earlier implementation reports remain preserved in the historical archive.

## Memory task baseline

Run `make memory-task-eval` with `backend/.venv/bin` on PATH. The hermetic CLI
`python -m personal_ai.evaluation.memory_task_baseline` accepts `--fixtures PATH`
and `--output PATH` (within root `artifacts/memory-task/`). It runs 30 public synthetic
cases from the active v2 corpus across `none`, `fixed`,
`full_eligible_history`, and `gold_authorized`. Corpus v1 and its result digest
are retained as historical evidence.
There is no live/paid dispatch option. The original evaluators are unchanged.

Results distinguish selected, packed and consumed sources; current canonical
task evidence is shared by every arm. Procedures are unsupported by current v1
memory; diagnostic gold cannot grant permissions. V2 checks causal action
ordering/results, binds reconciliation to the original effect key and scope,
and admits diagnostic derived claims only under exact support. Task outcomes are a finite
`synthetic_scripted_task_proxy`, not LLM task quality. Native bytes/quota and real
model quality remain null/unverified. See
the historical contract, architecture decision, and baseline report in the
chapter-two archive.

## Paired knowledge evaluation

`make memory-knowledge-eval` runs a frozen, separate 20-case suite. Its stored
suite identity remains unchanged for compatibility.
It compares no-memory, unsupported legacy fixed, verified schema-3 knowledge,
and full eligible history. The split is 4 workflow, 3 project-decision,
3 currentness, 6 scope/lifecycle, and 4 adversarial/non-beneficial cases, with
six tagged holdout cases. Source authority and final actions use a stateful fake;
Task A and Task B have separate run/result identities. All valid workflows can
also be rediscovered by the no-memory tool path; comparisons report repeated
discovery, newly observed results, source use, token estimates and JSON bytes.
This finite proxy is not measured real-agent lift. Independent fixture review
and production issuer/identity/deletion acceptance remain separate gates.

The CLI runs two semantic replays and writes ignored manifests,
per-case traces and observed fake-runtime timing. Counterfactual tests cover
source/branch/revision/permission changes, before-pack and before-use revoke,
forged outcomes, wrong receipt, duplicate directives and causal action order.
The fixture SHA256 is pinned in `test_memory_knowledge_evaluation.py`; earlier
task-corpus bytes and historical acceptance records are unchanged. See the
historical architecture decision and implementation report in the archive.

## Matched context comparison

Run `make memory-context-utility-check` with the locked backend environment.
It runs the immutable 48-scenario comparison and the separate supplemental
receipt, identity, and resource-counter controls in `test_controls.py`.
The comparison is a repository-side evaluator that runs against the source
checkout or a separately installed PAS core wheel. It has no provider or
production entry point.

```sh
export LITELLM_LOCAL_MODEL_COST_MAP=True
backend/.venv/bin/python -m experiments.memory.context_utility --output /tmp/memory-context.json
backend/.venv/bin/python -m experiments.memory.context_utility --verify /tmp/memory-context.json
```

`observations.json` is the frozen v1 receipt. Its published SHA-256 is checked
before replay; replay loads the evaluator from its recorded Git revision and
checks the recorded tree and source digests. Current replay provenance is
reported separately, so a valid source, direct-wheel, or sdist-rebuilt-wheel
environment does not need to match the historical import path.

New runs use the additive v2 schema and a clean committed evaluator revision.
The v2 ledger records prepared and received bytes, counter attempts and work,
current-read denials and successful reads, repository and lifecycle calls,
authority operations by stage, fixture tool-envelope bytes, and candidate,
packed, and consumed identity digests. Tool-envelope bytes describe canonical
in-process JSON; no network transport occurred. Deadlines remain cooperative.
Timing is unverified unless the receipt bytes match a published SHA-256
sidecar. The repository v1 receipt and the original 48-case cohort remain
unchanged.

```sh
backend/.venv/bin/python -m experiments.memory.context_utility \
  --output docs/memory/evidence/context-utility/observations-v2.json
backend/.venv/bin/python -m experiments.memory.context_utility \
  --verify docs/memory/evidence/context-utility/observations-v2.json
```

For an installed replay, first run `make backend-build`. In the isolated
environment that installed the selected core wheel, record its archive, lock, PEP 610 installed
archive URL, resolved module origin, imported baseline module hashes, and Python
version. The recorder checks that the PEP 610 URL points to the supplied wheel,
compares every non-RECORD wheel member with the installed file, and records the
verified wheel digest:

```sh
python -m experiments.memory.context_utility.artifact_profile \
  --profile direct-wheel \
  --wheel backend/dist/personal_ai_backend-0.1.0-py3-none-any.whl \
  --output /tmp/context-utility-direct.profile.json
python -m experiments.memory.context_utility \
  --verify docs/memory/evidence/context-utility/observations-v2.json \
  --profile-receipt /tmp/context-utility-direct.profile.json \
  --verification-output /tmp/context-utility-direct.replay.json
```

Use `--profile sdist-rebuilt-wheel --wheel PATH --sdist PATH` for the rebuilt
profile. The profile recorder rebuilds the wheel from that sdist and checks it
against the wheel installed in the active environment. The separate
verification receipt captures the replay profile and the artifact hashes.

A omits durable memory and can read the same current project source as the
other arms. B ranks current eligible records by single-token overlap with the
rendered record, then preserves canonical order on ties. C uses the frozen
verified-project selection order. D moves exact whole-token proposal-title
matches ahead of that order. D versus C ablates the sole change. All four
keep the same active conversation, authorized source, receiver and budgets.
B through D share the canonical knowledge service, authority dependencies and
packer. Time is split between fixture setup and the turn. The cold/warm
contrast concerns an extra fixture-project authority access before the turn.
OS caches and native index costs are outside that contrast.

The receiver only receives serialized role/content messages and a one-read
tool declaration. The scorer checks typed results and disclosure controls
outside the receiver. Replay recalculates every deterministic observation from
the fixture, including supported denials and failures. It checks timing fields
for format and internal consistency, while a published byte digest is required
to authenticate recorded timing. Candidate and dependency identifiers are
hashed in receipts; source text, model requests and raw source identifiers are
omitted.

D exists solely in this harness. Select C or stop running the experiment to
revert it. The experiment does not change durable records, permission epochs
or production defaults. The [implementation evidence](../../docs/memory/2026-12-03-context-utility.md)
records the observed results and the independent review gates.
