# Current implementation state

Updated 2026-12-03. This page is the living implementation and release boundary. Code, executable contracts, migrations, and tests control behavior; dated reports preserve the evidence collected at their revisions. Local synthetic checks do not establish provider, cloud, deployment, or production behavior.

Release preflight selects SDK 0.2.0 for Consumer v1.2.0, with separate legacy
0.1.0 evidence. V2 scorecards bind the canonical manifest, SDK, consumer contract
and validated receipt bytes. The offline development candidate includes a
synthetic installed `ApplicationPlan` witness. Operator trust, native installed
identity and local utility, exact host/account admission, and deployed recovery
remain open. Both preflights remain blocked, release is `NO_GO`, and independent
acceptance is `PENDING`. Manual editing stays available. [Readiness packet](context-inference-integration/evidence/2026-12-03-release-readiness.md)
· [Scorecard remediation](context-inference-integration/evidence/2026-12-03-release-scorecard-remediation-followup.md)

The shared dispatch review is complete for the isolated Travel and Health test compositions. Scoped E1 results, named native stores, final R7 checks and remaining release holds are in the [five-step reconciliation](context-inference-integration/evidence/2026-11-24-dispatch-reconciliation.md).

Private fixture offers now use exact owner/app narrowing, current quota or
included-plan evidence, and the existing deterministic ranking and confirmation
paths. The joined buffered Gemini and user-local SIWC witnesses exercise
selected execution and original-key recovery. Live provider coverage remains
partial and independent release acceptance remains open. See the
[capability and context evidence](context-inference-integration/evidence/2026-12-01-inference-capabilities.md).

The [free-first pilot readiness review](context-inference-integration/evidence/2026-12-02-free-first-readiness.md)
rechecks synthetic admission evidence and current provider choices. The
Claude and Gemini native preview candidates still require independently
accepted issuer-backed compositions and verified account eligibility.
Travel has a separate synthetic `answer-context` grant and a private planning demo. The hardware-backed
local run remains `NOT_RUN`, hosted strict-free selection is `NO_GO`, and
all live pilots remain closed. Use the
[operator runbook](context-inference-integration/free-first-operator-runbook.md)
for per-lane approvals and teardown.

The SIWC independent-review follow-up binds joined reservations to the
exact routing root and original key at both signer and receiver, withholds
offers on newer protected account-limit observations, and binds typed effort
status to the prepared offer. The signed local bridge suite was repeated in a
loopback-only namespace. Targeted independent review and joined native SIWC
verification remain open. See the December 1 review remediation in the
[integration evidence](context-inference-integration/evidence/).

See the [synthetic Travel integration demo](context-inference-integration/application-integration-demo.md) for the native reads, browser preview and original-key recovery. The [dated acceptance matrix](context-inference-integration/evidence/2026-12-02-application-integration.md) records the exact tested scope and release holds. The [MCP follow-up](context-inference-integration/evidence/2026-12-02-mcp-grant-restore.md) covers the three wires, timeout and named grant-store restore.

The [matched reasoning strategy comparison](reasoning-engine/evidence/2026-12-03-strategy-comparison.md)
keeps direct as the default and confirms shadow parity in the scripted
workflow. The isolated early-exit candidate improved aggregate scripted
completion against fixed PAS and regressed on decomposition-favorable cases.
The remediation implements a versioned rescorable-witness schema, full-grid
receipt validation, and evaluator-byte provenance while preserving the
original v1 protocol and receipts. Fresh v2 source/wheel/sdist receipts have
not been generated, so independent experiment acceptance remains open.
Adaptive promotion remains closed. Real-model utility and independent holdout
custody also remain open. See the
[remediation report](reasoning-engine/evidence/2026-12-03-strategy-comparison-remediation.md).

## Product and safety boundary

PAS is a reusable AI platform with optional reference applications. Routes and user interfaces remain thin; domain modules own authoritative application records and rules. Shared services own context assembly, provider-neutral inference, routing, evidence, memory, and evaluation contracts.

The fixed `local` owner is only a local/test identity. Deployed requests require verified Google user or service identity and private API invocation. Do not use local code or synthetic IAM to establish readiness for personal data. Credentials remain in untracked environment files or Secret Manager.

