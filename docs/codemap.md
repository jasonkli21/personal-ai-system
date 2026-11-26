# Code map

Use the [documentation router](README.md) to find the contract and verification for a specific change.

| Area | Ownership and entry points |
| --- | --- |
| API and worker | [FastAPI composition](../backend/src/personal_ai/main.py) installs protected and public routes. [Settings](../backend/src/personal_ai/settings.py) validates the flat configuration surface. Find the maintenance worker and runtime prerequisites in [operations](../stabilization/OPERATIONS.md). |
| Chat and context | [Chat service](../backend/src/personal_ai/services/chat/service.py) owns turn lifecycle and calls the [context assembler](../backend/src/personal_ai/context/assembler.py). Tests cover branch edits, budgets, source authorization and streamed terminal events. [API contract](api-contract.md) |
| Inference and usage | [LLM contracts and adapters](../backend/src/personal_ai/llm/README.md) own endpoint identity, serialization and provider translation. [Routing](../backend/src/personal_ai/routing/README.md) owns selection, admission and accounting. |
| Authentication | [Middleware](../backend/src/personal_ai/auth/middleware.py) resolves verified identity and scope before protected routes. [Security policy](../SECURITY.md) |
| Memory and evidence | [Memory](../backend/src/personal_ai/memory/README.md) handles durable records. [Retrieval](../backend/src/personal_ai/retrieval/README.md) provides permission-scoped and time-bounded evidence. |
| Applications and recovery | [Registry and contribution seam](../backend/src/personal_ai/applications/README.md), [reference apps](../reference-apps/README.md), [mutations](../backend/src/personal_ai/mutations/README.md) and [workflow](../backend/src/personal_ai/workflow/README.md) own composition, durable effects and reconciliation. |
| External consumers | [Python SDK](../sdk/python/README.md), [Reading Logbook](../examples/reading-logbook/README.md), [Project Checklist](../examples/project-checklist/README.md), [inbound MCP](../adapters/mcp_source/README.md), [outbound MCP](../adapters/mcp_context/README.md) and [Sites](../integrations/chatgpt_sites/README.md) each have their own install or transport boundary. |
| Browser | [Chat UI and tests](../frontend/src/features/chat/README.md). The [Next.js proxy](../frontend/src/lib/conversation-proxy.ts) is the server-side network boundary for browser requests. |
| Persistence and deployment | [Stores and migrations](../backend/src/personal_ai/persistence/README.md), [infrastructure](../infrastructure/README.md), [release verification](../stabilization/VERIFICATION.md). |
| Evaluation | [Evaluation packages](../backend/src/personal_ai/evaluation/) contain fixtures, tooling and integrity identities. The [Makefile](../Makefile) separates source tests, installed checks, and opt-in native or external lanes. |

Use `make backend-test-focused BACKEND_TEST_ARGS=tests/test_settings.py` to run a focused provider-free source test through the same harness as the full suite. The path is relative to `backend/`. [Verification guide](../stabilization/VERIFICATION.md)

`make check` runs static and source-identity checks. `make test` runs the provider-free backend suite with synthetic loopback. `make eval` runs the hermetic capability checks. `make release-check` runs release-profile, SDK installation, and installed-consumer checks, including synthetic HTTP. Native, hosted, and provider gates have separate commands. [Verification guide](../stabilization/VERIFICATION.md)
