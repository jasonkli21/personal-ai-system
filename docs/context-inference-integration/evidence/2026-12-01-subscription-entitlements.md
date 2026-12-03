# Optional subscription entitlement verification

2026-12-01. Engineering candidate ready for independent review. Product
coverage is partial and release is blocked.

## Baseline and decisions

PAS base and verified remote main was
`60ed648db46f8f391746f3da8106c992f76424a1`, following integration
`647d7097c71268cca24f772f5acfe498e561ea50` and exact preparation fix
`9dd66b01a48f9c92358ffd3b9596a44a5da61220`. Read-only remote checks resolved
Travel main to `3090bf25696dc44b7b6e90642acbe30b2d638d46` and Health main to
`29f909311d4e2c62489dc279148e2a68e9bc88b5`. No domain changes were made.
[Prior remediation record](2026-12-01-phase-4-remediation.md).

The optional SIWC witness uses the existing personal PAS foreground local
issuer, v1 local signed envelope, canonical isolated routing root and POSIX
receipt. The strongest join in this change is the local path. Existing v2
private ApplicationPlan behavior and installed SDK originals have their own
compatibility check. The in-process preview requires the exact observation
and owner confirmation. Previously supported boolean observations remain
limited to their historical synthetic seam.

Typed plan evidence binds the canonical profile and account reference, exact
package and caller, and the protected installation's registration digest.
Program and topology are explicit. An observed app cap and disabled credit
control are required. These assertions are fixtures with a bounded validity
window. A documented program alone cannot confer software admission.
Revalidation spans offer issuance, confirmation, final bridge release,
send-start, streamed output and original-key status. A fresh local
registration and matching protected receipt are required for terminal
status. This witness has no externally attested terminal or provider-side
atomic allowance check.