Provider SDKs stay behind the LLM and adapter boundaries. Every model turn uses the shared token-budgeted context assembler. Summaries remain lossy, branch-scoped working context. Durable user memory stays separate from time-sensitive external evidence, with source, observation time, freshness, and permission dependencies retained.

## Capability status

| Capability | Current behavior | Acceptance boundary |
| --- | --- | --- |
| Chat and context | Shared branch-aware context assembly, authorization, budgeting, and edit/retry behavior are implemented. | Local tests do not establish deployed identity, live model quality, or cross-device behavior. |
| Inference and routing | Provider-neutral execution and quota-aware routing enforce explicit profiles, disclosure checks, and bounded dispatch. An isolated source-free composition exercises owner policy CAS, exact routing preferences, and PostgreSQL monetary holds through the canonical lifecycle. Production composition does not install a paid charge-receipt authority, so paid settlement remains closed. | The strict-free remediation carries the committed preparation and digest-derived successful count identity into the final fixture send check. The joined buffered PostgreSQL witness and committed-preparation mismatch cases pass. GATE-02 remains open for independent acceptance. The GATE-01 source-freeze approval was scoped to the additive integrity repair. External owner approvals, joined streaming, and independently accepted live MCP clients remain open. See the [current verification record](context-inference-integration/evidence/2026-12-01-subscription-entitlements.md), [prior integration evidence](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-30-free-first-integration.md), and [operator runbook](context-inference-integration/free-first-operator-runbook.md). Live Gemini activation is closed, and Groq and Workers AI lack approved exact counters. Provider coverage is partial. Native quota/recovery evidence and independent acceptance are tracked separately. [Strict-free verification](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-30-strict-free-inference.md) and [accounting remediation](context-inference-integration/evidence/2026-11-30-strict-free-accounting-remediation.md). See the [configurable routing verification](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-18-configurable-inference-routing.md). |
| Optional subscriptions | Host-native MCP, local included ChatGPT allowance, and billed developer API credits have separate authority. The local SIWC fixture requires owner confirmation before dispatch, binds bounded completion to a signed protected terminal receipt, and recovers original-key status through a fresh authorized pairing. | OpenAI, Anthropic and Google developer credit eligibility is synthetic. Billed execution and live SIWC remain blocked. External owner approvals and GATE-02 native SIWC and independent acceptance remain open. [Subscription review remediation](context-inference-integration/evidence/2026-12-01-subscription-review-remediation.md) · [Subscription integration](context-inference-integration/subscription-integration.md) |
| Research and retrieval | Bounded source reads retain provenance, freshness, and rights; iterative workflows are gated. | Synthetic sources and fake providers do not establish external-source rights or live utility. |
| Memory | Durable memory contracts retain provenance and lifecycle boundaries. Experimental knowledge, controls, and optimization remain separately gated. | Synthetic evaluation does not establish native resource behavior, physical deletion, restore safety, or model-mediated utility. |
| Application context | A backend test composition exercises two synthetic application sources, shared context assembly, and an owner-confirmed in-process snapshot. | Private implementation was maintainer-authorized; independent Stage 0 entry and final review remain blocked. Mixed-provider aggregate source budgeting is unverified. Live identity, live sources, and external delivery remain open. See the [verification](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-17-synthetic-application-context.md) and [review remediation](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-18-synthetic-application-context-review-remediation.md). |
| Shared application service | A default-off ASGI fixture runs the consumer contract with separate Travel and Fitness client bindings and a third contribution. It rechecks runtime and inference-recipient grants at preparation, dispatch and replay. The installed SDK and provider transport are synthetic witnesses to the same continuation lifecycle. | The implementation awaits independent review. The disposable PostgreSQL check covers identity, routing, attempt and quota fences. Native conversation and source restore, hosted identity, private ingress and live source/provider rights remain open. See the [integration guide](context-inference-integration/shared-application-service.md) and [verification](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-18-shared-application-service.md). |
| Outbound protected context MCP | One optional test-only ASGI core serves read-only `search` and `fetch` against one authorized synthetic installation per invocation. Separate ChatGPT, Claude and Gemini profiles bind exact audiences, OAuth clients and recipient grants. ChatGPT retains its URL-free default and separate citation resource. Claude and Gemini have offline native-wire preview candidates using revision `2025-11-25`. [Native preview](context-inference-integration/native-context-preview.md) [Host isolation verification](context-inference-integration/evidence/2026-11-29-outbound-context-host-isolation.md) | Independent E1 acceptance remains open. Physical cancellation of a running legacy read remains blocked. Native E2 is `NOT RUN`, installed-client E2 is `BLOCKED_UNVERIFIED`, and production E3 is `NO_GO`. Free-account eligibility is unverified. [Adapter](../adapters/mcp_context/README.md) · [Baseline independent verification](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-23-context-mcp-independent-verification.md) |
| ChatGPT Sites | An owner-private Sites Worker serves read-only search and fetch over one fabricated itinerary. PAS is disconnected and staging mode disables reads. | Authenticated staging remains unverified. Real Travel and all Health data are outside this integration. [Worker contract](../integrations/chatgpt_sites/README.md) |
| Local ChatGPT inference | A test-only composition exercises one source-free foreground PAS chat turn, pinned to one local installation, with injected OAuth and Responses I/O. Rooted offers recheck the selected-account model catalog; joined SIWC reservations require their persisted root and original key at signing and receiver admission. Current protected account-limit evidence blocks stale offers at status and send-start, and effort status is bound to the prepared offer. SIWC `/complete` cannot turn client-supplied text or usage into provider-attributed success. | Fresh targeted independent E1 acceptance and native PostgreSQL verification remain open before activation. Local live execution is `BLOCKED_UNVERIFIED`. Managed use is `BLOCKED_PENDING_APPROVAL`. Current revocation authority exists only as an injected synthetic boundary; a live PAS-to-host revocation path, provider eligibility and zero-credit enforcement remain open. The additive source identities bind the reviewed runtime. Independent source acceptance remains separate. See the [local bridge](../backend/src/personal_ai/local_bridge/README.md), [verification](context-inference-integration/evidence/2026-11-18-synthetic-local-chatgpt-inference.md), and the December 1 review remediation report linked above. The [source-free runtime witness](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-21-source-free-runtime.md) adds a durable pre-send fence for the confirmed foreground fixture and awaits independent offline review. A separate offline fixture now coordinates PAS revocation and runtime fence persistence with one shared lock and preconfigured mutual TLS. The fixture is opt-in for tests and awaits independent acceptance. See the [private runtime verification](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-21-coordinated-private-runtime.md). |
| User-owned application inference | The isolated synthetic host serves explicit versioned preview and continue routes through the shared assembler and guarded application runtime. SDK 0.2.0 adds an opt-in typed client. Ordinary conversation operations retain original-key status and source-checked replay. | The maintainer waived the independent entry re-review for implementation. Independent E1 and native E2 acceptance remain unverified. Hosted inference remains **NO_GO**. See the [private profile](platform-independence/private-application-inference-v1.md) and [verification](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-21-private-application-inference.md). |
| Bound-source dispatch and recovery | An explicitly enrolled test host can prepare exact fake-provider bytes, consume one guarded confirmation and recover a verified terminal through a separate private media type. | The pinned PAS, Travel and Health synthetic paired matrices were repeated with separate stores. The PAS canonical journal is synthetic SQLite. Independent review, distributed continuity and deployed provider activation remain open. See the [synthetic dispatch profile](platform-independence/private-source-dispatch-v1.md). |
| Reasoning | Direct response is the default. Bounded synthetic strategies and preview flows remain opt-in; adaptive selection is not promoted. | Independent review, trusted source permissions at physical send, hosted model evidence, and restore acceptance remain open. |
| Persistence and recovery | Local Postgres/pgvector and DynamoDB Local paths support development and focused native checks. | Neon, AWS IAM, account recovery, distributed restore, backups, and physical erasure have not been established by local fakes. |
| SDK and consumers | Capability-oriented packages and HTTP contracts support independent local consumers. | Installed checks cover only the consumer profiles that actually ran; external identity and hosted acceptance remain open. |

