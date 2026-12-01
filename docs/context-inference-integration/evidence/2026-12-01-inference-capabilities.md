# Capability-aware inference verification

2026-12-01. Implementation evidence for Phase 6. Independent acceptance remains
open and production remains **NO_GO**. Remote main was fetched at
`71cef95c5ad71e21fe2be22330195ee7dd539a62`. Its parent is
`f6414373d19c80df2fc5b5255591bc34bcf9f964`, whose parent is
`60ed648db46f8f391746f3da8106c992f76424a1`. The candidate is the single
commit containing this report. Resolve it with
`git log -1 --format=%H -- docs/context-inference-integration/evidence/2026-12-01-inference-capabilities.md`
and compare that commit to the base. The prior review's receipt, confirmation,
status/code and original-key changes are the starting point.
[Subscription verification](2026-12-01-subscription-entitlements.md) · [Review remediation](2026-12-01-subscription-review-remediation.md)

## Design and coverage

- The private strict-free selection uses exact owner policy, fixture grant,
  registry admission and the existing quota-aware deterministic ranking over
  advisory quota and health reads. Unknown required units deny the offer.
  Selection creates no decision, quota window or attempt. The normal routed
  operation performs a fresh authoritative admission. The only pinned free
  composition here is Gemini Developer API `gemini-3.1-flash-lite` through
  LiteLLM 1.102.2 `v1beta` count and buffered GenerateContent.
- The private projection orders offers under the current owner revision and
  exact app narrowing. A local offer requires an authorized selected-model
  observation valid for 60 seconds, independent included-plan evidence, exact
  registration and protected pairing. It exposes class, model, status,
  requested/effective effort and optional local token estimate/ceiling.
  Missing or invalid offers are omitted. The projection does no discovery,
  credential refresh, claim, reservation or provider send.
- The foreground SIWC fixture binds the selected catalog observation and
  local budget to confirmation, then rechecks the account catalog before
  POST. Preparation narrows the shared assembler by global/model capacity,
  task input ceiling and output reserve. The fixture uses the existing
  text-only wire and its signed `bridge_observed` terminal. A local reserve
  gives no provider-side output or spend guarantee.
- Real provider mappings are absent. The synthetic `offline_fake-v1` path
  proves bounded mapping over its exact profile, SDK and streaming operation.
  Duplicate, malformed, expired and future proof cannot silently choose a
  mapping. Both joined provider fixtures use a direct baseline and expose
  requested native effort as unsupported.
- No account, real data, external provider API, live credential, delivery
  environment, public endpoint, native MCP schema or paid execution path was
  added. Credit assessments remain billed and informational. The private
  preference handoff preserves explicit execution entry points. The joined
  physical witnesses exercise each class separately.

### Provider documentation and evidence

