# Read-only application context over MCP

This optional adapter serves synthetic application context to an MCP client
over stateless Streamable HTTP. The default PAS API does
not load it. The [MCP source adapter](../mcp_source/README.md) handles the
opposite direction.

Use `personal_ai_mcp_context.server.context_mcp_app` from a test composition
with `enabled=True` and `environment="test"`. The original `issuer`,
`resource`, and `approved_clients` arguments select the ChatGPT recipient.
Pass an immutable [`ContextMCPProfile`](src/personal_ai_mcp_context/contracts.py)
as the sole registration when composing an explicit host. Each profile binds
one canonical HTTPS resource, exact issuer and approved OAuth clients to an
exact disclosure recipient and tool projection.

| Host family | Recipient | Projections | Eligibility |
| --- | --- | --- | --- |
| ChatGPT | `chatgpt-mcp` | URL-free or citations | Synthetic only |
| Claude | `claude-mcp` | URL-free | Synthetic only |
| Gemini | `gemini-mcp` | URL-free | Synthetic only |

```python
from personal_ai_mcp_context.contracts import ContextMCPProfile
from personal_ai_mcp_context.server import context_mcp_app

def claude_context_fixture(verify_access, reader):
    return context_mcp_app(
        profile=ContextMCPProfile(
            host_family="claude",
            recipient="claude-mcp",
            issuer="https://fixture-idp.invalid",
            resource="https://context.example.invalid/mcp/claude",
            approved_clients=frozenset({"claude-travel"}),
        ),
        enabled=True,
        environment="test",
        native_wire_enabled=True,
        verify_access=verify_access,
        reader=reader,
    )
```

The host supplies a verified access-token callback, account mapping, and a
reader authorized for that recipient. The ASGI app owns the MCP endpoint and
RFC 9728 protected-resource metadata route. The issuer owns its own metadata.
The factory opens no listener. Client input cannot select a profile. The host
family labels describe intended future clients. Free-account eligibility and
installed-client compatibility still need evidence, and plan information
plays no role in access decisions.

The verifier checks signature or trusted introspection and revocation for every
request and again before successful disclosure. The reader maps the verified
issuer and subject to the current PAS owner, selects one connection by OAuth
client ID, and checks the exact app, workspace, installation and profile
recipient grant for `answer-context`. The adapter independently checks the
returned recipient and purpose on initial and final resolution. Ambiguous
connections fail closed.
Workspace is required by default. Test composition may pass
`workspace_less_sources` with exact `SourceInstallation` application, source
and installation IDs. Those bindings must explicitly set `workspace_id=None`.
The reader verifies current domain ownership and enforces record and field ACLs
on search, fetch and revalidation. The synthetic Travel reader uses trip ACLs
within a tenant and owner. Fitness uses the exact workspace grant.
Each invocation gets one deadline and one budget, with at most one delegated
source request and zero retries. Source and permission revalidation precedes
the result. The adapter uses short-lived, capacity-limited selectors that become
unusable on eviction or restart. Each ASGI app serves one configured resource
with its own state. Compose distinct audiences and client registrations for
distinct recipients. The synthetic tests run separate in-process apps without
a shared router. The factory accepts only `process_count=1`. Within each
composition, linked subjects share a 30-call fixed one-minute window across
clients of the same issuer and subject. Unlinked subjects do not consume these
buckets. Each app admits at most eight in-flight requests. Aggregate rate and
concurrency across resources require separate deployment evidence.
Direct plain-HTTP requests are rejected. Any future
TLS-terminating proxy must be an explicitly trusted ingress that prevents direct
HTTP access; forwarded headers alone are not trusted.

The synthetic fixture adapts its legacy synchronous source client through at
most eight worker slots. A timed-out call cannot publish its late result, but
Python cannot forcibly stop an already running synchronous operation. The slot
remains occupied until that operation exits. This fixture shim does not establish
physical cancellation for E1 or a production source transport.

| Tool | Arguments | Successful structured result |
| --- | --- | --- |
| `search` | `query`, nonblank and at most 256 UTF-8 bytes | `results`, up to ten `{id, title}` objects |
| `fetch` | `id`, opaque ASCII selector of at most 200 bytes | `id`, `title`, `text`, `source`, `revision`, `observed_at`, `fresh_until` |

The test reader renders `text` as a JSON string of the allowed typed source
fields. Both structured and text MCP content encode the same projection.
The serialized tool result is capped at 8,192 bytes. The native edge includes
the entire JSON-RPC envelope in that cap. Fetch timestamps
use UTC. Both tools require `context:read`. HTTP 401 and 403 carry Bearer
challenges for missing or invalid credentials and insufficient scope
respectively. A credential failure during a read produces a tool-level
challenge. Business denials share one content-free tool error.

## Synthetic citation profile

The factory serves the ChatGPT citation projection only with the exact HTTPS
`/mcp-citations/v1` resource path and a separately trusted `verify_browser`
callback. An explicit profile also sets `projection="citations"`. Issued
access tokens must name that resource as their audience. The
default resource retains the URL-free tool schemas above.

| Tool | Successful structured result |
| --- | --- |
| `search` | `results`, up to ten `{id, title, url}` objects |
| `fetch` | `id`, `title`, `text`, and the search result's exact `url` |

Both representations share the 8,192-byte limit. The adapter generates
same-origin HTTPS URLs under `/citations/v1/` with an opaque locator that is
stable for the exact grant and record revision in that process. The browser
view requires a current, separately authenticated owner, subject, tenant and
actor. It checks the original connection, grant, field ACL, watermark, record
revision and expiry at open and before release. Its JSON body projects the
same title and text as fetch. It uses private no-store caching headers and a
no-referrer policy. Failed authentication or authority produces an empty denial
and the view issues no redirects. An external composition would require the
source owner's independently approved browser authentication and access-log
policy.

Installed ChatGPT, deep research and company knowledge require separate
client evidence. Production remains **NO_GO**. See the [read-direction
contract and release boundaries](../../docs/context-inference-integration/chatgpt-integration-boundaries.md).

Run `make mcp-context-check` from the repository root with CPython 3.12 and the
[locked optional MCP stack](../mcp_source/requirements-macos-arm64-py312.txt).
Set `MCP_ADAPTER_PYTHON` when using a different environment. The target also
needs the backend and pytest dependencies available to that interpreter. It
loads the source package by default. Set `MCP_CONTEXT_IMPORT_PATH` to the
installed package environment's import path or set it empty when the adapter
and backend distributions are both installed. The tests use the SDK over
in-process HTTP, the existing synthetic source package, and a test-only signed
issuer with controllable revocation. The runner blocks Python network egress.
The [verification record](../../docs/context-inference-integration/evidence/2026-11-29-outbound-context-host-isolation.md)
has the source, crossed-credential and installed-wheel commands.

## Native consumer preview

An explicitly enabled Claude or Gemini test profile can use the Streamable HTTP
`2025-11-25` compatibility edge. The native edge accepts initialization
and returns ordinary JSON responses without MCP sessions. It shares exact
authorization and tool execution with the SDK path. The default ChatGPT
factory continues to use `2026-07-28`. See the [offline preview and operator
contract](../../docs/context-inference-integration/native-context-preview.md).


For the isolated Travel source, use [the paired demo](../../docs/context-inference-integration/application-integration-demo.md).
The adapter's Travel reader uses one bounded TLS content exchange and one metadata only authority recheck.
Both use the existing tool deadline and budget. The synthetic registration supplies the verified PAS
connection and an independent service and delegation identity. The adapter never forwards the host access token.
