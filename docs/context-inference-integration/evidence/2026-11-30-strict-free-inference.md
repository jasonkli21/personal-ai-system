# Strict-free programmatic inference verification

2026-11-30 · Phase 3 implementation evidence. Independent acceptance is open and production remains `NO_GO`. Base `006a77b99cd84fac5508bf1f9defd3da6d404fe6` was verified against `origin/main` before work. The candidate is the commit containing this report. Use `git log -1 --format=%H -- docs/context-inference-integration/evidence/2026-11-30-strict-free-inference.md` to resolve it.

## Scope and decisions

The existing generation slot `gemini:generation` executes bounded completion and
streaming with exact input counting through LiteLLM 1.102.2. The private Python
composition substitutes a synthetic key and accepts an exact `httpx.MockTransport`
at the inner boundary. It rejects settings-only live selection. The trusted fixture
requires a current immutable profile, finite `synthetic_test` eligibility, exact
project quota, current owner consent and app narrowing, verified actor and
recipient, and a grant for the payload digest and public source-free use. The
operator kill switch, terms conditions, credential changes and disclosure guard
are checked before physical attempts. This uses existing registry and owner-policy
types and leaves historical records and migration schemas intact.

The wire observer checks the approved host, method, model and operation, header
credential, system instructions, contents, and generation bound. The transport
requires the pinned count/generation serialization, with no tools, cache or
redirect. A pin mismatch or late revocation prevents dispatch. The exact reported
input/output/total checks account for Gemini thought tokens. The strict-free
fixture disallows structured generation because it has no structured grant.
The adjacent gateway regression independently checks schema parity for its
existing adapter-level capability.

The selected pair owns physical accounting. Count reserves the configured input
ceiling and one request. Generation reserves the exact prepared input, bounded
output and one request. The native ledger keeps the full request debit and unknown
attempt after ambiguous send. It fences the original scope and rejects a fresh
root when the shared project quota is exhausted. The canonical decision service
owns durable route claim, authoritative release, deterministic safe reselection,
reconciliation and original-key replay. Its separate synthetic fixtures cover
those cases. Calling the selected pair from a claimed callback would double
reserve. No application or SDK route owns both proofs in one turn. Where the
existing selected pair sees a failure after a reservation, it retains the hold
conservatively, including when a second pre-send check prevents the inner call.

The implementation adds no external endpoint catalog, credential storage,
settlement path, traffic, deployment or fallback. The existing direct provider
evaluation constructors retain their distinct authorization boundary. ChatGPT,
Claude and Gemini MCP, private dispatch, Sites and SIWC use their own existing
entry points. Local inference retains its development-only hold. Phase 2C remains
deferred.

## Provider decision

Official documentation was reviewed on 2026-11-30. Free-first provider coverage
is **PARTIAL**, with one offline executable provider transport and zero accepted
live accounts. Public documentation does not establish an account's plan,
permissions, current quotas or zero-charge behavior.

