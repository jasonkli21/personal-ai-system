# Claude native context candidate · 2026-11-29

Base `b7259f59106810f48d4d2c6048b21ff769a9f5d5` was fetched from `origin/main`. Its latest remediation strengthens default route and private-dispatch isolation witnesses. The earlier host isolation review retains independent acceptance and physical source-cancellation holds. [Phase 1 evidence](2026-11-29-outbound-context-host-isolation.md)

## Implementation decisions

- Claude consumer documentation confirmed Free eligibility, one custom connector, HTTPS and the manual OAuth callback. The exact Claude consumer protocol revision remains unresolved. Google documents the 2025-11-25 handshake and stateless JSON responses. [Claude connector setup](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) · [Google transport requirements](https://developers.google.com/connected-apps/mcp/server-optimization)
- MCP and MCP Types 2.3.0 include both protocol eras. The SDK legacy JSON route is born-ready by default, supports a broader version surface and does not watch for disconnect while waiting for a JSON response. The narrow native edge uses SDK types, a fixed legacy response shape and a request-scoped disconnect watcher. Authentication, reader bindings, source budgets, final checks and publication remain shared. It serializes and charges the entire native tool response before publication. The SDK result serializer remains in use for current ChatGPT requests.
- The in-memory issuer transcript models a pre-approved fixture owner, exact registration, PKCE and revocation. The test issuer has one outstanding code and no network surface. The existing backend authentication stack provides principal mapping and delegations. A real consumer MCP authorization server and external operator approval are still required. [Preview and issuer contract](../native-context-preview.md)

## Verification

CPython 3.12.14 on Linux x86_64. Used both locked backend sync steps and the checked-in hash-locked optional stack from the quality workflow. Provisioning occurred separately from offline execution. The clean baseline passed 192 MCP checks.

| Gate | Claude candidate evidence |
| --- | --- |
| S01–S02 | Raw initialize, initialized notification, list, search/fetch and empty results. Authenticated transport and framing denials, protected metadata, schema/annotation checks, one read per tool. Current SDK regression guards the ChatGPT boundary. |
| S03 | Scripted issuer validates redirect, resource, S256, client, code expiry and replay. Redeemed token opens protected reads, then revocation denies and reauthorization restores access. No approved issuer or actual consumer callback exercised. |
| S04–S06 | Existing ordered profile boundary and ACL checks ran. Native wrong audience and scope deny before source. Native mid-read token revocation, restart, serialized-byte overflow and disconnect withhold results or publication. The existing suite exercises rate and concurrency limits. |
| S07–S08 | Default API unmounted, invalid opt-in rejected, test-only authority, unchanged ChatGPT, private dispatch, inbound MCP and Sites code. |
| S09 | Source and wheel suites, Ruff, diff hygiene, explicit dispatch and strict-zero fixture checks. Full combined contract checks follow on the Gemini commit. |
| S10, A11 | [Operator and Claude onboarding runbook](../native-context-preview.md). Native Claude Free is `BLOCKED_UNVERIFIED` pending authorized account, issuer and HTTPS pilot. |

- `backend/.venv/bin/python -m ruff check adapters/mcp_context` and `git diff --check` passed.
- `make mcp-context-check MCP_ADAPTER_PYTHON=backend/.venv/bin/python` passed **199** cases. The identical installed-wheel command with `MCP_CONTEXT_IMPORT_PATH=backend/src` passed **199** cases. No skips or blocked network attempts. Used offline no-build-isolation wheel build and no-deps installation, with isolated import provenance for the contracts, server and native wire modules.
- The Phase 1 hermetic dispatch command with `backend/tests/persistence/test_strict_zero_gate.py` added passed **127** cases, including crossed dispatch credentials and the strict-zero validator. No skips or blocked network attempts.

E1 independent acceptance is open, native E2 is `NOT RUN`, installed-client E2 is `BLOCKED_UNVERIFIED` and E3 is `NO_GO`. No deployment, real records, account action or inference occurred.
