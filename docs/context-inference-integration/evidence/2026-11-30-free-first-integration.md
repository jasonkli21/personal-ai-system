# Free-first integration verification

2026-11-30. Engineering candidate `PARTIAL`. The joined buffered strict-free
completion meets GATE-02 in the private application fixture. The freeze gate,
a protected MCP read backed by the paired Travel source, joined streaming and
the full process release lane remain open. Free-first product exit is blocked.
Independent acceptance is open and production is `NO_GO`.

| Repository | Verified base | Candidate |
| --- | --- | --- |
| PAS | `715f480afeca0e80a2b560cbe360c873154625e6` | The single commit containing this record, based directly on the verified base |
| Travel | `3090bf25696dc44b7b6e90642acbe30b2d638d46` | Same SHA |
| Health | `29f909311d4e2c62489dc279148e2a68e9bc88b5` | Same SHA |

The implementation used disposable sibling checkouts. The owner's existing
PAS checkout had unrelated local changes and a local main 61 commits behind.
The earlier [strict-free accounting remediation](2026-11-30-strict-free-accounting-remediation.md)
is an ancestor. The original external Phase 3 plan was unavailable. Its open
gates were reconciled against the executable Phase 3 fixture and the handoff.
No benchmark lock, normal provider selection, public endpoint, credential
custody, paid path, SIWC path or deployment was activated.

## Joined routing, wire and recovery

The default-off shared application composition uses the existing authenticated
`/v1/conversations` continuation and status handlers and normal context
assembler. It admits a fresh workspace-free Reading fixture turn with one
explicitly approved public synthetic message. The assembler budgets locally.
A one-stage canonical route binds the original continuation's assistant ID,
exact current endpoint, one digest-derived auxiliary count event, verified
scope and a finite deadline. The isolated-root auxiliary denial still applies.
Count reserves against the bounded input ceiling. The exact count and immutable
messages determine the generation preparation. Generation reserves for that
exact input plus the output bound.

The router owns reserve, claim and settlement for both operations. Inside its
committed callback the pinned synchronous LiteLLM delegate binds the exact
invocation and reservation once. The fixture checks the actual endpoint,
account, model, key reference, serializer, schema, output bound, immutable
message digest, current authority and mock transport. The final transport
boundary checks route authority, disclosure and deadline before consuming the
claim. Nested selected accounting within a claimed callback is denied. The
same mock host and pinned serializers handle both requests. Terminal usage
passes the existing strict validation before the router settles and the app
publishes. The transport has no fallback, retry or independent ledger.

The positive control recorded one count and one generation at the innermost
receiver, with the same serialized contents and canonical operation identities.
The native readback found one claimed attempt and one final accounting result
per operation, a closed route with one auxiliary event, and two request units
settled. The count reserved 128 tokens and settled 35. Generation reserved
135 and settled 36 with exact reported usage. Status and completed replay on
the original key added zero requests. Changing the approved input, another
owner in the same app, crossing the app client, revoking the grant, missing
usage and quota exhaustion failed closed. A lost result left the attempt
`unknown` and settled the full token reservation conservatively as
`uncertain`. A retained independent witness denied status and resubmission
against a pre-attempt PostgreSQL copy. Two simultaneous counts against one
shared three-request project allowed exactly one generation. A separate native
routing suite exercised authoritative unclaimed release.

The receiver is an injected `httpx.MockTransport` instrumented independently
from PAS accounting. It proves fixture arrivals within the process. PAS
principal mapping, route decisions, quota, attempts and owner policy used
PostgreSQL 17.11 with pgvector. The recovery witness was an external fixture
file. Conversations and individual route grants remained fixture-backed.
The observed database-copy quarantine does not establish all-store restart,
distributed exactly-once execution, live revocation or physical cancellation.

The exact LiteLLM 1.102.2 positive SSE control completed on macOS within the
diagnostic bound. The revocation control stopped publication and retained the
unknown outcome. The prior Linux hang was not reproduced here. Parser controls
also passed for monotone usage and denied malformed, regressive and missing
terminal usage. The joined witness buffers a completion through the app's
existing stream-shaped contract. Joined provider SSE remains unverified.

## Paired evidence

