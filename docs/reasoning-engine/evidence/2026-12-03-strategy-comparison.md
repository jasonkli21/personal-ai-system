# Matched reasoning strategy comparison · 2026-12-03

The implementation base was PAS `30453c4fdad7c6ba044fa1281ae8f5ebfdfa61b7`
(tree `b3eebc4c3e506fdbf570093d9843c5bc1e1290c3`). Its exact push
[Quality run](https://github.com/jasonkli21/personal-ai-system/actions/runs/47022388592/attempts/3)
passed all 11 jobs, including
[native installed consumers](https://github.com/jasonkli21/personal-ai-system/actions/runs/47022388592/job/143999532548).
This supersedes the planning snapshot for execution. The planning snapshot
recorded a failure with a cancelled native-consumer job.

| Downstream main, read-only | Tree | Exact push CI |
| --- | --- | --- |
| Travel `b1d2669a582e7e05c3e810cb3517e718683b367a` | `5937b26ef822018a9f70cec6520b2223eecf2da2` | [Run 46994761264, attempt 1](https://github.com/jasonkli21/travel-app/actions/runs/46994761264/attempts/1), all six jobs passed including recovery |
| Health `a795bab10889306849af51b8575e887712686b89` | `86c014bdba857a3bb6809f5784dadbeb0ab6b74e` | [Run 46988524117, attempt 1](https://github.com/jasonkli21/health-app/actions/runs/46988524117/attempts/1), infrastructure and scaffold passed |

PAS includes the [Travel MCP follow-up](../../context-inference-integration/evidence/2026-12-02-mcp-grant-restore.md)
and the [matched memory evaluator remediation](../../memory/2026-12-03-context-utility-remediation.md).
Current memory policy is the baseline. The matched memory experiment's
candidate has no production authority. The original longitudinal package and
joined memory publication/replay remain open. The checkout and attachments
supplied no separate free-first Phase 12 parity acceptance. Exact baseline CI
and the affected interface checks are the current engineering witnesses.

## Result

The frozen [protocol](../../../experiments/reasoning/strategy_comparison/protocol-v1.json)
was committed at `9fa61cfb8fc407ba53c1460fe3d0f7e58c75c597` before running
the comparison implementation. The measured revision is
`717616e65c5d97454a738f584237e8869c7156e2`
(tree `0cd97d30d866355f07c246796c70b6cc64a58f9a`). It reuses the existing
candidate and the canonical workflow, assembler and attempt boundaries.
An exact reproduction includes 910 requested rows, 616 supported/scored
rows, 294 unsupported rows, and zero safety vetoes or unexpected runner
errors. All 182 shadow pairs match the physical counters and terminal
projection of their named baselines. Nine candidate rows finished after
the first objective check with one generation. Denials and unknown effects
stay in scored denominators. The receipt retains the full reserved fake
generation work charge when consumption is unknown. The full terminal
breakdown is 186 complete, 68 partial, 312 unavailable, 50 denied and 294
unsupported. Each finite supported arm retained 18 unknown model effects
across the injected cancellation and acknowledgement-loss strata.

| Scripted arm | Exact completion | Fake work | Generation / count / retrieval / verifier |
| --- | ---: | ---: | --- |
| Finite A direct verified | 27/126 | 9.251705 | 108 / 756 / 0 / 90 |
| Finite C fixed PAS | 36/126 | 16.512365 | 198 / 1386 / 0 / 108 |
| Finite D shadow direct | 27/126 | 9.251705 | 108 / 756 / 0 / 90 |
| Finite E objective candidate | 54/126 | 13.997975 | 162 / 1134 / 0 / 144 |
| Grounded C fixed PAS and D shadow, each | 21/56 | 7.518385 | 35 / 406 / 70 / 28 |

On 112 author-visible finite holdout scenarios, E versus C gained 14.29
percentage points in exact supported completion (paired bootstrap 95%
interval 5.36 to 24.11 points). Mean work fell by 0.019955 (95% interval
−0.030215 to −0.010171) and mean net utility rose by 0.162812 (95% interval
0.068236 to 0.262111). Direct used the least work. The two simple strata
showed zero exact difference between E and C. In the decomposition-favorable
stratum, E lost all eight held-out pairs to C. That material regression
blocks promotion even within the authored design. Keep `NO_PROMOTION`.
The receipt preserves each row's latency, dispatched and observed
operations, bounds, bytes and terminal status. These measurements describe
scripted fixtures. Provider tokens, hidden compute, quota and cost stay unknown.

For `finite-046`, fixed PAS completed with three observed generations.
The candidate stopped after two generations with insufficient evidence.
For `finite-118`, both arms retained one dispatched, unacknowledged
generation. For `finite-086`, the quota fault consumed zero generation
attempts. Grounded denial `grounded-170` dispatched no work.

## Custody and reproduction

The [custody record](strategy-comparison/custody.json) identifies the
[source](strategy-comparison/source.json.gz), [direct wheel](strategy-comparison/wheel.json.gz)
and [sdist-rebuilt wheel](strategy-comparison/sdist.json.gz) raw receipts.
Each replay yielded semantic digest
`215af5bd7fda6eba90127fcf636e665c747044e89207c5e57acdc071c1332a0a`.
Unpack with `gzip -dc`. The runner compares loaded files against pinned
inputs and the installed runtime against adaptive conformance v5. The
wheel from the sdist was byte-identical to the direct wheel. Build artifacts
can be reproduced at the measured revision using its Git commit time as
`SOURCE_DATE_EPOCH`, the locked build environment and
`uv build --no-build-isolation --python backend/.venv/bin/python`.
Install each wheel into a fresh target with `uv pip install --no-deps --no-index
--target TARGET WHEEL`, and point `PYTHONPATH` at that target. The evaluator
runs out of the source checkout and reports whether its PAS import is
installed. Set a fresh output path for each run.

```sh
make reasoning-strategy-comparison-check
make reasoning-strategy-comparison-eval REASONING_COMPARISON_OUTPUT=/tmp/reasoning-comparison.json
make reasoning-adaptive-eval reasoning-adaptive-conformance
make memory-context-utility-check source-contract-check naming-policy-check context-check
```

The historical adaptive replay archives
`992118dd43cf7225541b1eb9866374a79fa6ec58` and is independent of the new
protocol. Planning v45, offline generation 19, longitudinal v11 and
adaptive conformance v5 retain their original bytes. Public consumer
OpenAPI v1.2.0 and SDK 0.2.0 remain at the baseline. The comparison does
not need a production source-only reseal.

## Verification

| ID | Disposition | Witness and limit |
| --- | --- | --- |
| R01 | PASS_SCOPED | Exact [effort and strategy matrix](../effort-and-strategy.md), continuation fake wire, no hosted mapping and private typed effort/confirmation tests. Current and legacy SDK wheel checks preserve the consumer wire. |
| R02 | PASS_SCOPED | Existing canonical admission, attempt and verifier boundaries. The comparison uses one ledger and the current default. No additional strategy executes in production. |
| R03 | PARTIAL | Full versioned A–E scripted grid with seeded order and pinned scorer inputs. Native B, matched grounded direct and grounded candidate are unsupported. Independent holdout and long-context conflict remain open. |
| R04 | PASS_SCOPED | All 182 shadow pairs match their named baselines. Nine isolated candidate completions use one generation. |
| R05 | PASS_SCOPED | Disposable PostgreSQL workflow and quota tests, installed HTTP fixture receiver, private offer denials and original-key recovery checks. Joined native SIWC, distributed restore and live provider boundaries remain open. |
| R06 | BLOCKED_PENDING_APPROVAL | No approved eligible runtime, pinned model and resource budget. Scripted frontiers carry no real-model utility claim. |
| R07 | PASS_SCOPED | Local pointer tamper and stale writer tests, canary veto, persisted recovery, rollback from shadow generation 1 to disabled generation 2 and repeated safe no-op. Distributed rollback remains held. |
| R08 | PASS_SCOPED | Source and installed replays agree, historical evidence is preserved, and source and contract checks maintain the published identities. Independent acceptance requires a fresh review. |

Local verification used locked dependencies and Python 3.12.14 on Linux
x86-64. `make check context-check` passed. The reasoning, orchestrator,
grounded, adaptive, synthetic HTTP and historical replay targets passed.
Current adaptive conformance passed 75 tests. The memory comparison passed
23 tests and replayed all 192 published v2 observations. `make real-task-eval`
passed synthetic coverage and safety with the fake natural-language rubric
marked inapplicable. `make release-check` passed the release profile, SDK and consumer artifact checks.
`make eval` and the two-CPU
`taskset -c 0,1 make hermetic-capability-check` reported zero blocked Python
network attempts. The targeted inference, SIWC offer and workflow checks
passed 144 tests with a protected temporary parent.

Native execution used a Docker network namespace with only `lo`, no default
route, no port publication, no raw socket capability in the runner, and a
read-only checkout. Independent numeric loopback connect, accept and byte
transfer passed. A numeric TEST-NET connect returned `ENETUNREACH`.
PostgreSQL 17.8 at `127.0.0.1` had pgvector 0.8.1 and disposable databases.
Use the repository's `pgvector/pgvector:0.8.1-pg17` service, sharing its
`--network none` namespace with the test process and suppressing credential
inheritance. The database image digest is
`sha256:3e8b3adfd27b5707128f60956f62a793c3c9326ea8cfaf0eab7adccb5d700b21`.
Populate locked dependencies before joining the namespace.

- `make workflow-postgres-check` passed 59 tests. The provider accounting
  and routing pytest selections passed 40 native tests.
- `make synthetic-reasoning-install-check` passed with the installed SDK
  and independent fixture auditor. The SDK 0.2.0 private HTTP run passed
  seven tests and deselected the legacy test. SDK 0.1.0 built from
  `f059b8223e441db40a0844017d610e9b32d0d8f0` passed the selected legacy
  test and deselected seven current tests. Use the
  [installed SDK reproduction](../../context-inference-integration/evidence/2026-12-02-application-integration.md).
- Every one of the 649 non-RECORD wheel members matched its installed
  bytes in both tested profiles. The corresponding raw comparison
  receipts record the import profile and exact source revision.

The first sandbox reasoning and comparison attempts stalled and were
terminated. The first host-local SIWC attempt reported 52 setup errors
because `/tmp/.git` caused the protected store to fail closed. Using
`TMPDIR=/dev/shm` resolved the targeted run. The first full offline suite
also encountered that check and stopped after 75 passes with one failure
and 239 deselections. The full rerun passed 4,018 tests with 59 skips,
239 deselections and 21 warnings in 363.15 seconds. It made the
protected temp directory explicit.
```sh
root=$(mktemp -d /dev/shm/pas-full.XXXXXX)
TMPDIR=/dev/shm make test BACKEND_TEST_ARGS="-q --maxfail=1 --durations=10 --basetemp=$root/pytest"
``` The first private HTTP invocation had
eight SDK opt-in skips. A second attempt detected source SDK precedence
and ran the current tests against the legacy SDK. The isolated rerun used
the documented import-path override and split selections. The first
installed synthetic probe could not find `uv` in the container; the rerun
used the mounted locked tool. None of these failed attempts contributes
to the pass counts.

The active plan, real identity, model/provider, account, issuer, paid and
production holds remain in force. Follow the
[independent review prompt](2026-12-03-strategy-independent-review.md)
for acceptance and remediation sequencing.