Credit eligibility binds independently supplied current observation, owner
permission, per-turn credit-only consent and the canonical billed exposure.
All three program families have positive synthetic evidence and negative
controls. The witness contains no provider count, generation, ledger claim
or provider reconciliation. Gemini's pinned strict-free fixture depends on
its strict-free attestation and count envelope. The isolated billed
composition accepts zero auxiliary calls and a synthetic write callback. It
cannot prove a billed count and generation at the pinned transport with one
root and verified gross exposure. A separate private billed preparation
path would need a canonical count event and its own claim, committed digest
binding, exact paid profile and price, with funding evidence checked at both
operation claims. The gross hold must cover actual provider exposure even
when credit covers the bill. No alternate ledger or allowance-as-free route
was introduced. See the [provider and funding matrix](../subscription-integration.md#developer-api-credit-decisions).

Provider documentation was checked on 2026-12-01. Native MCP documents describe
availability conditions at the host, while PAS reader profiles remain
independent. None of the documentation proves this installation, an
account-specific benefit, or a live hard stop.
[Claude connectors](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp)
[Gemini custom apps](https://support.google.com/gemini/answer/17209137)
[SIWC terms](https://openai.com/policies/sign-in-with-chatgpt-terms/)
[SIWC wire and limitations](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations)
[OpenAI credit benefit](https://help.openai.com/en/articles/20001626-api-credits-benefit-for-eligible-chatgpt-subscriptions)
[Claude credit benefit](https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-ultra-and-team-plans)
[Google credit benefit](https://developers.google.com/profile/help/benefits).

## Physical and durable observations

- SIWC positive local turn had one account catalog GET and one POST to
  the pinned `/v1/responses` mock. The arrival observer verified
  `send_started` on the exact package before accepting the POST. The bounded
  terminal retained `bridge_observed` provenance. The protected receipt
  settled to success and PAS to completed. Original-key status added zero
  catalog or Responses requests. Changed receipt, account revision, caller,
  owner, evidence revision and confirmation deny. A freshly signed replacement
  envelope with the same root reached neither models nor generation.
- The missing-terminal case had one POST and retained `send_started`.
  PAS recorded unknown. Original-key status compared the retained receipt
  and added zero network operations. An adversarial redispatch could repeat
  the account catalog read but the protected fence denied a second POST.
  Changed credit control inside the pre-send boundary yielded one catalog
  GET, zero POSTs and no retained receipt. Earlier denials reached neither
  catalog nor send. Tests for policy and app narrowing deny before
  preparation. Package-specific evidence denial can leave an existing PAS
  preparation without a signed offer or provider attempt.
- The strict-free native PostgreSQL positive had one count, one buffered
  generation and zero replay arrivals. Count and generation shared the
  normalized contents and distinct wire digests. The two exact attempts
  settled 35 input tokens at count and 35 input plus 1 output token at
  generation. Quota settlements were 1, 1, 35 and 36 units. The wrong
  count-event and modified generation-body negatives saw zero generation and
  no successful terminal. Three-way crossed-authority negatives saw zero
  source reads or provider attempts in their asserted lanes. The two test
  hosts use their own scoped fixture identity verifiers.
- The existing billed monetary control recorded an 8 USD-micros gross hold,
  one claim and synthetic callback, then 3 USD-micros settlement through
  exact receipt verification. Other tests retained unknown holds across
  cycles and covered payer contention, rollover, and restore.
  The credit eligibility tests created zero count, generation or ledger
  entries and made zero claims against any provider balance.

## Verification

Commands used locked backend dependencies, CPython 3.12.14, protected temp
roots under `/dev/shm`, and uvloop 0.23.0 when using the focused offline runner.
Database checks ran PostgreSQL 16.2 with pgvector 0.6.2 in a disposable local
cluster over a private Unix socket. The PAS database fixture created independent
test databases. Use `PERSISTENCE_TEST_POSTGRES_DSN` for the isolated local
CREATEDB role and the existing test selector. Numeric loopback private-dispatch
tests used `backend/scripts/signed_http_checks.py`. Offline groups used
`backend/scripts/offline_test_runner.py`, invoking it with uvloop installed
before pytest. Reported passing runner groups observed zero denied Python
network operations. These audit hooks cover Python and do not replace the
native process isolation gate.

| Command or exact test group | Observed result |
| --- | --- |
| Base `test_chatgpt_local_turn.py test_isolated_inference.py` | Exit 0. 40 passed. |
| `test_subscription_entitlements.py test_chatgpt_oauth.py test_chatgpt_bridge_transport.py test_chatgpt_local_lifecycle.py test_chatgpt_local_operator.py test_chatgpt_local_turn.py test_external_execution_contracts.py` | Exit 0. 426 passed, including 150 credit and 19 exact local-plan cases. A default-sandbox attempt failed one inherited multiprocess bridge race. The same complete suite passed with Unix IPC available and Python provider traffic fenced. |
| `test_isolated_inference.py test_inference_execution.py test_routing_decision_lifecycle.py test_quota_aware_routing.py test_provider_usage.py` | Exit 0. 177 passed. |
| `persistence/test_inference_monetary_accounting.py test_strict_zero_gate.py test_provider_usage_accounting.py test_routing_decisions.py test_routed_gemini_postgres.py test_application_plan_postgres.py` under the native fixture | Exit 0. 72 passed, including all 11 routed Gemini cases and four native ApplicationPlan cases. |
| Explicit `check_dispatch_mcp_boundary.py` with the adapter and both test support directories on the import path | Exit 0. 2 passed after isolating test-only verifiers. |
| `test_application_plan_inference.py test_private_application_plan_http.py sdk/python/tests -m 'not loopback_http'` | Exit 0. 106 passed, 8 deselected. |
| `signed_http_checks.py -q backend/tests/test_private_dispatch.py` | Exit 0. 32 passed. The general offline combination was stopped because that fixture intentionally binds numeric loopback. |
| `adapters/mcp_context/tests`, source and installed wheel with pinned MCP SDK 2.3.0 | Exit 0 on both Linux runs. 214 passed per run under uvloop. The initial Make invocation without uvloop reached no summary. The installed import resolved to the wheel in site-packages. The repository's macOS dependency-hash job was outside this Linux run. |
| `make sdk-install-check` and installed SDK ApplicationPlan selection `two_owners or same_key_race or restart` | Exit 0. Independent wheel and sdist smoke passed. The selected compatibility suite imported the wheel from site-packages and passed 3 cases, 53 deselected. |
| `test_travel_plan_paired.py test_health_plan_preview.py` | Exit 0. 26 PAS-side checks passed and 2 external checkout cases skipped. The separate external domain harnesses were not rerun. Historical paired Travel 28 scenarios and Health 26 scenarios retain their original scope. |
| `signed_http_checks.py -q backend/tests/test_application_plan_process_delivery.py` | Exit 0. 1 portable frame case passed and 20 opt-in cases skipped. Network namespace creation was denied and Docker socket access was unavailable. |
| `ruff check backend adapters/mcp_context`, `git diff --check`, `make naming-policy-check` | Exit 0. Naming has 5 control tests. The baseline naming check caught a phase-coded living status line. Current status references this date's record, and the historical record is retained. |
| `make release-profile-check` | Exit 0. 10 profile and 15 artifact gate tests passed. |
| `make consumer-contract-check`, standalone `consumer_contract_check.py --check` | Aggregate exit 2 at the frozen planning baseline in the core evaluation probe. Standalone executable contract exit 0. |
| Standalone `consumer_artifact_checks.py` on a candidate package build | Exit 0. Core 178, reference 190 and restored reference 56 passed. Reading Logbook installed compatibility passed 192 with 1 skipped. Fake core and no-provider checks passed. This build preceded the final receipt-root type guard and approved-account status distinction. |
| `make reasoning-adaptive-conformance` | Exit 2 on base and candidate, `adaptive_conformance_source_changed`. |
| `make hermetic-capability-check` | Timeout 124 during the first reasoning group with its default runner. All 16 offline fence control tests passed before timeout. |
| `make provider-isolation-check` | Exit 2 because this OS did not provide the native sandbox required by the runner. No live provider test ran. |

## Frozen source ownership and release gates

**GATE-01** remains `BLOCKED_PENDING_OWNER_APPROVAL`. The baseline source
check exited 2 on existing drift. The candidate's source modifications add
further drift. Read-only proposals over candidate bytes report these
fingerprints. No accepted manifest, seal, case, threshold or historical
benchmark identity was rewritten.

| Identity | Frozen value | Candidate or proposal |
| --- | --- | --- |
| Planning v44 source digest | `41b0b434cc8fe9c78e7386cea14d0057cae9fe4d8e556785f8b90a69a025db04` | Proposed v45 `6cf0b683027a77a362ac786afdffd58d6d2c60149070c252f8db58c9df87929b` |
| Information handling generation 18 runtime digest | `56b88ebc3fa72f974c7e05423525118fe58b2f5cfc9cc06274c1f1f11ab3cce6` | Proposed generation 19 `7e55e2e5137bdc69372525247a57e6be49eab97d851d42e07ad4dfb3963b2aaa` |
| Adaptive v4 sealed file | `464d4af4dfd5cd95afc4dc9535d18b92985ac0caafe74ec3f7429852afb77a71` | Retained. The existing drift is `llm/execution.py`, whose candidate SHA-256 is `cf6c805427039a230e63f02eed2cf56d8319a14c194351542e46a8c770d1225e`. |
| Longitudinal v10 lock | `560ef6fde0db77e79f2c1f587161f889d948f3a48b14c2a08f1d91595ea90595` | Retained. All 122 source hashes matched. |

After separate owner approval, generate additive planning v45 and information
handling generation 19 from the clean reviewed candidate. Apply the existing
proposal commands with owner-approved freeze date, change summary and
preregistration. For adaptive v5, preserve v4 and its seal, carry forward its
protocol, custody, promotion and exact path set, hash the reviewed paths,
record the v4 predecessor and append only the newly approved seal. Preserve
longitudinal v10. Re-run historical replay, tamper controls, independent
review and the clean source, consumer and adaptive release gates before
promotion. [Exact additive commands and lineage](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-30-free-first-integration.md#gate-01-owner-decision).

**GATE-02** now has the latest buffered joined native witness and corrected
count/send and crossed-authority controls. Independent acceptance remains
open. Joined provider SSE, real Travel reader authorization for native MCP,
separate process/TLS acceptance, distributed all-store restore and physical
cancellation remain unverified. Native Claude/Gemini account E2 remains
`NOT RUN`, installed end-user E2 remains `BLOCKED_UNVERIFIED`, E1 stays
open, and production E3 remains `NO_GO`. SIWC live remains
`BLOCKED_UNVERIFIED` and a managed topology remains
`BLOCKED_PENDING_APPROVAL`. Health live Assistant stays disabled. Real-data
consent, product/account eligibility and independent release acceptance are
separate owner decisions. A subscription-funded API pilot would additionally
require an approved exact counter and monetary composition, price agreement
and verified provider credit-only hard stop. No live activation was attempted.

## Acceptance crosswalk

| ID | Evidence and remaining constraint |
| --- | --- |
| P5-01 | Verified PAS and paired heads, preserved accepted identities, recorded additive proposals. GATE-01 awaits owner approval. |
| P5-02 | Default owner and app narrowing denied before preparation. Normal fake and strict-free regression suites passed. |
| P5-03 | Exact route, issuer, caller, registration and payload binding. Current evidence must match for confirmation, send and status. Native host has no inference entitlement input. |
| P5-04 | Source and installed MCP protocol and grant tests passed. Actual account and Travel reader grant are open. |
| P5-05 | Foreground local fixture only with program/registration control. Paired caller, wrong registration, managed topology and real transport denied. |
| P5-06 | Current cap and disabled credits required. Unknown and exhausted observations, revision changes and pre-send credit drift denied. |
| P5-07 | Local v1 signed path and pinned synthetic Responses positive. One arrival and matching receipt, original-key status zero. Existing v2 SDK compatible separately. |
| P5-08 | Locked OAuth, lifecycle, operator and protected-store suite. Existing scope and signed account tests exercised. |
| P5-09 | Missing terminal retains durable fence and original key. Wrong receipt, re-signed envelope and generic error controls covered. Isolated process proof remains open. |
| P5-10 | Three executable credit program controls and documented-only denials. Native and consumer OAuth identity cannot describe API credit. |
| P5-11 | Independent credit consent, exact current binding and upstream hard-stop witness. Debit topology, external exposure, changed quote and expiry deny. |
| P5-12 | Credit execution blocked at the billed count/claim/price composition. Synthetic eligibility only. |
| P5-13 | Native monetary/quota contention and settlement controls ran. Credit-specific monetary execution remains blocked. |
| P5-14 | Both crossed-authority tests and latest strict-free native controls passed. Separate external paired execution remains historical. |
| P5-15 | Offline, pinned-wire, native accounting, SDK/MCP and release checks recorded above with skips, timeout and frozen drift. |
| P5-16 | Private engineering candidate. Product coverage partial. Owner and independent release holds remain. [Runbook](../free-first-operator-runbook.md#optional-subscription-checks). |