- Travel ran its unchanged logic with a temporary substitution of its Linux
  `/dev/shm` fixture directory with `/private/tmp`. The verified aligned-owner
  lane ran 28 scenarios with 8 issued and 8 independently received model POSTs.
  The positive case was 1/1. The concurrent schedule was 1/1. The distinct
  opaque-owner lane was 0/0 with PAS create 201 and Travel 404 before preview.
  Revocation, lost ACK, worker exits and native named-store restores produced
  the intended trace. Travel and PAS used pinned loopback TLS and the receiver
  used numeric loopback HTTP. The native topology included Travel PostgreSQL
  and its confirmation journal, PAS PostgreSQL roots, identity and memory,
  SQLite dispatch and witness stores, and the POSIX send fences. Conversation
  state and some authorities remained fixture-backed. Python network audit
  recorded zero denied attempts in all three participants. The harness's
  output labels its historical PostgreSQL version as 16.2. This run used 17.11.
  [Paired harness and historical evidence](https://github.com/jasonkli21/travel-app/blob/3090bf25696dc44b7b6e90642acbe30b2d638d46/backend/verification/step4_travel/VERIFY.md)
- Travel's paired signed `travel-context-read-v2` path provided the actual
  protected source projection for app preview. The native MCP adapter uses an
  independent `AuthorizedSourceReader` with search, exact fetch, revision and
  current recipient grant checks. The paired Travel read is tied to a
  conversation and private application-plan purpose. The fixture offers no
  independent native MCP recipient registration for that reader. Reusing its
  dispatch grants or substituting an in-memory record would defeat the
  separation being tested. Native-compatible MCP reads are still covered by
  the PAS synthetic source fixture. The actual paired-reader MCP lane is
  blocked on a purpose-bound Travel reader and independent grant.
- Health produced 26 distinct scenario observations, 9 issued and 9
  receiver-observed POSTs, with 17 scenarios at 0/0. Positive 1/1 dispatch used
  separate signed original, preview and terminal roles and recovered through
  the original key. The ordinary confirmation stayed HTTP 422. Both native
  consent flags, crossed owner and recipient, epoch and record changes,
  revocation, interruption and forged terminal controls ran. The native Health
  journal and consent store and PAS PostgreSQL roots, principals and memory
  used disposable databases. The SQLite journal, independent witnesses, POSIX
  fences and in-memory authorities remain part of the topology. Local API
  tests also exercised the disabled Assistant contract. Hosted Firebase,
  real Health data, provider admission and full independent restore remain
  outside the evidence. [Paired harness and historical evidence](https://github.com/jasonkli21/health-app/blob/29f909311d4e2c62489dc279148e2a68e9bc88b5/verification-step4/README.md)

## Gate 01 owner decision

`BLOCKED_PENDING_OWNER_APPROVAL`. The clean base source, consumer and adaptive
gates each exited 2. The candidate consumer and adaptive gates reproduced
their source-identity failures. The clean committed candidate source check
exited 2 with the candidate planning and information-handling digests below.
The historical adaptive replay at `992118dd43cf7225541b1eb9866374a79fa6ec58`
passed one sealed test with 68 deselected and no denied Python network
attempts. Longitudinal v10 verified its current 122-file source closure.
Accepted predecessors, cases, thresholds, custody and non-promotion decisions
were preserved.

| Identity | Accepted value | Verified base value | Candidate value |
| --- | --- | --- | --- |
| Planning v44 source digest | `41b0b434cc8fe9c78e7386cea14d0057cae9fe4d8e556785f8b90a69a025db04` | `527e3a7a0f391d44ea3e80d53050429b08081b3c3ec9710ef6768a9cc2b2f902` | `edcb3c883d28b5ab8a93a12bd155b810eecb35f80dfc16e5b64bdea35392bf82` |
| Information handling generation 18 core runtime | `56b88ebc3fa72f974c7e05423525118fe58b2f5cfc9cc06274c1f1f11ab3cce6` | `7241647067aa1d7d38bb6c6468404f4d5283aa82b967912b4b03d59759df6074` | `45fb35fffc4cd6b73274359f33743ef4ab19b254551fd8f0e6d44778311dd324` |
| Adaptive v4 sealed manifest SHA-256 | `464d4af4dfd5cd95afc4dc9535d18b92985ac0caafe74ec3f7429852afb77a71` | Same sealed file, source drift in `llm/execution.py` | Same sealed file, current sorted JSON source-map SHA-256 `4a35ecc72184c8ef6327d2f7b6377c2a719cda0a7ea4bc681f9040d7b3a7bd6c` |
| Longitudinal v10 lock SHA-256 | `560ef6fde0db77e79f2c1f587161f889d948f3a48b14c2a08f1d91595ea90595` | Same | Same |

The planning v44 lock file SHA-256 is
`df1cb1fca7b554d2d9364ff017eb59e3ae9d387d7bd80b2f18666ddcc037337e`.
The generation 18 manifest SHA-256 is
`6a9f4fb71b0be0446bd1636c3cb4dc86aa4a916b61828ba68c7ba850fa5806fe`.
Planning source drift relative to v44 covers these files under
`backend/src/personal_ai`:

- Existing strict-free delta in `llm/README.md`, `llm/execution.py`,
  `llm/litellm/accounting.py`, `llm/litellm/gateway.py`,
  `llm/litellm/streaming.py`, `llm/litellm/transport.py`, the added
  `llm/strict_free.py`, and `routing/README.md`.
- Joined fixture delta in `llm/execution.py`, `llm/litellm/gateway.py`,
  `llm/litellm/transport.py`, `persistence/postgres/usage/accounting.py`,
  `routing/README.md`, `routing/service.py` and `usage/context.py`.
  Information handling hashes the runtime Python files. Adaptive binds
  `llm/execution.py` from those changes.

Review the exact candidate, these digests and the read-only proposal reports.
The owner can then approve planning v45, information handling generation 19
and adaptive conformance v5 as additive identities. The historical commands
below preview the existing proposal mechanisms without writing locks.
After approval, pass the exact new path and owner-reviewed freeze timestamp
and summary or preregistration to write the first two proposals. For adaptive,
retain the v4 manifest and seal, copy its protocol, custody, promotion and
exact path set, compute the candidate SHA-256 for each existing path, make v5
supersede the v4 file digest above, and append the new manifest seal to
`replay_adaptive_history.py`. Keep longitudinal v10 unless future source
changes affect its own closure. Recheck historical lineage and tamper
controls and verify all gates before changing the release decision.

```sh
P=backend/.venv/bin/python
$P -I backend/scripts/source_contract_check.py --propose-planning
$P -I backend/scripts/source_contract_check.py --propose-offline-benchmark
# After explicit approval, in a clean reviewed checkout:
$P -I backend/scripts/source_contract_check.py --propose-planning \
  --output backend/src/personal_ai/evaluation/fixtures/context/planning-baseline-v45.json \
  --source-change-summary "$OWNER_REVIEWED_SUMMARY" --frozen-at "$OWNER_REVIEWED_FREEZE_UTC"
$P -I backend/scripts/source_contract_check.py --propose-offline-benchmark \
  --output backend/src/personal_ai/evaluation/fixtures/offline_information_handling/source-manifest-v2-generation-19.json \
  --preregistration "$OWNER_REVIEWED_PREREGISTRATION"
$P -B backend/scripts/replay_adaptive_history.py
make source-contract-check consumer-contract-check reasoning-adaptive-conformance
```

## Verification ledger

Python 3.14.9 used the PAS backend lock and LiteLLM 1.102.2. The optional
MCP environment used Python 3.12.13 and the hash-pinned MCP 2.3.0 dependencies.
Domain integrations ran native PostgreSQL 17.11 with disposable synthetic
stores. Python audit fencing in the hermetic and paired lanes is separate from
the macOS native OS-denial sentinel.

| Command or exact selection | Result |
| --- | --- |
| `make backend-lint backend-typecheck naming-policy-check release-profile-check`, `python -m ruff check backend adapters/mcp_context`, `git diff --check` | Passed. |
| `backend/scripts/offline_test_runner.py -q` on `test_inference_execution.py`, `test_isolated_inference.py`, `test_routing_decision_lifecycle.py`, `test_quota_aware_routing.py`, `test_application_plan_inference.py`, `test_cascade_lifecycle.py`, `test_shared_application_service.py` | 280 passed, exit 0, no denied Python network attempts. |
| Same runner, `test_inference_execution.py -k 'fixture_stream_delivers or strict_gemini_parser'`, faulthandler at 12 seconds | 7 passed, 69 deselected, exit 0, no denied network attempts. |
| `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -p anyio.pytest_plugin` with disposable `PERSISTENCE_TEST_POSTGRES_DSN`, tests under `backend/tests/persistence` | `test_routed_gemini_postgres.py` 9 passed. `test_provider_usage_accounting.py`, `test_routing_decisions.py`, `test_strict_zero_gate.py`, `test_application_plan_postgres.py`, `test_shared_application_service_postgres.py` 51 passed. |
| `make mcp-context-check MCP_ADAPTER_PYTHON="$MCP_PYTHON"`, then repeat with `MCP_CONTEXT_IMPORT_PATH=backend/src` after wheel installation | 214 passed each, exit 0, no denied network attempts. Fixed pinned SDK initialization model and authenticated the Gemini negative OAuth checks so they reached the intended grant validation. The inbound `make mcp-adapter-check` passed 44 with no denied network attempts. |
| Explicit `backend/tests/check_dispatch_mcp_boundary.py` using the offline runner and MCP adapter/test paths | 1 passed. Signed native MCP and private dispatch credentials denied before protected lookup in the crossed tests. |
| `make sdk-install-check`, `make consumer-build` followed by `python backend/scripts/consumer_artifact_checks.py` | SDK wheel and sdist passed. Installed core, reference and signed HTTP client checks passed, including 192 passed and 1 skipped in the installed signed HTTP run. The separate `test_private_application_plan_http.py` loopback selections passed 1 for the legacy 0.1.0 wheel from `f059b8223e441db40a0844017d610e9b32d0d8f0` and 7 for the candidate 0.2.0 wheel. The 0.2.0 suite's own audit hook verified its deliberate external DNS denial. Aggregate `consumer-contract-check` separately exits 2 at the frozen planning identity. |
| `make -k hermetic-capability-check`, `make provider-isolation-check` | Hermetic aggregate exits 2 at adaptive source drift. Other invoked targets passed with zero blocked Python network attempts. OS sentinel passed native IPv4, IPv6 and Unix denial. Provider aggregate recorded 886 passed and 3 frozen planning failures, exit 2 through Make. |
| `python -m pytest -p anyio.pytest_plugin backend/tests/test_private_dispatch.py` | 32 passed with numeric-loopback receiver. The separate opt-in `test_application_plan_process_delivery.py` requires a dedicated Linux network namespace. On this macOS host 20 opted-in cases errored on missing `/proc/net/dev`. The portable frame boundary case initially timed out on the local socket buffer. Concurrent read and write preserved its maximum-size and sequence assertions and passed with 20 deselected. The Linux gate remains open. |
| Travel native API selections `test_private_dispatch_postgres.py`, `test_private_plan_postgres.py`, `test_private_plan_delegation.py`, `test_personal_ai_context.py`, `test_personal_ai_client.py`, `test_private_dispatch_wire.py` | 91 passed, 1 skipped, 22 subtests passed. `node --test tests/travel-sidecar-policy.test.mjs tests/comparison-recovery.test.mjs tests/shopping-task-recovery.test.mjs` passed all 15. |
| Health native API selections `test_health_dispatch.py`, `test_health_dispatch_wire.py`, `test_provider_identity_persistence.py` | 15 passed using `TEST_DATABASE_URL`. The earlier no-DB run passed 3 and skipped 12. `test_ai_boundary_api.py`, `test_personal_ai_context_contract.py` and `test_personal_ai_context_db.py` passed 28 against the disposable Health database. |
| Health `corepack pnpm --filter @personal-health/mobile test tests/plan-dispatch-session.test.ts tests/planning-create-recovery.test.ts` | 11 passed in 2 files. Node 22.20.0 and pnpm 9.15.0 used a fresh frozen lock installation. The initially available desktop Node process could not load the existing Rollup native module. |
| Travel `bash backend/verification/step4_travel/run.sh` with `PAIR_PG_BIN`, `PAIR_PG_PORT`, `PAIR_PAS_PYTHON`, `PAIR_TRAVEL_PYTHON`, `PAIR_EVIDENCE_DIR`; repeat with `PAIR_DISTINCT_OWNER=1` | Both passed. The temporary directory substitution was removed after the runs. |
| Health `bash verification-step4/setup-postgres.sh`, `run-matrix.sh "$FIXTURE_DIR"` with the documented DSNs, interpreter overrides and macOS `LC_ALL=en_US.UTF-8` | The final unmodified matrix passed all 26 cases. An earlier matrix and one retry stopped at the Health AI consent preview before mutation. A diagnostic retry and the final unmodified rerun both recovered the intended denial. |

Wheel SHA-256 values from the installed runs are
`e4c6288f584771c05e42543fc2e93e78172852b58033a4b1c3dc03d7aed86c13`
for PAS core, `ef607c7ab11a6cf72a6adf6cb5aaf8f58487bae87abacde287c40b5287a3fe70`
for reference apps, `ebb6a4eb1a293ab501b70c88d80f4b0a0db4baabb5e2c5b0f58283a0c10c2b5d`
for SDK 0.2.0, and `513b672bdd2fa17a17128099874d45a779584f3b7d4a66f55d394a95dc71ab26`
for the MCP adapter. The installed adapter command removed its source directory
from the import path. The installed consumer probe used fresh isolated
interpreters and revoked source-tree imports.

## Acceptance crosswalk

| Gate | Result |
| --- | --- |
| P4-01 | PASS. Three remote heads matched planning. Exact SHAs and predecessor limits are recorded above. |
| P4-02 | PASS for joined completion. Native app route, committed count and generation, exact settlement and zero replay requests. |
| P4-03 | PASS for scoped fixture. Count/generate wire equality, one claim, nested selected count denial, changed digest and revocation controls. Existing direct-delegate and non-mock denial controls passed. |
| P4-04 | PASS for scoped fixture. Explicit public-only approval, current principal and route grant, finite preflight and verified hard-free quota. Existing default fake, kill switch, paid/plan denial and excluded Health policy controls passed. |
| P4-05 | PASS for named native stores. Exact quota contention, original-key recovery, unknown conservative token accounting and older PostgreSQL-copy quarantine. Full continuity remains unverified. |
| P4-06 | PARTIAL. Positive pinned SSE and negative parser/revocation controls ran. Joined streaming, Linux hang reproduction and broader physical cancellation remain open. |
| P4-07 | BLOCKED_PENDING_OWNER_APPROVAL. Additive identity review above. |
| P4-08 | PASS for the current synthetic Travel pair and named restore topology. Distinct opaque owner compatibility remains blocked. |
| P4-09 | BLOCKED. The real paired Travel reader lacks independent native MCP grant and registration. Existing native synthetic endpoint does not establish paired source acceptance. |
| P4-10 | PASS for named synthetic Health and native consent/dispatch observations. Live Assistant remains disabled. Distributed restore remains unverified. |
| P4-11 | PARTIAL. Existing signed private dispatch/MCP isolation, native and modern MCP source/wheel controls, and app inference owner/client denials ran. A single joined three-path crossed witness remains open. |
| P4-12 | PARTIAL. Native DB, source and installed MCP, core/consumer and SDK checks passed. Frozen aggregate identity and Linux process release checks remain held. |
| P4-13 | PASS for the conditional [operator runbook](../free-first-operator-runbook.md). User-side manual workflows remain available. |
| P4-14 | BLOCKED_UNVERIFIED. Claude Free and Gemini Free normal-chat checks were not run. Exact prerequisites are in the runbook. |
| P4-15 | BLOCKED_UNVERIFIED for product coverage. One synthetic Gemini API candidate. Zero accepted live routes and zero approved second exact counters. |
| P4-16 | PARTIAL. Scoped evidence and delivery target recorded. Independent acceptance, deployed privacy and cancellation are open. |

## Owner and reviewer decisions

- Approve specific additive identity successors only after reviewing the exact
  changed closure and freeze metadata. This controls GATE-01 and the source,
  consumer and adaptive release checks.
- Supply current, independent issuer, OAuth client, HTTPS, eligibility and
  hosting evidence before authorizing a named normal-chat pilot. Keep Health
  outside that pilot. A separate Travel read grant and purpose-bound reader
  are needed for paired MCP validation.
- Authorize an exact eligible developer-purpose API topology and safe data
  classification before any live API call. Actual no-charge and hard-free
  exhaustion evidence, the second exact counter and project quota model remain
  required for the original coverage target.
- Keep native MCP write support and Health live inference deferred unless
  separately scoped and accepted. Keep private ingress, erasure, revocation,
  restore, issuer/key custody, SIWC and paid release holds in force.

| Lane | E1 implementation evidence | E2 verification scope | E3 |
| --- | --- | --- | --- |
| Strict-free API | Joined authenticated app completion and separate selected SSE | Native PAS PostgreSQL for named stores. No live account, provider or billing evidence | `NO_GO` |
| Travel and Health dispatch | Current paired private synthetic source and delivery witnesses | Travel named-store restore ran. Health used native stores and fresh caller recovery | `NO_GO` |
| Native Claude and Gemini MCP | Offline wire, source and installed adapter wheel | Ordinary Free consumer chat and live issuer/hosting blocked | `NO_GO` |
| Existing ChatGPT MCP and SIWC | Existing scoped offline fences and regressions | Prior installed-product and privacy holds apply | `NO_GO` |

Independent E1 acceptance is open. This report contains local results and no
remote CI verdict. A fresh reviewer can use the single-commit
range directly after the PAS base above. A separate remediation session owns
any supported release-blocking findings.
