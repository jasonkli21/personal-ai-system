# ADR 0031 — Recipient-bound outbound context MCP

Accepted for synthetic development on 2026-11-29.

The outbound MCP adapter composes one stateless HTTPS resource per ASGI app.
The immutable resource profile binds the exact issuer, audience and clients
to a host family, disclosure recipient, tool projection and synthetic-only
eligibility. The existing factory registration keywords continue to
select ChatGPT. Its citation resource requires separate browser authority.
Claude and Gemini use the URL-free schema with explicit synthetic recipients.

The host maps verified issuer and subject to an account and supplies a reader
that resolves one connection and checks the current source grant and field
ACLs. The edge independently checks the profile's exact recipient and purpose
at each resolution and rechecks the full binding before release. Existing
source delegation checks continue to match the grant's opaque recipient.
The synthetic fixture can therefore provision distinct grant rows using the
existing authority without adding release eligibility to owner controls,
persistence or shared wire and SDK contracts.

Each ASGI app owns its rate table, concurrency slots, selectors and citation
state. A composition uses one process, with distinct audiences and client
registrations for the separately tested resources. Rate admission still
counts linked subjects across clients within a resource. Aggregate admission,
multi-process operation, native OAuth and physical cancellation of synchronous
source work require separate evidence before deployment.

The existing transport owns framing, metadata and token checks. The default
PAS API does not mount the adapter. Future eligibility decisions require
independent evidence of provider access and data use. See the
[adapter contract](../../adapters/mcp_context/README.md) and
[synthetic verification](../context-inference-integration/evidence/2026-11-29-outbound-context-host-isolation.md).