| Provider and operation | Documentation and decision | Executable coverage and live state |
| --- | --- | --- |
| Gemini Developer API `gemini-3.1-flash-lite`, `v1beta` `countTokens`, `generateContent` and SSE `streamGenerateContent` | Pricing lists standard free text input and output including thought tokens. CountTokens counts input. Limits are project scoped. Terms effective March 23, 2026 limit use to adult professional/business development, restrict API-client availability in EEA/Switzerland/UK to Paid Services, and preclude sensitive, personal or confidential inputs under unpaid terms. Google describes improvement and possible human review. [Terms](https://aistudio.google.com/docs/terms) · [Pricing](https://aistudio.google.com/docs/pricing#gemini-3.1-flash-lite) · [Billing](https://ai.google.dev/gemini-api/docs/billing) · [Count](https://ai.google.dev/gemini-api/docs/tokens) · [Project limits](https://ai.google.dev/gemini-api/docs/rate-limits) · [Regions](https://ai.google.dev/gemini-api/docs/available-regions) | Executable with synthetic public input and mock wire. Live activation closed. Exact provider-side count parity and zero-charge exhaustion require authorized account validation. Consumer PAS use is outside the documented Developer API terms. |
| GroqCloud `groq:generation`, `openai/gpt-oss-20b`, `/openai/v1/chat/completions` | An organization-wide Free plan is listed, with separate Developer upgrade and account-specific request and token limits. Data controls describe routine inference without content retention and exceptions for stateful features, reliability and abuse. The reference documents generation and usage reporting. No same-model/template authoritative preflight counter was found. [API](https://console.groq.com/docs/api-reference) · [Billing](https://console.groq.com/docs/billing-faqs) · [Quota](https://console.groq.com/docs/rate-limits) · [Data controls](https://console.groq.com/docs/your-data) · [Terms](https://console.groq.com/docs/legal/services-agreement) | Existing generation-only evaluation adapter. Normal pair selection denies. Revisit with a provider-backed exact serializer/count guarantee, reasoned-output bound and verified organization and app eligibility. |
| Cloudflare Workers AI `cloudflare_workers_ai:generation`, `@cf/meta/llama-3.1-8b-instruct`, account `/ai/v1/chat/completions` | Direct Workers Free has 10,000 neurons/day, reset at 00:00 UTC. Workers Paid overflow and AI Gateway credits are separate charge paths. Standard inference has limited service retention and no training under the documented policy and applicable terms. The REST guide documents model execution. No exact preflight counter or approved model-to-neuron reservation bound was established for the installed adapter. [Pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/) · [Data](https://developers.cloudflare.com/workers-ai/platform/data-usage/) · [REST](https://developers.cloudflare.com/workers-ai/get-started/rest-api/) | Existing generation-only evaluation adapter. Normal pair selection denies. Requires exact preflight, verified neuron reservation and account/model/license evidence for the direct free topology. |

No secondary provider was added. Post-response usage and generic local estimates
cannot establish an authoritative pre-disclosure bound.

## Acceptance crosswalk

| ID | Result and evidence |
| --- | --- |
| P3-01 | Pass offline. Existing chat/continuation witnesses preserve distinct fake identity, local endpoint behavior and paid/unknown denial. |
| P3-02 | Pass offline. Selected Gemini pair uses the pinned count/completion/SSE wire and emits exact profile and ledger attribution. |
| P3-03 | Pass offline for supported text operations. System instructions and contents match across count and generation with UTF-8 payloads and bounded preparation. Existing gateway checks schema parity and deadlines. Fixture denies structured use and serializer drift before the relevant disclosure. |
| P3-04 | Pass offline. No settings-only activation. Fixture accepts only current bounded synthetic evidence and a mock transport. Invalid tier, paid-overflow facts, provenance, quota or identity deny. |
| P3-05 | Pass offline. Owner, actor, app, recipient, exact digest, scope, grant freshness, nonpublic data, source references, simulated adult/developer use, region and operator conditions are checked before count. |
| P3-06 | Pass offline. Revocation after count or before physical reservation prevents generation. Revocation after a streamed delta withholds further output and keeps unresolved accounting. |
| P3-07 | Pass offline for supported text operations. Exact wire usage includes thought tokens. Missing usage, transport ambiguity or overflow rejects and retains unknown accounting. |
| P3-08 | Pass offline and native. Two separately accounted operations use shared project quota. The disposable database suites verify atomic contention and unknown retention. |
| P3-09 | Pass in separate synthetic and native witnesses. Quota stops the fixture without a replacement send. Canonical routing independently tests deterministic choice and linked safe reselection at the original root. |
| P3-10 | Pass with split lifecycle evidence. Selected-wire ambiguity retains the hold and the original accounting request fence. Canonical routing independently verifies claim, crash recovery, original-key status/replay and authoritative unclaimed release. An end-to-end app turn combining the two remains open. |
| P3-11 | Pass offline. Fixed pinned origin and operation guards, body binding, mock-only inner transport, replacement-handler and retry regressions, and Linux and Python fences cover the tested paths. |
| P3-12 | Pass for the feasibility decision. Groq and Workers AI stay outside the exact factory catalog. A second executable strict-free provider remains blocked. |
| P3-13 | Pass with disposable PostgreSQL and pgvector. Native quota, contention, release and unknown/replay were exercised. Monetary settings and production data were outside the run. |
| P3-14 | Partial. Focused application, source disclosure and dispatch regressions ran. Three outbound MCP failures reproduced on the clean baseline. Native account and installed-client acceptance remain open. |
| P3-15 | Partial. Naming, lint, type and release-profile checks pass. Intentional source edits create a new runtime identity; frozen evaluation/consumer gates require separate review. Verification below distinguishes synthetic, native accounting and release evidence. |

## Verification record

Backend used the repository's locked Python 3.12.14 environment and LiteLLM
1.102.2. Base tests ran on a separate clean worktree. Fenced candidate tests
used a fresh Linux network namespace, native IPv4/IPv6/Unix `connect` denial
probes and the repository's Python audit runner. The Mac-specific Make target
refused Linux. The separate private-dispatch run enabled only loopback for
its synthetic receiver. PostgreSQL intentionally used disposable loopback.
No provider request or billing change was made.

| Command or suite | Result |
| --- | --- |
| Baseline offline runner on inference execution, LiteLLM gateway, endpoint registry, quota-aware routing, lifecycle, usage, matrix, isolated routing and external execution contracts | Exit 0, 320 passed, zero blocked network attempts. The initial default workspace sandbox stalled baseline asyncio execution. The clean-worktree rerun used the offline audit fence with working asyncio. |
| Linux-fenced focused inference, routing, application and dispatch run | 594 passed, 22 failed, 8 deselected. All failures were private-dispatch fixture storage under the managed `/tmp` hierarchy. In a protected directory the receiver requires loopback sockets, which the Python audit runner denies. Reproduced the socket failure on base. The corrected loopback-only private-dispatch, private-plan and external consumer regression passed 33 with 8 SDK-version-dependent skips. |
| Linux-fenced final execution file and fake/local/continuation rerun | Exit 0, 67 passed in the execution file, 120 in the final execution/source-consent run, and 160 in the earlier execution/fake/local/continuation run. Zero blocked network events. |
| Native disposable `test_provider_usage_accounting.py`, `test_routing_decisions.py`, `test_inference_monetary_accounting.py`, `test_strict_zero_gate.py` | Exit 0, 57 passed on PostgreSQL 17.8 and pgvector image `pgvector/pgvector:0.8.1-pg17` digest `sha256:3e8b3adfd27b5707128f60956f62a793c3c9326ea8cfaf0eab7adccb5d700b21`. The pre-existing cases passed 56/56. The final expanded native wire test passed separately and covers the fresh-root hard quota and original-request hold. |
| `make backend-lint backend-typecheck backend-maintained-lint naming-policy-check release-profile-check`, `git diff --check` | Exit 0. Type target passed its four configured files. Naming script and five unit cases passed. Release profile and artifact unit suites passed 10 and 15. |
| `make source-contract-check` | Baseline passed with planning v44 and offline benchmark manifest generation 18. Candidate changes bound runtime bytes. The frozen identities were retained. |
| `make consumer-contract-check` and `consumer_contract_check.py --check` | Wheels built and dependency inventory passed. Aggregate exited 2 at the planning portable source-identity check. The same base planning probe and the standalone consumer contract schema check passed. |
| Standalone rebuilt installed consumer artifacts | Exit 0. Installed backend suites passed 169, reference and original-key suites passed 190 and 56, and the signed loopback consumer suite passed 192 with one skip. Install/uninstall probes passed. The independent private-plan contract cases still require the named SDK versions. |
| `make hermetic-capability-check` and remaining targets separately | Aggregate exited 2 at `adaptive_conformance_source_changed`; baseline conformance and 75 tests passed. The preceding fenced test suites passed 16, 123, 57, 77 and 75 cases. Independently, synthetic reasoning, memory episode, consolidation, navigation, research, governance and workflow/mutations passed 3, 93, 107, 57, 113, 105 and 70 cases respectively. Zero blocked Python network attempts in the successful runs. |
| `make provider-isolation-check` and supplemental namespace | Make exited 2 with its Linux unsupported diagnostic. The supplemental namespace and seccomp native connection probe denied IPv4, IPv6 and Unix connections. The Python audit fence reported zero blocked attempts in successful focused runs. |
| `make mcp-context-check` in a separate Python 3.12 environment using the optional SDK lock | Source and installed adapter wheel each yielded 211 passed and 3 failed with zero blocked network attempts. Clean base reproduced the same 3 failures. Claude and Gemini `test_native_preview` reference a missing SDK `InitializedNotificationParams`. Gemini `test_scripted_issuer_contract` gets 401 where it expects 400. |
| `make mcp-adapter-check` with appropriately owned temporary storage | Exit 0, 44 passed, zero blocked network attempts. The namespace run with unsuitable path ownership reproduced 11 custody failures on both base and candidate. |

## Review handoff

Review the single commit above against its parent. Follow the exact physical
attempt sequence, confirm no application entry point can inject the fixture, and
inspect source-bound verification and prior MCP failures independently. Live
account acceptance, installed client interoperability, source-identity promotion,
Health hosted enrollment, private dispatch E2, native MCP E1 and E2, local SIWC
`BLOCKED_UNVERIFIED`, managed SIWC `BLOCKED_PENDING_APPROVAL` and production E3
`NO_GO` remain open. The [preflight runbook](../strict-free-inference.md) lists
the account, topology and zero-charge evidence needed before external acceptance.
