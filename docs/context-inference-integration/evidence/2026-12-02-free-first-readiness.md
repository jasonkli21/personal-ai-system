# Free-first pilot readiness · 2026-12-02 UTC

Pilot entry is held. This review covers synthetic engineering evidence and
public provider documentation. Independent acceptance is pending, owner pilot
decisions are unrecorded, all live execution is `NOT_RUN`, and production is
`NO_GO`. GATE-01 covered the Phase 7 source freeze and preregistration.
GATE-02 remains open. The [consolidated report](2026-12-02-consolidated-acceptance.md)
qualifies its historical counts because original independent receipts were
unavailable.

## Baseline and corrections

| Repository | Verified remote main |
| --- | --- |
| PAS | `996da46203f30a732be74a0339e031cbc803d08d`, tree `a98fa41a85c74c9c4f1951d7acaab0182455b9c2` |
| Travel | `3090bf25696dc44b7b6e90642acbe30b2d638d46`, read-only |
| Health | `29f909311d4e2c62489dc279148e2a68e9bc88b5`, read-only |

The clean PAS checkout fast-forwarded from `37dd7062`. Remote heads matched
all three planning anchors. The [Quality run at 996da462](https://github.com/jasonkli21/personal-ai-system/actions/runs/46867217382)
failed Ruff in the two backend jobs at the crossed-authority test's
undefined local verifier. The native installed consumers job was cancelled.
The [preceding Quality run](https://github.com/jasonkli21/personal-ai-system/actions/runs/46825806090)
succeeded at `37dd7062`. The [earlier installed benchmark](https://github.com/jasonkli21/personal-ai-system/actions/runs/46808629127)
timed out and later passed on the same SHA. The worker-stage cause remains unresolved.

The shared fixture installs its verifier before the test body. Capture it
before building the private fixture. Assert that the synthetic verified
claims actually reach the receiving policy. The private bearer is checked
against its issuing audience, then the receiving edge checks the unchanged
claims. MCP access tokens and PAS ID tokens also have distinct token types
and trust roots. The wrong-digest test distinguishes an unclaimed, rejected
generation reservation from a physical generation attempt. Count can settle
successfully before that reservation. The rejection must settle generation
quota at zero and replay must send nothing. The critical tests use an
independent loopback process to observe the Gemini paths and request-byte
digests after the injected transport boundary.

The runtime and public contract retain planning v45, offline generation 19,
longitudinal v11, adaptive v5, consumer 1.2.0 and SDK 0.2.0 with legacy 0.1.0
compatibility. The consumer OpenAPI SHA-256 is
`68dbb68e5b59cabb3fde1a382edd9c7f36a194d9fd9e113458d6d67ad7ac7e28`.

## Native issuer and paired Travel dependencies

Existing default-off Claude and Gemini resources and the ChatGPT legacy and
citation profiles already expose the bounded test seams. The factory rejects
environments other than `test`. A separate reviewed pilot entrypoint and
admission policy are needed before deployment. The composition needs an
approved issuer, validated discovery and credential custody, exact
client/redirect/resource registration, current revocation and a durable
issuer/subject-to-owner and connection/grant mapping. The issuer/client owns
authorization code, S256 PKCE, state and redirect validation. The PAS resource
owns access-token type, issuer, resource, client, scope, current connection,
authorized reader and a final currentness check before publication. A wrapper
around the synthetic signer or an unscoped token verifier would leave those
dependencies unresolved. The [runbook](../free-first-operator-runbook.md)
has the admission, ordinary-chat and teardown steps. Claude is first, Gemini
second subject to actual Free account eligibility, and ChatGPT is conditional.
Sites and SIWC have separate release holds.

Travel's `read_personal_ai_context` validates the selected trip with
`TripService.get` for its authenticated app owner, then projects bounded
fields. Its private app-plan reverse hop binds dispatch preview and recovery.
To open the paired native lane, Travel must independently bind a current
grant to an opaque Travel owner, trip and ACL revision, exact host/client and
resource recipient, `answer-context` purpose, projection fields, expiry and
revocation. Travel should use its existing canonical trip ACL and source
revision to check before read and expose a bounded currentness check before
PAS publishes. PAS maps verified issuer/subject to the exact connection and
supplies the narrowed grant and selector through `AuthorizedSourceReader`.
Use an additive Travel grant migration only if the owning datastore cannot
represent and revoke the distinct binding. Require two owners, one allowed
and one ungranted record, host and stale-selector controls, mid-read
revocation/ACL/revision changes, observer counts, and zero inference sends.
P4-09 stays blocked. The pinned [Travel procedure](https://github.com/jasonkli21/travel-app/blob/3090bf25696dc44b7b6e90642acbe30b2d638d46/backend/verification/step4_travel/VERIFY.md)
and [Health procedure](https://github.com/jasonkli21/health-app/blob/29f909311d4e2c62489dc279148e2a68e9bc88b5/verification-step4/README.md)
cover other application-plan compositions. Health remains out of outbound
disclosure.

## Hosted feasibility

Public documentation rechecked December 2, 2026 UTC. Models below are
investigation references. Account rights, age/region eligibility, terms
acceptance, retention settings, exact endpoint/revision, token ceilings and
actual quotas still require an approved account and an independent verdict.
No endpoint was called.

| Follow-up order | Candidate and documented financial boundary | Context/token and quota boundary | Data and admission gap |
| --- | --- | --- | --- |
| 1 | Groq `llama-3.1-8b-instant`, `/openai/v1/chat/completions`. Free tier has organization limits. A payment method enables an immediate Developer upgrade. | Request and model token limits apply across organization callers. Require current limits and reset/429 observations. No reviewed same-serializer preflight count or exact model/template identity. | Standard inference defaults to no content retention with limited reliability/abuse exceptions. Metadata is retained. Verify opt-out, product rights and a provider-enforced zero-charge credential across tier changes. [Models](https://console.groq.com/docs/models), [API](https://console.groq.com/docs/api-reference), [billing](https://console.groq.com/docs/billing-faqs), [limits](https://console.groq.com/docs/rate-limits), [data](https://console.groq.com/docs/your-data), [terms](https://console.groq.com/docs/legal/services-agreement) |
| 2 | Workers AI `@cf/meta/llama-3.1-8b-instruct-fp8-fast`, direct account `/client/v4/accounts/{account_id}/ai/run/{model}`. The November 18 pricing page describes 10,000 neurons/day on Free, reset at 00:00 UTC. Paid tier allows overage. | Published per-model factors are 4,119 input and 34,868 output neurons per million tokens. Require enforced model/output/tokenizer bounds, billing rounding, shared quota and fail-closed entitlement across upgrades. | Stateless input/output retention is limited to completing the request with documented exceptions. Operational metadata can persist. Validate model license and account eligibility. Exclude Gateway, stateful features and credits. [API](https://developers.cloudflare.com/api/resources/ai/methods/run/), [pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/), [data and terms](https://developers.cloudflare.com/workers-ai/platform/data-usage/) |
| 3 | OpenRouter `nvidia/nemotron-3.5-lightning:free`, `/api/v1/chat/completions`. Named zero-price variant. Fixed upstream allowlist, disabled fallbacks and price constraints merit review. | Free request ceilings and upstream capacity vary. Need an exact approved upstream, wire normalization contract, tokenizer and current shared limits. The gateway can transform input on behalf of the upstream. | The named free endpoint discloses logging for security and product improvement. Verify upstream licensing, privacy and exact zero-price admission including ancillary charges and route substitution. Exclude BYOK, credits and auto-routing. [Model](https://openrouter.ai/nvidia/nemotron-3.5-lightning:free), [endpoint notice](https://openrouter.ai/blog/insights/nemotron-3-5-lightning/), [limits](https://openrouter.ai/docs/api/reference/limits), [provider selection](https://openrouter.ai/docs/guides/routing/provider-selection), [privacy](https://openrouter.ai/docs/guides/features/privacy), [terms](https://openrouter.ai/terms) |
| Excluded | Cerebras Shared Inference `/v1/chat/completions`. Current Free Trial requires verified payment and provides $5 expiring in 30 days. Public docs explicitly exclude a recurring free allowance. | Organization/model request and token buckets include total and uncached tokens with continuous replenishment. Server admission uses an estimate before reconciliation. | Trial, paid plan and any corresponding retention and regional rights are outside this pilot envelope. No counter or zero-charge proof accepted. [Rate limits and tiers](https://inference-docs.cerebras.ai/support/rate-limits), [policy index](https://www.cerebras.ai/policies) |
| Separate eligible business use only | Gemini Developer API. The terms effective March 23, 2026 restrict use to professional/business purposes and impose Paid Services requirements for making clients available in the EEA, Switzerland and UK. | Same-model counting is documented. The synthetic joined fixture exercises exact count/preparation/attempt linkage. Live account limits and the hard-free tier-change invariant still need proof. | Unpaid inputs must be public and nonconfidential for this scenario. Google documents use of submitted content to improve products and human review of some inputs. Personal consumer PAS is closed. [Terms](https://ai.google.dev/gemini-api/terms), [counting](https://ai.google.dev/gemini-api/docs/tokens), [pricing](https://ai.google.dev/gemini-api/docs/pricing) |

Decision `NO_GO` for all hosted candidates under current exact semantics.
Keep the external kill switch and ordinary selection gates closed. The
existing joined Gemini fixture remains source-free, buffered and synthetic.

### ADR proposal for a future conservative admission policy

**Proposed for separate review.** Keep exact counting as the admission rule.
A scoped alternative would reserve an explicitly named upper bound only for
one pinned text-only endpoint after the provider proves a bound on
normalization, framing and model-side tokenization. A byte-based derivation
would require proof that a versioned normalizer emits at most
`k × serialized_utf8_bytes + c` bytes and the pinned tokenizer consumes at
most one token per normalized byte, plus documented maximum framing and
special-token overhead. Reserve that ceiling plus enforced output and hidden
reasoning limits. For compute billing require the provider's full unit
formula including rounding, fixed fees and all hidden units. No candidate
published sufficient evidence for these premises.

Conserve quota with atomic per-key and shared-bucket holds. Reject at drift,
content or capacity denial, and keep the full hold for unknown outcomes.
Concurrent caller usage requires provider-side admission. Provider-side
hard zero-price/no-overflow admission must also hold across tier changes.
A conservative maximum reduces useful context and can reject small real
requests near quota. Test normalization expansion, malformed Unicode,
framing and version drift, hidden tokens, model fallback, changed tier,
cross-account quotas, concurrent last-unit claims, 429 and ambiguous
recovery before considering a versioned policy change. PAS needs separate
owner and independent approval to implement or activate such a policy.

## Reproduction and observed boundaries

The locked local verifier ran on Linux x86_64, CPython 3.12.14, pytest 8.4.2,
LiteLLM 1.102.2 and MCP 2.3.0. Backend lock SHA-256 is
`7bc115a1e68002f0ce490450de5eb75daac1fba9271b32251ba6ff8229c6dc67`.
The hash-locked MCP overlay has SHA-256
`d443c5faa8885c3a485c0d3007dcc7204dccdb3dc81de87b6d6121d527402e2c`.
The initial Linux overlay resolution requested an unpinned transitive requirement.
Installing the explicit lock entries with hashes and `--no-deps`, followed
by `uv pip check`, verified the combined environment. The installed outbound
MCP wheel's SHA-256 is
`513b672bdd2fa17a17128099874d45a779584f3b7d4a66f55d394a95dc71ab26`.
Isolated `python -I` resolved adapter modules from the overlay's
`site-packages`.

The disposable PostgreSQL 17.12/pgvector 0.8.7 container used the workflow's
image `pgvector/pgvector:0.8.7-pg17` with digest
`sha256:b513c48566e4777cd3370451400000c78eda6a08131d68f4c31d4a76f27bd8fd`.
The engine listened only on a private local Unix socket with Docker networking
disabled. Fresh database fixtures ran 37 migrations through 037. Readback of
the sorted migration version/checksum ledger hashed to
`11a61117173daa268367746ef2bf867789ce789a4ad5e1300a52fcf1664d5345`. Linux
`unshare -Urn` isolated the test processes with only loopback up and no
default route. A numeric external sentinel returned `ENETUNREACH`, and the
process test's AF_PACKET observer saw its own loopback control and TLS records.

| Check | Observed result |
| --- | --- |
| Static, capability router and seals | `make context-map context-check check source-contract-check reasoning-adaptive-conformance` passed, including 75 adaptive conformance tests and source integrity checks. |
| Crossed authority | Both explicit checks passed in source and installed adapter compositions. Four Google fixture claims reached receiving policy. Denied crossings produced zero source reads or provider attempts, private receiver sends or dispatch progression. The matching controls produced one private dispatch, one MCP read and count plus generation at the independent Gemini fixture peer. |
| Wrong prepared digest | Independent receiver observed one count request and zero generation requests. Native ledger recorded a claimed successful count (128 reserved, 35 input) and a rejected unclaimed generation reservation (135 reserved). Both generation quota units settled at zero. Original-key replay added zero sends and no ledger rows, and returned no successful terminal. |
| Native persistence aggregate | 74 passed on the corrected diagnostic rerun, with zero forbidden Python network attempts. The final test bytes were exercised again by the three focused mismatch nodes, which all passed and emitted the detailed counters. |
| Independent peers | Separate loopback processes saw private dispatch HTTP and relayed synthetic Gemini path and byte digests. The relay exercised the selected transport boundary. Provider TLS, billing behavior and native hosted entitlement require separate evidence. |
| Separate process delivery | 21 tests passed in the dedicated loopback-only Linux namespace, with zero forbidden Python network attempts. Includes ciphertext observation and release/confirmation/recovery controls. |
| Outbound adapter | 214 passed from source and 214 from the installed wheel. Includes all ordered host swaps, current/bounded reads, late suppression, modern SDK, URL-free legacy and the separate citation resource. |
| Inference/local accounting | Focused offline tests passed, 101 cases. The 12-case task evaluation passed scripted coverage and safety canaries with `offline_fake`. Model quality remains unmeasured. |
| Hermetic capabilities | Aggregate passed normally and under the Quality CPU load loop. |
| Installed consumers and release | `make release-check` passed on Linux including release profile, SDK, consumer contract and legacy installed smoke. Hosted macOS native fence and complete Quality remain separate evidence. |

First native run collected 74 tests with 73 passes and one failure. Its
wrong-digest assertion expected no generation row. Native readback showed a
rejected unclaimed reservation. A subsequent readback attempt used the wrong
SQL join and was corrected to follow attempt ID then invocation ID. The first
combined test passed its negative controls but failed its positive inference
control. The existing HTTP capture fixture supplied `None` as a headers
argument when the new relay omitted it. Explicit empty headers fixed the test
interaction. A short out-of-repository temp directory resolved a separate
protected-store path failure. The passing critical runs kept runtime sources,
timeouts and ledger semantics intact. JUnit properties retain only recorded
counts, operations, usage and synthetic wire digests.

To reproduce the native checks, use the [Quality lock and install
steps](../../../.github/workflows/quality.yml) and the dedicated no-egress
topology above. Set `PERSISTENCE_TEST_POSTGRES_DSN` to the disposable
loopback/local host URL, with its Unix socket in the `host` query parameter
where applicable. Use a short temporary root outside any checkout and set
`LITELLM_LOCAL_MODEL_COST_MAP=True`. From the root in the isolated namespace:

```sh
PYTHONPATH=backend:backend/src:backend/tests:adapters/mcp_context/tests:adapters/mcp_context/src \
  "$overlay_python" backend/scripts/signed_http_checks.py -v -ra \
  -o junit_family=legacy --junitxml="$receipt_dir/crossed-authority.xml" \
  backend/tests/check_dispatch_mcp_boundary.py
# Remove adapters/mcp_context/src from PYTHONPATH for the installed repetition.

(
  cd backend
  .venv/bin/python scripts/signed_http_checks.py -v -ra -m persistence_integration \
    -o junit_family=legacy --junitxml="$receipt_dir/native-accounting.xml" \
    tests/persistence/test_routed_gemini_postgres.py \
    tests/persistence/test_inference_monetary_accounting.py \
    tests/persistence/test_provider_usage_accounting.py \
    tests/persistence/test_routing_decisions.py \
    tests/persistence/test_application_plan_postgres.py \
    tests/persistence/test_shared_application_service_postgres.py
)

PRIVATE_PROCESS_DELIVERY_TEST=1 PYTHONPATH=backend:backend/src \
  backend/.venv/bin/python backend/scripts/signed_http_checks.py -v -ra \
  backend/tests/test_application_plan_process_delivery.py
```

## Acceptance matrix and next use

Each row has independent acceptance pending and no owner pilot approval.
Live execution is `NOT_RUN`; release remains `NO_GO`.

| Row | Engineering disposition | Remaining gate |
| --- | --- | --- |
| A01 | `PASS_SCOPED` for remote pins, source seals and public schema. | Final exact-SHA Quality verdict lives in GitHub Actions. |
| A02–A03 | `PASS_SCOPED` for current native-store and receiver regressions. | Independently inspect the sanitized receipts and reproduce the critical rows. |
| A04 | `BLOCKED_PENDING_APPROVAL` for activation. | Independent revision-specific verdict, then exact per-lane owner authorization. |
| M01 | `PASS_SCOPED` for public eligibility documentation. | Verify each approved account's actual connector availability, region, consent and retention. |
| M02 | `BLOCKED_UNVERIFIED`. | Select and review the issuer, dedicated pilot entrypoint, TLS ingress, current identity mapping and end-to-end OAuth tests. |
| M03 | `PASS_SCOPED` for source and installed adapter fixtures. | Actual issuer and ordinary-chat evidence remain open. |
| M04 | `BLOCKED_UNVERIFIED` for paired Travel. | Travel must implement its independent host-specific grant. Separate downstream app-plan runners were not repeated. |
| M05–M07 | `NOT_RUN` for Claude, Gemini and conditional ChatGPT chat pilots. | M02, independent verdict and per-account decisions. Health stays disabled. |
| L01–L03 | `PASS_SCOPED` for offline profile/accounting fixtures. Real-model run and measurements are `NOT_RUN`. | Approved resources, an existing reviewed llama.cpp build and GGUF, model-host fencing and ledger-backed run. |
| F01–F02 | `PASS_SCOPED` for public research. Exact-counter evidence absent for the recurring-free candidates. | Vendor counter/serializer proof or separate review of a proved conservative policy. |
| F03 | `NO_GO` for hosted selection. | An eligible candidate must independently satisfy price, context and quota admission together. |
| F04 | `PASS_SCOPED` for existing synthetic Gemini accounting using native PostgreSQL. Conditional implementation of a new candidate is held. | An eligible candidate is required for candidate-specific verification. |
| F05 | `NOT_RUN`. | Approved account, source-free fixture and provider-side hard-zero-charge evidence. |
| O01 | `PASS_SCOPED` for the operator handoff. | Complete the [decision record](../free-first-operator-runbook.md#decision-record) for one exact lane before each pilot. |
| O02 | Local check results and exact commands above. | Verify the full Quality verdict for the final published SHA. |
| O03 | `NO_GO` for pilot entry and production. | Engineering evidence, independent acceptance, owner approval, live execution and release are distinct decisions. |

Phase 10 can reuse the tested canonical policy, existing synthetic MCP
projections, native ledger and original-key recovery controls, and manual
fallback. Actual Travel context needs M04 and a separately accepted reader.
Local or host MCP use leaves the two-hosted-free-API target open. Joined SIWC,
true upstream SSE, all-store restore and physical cancellation of already
running legacy reads retain their own acceptance boundaries. Obtain the
independent Sol High review, then Luna High remediation where needed, and
repeat affected checks before any live pilot decision.