| Surface | Official behavior checked on December 1 | PAS evidence |
| --- | --- | --- |
| SIWC open-source connected account | Account catalog uses the inference token and visible slugs. HTTP preview requires ephemeral streaming and excludes `max_output_tokens`. [Models and inference](https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference) · [Preview limits](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations) | Pinned mock selected-account GET and Responses POST. Live local `BLOCKED_UNVERIFIED`, managed `BLOCKED_PENDING_APPROVAL`. |
| Gemini Developer API | Input count exists separately from response usage and thinking. The current general documentation includes Interactions and does not establish the installed GenerateContent adapter's native effort mapping. [Counting](https://ai.google.dev/gemini-api/docs/tokens) · [Thinking](https://ai.google.dev/gemini-api/docs/thinking) · [Terms](https://ai.google.dev/gemini-api/terms) | Joined native PostgreSQL and pinned HTTP receiver prove buffered fixture count/generation. Live use remains closed. |
| Developer API billing | OpenAI standard Responses documents a separate output bound including reasoning. Claude token count is an estimate. Alerts-only Google Cloud budgets do not stop charges. [OpenAI reasoning](https://developers.openai.com/api/docs/guides/reasoning) · [Claude counting](https://platform.claude.com/docs/en/build-with-claude/token-counting) · [Google Cloud budgets](https://cloud.google.com/billing/docs/how-to/budgets) | OpenAI, Anthropic and Google credit eligibility is synthetic and read-only. Credit-funded calls require separately authorized exact counting, gross holds, receipts, and a verified hard credit-only stop for both attempts. |
| Native ChatGPT, Claude and Gemini | Each host controls model, reasoning, usage and product rollout. [Claude connectors](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) · [Gemini connections](https://support.google.com/gemini/answer/17209137) | PAS source and installed MCP wheel cover the read-only adapter. Independent E1 and real Free account E2 remain open. |

### Physical arrivals

| Selected operation | Count | Catalog GET | Generation POST | Additional calls on original-key recovery |
| --- | ---: | ---: | ---: | ---: |
| Joined buffered Gemini | 1 | 0 | 1 | 0 |
| Foreground SIWC before confirmation | 0 | 1 | 0 | — |
| Foreground SIWC after confirmation | 0 | 1 | 1 | 0 |

Gemini's receiver independently records identical normalized count/generation
contents and separate wire digests. The paired response reports exact mock
input 35 and output 1. The ledger settles request, count and generation
units once under the original decision. SIWC tests verify the exact signed
terminal digest, changed output rejection, and a restarted bridge with a fresh
pairing after proof expiry. Model disappearance after confirmation allows the
catalog read and prevents POST. Wrong or stale selected-model observation
denies the offer. Changing the task's effective budget invalidates confirmation.

## Context efficiency

Six fabricated scenarios use the original shared assembler and the same active
authorized history, same pending text and same byte estimator. The baseline
input ceiling is 700. The enhanced path applies the exact local limits from
the test parameters. Provider counts were never called. The latest complete
turn is the relevant history in the applicable cases. All retained units are
estimates, including the common estimator overhead in the mandatory column.

| Scenario | Local ceiling | Baseline → bounded estimate | Mandatory + retained history | Omitted messages and reason |
| --- | ---: | ---: | ---: | --- |
| Short | 580 | 313 → 313 | 139 + 174 | 0 |
| Long active branch | 530 | 660 → 487 | 139 + 348 | 8 budget |
| Redundant older turns | 410 | 660 → 313 | 139 + 174 | 10 budget |
| Higher output reserve | 410 | 660 → 313 | 139 + 174 | 10 budget |
| Revoked history | 530 | 139 → 139 | 139 + 0 | 12 source permission revoked |
| Mandatory overflow | 300 | 610 → denied | 436 needed | Mandatory input exceeds budget |

The redundant-history fixture retains the recent relevant pair and selects 347
fewer estimated units. This is budget narrowing without semantic deduplication
or a quality claim. The long branch drops one additional old pair. The
oversized case trades completion for a budget denial. Every comparison makes
zero provider attempts before and after. No benchmark corpus, expected value
or threshold was changed.

## Acceptance crosswalk

| ID | Implementation evidence |
| --- | --- |
| P6-01 | Remote base and parent verified. Free-only policy and synthetic offline identity preserved. |
| P6-02 | Redacted exact offer projection and native select-without-publication witness. Projection reports current offers and omits unavailable ones. |
| P6-03 | Source-free bridge fixture denies stale model, changed account/registration or evidence, documented evidence, unknown or exhausted cap, enabled credits and wrong owner. |
| P6-04 | CAS, app narrowing, private class order and canonical deterministic quota ranking. The physical witnesses are separate strict-free and local-plan compositions. |
| P6-05 | Native exact count, generation, settlement and original-key replay witness. |
| P6-06 | Actual mock catalog at preview and dispatch, zero pre-confirm POST, one post-confirm POST, signed terminal, no recovery I/O. |
| P6-07 | Synthetic native mapping and unsupported actual-route baseline. No added SIWC wire fields. |
| P6-08 | Shared conservative selection, whole authorized turns, mandatory overflow denial and task/reserve limits. |
| P6-09 | Six deterministic offline comparisons above. |
| P6-10 | Current offer binds model, registration, evidence, budget and selected package. Canonical count-event/digest and signed-receipt checks retain their authority. |
| P6-11 | Native project contention and unknown recovery, exact current quota admission and no automatic class switching. |
| P6-12 | Local receipt, fresh pairing, status/error classification, confirmation race and four bridge process-fence cases. Isolated TLS process and distributed restore acceptance remain open. |
| P6-13 | Credit-only informational scope, strict-zero accounting, crossed authorities and source/installed MCP checks. Health remains disabled and Travel retains its manual/source boundaries. |
| P6-14 | Deterministic routing and replay regression pass. Frozen source checks remain blocked and adaptive proposals remain shadow-only. |
| P6-15 | Native, process, offline, SDK and MCP results below. |
| P6-16 | Operator workflow and readiness ledger updated. Git delivery and independent review refer to the commit containing this report. |

## Reproducible checks

Python 3.12.14 with the backend lock (including Pydantic 2.13.5, pytest 8.4.2 and
uvloop 0.23.0). Linux Debian 13 x86-64. PostgreSQL 17.12 and Debian pgvector,
UTF-8 disposable databases with CREATEDB access and a private Unix socket.
The protected runtime directories used `TMPDIR=/dev/shm`. Package setup and
public documentation lookup were separate from tests. The joined receivers are
injected mock transports. The offline runner and signed HTTP runner report
Python audit observations. OS-level native egress remains a separate gate.

| Command or runner | Candidate result |
| --- | --- |
| `make backend-lint naming-policy-check PLATFORM_PYTHON=backend/.venv/bin/python`, `git diff --check` | Ruff and naming policy pass, including 5 naming-policy tests. |
| `make backend-test-offline PLATFORM_PYTHON=backend/.venv/bin/python` with file list below | 869 passed, 4 deselected, 2 dependency warnings. The four subprocess cases ran separately. |
| Native pytest with file list below | 72 passed, 1 dependency warning. Includes all 11 joined Gemini and all four native ApplicationPlan cases. |
| `signed_http_checks.py -ra -q backend/tests/test_private_dispatch.py` | 32 passed, zero forbidden Python network attempts. |
| `signed_http_checks.py -ra -q backend/tests/test_chatgpt_bridge_transport.py -k 'foreground_process_fence_survives_receipt_rollback or repaired_processes_and_restart_share_one_physical_post'` | 4 passed, 146 deselected, zero forbidden Python network attempts. |
| `offline_test_runner.py -ra -q tests/check_dispatch_mcp_boundary.py` from `backend`, with native DSN, MCP source/tests on import path and uvloop | 2 passed, zero blocked Python network attempts. |
| `make mcp-context-check` with MCP 2.3.0 and hash-pinned adapter dependencies | 214 passed source and 214 passed installed wheel. Installed module paths verified under that interpreter's site-packages. Zero blocked Python network attempts. |
| Application contracts and installed listener | 102 PAS application contract cases passed under uvloop and the offline runner. Installed SDK 0.2.0 listener passed 6 with 2 deselected, and SDK 0.1.0 legacy control passed 1 with 7 deselected. Both signed HTTP runs reported zero forbidden attempts. The listener's intentional DNS denial passed separately under its own audit fence. |
| `make release-check` | 10 release profile and 15 artifact tests passed. SDK 0.2.0 and checklist install smoke passed from wheel and sdist. Consumer dependency inventory passed. Combined release fails at the planning source identity during the portable core probe. |
| `make source-contract-check reasoning-adaptive-conformance` (separate targets) | Source and adaptive fingerprints drift from frozen identities, also observed at the base. |
| `make hermetic-capability-check` | Fence 16, reasoning 124, orchestrator 57, grounded 77 and adaptive 75 passed with zero blocked Python network attempts per suite. Combined target stops at adaptive conformance. |
| `make installed-core-smoke`, `make provider-isolation-check` | `no_reviewed_native_launcher` and no equivalent native network sandbox. |
| `signed_http_checks.py -ra -q backend/tests/test_application_plan_process_delivery.py` | 1 portable frame case passed, 20 dedicated namespace cases skipped. Namespace creation is denied on this Linux host. Zero forbidden Python network attempts. |

Offline selectors under `backend/tests/` run with `-q` and the excluded
bridge subprocess cases run separately as reported.

```text
test_context.py test_continuation_effort.py test_isolated_inference.py
test_subscription_entitlements.py test_inference_execution.py
test_chatgpt_local_turn.py test_chatgpt_bridge_transport.py
test_chatgpt_local_lifecycle.py test_chatgpt_local_operator.py test_chatgpt_oauth.py
test_routing_decision_lifecycle.py test_quota_aware_routing.py test_provider_usage.py
test_external_turns.py test_reasoning_v2.py test_reasoning_adaptive.py
test_adaptive_routing_evaluation.py
-k 'not foreground_process_fence_survives_receipt_rollback and not repaired_processes_and_restart_share_one_physical_post'
```

Native command runs from `backend` with `PERSISTENCE_TEST_POSTGRES_DSN` pointing
to the private socket, `TMPDIR=/dev/shm`, and `LITELLM_LOCAL_MODEL_COST_MAP=True`.

```sh
.venv/bin/python -m pytest -q tests/persistence/test_routed_gemini_postgres.py \
  tests/persistence/test_routing_decisions.py tests/persistence/test_provider_usage_accounting.py \
  tests/persistence/test_inference_monetary_accounting.py tests/persistence/test_strict_zero_gate.py \
  tests/persistence/test_application_plan_postgres.py
```

The 102 application cases use `offline_test_runner.py -ra -q` with
`backend/tests/test_application_plan_inference.py`,
`backend/tests/test_shared_application_service.py`, and
`backend/tests/test_external_execution_contracts.py`. The installed listener
selects `backend/tests/test_private_application_plan_http.py` with
`-k 'not legacy_wheel and not external_dns'` for SDK 0.2.0 and
`-k legacy_wheel` for the 0.1.0 wheel rebuilt from `f059b822`. Import
provenance was verified before the test runner loaded the source path.
The intentional DNS case uses the listener's own audit fence. Earlier runs
without the installed site variable or with source taking import precedence
failed the harness checks. A broad default-loop application run reached its
time limit, so the relevant selectors were rerun with uvloop.

## Readiness ledger and owner decisions

| Roadmap work | Engineering evidence | Remaining live or acceptance work |
| --- | --- | --- |
| 1 · Host isolation | Source and installed read-only MCP and crossed authority tests | Independent E1 and physical cancellation evidence |
| 2 · Native host preview | Claude and Gemini preview contracts and ChatGPT host boundary | Real Free accounts, issuer/HTTPS and installed end-user E2. Native writes and 2C deferred. |
| 3 · Strict-free accounting | Canonical strict-zero gates and pinned Gemini native DB evidence | Compliant real Gemini use and distinct second free API. Groq exact counter and Workers AI counter/neuron verification open. |
| 4 · Free-first integration | Joined buffered fixture and protected application paths | Independent DB/process and restore acceptance, joined provider SSE and a paired native Travel reader with separate recipient authority |
| 5 · Subscription controls | User-local included plan fixture and signed receipt, native private ApplicationPlan separately tested | User-owned SIWC registration/program, included allowance hard stop, credit controls and live revocation. Billed credit execution needs separate authorization. |
| 6 · Capability-aware inference | Private selection, context budgets and joined fixture witnesses | Independent review of the exact candidate. No live promotion. |

Source identity proposals were derived from current bytes with
`source_contract_check.py --propose-planning` and
`--propose-offline-benchmark`. Planning v45 candidate digest is
`8d9a3ceae685d766f3a7f95a6273bc74e67086f1be2c4ada3bc6220c309b48c6`.
Information handling generation 19 candidate core digest is
`f0dddb20768fc29a5fc5f57b9f9036b27242b7e449eb16187b89b55c1f019df7`.
The candidate adaptive v5 manifest hash for sorted, two-space JSON plus a
final newline, using the v4 source paths, v4 predecessor hash and current file
digests, is `429044c6e07af1cb8917223c60326df0d5587651a3bdd93f2c49a7db36e3e8e7`.
No proposal files or accepted identities were written. Longitudinal v10
closure was exercised and rejects source drift at the base and candidate
(`study_source_changed_requires_new_generation`). Freeze timestamp, exact
reviewed change summary, preregistration and any identity succession require
separate owner approval. GATE-01 remains blocked.

GATE-02 has current joined buffered, native database and bridge subprocess
evidence. Dedicated no-egress process delivery, full restore and independent
acceptance remain open. Native Free E2 is **NOT RUN**, installed end-user E2 is
**BLOCKED_UNVERIFIED**, and E3 remains **NO_GO**. Actual external coverage is
partial. The next engineering action is independent Sol High review of this
commit and the supplied implementation and review prompts.
