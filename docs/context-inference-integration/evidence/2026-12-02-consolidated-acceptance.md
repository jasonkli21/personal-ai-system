# Consolidated inference and context verification · 2026-12-02

PAS baseline `305a4bb844c583e95cec924873f80d1bc13dd3f9`, tree
`bd729182b0bd4d5b5f23d35c423c3a4faf9c2cce`. Fetched `main` in PAS and
verified unchanged Travel `3090bf25696dc44b7b6e90642acbe30b2d638d46` and Health
`29f909311d4e2c62489dc279148e2a68e9bc88b5` heads. The Phase 1–7 integration and
review commits are ancestors of the baseline. The verification commits add test assertions, a paired fixture correction,
and this record. Ordinary product composition stays gated.
No downstream tracked files were edited.

## Provenance qualification added 2026-12-02

The local acceptance counts below are implementation-reported. The original
per-run receipts and raw receiver/database observations were not present in
the checkout or attached handoff, so the counts are not independently
reproduced by this record. In particular, the crossed-boundary, native
accounting, process-delivery, and paired Travel/Health rows do not prove a
current independent run at the PAS and downstream pins listed here. The
historical Travel 7/7 observation and later 8/8 implementation reports remain
separate observations.

The remediation checkout is PAS `37dd7062cc7653dfd633a0da68e0168fea98d731`
(tree `4a67350b5502b615418cef5a065bd7065d07c4e1`), clean at start. Runtime
changes are limited to acceptance tests and evidence. The `check_dispatch_mcp_boundary.py`
test now composes the two test verifiers so foreign PAS tokens resolve to the
issuer's original synthetic claims before receiving-lane policy checks. The
routed Gemini PostgreSQL test now adds a successful-count / foreign-prepared-
digest claim case. These additions have only passed Python bytecode compilation
and `git diff --check` in this workspace; the signed test runner could not
start because `pytest` is absent (`ModuleNotFoundError`). No Postgres DSN,
disposable server, paired downstream checkout/interpreter, process fence, or
raw receiver artifacts were provisioned in this run. The findings therefore
remain unverified until the exact regression commands below pass on their
specified topology and content-free run receipts capture the actual tree,
downstream pins/migration, package origins, commands, counters, and artifacts.

This evidence correction does not promote a gate. Production remains
**NO_GO** and Phase 9 live entry remains held.

## Entry and integrity

