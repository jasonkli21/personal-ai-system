# Glossary

- **PAS** means Personal AI System, the shared platform that owns chat execution, context assembly, memory and evaluation contracts.
- **Application contribution** is a selected, trusted package registration. An application keeps authority over its domain records, permission checks and writes.
- **Context** is information assembled for a particular model turn. A summary belongs to the active conversation branch. Durable memory and time-sensitive external evidence have separate provenance and permission lifecycles.
- **MCP** means Model Context Protocol. The inbound adapter reads registered sources for PAS. The outbound context adapter exposes opted-in synthetic PAS reads to a consumer. [Integration boundaries](context-inference-integration/chatgpt-integration-boundaries.md)
- **SIWC** means Sign in with ChatGPT in the local bridge. Local execution uses an explicitly confirmed fixture profile with separately gated provider and account acceptance. [Local bridge](../backend/src/personal_ai/local_bridge/README.md)
- **Sites** is the separate ChatGPT-hosted connection-status page and read-only MCP Worker. The current Worker serves one fabricated itinerary. [Sites integration](../integrations/chatgpt_sites/README.md)
- **Reconciliation** resolves a retained operation after an interrupted or ambiguous effect. The original identity and authorization binding remain necessary when writes are disabled. [Mutation contracts](../backend/src/personal_ai/mutations/README.md)
- **Source identity** is a digest over an evaluation's declared inputs and code. An additive source generation binds revised bytes while retaining predecessor identities. [Source integrity](verification/current-source-integrity.md)