Experimental capabilities remain off until their owning acceptance evidence is complete. No cloud deployment or paid/live provider call is implied by this status.

## Current-source verification repair

Planning lock v45, offline information-handling generation 19, longitudinal lock v11, and adaptive conformance v5 bind the reviewed source through additive identities. The portable source check passed on the clean source seal. Strict historical replay, installed native validation, complete hosted Quality, and independent acceptance have separate evidence. Earlier observations remain tied to their original revisions. [Repository integrity verification](verification/2026-12-02-repository-integrity.md) · [Source integrity procedure](verification/current-source-integrity.md)

`make source-contract-check` is read-only and fails on dirty bound files or digest drift. Proposals create a new versioned candidate and refuse to overwrite an existing one.

## Recent verification and open gates

- **Repository simplification.** The dated comparison records navigation,
  package and integration checks. [Verification](verification/2026-12-03-repository-simplification.md)

- **Matched memory/context comparison.** Over 48 author-visible scenarios and
  192 scripted observations, the evaluator-only whole-title candidate packed
  eight more relevant records and made eight fewer fixture current reads than
  the frozen verified-knowledge order. The v1 receipt retains exact bytes and
  verifies Git revision/tree and evaluator/baseline digests. V2 records bounded
  work, per-stage authority and store operations, and candidate, packed and
  consumed identities. Retrieval and edit/retry evidence is synthetic.
  Joined persisted-memory terminal/original-key replay, native reproduction,
  the original longitudinal package, real-model approval and independent
  holdout remain open. Promotion remains closed.
  [Evidence and rerun](memory/2026-12-03-context-utility.md) · [Remediation](memory/2026-12-03-context-utility-remediation.md)

