# Documentation router

Run `python3 stabilization/scripts/context_map.py show ID --locations` from the
repository root for source ranges, contracts and tests. Run `make context-map` to browse
IDs, or use the [code map](codemap.md) for search and impact commands.

[Current state](current-state.md) owns status and gates. The [root README](../README.md)
and [Makefile](../Makefile) own setup and commands. See [development instructions](../AGENTS.md)
for source precedence.

## Contracts and guides

| Task | Capability or guide |
| --- | --- |
| Architecture and API | [Architecture](architecture.md), [API](api-contract.md), [glossary](glossary.md) |
| Chat edit/retry, browser and context selection | `chat`, `frontend`, `context` |
| Routing, exact counts, quota recovery and local subscriptions | `inference`, `strict-free`, `local-bridge` |
| App plans, private dispatch and original-key recovery | `applications`, [Travel demo](context-inference-integration/application-integration-demo.md) |
| MCP reads, grant revocation and ChatGPT Sites | `inbound-mcp`, `outbound-mcp`, [Sites Worker](../integrations/chatgpt_sites/README.md) |
| Memory correction, research and reasoning defaults | `memory`, `retrieval`, `reasoning` |
| Authorization and durable operations | `auth`, `persistence`, `operations` |
| Consumer schema, SDK and installed dependencies | `sdk`, `packaging` |
| Matched memory replay and installed artifact verification | `memory-context-utility` |
| Matched reasoning comparison, v2 rescore and full-run status | `strategy-comparison` |
| Frozen evaluation inputs and source verification | `evaluation`, [evaluation guide](verification/evaluation.md) |
| Release trust, preflight and typed/legacy SDK probes | `release-trust`, [naming exceptions](naming-exceptions.md) |

## Evidence and history

Use the [history index](history/README.md) for archived snapshots and the
[Chapter 2 planning index](personal-ai-chapter-2/README.md) for retained plans
and evidence. See the [quality assessment](../stabilization/CODE-QUALITY.md)
for the earlier maintainability review.