The first Quality attempt at `305a4bb` failed one of 11 jobs. Its installed
Reading Logbook client/host benchmark observed 68 arms, with one
`profile/candidate` unmeasured (`operation_timeout`, `unknown_evidence`,
`audit_incomplete`). Installed core-only returned the expected missing-host
ineligibility. The source/native benchmark had valid coverage. One rerun of
the failed job on the same SHA passed. It recorded 67 source tests, valid
coverage for all 68 installed client/host arms, expected core-only
ineligibility, then successful SDK wheel/sdist and installed synthetic
reasoning probes. The sealed runner starts a worker per
arm and gives it a five-second join deadline. The artifact runner also has
a separate outer subprocess timeout. The failure was reported by the arm
runner and the logs do not identify the worker stage that used the budget.
Keep both observations. The cause remains undetermined and the frozen
deadlines, audit, counts and native checks retain their original rules.
[Initial job](https://github.com/jasonkli21/personal-ai-system/actions/runs/46808629127/job/143212892833) · [Same-SHA rerun](https://github.com/jasonkli21/personal-ai-system/actions/runs/46808629127/job/143259835009) · [Published Quality workflow](https://github.com/jasonkli21/personal-ai-system/actions/workflows/quality.yml)

Portable source and naming checks passed. The actual active identities are
planning v45, offline information handling generation 19, longitudinal v11,
and adaptive conformance v5. Their SHA-256 values and those of all four
predecessors match the integrity record. Git anchor validation remains in
the ordinary check. The consumer 1.2.0 OpenAPI bytes retain SHA-256
`68dbb68e5b59cabb3fde1a382edd9c7f36a194d9fd9e113458d6d67ad7ac7e28`. The
historical replay, model utility, promotion and independent reviewer verdicts
remain separate. GATE-01 was satisfied for the exact additive source freeze
and preregistration only. External owner approvals and GATE-02 independent
acceptance remain open.
[Phase 7 integrity](../../verification/2026-12-02-repository-integrity.md) · [Evaluation](../../verification/evaluation.md)

## Requirements and limits

| Requirement and owning seam | Implementation observation | Independent verdict | Activation prerequisite |
| --- | --- | --- | --- |
| P4-01, P4-07, P5-01 · Git anchor and source validators | PASS_SCOPED. Heads, seals, historical pins and public schema verified. | Pending | Source-only approval has no activation effect. |
| P4-02–05, FREE-P4-001, N01–05, S02–04 · `GeminiFixture`, `execute_claimed_gemini_fixture`, `RoutingDecisionService`, PostgreSQL accounting | PASS_SCOPED for the migrated buffered path and named-store accounting. Shared consumer resolves exact scope, revalidates public disclosure, and executes one digest-bound count before one guarded buffered generation. The new test independently reads preparation, auxiliary identity, dispatch and settled attempts under the same root. | Pending | Live endpoint/model/account and exact count, zero-charge and provider rights, plus current independent review. |
| P4-06 · `LiteLLMGateway.stream_events` and routed dispatch | BLOCKED for joined SSE. The current routed seam admits only synchronous count and bounded generation and settles a returned result. The separate gateway SSE witness exercises provider-shaped deltas and usage. A joined adapter would have to preserve the committed permit and count, per-publication revalidation, conservative settlement on cancellation, and canonical terminal/replay ownership across asynchronous delivery. | Pending | No joined streaming candidate. |
| P4-11, P5-14, FREE-P4-002, S01–05 · explicit crossed-authority suite | PASS_SCOPED. The existing combined test uses the enrolled private dispatch seam, MCP reader and migrated inference ledger. It now measures the private receiver and lookup counters on denial and uses issuing-lane credentials as positive controls. Setup precedes creation of the expiring preview. | Pending | No shared credentials, recipient grants or fallback. |
| P4-08, P4-10, R7 X/H · `PrivateDispatch` and application-owned source/intent journals | PASS_SCOPED for the pinned private synthetic pairs. Named-store and exact original-key witnesses only. Distributed writer ordering and all-store restore remain unverified. | Pending | Independent pair-specific approval, exact opaque-owner mapping, private trust and source authority. Health Assistant off. |
| P4-12, FREE-P4-003, P5-08–09, D01–05 · process delivery and protected POSIX store | PASS_SCOPED for the Linux opt-in suite and signed bridge subprocess suite. The process fixture binds preview/confirmation to mutual TLS, tests revocation ordering around the retained fence, and observes ciphertext independently. Signed bridge recovery is a separate witness. | Pending | Hosted peer and revocation authority, independent review and applicable native SIWC coverage. |
| P5-02–03, P5-05–09, OPT-P6-001–003, N06 · `ScopedIncludedOffer`, signed grant and protected `LocalChatInstallation` | PASS_SCOPED for local synthetic transport, account limits, effort digest, and same-key/root recovery. BLOCKED for joined native SIWC persistence: the native Gemini and ApplicationPlan fixtures do not exercise protected account observations with a joined SIWC reservation. | Pending | Joined native authority witness and exact live plan, installation, provider terms and zero-credit controls. |
| P5-10–13, N07 · `subscription_entitlements`, owner admission and usage accounting | PASS_SCOPED for read-only synthetic eligibility and closed paid settlement. No native provider effort setting is inferred from typed effort. | Pending | Eligibility conveys no authority to spend. |
| T01–T12, P5-04, P4-09, P4-14, R7 M02–08, S01–02, S05–07 · `AuthorizedSourceReader`, resource and publication checks | PASS_SCOPED for source and installed synthetic adapter, six ordered host pairs, selector/revocation and late-result suppression. BLOCKED for paired Travel MCP and physical cancellation of an already-running synchronous legacy source read. Actual Free accounts and hosted OAuth NOT_RUN. | Pending | Establish purpose-bound Travel grant and source composition, then obtain separate per-host owner approval and verify actual Free account/resource identity. |
| P4-12–13, P5-15 and R7 X15 · SDK, installed consumers and public HTTP projection | PASS_SCOPED for the published schema, installed SDK HTTP controls and package isolation. Binding fields stay private on public detail, continuation and SSE. The existing operator runbook supplies the external preflight. | Pending | Ordinary legacy compatibility is a review candidate. No private or live activation. |
| P4-15–16, P5-16 and FREE-P4-004 · coverage and disposition | BLOCKED for second exact counter, external eligibility, deployed privacy and product promotion. Actual external identities, billing, ingress and provider execution NOT_RUN. | Pending | Separate owner decision for each live lane. |

In private dispatch, the application owns the selected-record ACL and
original intent. PAS verifies the create/preview binding before disclosing
one assembled package. Its journal claims the original key before release.
The process receiver authenticates the peer and retains the send-start
fence before transport. Canonical status requires a matching bound terminal
and current source authority. The ordinary consumer uses the same external
turn lifecycle with its own app/client scope and public response projection.
A native MCP token authorizes a read projection only. Model selection and
usage belong to the host in that lane.

The separate PAS Travel preview fixture initially failed at the stale
migration assertion after applying the pinned Travel head. Its worker now
recognizes the two known schema revisions, `0022` for receipt bindings
and `0023` for the native confirmation journal. The fixture still runs the
migration and Alembic drift check and rejects other revisions.

### Travel MCP handoff

Travel's `read_personal_ai_context` uses the verified Travel owner and
`TripService.get` on the selected trip. Its current private reverse hop
verifies its own purpose and signed app-plan binding. Neither provides a
registered `answer-context` grant to the exact ChatGPT, Claude or Gemini
recipient. PAS and Travel owners should jointly specify that mapping,
including issuer/subject and distinct opaque owner, host/client/resource,
grant lifetime, trip membership and current revision. The PAS composition
must call the actual Travel reader once, charge the existing read budget, and
check the full binding again just before publishing. Acceptance needs granted
and ungranted trips, two identities, crossed hosts, stale selector, and
mid-read ACL/revision/revocation controls with independent read and publication
counters. Keep the app-plan grant and legacy ChatGPT registration separately
scoped. [Adapter contract](../../../adapters/mcp_context/README.md) · [Integration history](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-30-free-first-integration.md#acceptance-crosswalk)

## Reproduction and counters

Local Python 3.12.14, uv 0.13.6, Linux x86_64. PAS and Travel used their
locked dev sets. Health used its pinned development requirements. MCP used
the repository's hash-pinned overlay in a separate interpreter. Package
acquisition preceded fenced runs. Docker provided dedicated `--network none`
namespaces. Test runners shared the native PostgreSQL namespace over loopback
only. Disposable PostgreSQL 17.12 ran the workflow image
`pgvector/pgvector:0.8.7-pg17` (vector 0.8.7). The native PAS fixture created
separate databases and applied migrations through 037. The process suite
required only loopback, no default route and AF_PACKET. A numeric external
sentinel failed with `ENETUNREACH`, loopback transferred the control bytes,
and AF_PACKET was available. The Python audit runners log forbidden attempts
independently of the Linux namespace.

| Command or selection | Result |
| --- | --- |
| `make context-map context-check check`; `make source-contract-check`; `make reasoning-adaptive-conformance`; `git diff --check` | Exit 0 for context, lint/type checks, naming, portable source and diff checks. Adaptive conformance retains `NO_PROMOTION`. |
| In `backend`, `python scripts/signed_http_checks.py -q -ra -m persistence_integration` with `tests/persistence/test_{routed_gemini_postgres,inference_monetary_accounting,strict_zero_gate,provider_usage_accounting,routing_decisions,application_plan_postgres,shared_application_service_postgres}.py` | Exit 0, 73 passed, 3 deselected, zero skips or forbidden attempts. The first run, with concurrent heavy checks and a different interpreter entry point, had 68 passed and five deadline/readiness failures. The locked-interpreter rerun used the original test deadlines. By file in selection order, 11, 14, 0, 18, 22, 4 and 4 passed. All three strict-zero report-validator tests are unmarked. Run `python -m pytest -q tests/persistence/test_strict_zero_gate.py` separately (exit 0, three passed). |
| From repository root, `PRIVATE_PROCESS_DELIVERY_TEST=1 python backend/scripts/signed_http_checks.py -q -ra backend/tests/test_application_plan_process_delivery.py` | Exit 0, 21 passed, zero skip or forbidden attempts. A plain interpreter first lacked the scrubbed child environment's dependencies. The next run passed 18 with three deadline failures under overlapping checks. The locked interpreter completed the full suite with the original limits. Reproduce inside the dedicated Linux loopback namespace with only scoped packet capability and the locked dependencies installed in the interpreter used by subprocesses. |
| Same signed runner on `test_chatgpt_bridge_transport.py`, `test_chatgpt_local_turn.py`, `test_chatgpt_local_lifecycle.py` | Exit 0, 247 passed, zero forbidden attempts. Includes receipt rollback and repaired-process restart witnesses. |
| Same signed runner on `backend/tests/check_dispatch_mcp_boundary.py` with `PYTHONPATH=backend:backend/src:backend/tests:adapters/mcp_context/tests:adapters/mcp_context/src`, separate MCP interpreter and local DSN | Exit 0, 2 passed, zero forbidden attempts. Denial counters were zero. Each matching credential worked, with one MCP lookup/read, one signed private POST/terminal and two successful native inference attempts for count and generation. |
| `make mcp-context-check MCP_ADAPTER_PYTHON=<overlay interpreter>`, repeated with `MCP_CONTEXT_IMPORT_PATH=backend/src` after offline wheel install and `python -I` origin check | Exit 0 each, 214 + 214 passed, zero blocked attempts. Linux x86_64 installed import scope. ARM64 is the hosted job. |
| Travel `backend/verification/step4_travel/run_pair.py` in PAS backend with the published runner's variables, then the distinct-owner variant in two fresh databases | Both exit 0. Aligned owners produced 28 rows and 8 issued / 8 received POSTs. The distinct opaque-owner case produced PAS create 201, Travel 404, and 0 / 0 POSTs. |
| Health `verification-step4/run-matrix.sh` with separate Health/PAS Unix-socket databases, Health migration head `20261123d102`, and sibling checkout layout in disposable storage | Exit 0, 26 rows, 9 issued / 9 received POSTs. Ordinary confirmation stayed at 422. PAS native identity/memory and Health native intent were exercised alongside synthetic conversation/dispatch custody. |
| PAS signed runner on `test_travel_plan_paired.py` and `test_health_preview_paired.py` with the separate locked workers and disposable Unix-socket source databases | Travel exit 0, one passed after the migration assertion fix. Health exit 0, 28 passed. Zero forbidden network attempts in both selections. |
| Downstream disposable DB regressions, `python -m pytest` on Travel private dispatch/plan PostgreSQL, wire and delegation tests and Health dispatch, wire and R5 preview tests | Exit 0 each. Travel 35 passed plus 22 subtests. Health 32 passed. No skips. |
| `make consumer-build sdk-build release-check`; installed private HTTP witness with each SDK wheel first in pytest's import path | Release and artifact checks exited 0. The installed Reading Logbook check passed 192 tests with one expected skip for the second host, which the source profile covers. Core-only and reference package isolation passed. The SDK wheel and rebuilt sdist both installed successfully. Legacy 0.1.0 from `f059b8223e441db40a0844017d610e9b32d0d8f0` passed one HTTP node with seven deselected. Current 0.2.0 passed seven with one deselected, including the listener's intentional DNS denial. The macOS Reading Logbook native benchmark passed on the baseline rerun linked above. The final hosted job carries the published-SHA verdict. |
| Same signed runner on `test_inference_execution.py`, `test_subscription_entitlements.py`, `test_openapi.py` | Exit 0, 230 passed, zero forbidden attempts. Includes standalone provider-shaped SSE, paid/credit denials and public projection. |
| `make backend-test-offline`; `make sdk-check`; `make hermetic-capability-check` normal and bounded CPU load | `sdk-check` exited 0 with 497 passed, 12 deselected, zero blocked attempts. Both normal and bounded-load hermetic aggregates exited 0 with 972 passes each and zero blocked attempts. The full backend offline run was in progress at the report cutoff. The first full run used a root-owned read-only container and was stopped after Git ownership failures. The replacement uses the locked checkout owner's interpreter. |
| `make provider-isolation-check` | BLOCKED on Linux. Exit 2 from Make because the standalone native IPv4/IPv6/Unix denial runner needs its reviewed macOS sandbox. The separate Linux process and hosted macOS benchmark fences have their own receipts. |
| `make frontend-lint frontend-typecheck frontend-test frontend-build`; in `integrations/chatgpt_sites`, `pnpm test && pnpm build` | Exit 0 with frozen lockfiles, Node 24.22.1 and pnpm 11.25.0. Hosted Quality carries its pinned Node/pnpm toolchain and container builds. No Sites publication. |

### Local build fingerprints

| Artifact | SHA-256 |
| --- | --- |
| PAS core wheel | `ba0b08449cac8403d4bf1d20e38c0069453b43bfa87a37a2ba3589c926eff64a` |
| PAS core sdist | `b82d33dca227e31ce6bec24cfc3ab37b33835f7a84f96b248a08120f216b2192` |
| SDK 0.2.0 wheel | `ebb6a4eb1a293ab501b70c88d80f4b0a0db4baabb5e2c5b0f58283a0c10c2b5d` |
| SDK 0.2.0 sdist | `051d2d1b7be144fda2cb9546ad24fc6b1ceba27dfee4ecc1fb65713478f2bc32` |
| SDK 0.1.0 wheel | `51613a46932a7a56c9a4158996e5cdafd6e6bc766b38ca0083b05a52cb150c4c` |
| Outbound MCP wheel | `513b672bdd2fa17a17128099874d45a779584f3b7d4a66f55d394a95dc71ab26` |
| Reading Logbook client wheel | `0c7bff265aa508ea202dcfd41360d0601344d520849812be4feb86f7ef294fdc` |
| Reading Logbook host wheel | `4273aff4c09dcadb526607f4841747e350b3597c1a157e8a84392abaf51bae36` |

Paired results use the published synthetic private dispatch procedures with
the local database engine above. No app data, external account, OAuth,
provider credentials, real inference, external deployment, or managed
subscription was exercised. Prior criteria retain their original evidence
tiers. [R7 reconciliation](2026-11-24-dispatch-reconciliation.md) · [Subscription remediation](2026-12-01-subscription-review-remediation.md) · [Capability remediation](2026-12-01-phase-6-remediation.md)

Phase 9 can consider legacy compatibility and the scoped offline MCP, buffered
strict-free and private dispatch witnesses in independent review. Native
Travel MCP, true joined SSE, joined native SIWC, live Free accounts and all
paid execution remain held. An independent Sol High review and any Luna High
remediation apply to the exact published revision. Production is **NO_GO**.
