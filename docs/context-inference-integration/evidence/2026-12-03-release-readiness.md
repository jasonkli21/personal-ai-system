# Subscription and release readiness · 2026-12-03

Engineering scope is PAS, synthetic fixtures, and read-only downstream
verification. Independent acceptance and the owner release decision are open.

## Execution baseline

The planning anchor is an ancestor in each checkout. Fetches and exact push
workflow queries returned these pins.

| Repository | Commit | Tree | Exact push workflow |
| --- | --- | --- | --- |
| PAS | `dc9282cacc2e432679d885e4c3725ec3a6bff71e` | `a97c3866a3518842a6c2eeba5c27405b4ec7b566` | [Quality #186](https://github.com/jasonkli21/personal-ai-system/actions/runs/47105644488), ten successful jobs and one failure |
| Travel | `b1d2669a582e7e05c3e810cb3517e718683b367a` | `5937b26ef822018a9f70cec6520b2223eecf2da2` | [CI #74](https://github.com/jasonkli21/travel-app/actions/runs/46994761264), six successful jobs including recovery |
| Health | `a795bab10889306849af51b8575e887712686b89` | `86c014bdba857a3bb6809f5784dadbeb0ab6b74e` | [CI #19](https://github.com/jasonkli21/health-app/actions/runs/46988524117), infrastructure and scaffold successful |

The PAS macOS 3.11.9 native installed-consumer job passed the portable source
check and the 68-arm source run. The core-only wheel probe reported 52
ineligible arms as expected for the absent optional packages. With both Reading
Logbook wheels installed, the branch baseline was unmeasured
(`operation_timeout`, `audit_incomplete`). Coverage was 68 observed of 68
expected with one non-measured arm and one incomplete score. SDK and synthetic
reasoning installation were downstream of that failed Make target. The log
does not establish the cause of the timeout. Reproduce with the same command
and pinned macOS toolchain, preserving the deadline and all 68 arms.
[Failing job and diagnostics](https://github.com/jasonkli21/personal-ai-system/actions/runs/47105644488/job/144257990736)

## Revised work plan and predecessor dispositions

- Retained the free-first order and the existing authorization, grounding,
  original-key, accounting and release gates. Phase 7 native accounting and
  Phase 8 private dispatch witnesses are scoped synthetic proofs. Phase 9
  comparison still has no eligible hosted route. The terms refresh below
  revisits the actual new docs before selecting any next test.
  [Consolidated evidence](2026-12-02-consolidated-acceptance.md)
  · [Free-first review](2026-12-02-free-first-readiness.md)
- Phase 10 added all three synthetic Travel wires and a named grant-store
  restore. Travel remediation added exact submitted-question binding,
  expiry/manual status, verified field labels and foreground status recovery.
  The latest Travel run completed its recovery job. Health's timezone fix
  and formatting follow-up have newer green exact-head CI. Treat independent
  application verdict, paired browser replay, deployed issuer and all-store
  recovery as separate evidence.
  [PAS follow-up](2026-12-02-mcp-grant-restore.md)
  · [Travel follow-up](https://github.com/jasonkli21/travel-app/blob/b1d2669a582e7e05c3e810cb3517e718683b367a/docs/reviews/2026-12-02-phase-10-remediation.md)
  · [Health follow-up](https://github.com/jasonkli21/health-app/blob/a795bab10889306849af51b8575e887712686b89/docs/implementation/evidence/2026-12-02-timezone-fallback.md)
- Phases 11 and 12 have scoped synthetic memory and context evaluation with
  strengthened wheel replay. Phase 13 remediation adds v2 strategy receipt
  and rescore validation. Fresh v2 source, wheel and sdist receipts and
  independent experiment acceptance remain open. Keep direct as the default
  and the memory and adaptive pointers closed.
  [Current state](../../current-state.md)
  · [Context utility remediation](../../memory/2026-12-03-context-utility-remediation.md)
  · [Strategy remediation](../../reasoning-engine/evidence/2026-12-03-strategy-comparison-remediation.md)
- Correct the stale SDK identity in release preflight and bind receipts to the
  SDK under review. Retain legacy evidence compatibility and existing trust
  and profile requirements. No changes to consumer OpenAPI, migrations,
  admission or evaluation source. Active identities at baseline are planning
  v45, offline information generation 19, longitudinal v11 and adaptive v5.
- Verify engineering and packaging with source and wheel checks, separately
  from native account gates. Prepare the exact operator decision and recovery
  procedures in the owning runbooks. No live pilot, real task utility claim,
  hosted infrastructure estimate or provisioning without approved inputs.

## Official documentation observed on 2026-12-03 UTC

These are documented lanes. The exact account plan, region where it applies,
issuer, project, payer, model/revision, live cap and privacy controls still
need an independent account observation before any applicable row can run.
Unauthenticated documentation requires no account credentials. Effective
dates are listed when the document provides one.

| Lane and funding | Current documentation | PAS disposition and owner evidence |
| --- | --- | --- |
| Claude native host | Custom remote MCP on Free with one custom connector, also on eligible paid plans. Ordinary web chat and preregistered OAuth are documented. | First pilot candidate, synthetic read-only Travel, exact host recipient and approved retention/training settings. Operator verifies supported region, unused slot, issuer, redirect, resource and current account. Host runs the model. Live NOT_RUN. [Custom connectors](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) · [Connection guide](https://support.claude.com/en/articles/11176164-use-connectors-to-extend-claudes-capabilities) |
| Gemini native host | Custom apps in US English, personal Google account age 18+, with History on. Web links the resource for web/mobile use. | Second candidate after actual Free account and retention/History consent. Separate OAuth registration and recipient. Live NOT_RUN. [Gemini help](https://support.google.com/gemini/answer/17209137) · [OAuth](https://developers.google.com/connected-apps/mcp/oauth) |
| ChatGPT native host | Official help documents Pro read/fetch and Business or Enterprise/Edu full MCP on web. | Conditional read-only compatibility only. Free custom MCP eligibility is unverified. Actual compatible account and exact ordinary-chat scope required. Live NOT_RUN. [ChatGPT help](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) |
| Local llama.cpp | Local inference on operator hardware, with no remote model fee. Existing PAS lane binds prepared token IDs through a Unix socket. | Real-model run NOT_RUN pending approved build and GGUF hashes/license, hardware envelope, fenced socket, one real canonical attempt and independent capture. [PAS local profile](../../harness-excellence/local-inference.md) · [Upstream](https://github.com/ggml-org/llama.cpp) |
| Gemini Developer API | Terms effective 2026-03-23 restrict use to professional/business purposes and require Paid Services where specified in the EEA, Switzerland and UK. Unpaid processing can include use of submitted content for improvement subject to the terms. | Keep consumer use closed. Exact model count plus separate project rights, quota, data handling and zero-charge evidence for any later explicitly approved public developer fixture. [Terms](https://aistudio.google.com/docs/terms) · [Counting](https://ai.google.dev/gemini-api/docs/tokens) |
| Groq and Workers AI recurring free | Groq publishes org/model request and token limits. Workers AI pricing updated 2026-11-18 gives 10,000 neurons/day on Workers Free, with paid overage on Workers Paid and billing requirements for some models. | No approved same-serializer exact count or approved upper bound. Verify concurrency, account/tier stability, quota units, model terms and retention before considering an exact model. [Groq limits](https://console.groq.com/docs/rate-limits) · [Groq data](https://console.groq.com/docs/your-data) · [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/) · [Data usage](https://developers.cloudflare.com/workers-ai/platform/data-usage/) |
| OpenRouter and Cerebras | OpenRouter documents named free variants and account request limits. Cerebras documents an expiring trial tier. | No exact approved upstream/counter, privacy and no-overflow proof for OpenRouter. Cerebras trial is excluded from recurring free selection. Google AI Mode remains deferred. [OpenRouter limits](https://openrouter.ai/docs/api_reference/limits) · [Privacy controls](https://openrouter.ai/docs/guides/features/privacy) · [Cerebras tiers](https://inference-docs.cerebras.ai/support/rate-limits) |
| SIWC included allowance | Separate sign-in and plan-sharing permission. Approved partners and an open-source program have their own app registration, model and ChatGPT allowance. Credits have separate user controls. | Keep user-local and default off. Exact program, registered build, local credential scope/custody, current revocation and provider-enforced zero-credit behavior across a tier/allowance change must be independently verified. Source-free only for any separately approved future pilot. [Program](https://developers.openai.com/siwc/token-sharing-open-source) · [Plan controls](https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites) · [Terms](https://openai.com/policies/sign-in-with-chatgpt-terms/) |
| Developer credits and explicit paid | OpenAI eligible subscriptions fund a linked API org. Anthropic Max/Ultra/Team fund a linked Console org. Google AI Pro/Ultra developer benefits fund Cloud services under the benefit terms. | Separate beneficiaries, grant expiry and metered API rights. Verify only the grant can be drawn, with no purchased credits, recharge, shared callers or invoice overflow. Existing eligibility is read-only. Require gross per-turn/owner cap, explicit payer consent and authoritative receipt/settlement before any paid transport. [OpenAI credits](https://developers.openai.com/api/docs/guides/chatgpt-api-credits) · [Anthropic credits](https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-ultra-and-team-plans) · [Google benefits](https://developers.google.com/profile/help/benefits) |

No new hosted API candidate meets the required proofs. Carry forward the
[conservative bound proposal](2026-12-02-free-first-readiness.md#hosted-feasibility)
as a review item. A budget alert and post-response usage cannot supply exact
admission. Retain conservative unknown consumption and GET-only recovery.

## Owner and reviewer decision packet

| ID | Disposition and next witness |
| --- | --- |
| F01 | **PARTIAL E0.** Docs refreshed. Provider operator must independently observe the exact approved account, rights, price, retention, and cap for any lane it proposes. |
| F02 | **BLOCKED_PENDING_APPROVAL E3.** Live host rows NOT_RUN. Security and source operators must approve a maintained issuer profile and prove exact binding, wrong-owner denial and late suppression with independent read counters before Claude, then Gemini. [Pilot procedure](../free-first-operator-runbook.md#native-normal-chat-pilot) |
| F03 | **BLOCKED_UNVERIFIED E2/E3.** The local operator needs pinned real-model inputs and native task/resource evidence. Hosted routes lack required exact admission plus zero-charge proof. |
| F04 | **BLOCKED_UNVERIFIED E2/E3.** Run the joined native observation, routing root, protected receipt and monotonic restore witness. Local fixture success cannot prove the provider's allowance policy or zero-credit stop. |
| F05 | **PARTIAL E1, spend blocked.** Eligibility only. Provider and billing owners must demonstrate an exclusive credit-only stop and gross reservation or leave transport closed. |
| F06 | **PARTIAL E0/E1.** The SDK profile validates current and legacy receipts. Require native installed compatibility, trusted dependency origin and independently inspected exact-profile outputs. |
| F07 | **BLOCKED_UNVERIFIED E4.** Existing named-store restore is scoped. Storage and security owners require mixed-age recovery across source writers, issuer, journal, accounting, receipts, fences, replicas and backups. [Drill](../../harness-excellence/release-operator-guide.md#operator-recovery-drill) |
| F08 | **PASS_SCOPED E0.** Operator controls connection and ingress. User can keep editing manually while AI is unavailable or an original intent's delivery is uncertain. [Operator and user status](../subscription-integration.md) |
| F09 | **BLOCKED_PENDING_APPROVAL.** Exact push Quality, a fresh independent verdict and a separate owner decision are each required. |

`offline_development` is the synthetic-only candidate. The local developer
preview needs trusted native installation, signed identity and a real task.
Hosted opt-in adds actual rights, privacy and a hard cost bound for each
approved operation and recipient. Cloud operator adds deployed recovery and
erasure. All have release `NO_GO`. Use the
[existing profile inventory](../../harness-excellence/release-operator-guide.md)
and [cross-phase gates](../../platform-independence/pi-cross-phase-gate-registry.md)
for the mandatory rows. Preserve manual fallback, disabled Health Assistant,
disconnected Sites, unpromoted memory/reasoning and the direct default.