- **Consolidated verification.** The current evidence distinguishes native accounting, opt-in process delivery, package installation, and downstream synthetic results from acceptance of real accounts and hosted operation. The installed Reading Logbook benchmark failed one arm at the integrity repair baseline and passed on one same-SHA rerun. The original timeout remains unexplained. [Consolidated evidence](context-inference-integration/evidence/2026-12-02-consolidated-acceptance.md) · [Hosted Quality workflow](https://github.com/jasonkli21/personal-ai-system/actions/workflows/quality.yml)
- **Private application plans.** The installed SDK and local receipt/lifecycle checks have scoped synthetic evidence. The paired suites and published synthetic dispatch harnesses passed against the reviewed PAS source with disposable stores. Full native E2 and independent acceptance remain pending. Travel verifies PAS-signed original create and preview receipts, with older bindings quarantined by migration 0022. Integrated Travel dispatch remains `BLOCKED_CONTRACT`. [Travel receipt and recovery verification](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-22-travel-plan-receipt-remediation.md) · [Paired verification](verification/2026-11-26-pas-review-follow-up.md#paired-consumer-verification)
- **Local ChatGPT execution.** Owner-confirmed preview, receipt-bound completion and fresh-pair original-key recovery now have focused synthetic regressions. Independent acceptance and a live revocation authority remain required before promotion. [Subscription review remediation](context-inference-integration/evidence/2026-12-01-subscription-review-remediation.md) · [Repair record](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-18-siwc-repair.md) · [Private runtime verification](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-21-coordinated-private-runtime.md)
- **Health preview.** Direct PAS-audience verification, scoped memory challenges and receipt adoption have synthetic evidence. Hosted enrollment, callback routing, receipt key custody, source-writer serialization and independent multi-store restore remain gated. [Offline Health candidate](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-22-health-preview-candidate.md)

## Release boundary

Production remains **NO_GO**. Independent final review remains pending. External acceptance for real identity, model/provider rights, cloud IAM and billing, distributed restore, physical deletion, and hosted operation remains open or `BLOCKED_UNVERIFIED`. Existing memory, reasoning, workflow, and source-disclosure gates stay disabled where their contracts require it.

The preserved historical release matrix recorded 24 passed offline rows. That figure is revision-specific evidence, not a result for the current source tree or a release approval.

The [documentation router](README.md) points to current contracts and owning modules. The [naming compatibility register](naming-exceptions.md) is the complete list of phase-coded identifiers retained for compatibility. The [history index](history/README.md) links to prior published snapshots.
