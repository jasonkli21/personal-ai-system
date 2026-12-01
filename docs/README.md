# Documentation router

Read [current state](current-state.md) for implementation and release boundaries. Then read only the task route below, the owning module README, executable contract, and focused tests. The [root README](../README.md) and [Makefile](../Makefile) own setup and commands.

For a cross-repository map and terminology, see [code map](codemap.md) and [glossary](glossary.md).

## Authority

Code, executable contracts, migrations, and tests → dated verification/review evidence → accepted ADRs → architecture/product intent → authorized plans → history. Security and privacy constraints apply throughout. Plans and fake tests do not prove delivery or external acceptance.

## Routes

| Task | Start here |
| --- | --- |
| Architecture and boundaries | [Architecture](architecture.md), [current state](current-state.md) |
| Core startup and API | [API contract](api-contract.md), `backend/src/personal_ai/` |
| SDK, Checklist and MCP | [Capability inventory](harness-excellence/README.md), [MCP source adapter](../adapters/mcp_source/README.md) |
| HTTP consumers and reference apps | [Consumer contract](platform-independence/consumer-v1.md), [private inference profile](platform-independence/private-application-inference-v1.md), [reference apps](../reference-apps/README.md), [Reading Logbook](../examples/reading-logbook/README.md) |
| Inference and routing | [LLM README](../backend/src/personal_ai/llm/README.md), [routing README](../backend/src/personal_ai/routing/README.md) |
| Application context and inference integration design | [Architecture and draft contracts](context-inference-integration/README.md) |
| Outbound protected context MCP | [Outbound adapter](../adapters/mcp_context/README.md), [ChatGPT read contract](context-inference-integration/chatgpt-integration-boundaries.md#read-direction-chatgpt-to-pas-protected-mcp) |
| Synthetic ChatGPT Sites | [Worker and tool contract](../integrations/chatgpt_sites/README.md), [release and verification](../integrations/chatgpt_sites/DEPLOYMENT.md) |
| Local ChatGPT account controls and synthetic inference | [Local bridge](../backend/src/personal_ai/local_bridge/README.md), [connected-app inference boundary](context-inference-integration/chatgpt-integration-boundaries.md#execution-direction-connected-app-inference) |
| Optional subscription and developer credit eligibility | [Subscription integration](context-inference-integration/subscription-integration.md) |
| Context and chat | [API contract](api-contract.md), `backend/src/personal_ai/context/`, `services/chat/`, focused tests |
| Memory | [Memory README](../backend/src/personal_ai/memory/README.md), [owner controls and portability](memory/owner-portability.md), [synthetic governance contracts](../backend/src/personal_ai/memory/governance/README.md), [terminal-step development boundary](memory/2026-11-03-episode-plan-hardening.md), [memory docs](memory/) |
| Memory experiments and longitudinal evaluation | [Offline research usage](../backend/src/personal_ai/memory/README.md#longitudinal-offline-research), [research custody and decision authority](decisions/0026-offline-memory-research-custody.md), [2026-11-04 independent-review remediation](memory/2026-11-04-longitudinal-review-remediation.md) |
| Governed local workflows | [Workflow runtime](../backend/src/personal_ai/workflow/README.md), [execution authority](decisions/0025-workflow-lifecycle-authority.md) |
| Retrieval and tools | [Retrieval README](../backend/src/personal_ai/retrieval/README.md), [retrieval contract](platform-independence/retrieval-v1.md) |
| Research | [Research guide](research-agent.md), `backend/src/personal_ai/agents/research/` |
| Authentication and security | [Security policy](../SECURITY.md), `backend/src/personal_ai/auth/` |
| Persistence and recovery | [Persistence README](../backend/src/personal_ai/persistence/README.md), [operations](../stabilization/OPERATIONS.md) |
| Frontend and sidecar | [chat feature README](../frontend/src/features/chat/README.md), [API contract](api-contract.md) |
| Reasoning policy and offline benchmark | [Reasoning engine](reasoning-engine/README.md), [adaptive fixture selection](reasoning-engine/adaptive-selection.md), [execution authority](decisions/0028-reasoning-policy-and-execution-ownership.md) |
| Synthetic reasoning preview and SDK | [Preview protocol and operator controls](reasoning-engine/synthetic-preview.md), [current state](current-state.md) |
| Evaluation and experiments | `backend/src/personal_ai/evaluation/`, fixture/lock and focused tests; [current status](current-state.md) |
| Operations and release gates | [Release profiles and operator guide](harness-excellence/release-operator-guide.md), [Current verification](../stabilization/VERIFICATION.md), [operations](../stabilization/OPERATIONS.md), [current state](current-state.md) |
| Compatibility and independent acceptance | [Platform independence](platform-independence/README.md), then the relevant contract and dated evidence |
| Maintainability or future work | [Quality assessment](../stabilization/CODE-QUALITY.md), then the specifically authorized plan |
| Naming compatibility | [Naming exceptions](naming-exceptions.md), then the active paths and naming-policy check |

## Evidence and history

Use the owning code and tests first. Dated reports preserve what was checked at a particular revision; they do not override current behavior or close a gate without explicit acceptance. Use the [history index](history/README.md) for archived snapshots and the [Chapter 2 planning index](personal-ai-chapter-2/README.md) for retained plans and evidence.
