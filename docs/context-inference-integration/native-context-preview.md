# Native MCP context preview

The protected read adapter has an offline Claude candidate for one synthetic Travel installation. The offline wire client uses in-process HTTPS ASGI, a scripted issuer transport, and existing PAS source authority. There is no listener or provider egress. The installed wheel includes the transport and runtime contract. Fixture signing and registration are under the test tree.

Run from the repository root after the locked setup in the [adapter README](../../adapters/mcp_context/README.md).

```sh
make mcp-context-check MCP_ADAPTER_PYTHON=backend/.venv/bin/python
```

The native transcripts cover discovery, authorization code exchange, initialize, tool listing, search for `Demo`, fetch of one selected result, no matches, revocation and reauthorization. The [.invalid registration sample](../../adapters/mcp_context/tests/native-preview.example.json) is loaded by the offline fixture and contains no credentials.

## Operator authorization contract

Construct a `ContextMCPProfile` with the exact HTTPS resource and issuer, a separate client registration for the resource, and the matching recipient. Select the native edge with `native_wire_enabled=True` only in the explicitly enabled, single-process test composition. Supply an issuer-backed `VerifyAccess` and the source host's `AuthorizedSourceReader`. The profile and wire selection come from composition configuration.

- An approved authorization server publishes accurate discovery metadata and implements authorization code with PKCE S256, exact registered redirects and compatible client authentication. Require a single-use, short-lived code tied to the same client, redirect, resource and scope at authorization and exchange. The host checks state on callback. Register only `context:read` for this resource. Advertise dynamic registration only when an approved implementation enforces client and redirect policy. Use reconnect with an issuer configured without refresh, or verify refresh rotation and revocation before admitting refresh.
- The verifier checks signature or introspection, token kind, validity and current revocation on each use. It returns the issuer's verified claims through `VerifiedAccess`. PAS compares exact human issuer, client, resource and time bounds and requires the read scope. Google or Anthropic account tokens confer no authority to this resource. The backend account identity and delegation modules do not issue OAuth authorization codes for external MCP clients.
- Bind the owner independently by stable issuer and subject. The reader resolves the active owner and tenant, an exact Travel installation and workspace, the current client connection and the recipient-specific `answer-context` grant. It checks the source record and fields on each read and revalidates before disclosure. Disconnect the provider integration and revoke the PAS grant and issuer tokens to end access. Revocation cannot recall content already sent.
- For any separately approved pilot, the operator must supply dedicated synthetic fixtures, isolated credentials from the approved secret store, a trusted HTTPS ingress with recognized TLS on port 443, access logging that omits credentials, request bodies and query strings, and restricted egress. Native resources reject raw forwarding headers and require a trusted HTTPS ASGI scope. Block access to the ASGI listener behind ingress. Disable by removing ingress routing and disabling the app, then revoke issuer tokens and PAS grants. Operator-managed hosting and its cost enforcement need separate evidence and approval.

The local script exercises the contract with a single pre-approved synthetic owner and a public-client PKCE transcript. Real consent, client authentication, verified issuer integration and provider-specific registration are external prerequisites.

## Claude Free

Claude documents one custom connector on Free and a cloud-reachable HTTPS endpoint on port 443. In Claude web or desktop, open **Customize → Connectors**, add a custom connector, and use the exact resource URL. For manual OAuth registration use the documented exact redirect `https://claude.ai/api/mcp/auth_callback` and enter the issued client ID and secret if required. Confirm the client authentication method with the issuer and the current connector UI. Leave any existing connector in place unless the owner chooses to replace it. Claude’s consumer help does not identify the negotiated revision. [Custom connector setup](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) · [Connector usage](https://support.claude.com/en/articles/11176164-use-connectors-to-extend-claude-s-capabilities)

For an approved pilot, link the synthetic PAS owner, review tool approval and sharing settings, then use ordinary Claude chat to ask for the invented Demo itinerary. Verify search and exact fetch, try a query with no matches, revoke the PAS grant and issuer token, and check denial before reconnecting. Capture plan, account eligibility, region, surface, model, protocol and redacted traces, and verify no paid entitlement. Disconnect and remove pilot authority afterward. Review current model-improvement and retention settings before sharing even synthetic results. [Claude consumer terms](https://www.anthropic.com/legal/consumer-terms) · [Privacy policy](https://www.anthropic.com/legal/privacy)

## Release status

Independent E1 acceptance remains open. Physical cancellation of an already running synchronous legacy source operation remains blocked. Rate and selector state are per composition. Native E2 is `NOT RUN`, installed-client E2 is `BLOCKED_UNVERIFIED`, and E3 is `NO_GO`. Live consumer validation requires separately authorized eligible Free accounts, an approved issuer and an approved HTTPS pilot. No end-user inference API key or paid subscription is part of the candidate.
