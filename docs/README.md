# Documentation router

Use the [code map](codemap.md) to find source, contracts and focused tests for
one task. Run `make context-map` for capability IDs, or browse the
[capability map](../stabilization/context-map.toml). Read
[current state](current-state.md) for implementation status and release gates.
The [root README](../README.md) and [Makefile](../Makefile) own setup and commands.

## Authority

Code, executable contracts, migrations and tests → dated verification and
review evidence → accepted ADRs → architecture and product intent → authorized
plans → history. Security and privacy constraints apply throughout. Evidence
applies to the revision and topology it actually covers.

## Contracts and guides

| Task | Start here |
| --- | --- |
| Architecture or core API | [Architecture](architecture.md), [API contract](api-contract.md), [glossary](glossary.md) |
| Synthetic Travel integration | [Travel demo and contracts](context-inference-integration/application-integration-demo.md) |
| Inference and routing | [LLM](../backend/src/personal_ai/llm/README.md), [routing](../backend/src/personal_ai/routing/README.md), [strict-free](context-inference-integration/strict-free-inference.md), [operator runbook](context-inference-integration/free-first-operator-runbook.md) |
| Subscriptions and local ChatGPT | [Subscription integration](context-inference-integration/subscription-integration.md), [local bridge](../backend/src/personal_ai/local_bridge/README.md) |
| Applications and consumer SDK | [Integration contracts](context-inference-integration/README.md), [consumer compatibility](platform-independence/README.md), [reference apps](../reference-apps/README.md) |
| MCP and ChatGPT Sites | [Inbound source](../adapters/mcp_source/README.md), [outbound protected context](../adapters/mcp_context/README.md), [Sites Worker](../integrations/chatgpt_sites/README.md) |
| Memory, retrieval and reasoning | [Memory](../backend/src/personal_ai/memory/README.md), [retrieval](../backend/src/personal_ai/retrieval/README.md), [research](research-agent.md), [reasoning](reasoning-engine/README.md) |
| Authorization and durable operations | [Security](../SECURITY.md), [persistence](../backend/src/personal_ai/persistence/README.md), [workflow](../backend/src/personal_ai/workflow/README.md) |
| Browser chat and sidecar | [Chat feature](../frontend/src/features/chat/README.md) |
| Evaluation and frozen inputs | [Evaluation guide](verification/evaluation.md) |
| Release and maintenance | [Release operator guide](harness-excellence/release-operator-guide.md), [operations](../stabilization/OPERATIONS.md), [naming exceptions](naming-exceptions.md) |

## Evidence and history

Use the [history index](history/README.md) for archived snapshots and the
[Chapter 2 planning index](personal-ai-chapter-2/README.md) for retained plans
and evidence. See the [quality assessment](../stabilization/CODE-QUALITY.md)
for the earlier maintainability review.
