# Free-first onboarding and pilot runbook

Use the manual Travel and Health workflows when AI is unavailable. Travel owns
trip changes and requires the existing app confirmation for any proposal it
supports. Health owns consent, writes and local records. Its live Assistant
remains disabled. Keep Health records out of native MCP and external free
inference. Keep Travel projections out of the programmatic free API. The two
paths have separate client, resource, grant and recipient identities.

## Operator preflight

1. Obtain explicit owner approval for a named synthetic pilot and an independent
   decision on the candidate revision. Record which host or API may run, who
   controls the account, the expiry and the allowed data and operations. Record
   operator HTTPS hosting, ingress, identity issuer, credentials and budget
   separately from inference charges. The user needs an eligible account and
   consent interface. The operator owns infrastructure and rollback.
2. Default to `offline_fake` and keep external providers closed. Use the
   [strict-free fixture](strict-free-inference.md) for local verification and
   the [native preview runbook](native-context-preview.md) for protected
   client and resource bindings. Keep test signers and fixture credentials
   out of any reachable deployment. Register separate HTTPS OAuth clients
   and exact redirects only after approval. Require code with PKCE, state,
   bounded expiry, exact issuer, audience, authorized client and resource,
   with current revocation and TLS in both directions. Keep credentials in
   operator-controlled secret storage as opaque references.
3. Seed one fabricated Travel trip and one distinct, ungranted trip. Grant
   only the approved record fields and read operations to one exact host.
   Use a dedicated public text prompt for the API lane, for example “List
   three imaginary landmarks in Demo City.” Keep other sources and history
   out of the API test. Explicitly approve developer purpose and public use.
4. Stop on account, source, trust, quota or authorization uncertainty. In the
   app, tell the user AI is unavailable and leave manual actions available.
   If a send may have happened, use the original continuation key for status.
   Preserve the intent and do not resubmit it with a new key. Unknown attempts
   retain conservative accounting. A local text export has its own recipient
   and permission boundary.

## Native normal-chat pilot

Run each row independently under a separately authorized eligible account.
Capture the account tier and date, surface, region, language, age eligibility,
connector availability, approved issuer/client/resource, prompt fixture ID,
lookup and publication counts, and result. Keep tokens, keys and raw payloads
out of the record. Ordinary-chat execution for every row is `NOT_RUN`.

| Host | Confirm before connecting | Actions in ordinary chat |
| --- | --- | --- |
| Claude Free, first | Custom remote MCP is documented with one custom connector on Free. Confirm an unused slot, ordinary chat and supported OAuth registration. [Claude custom connectors](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) | Open Customize → Connectors → Add → Custom → Web. Enter the approved HTTPS resource, use the approved OAuth client, sign in and enable the connector in a new chat. Disconnect the connector in the same settings at teardown. [Connector setup](https://support.claude.com/en/articles/11176164-use-connectors-to-extend-claude-s-capabilities) |
| Gemini Free, second | Confirm age 18+, US, personal Google account, English, History enabled and actual Free availability. Obtain separate retention and History consent. [Custom apps](https://support.google.com/gemini/answer/17209137), [OAuth guide](https://developers.google.com/connected-apps/mcp/oauth) | On Gemini web use Settings → Connected Apps → Custom apps. Add the approved HTTPS URL and use Advanced features for the approved preregistered client. In a new chat choose the app with `@`. At teardown use More details → Disconnect and remove the custom app. |
| ChatGPT compatibility, conditional | OpenAI documents read/fetch access for custom MCP on Pro separately from full custom MCP support for Business and Enterprise/Edu on web. Apps SDK development availability on Pro is a separate capability and does not establish a PAS inference route. Leave Free eligibility unverified. Before invocation, verify the actual reviewed account, ordinary chat surface, exact read scopes and retention decision. [Custom MCP](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) | In the approved web workspace connect only the reviewed read-only resource. Verify URL-free legacy search/fetch. Test the separate citation resource only under its own browser assurance. Disconnect the app, revoke its grant and remove its registration. |

Before any link, require a reviewed issuer-backed composition. The PAS adapter
takes `ContextMCPProfile`, `VerifyAccess` and `AuthorizedSourceReader` as
dependencies. The installed wheel only supports test compositions. Require
an independently accepted pilot entrypoint before starting the service.
The operator must supply the maintained issuer integration, exact registered
client/redirect and resource metadata, current revocation, issuer/subject to
opaque owner mapping, source ACL and bounded reader. Use dedicated HTTPS
ingress with a private origin. Verify code reuse denial, S256 PKCE, state and
redirect validation at the issuer/client boundary, then valid versus wrong
issuer, audience, client, token kind, subject and scope at the resource.
Use short-lived credentials and reconnect if refresh is unapproved. Check
host terms, training controls and data retention on the approved account
before authorizing the fixture. Keep automatic registration off.

For the first Claude Free candidate, evaluate a maintained Keycloak release
with its documented MCP authorization-server support. Put a dedicated pilot
realm and the read-only MCP resource behind operator HTTPS. Give each host its
own preregistered authorization-code client and resource URL. Register the
exact callback documented by that host. For Claude's preregistered option
that is `https://claude.ai/api/mcp/auth_callback`. Load the exact allowed
resource into the issuer policy and verify it becomes the token audience. Use
separate credentials for the resource server's authenticated introspection
and for Travel's private projection service. Keep both out of the host.
[Keycloak MCP configuration](https://www.keycloak.org/securing-apps/mcp-authz-server)
· [Claude registration](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp)
· [Gemini registration](https://developers.google.com/connected-apps/mcp/oauth)

Record the proposed mapping before authorizing ingress.

| Binding | Expected evidence |
| --- | --- |
| Issuer and discovery | Exact HTTPS realm issuer and protected resource metadata. Authorization-code flow with S256 PKCE, exact redirect and state validation. No client registration by the request. |
| Client and recipient | One configured host client per PAS recipient. Token validation requires access-token kind, issuer, expiry, client, resource audience, scope and current revocation. A valid token from another host or resource must fail before Travel is called. |
| Owner and source | A provisioned issuer/subject mapping selects one opaque owner in PAS and Travel. Travel checks that owner's current trip ACL and exact `answer-context` grant. Search emits only authorized selectors. Verify one content lookup and at most one authority recheck per eligible read. |
| Revocation | Unlink the host connection and revoke its issuer session separately from revoking the Travel grant. A grant revoked or superseded during the read suppresses late output. Reconnect or re-grant requires a new selection. Keep an operator disconnect path after membership loss. |

The proposed issuer and gateway still need an independently reviewed installed
composition and an approved test account. Keycloak lists MCP 2025-11-25 and
RFC 8707 resource indicators as experimental. Treat that as an open issuer
selection gate for Claude and Gemini. Gemini's guide lists callback URL
patterns. Obtain the actual registered callback and prove exact matching with
the intended surface before any link. If either host cannot use the exact
registration and revocation profile, defer that host. Sites uses the
disconnected demo separately.

Use one exact `answer-context` grant for a fabricated “Demo Harbor” trip
with title and an approved synthetic field, a second “Demo Inland” trip with
no grant, and a second synthetic owner with a distinct issuer/subject pair.
For each host allow at most four chat prompts during a short pilot window:
search Demo Harbor, fetch its exact selected record, search for an absent
item, and try Demo Inland. Set and record separate discovery and tool-call
caps before linking. Expect only the granted projection, one source lookup
per permitted tool call, no publications for stale or unauthorized results,
and zero PAS model calls or write actions. Use the independent receiver
counters to distinguish new tool calls from host-cached text. Reserve extra
calls for an expressly approved revocation/relink control.

For each host, revoke the grant during the approved control and verify new lookups and
further publication fail. Confirm a stale selector and the ungranted trip
produce no result, and the dedicated API accepts no host token. Record
read-only search and fetch. Existing app-owned manual writes remain the way
to change records. The original native write-tool coverage is deferred.
At cleanup revoke the exact grant and client credential, unlink, disable
ingress, remove synthetic data per the approved retention policy and confirm
status from a new chat with the old grant. Revocation cannot recall bytes
already sent or stop every synchronous source read physically.

## Programmatic live feasibility

Hosted selection is `NO_GO`. The dated review records the [provider
comparison and evidence required to reopen admission](evidence/2026-12-02-free-first-readiness.md#hosted-feasibility).

| Provider | Documented capability | Admission gap |
| --- | --- | --- |
| Gemini Developer API | Same-model input counting is documented. The terms restrict the API to professional or business purposes and restrict unpaid data. Paid Services are required for making API clients available to users in the EEA, Switzerland or UK. [Terms](https://ai.google.dev/gemini-api/terms), [counting](https://ai.google.dev/gemini-api/docs/tokens), [billing](https://ai.google.dev/gemini-api/docs/billing), [limits](https://ai.google.dev/gemini-api/docs/rate-limits) | One pinned synthetic Gemini fixture. Personal PAS use is ineligible. A separately approved professional or business pilot still needs a supported account, region, model, no billing linkage or trial or credits, verified project quota and provider-side zero-charge proof. |
| Groq | Free service limits and a completion API are documented. [API reference](https://console.groq.com/docs/api-reference), [billing](https://console.groq.com/docs/billing-faqs), [limits](https://console.groq.com/docs/rate-limits) | PAS lacks an approved exact preflight counter for the request serializer and account-bound quota evidence. Post-response counts do not meet the preflight requirement. |
| Cloudflare Workers AI | The Free plan has a daily neuron allocation. Paid plans can charge beyond it, and some models require a paid billing method. [Pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/), [data usage](https://developers.cloudflare.com/workers-ai/platform/data-usage/) | PAS lacks both approved exact preflight counting and a verified model- and account-specific neuron reservation. |
| OpenRouter | Named zero-price variants and request-level endpoint selection and price controls are documented. [Rate limits](https://openrouter.ai/docs/api/reference/limits), [provider selection](https://openrouter.ai/docs/guides/routing/provider-selection) | Needs a fixed approved upstream endpoint, an exact preflight counter, and reviewed zero-charge enforcement for the exact operation and account. |
| Cerebras | The publicly documented new-account tier is an expiring $5 trial requiring a verified payment method. [Rate limits](https://inference-docs.cerebras.ai/support/rate-limits) | Recurring zero-charge access is unavailable under the documented tiers. |

If a compliant pilot is authorized, record the exact endpoint version, model,
serializer, counter, dedicated account and project, symbolic credential reference,
consent, approved sensitivity, quota units and windows, and the hard-free
attestation expiry. Confirm there is no paid overflow, billing linkage,
subscription proxy, credit or trial path. If the tier can change between
observation and execution and no independently accepted bound exists, keep
the route closed. For an eligible route, use only the approved synthetic input.
Observe one count, one generation, exact usage, zero replay sends and a
provider-side no-charge record. Exercise exhaustion with an approved
provider-supported test control. Stop on an ambiguous send, preserve its key
and hold, revoke the grant and credential, and disable the route. Do not
deliberately spend the allowance as an unauthorized quota test.

The first useful baseline is two distinct eligible Free native hosts and one
accepted real programmatic route. Two accepted hosted free APIs are tracked
separately. Each live row remains unaccepted. Hosting cost, local hardware
cost and production admission are separate owner decisions.
[Delivery and acceptance](delivery-and-acceptance.md)

## Local development pilot

The operator owns the reviewed build, GGUF, hardware, operating-system fence
and disposable stores. Follow the [local setup, commands and rollback](../harness-excellence/local-inference.md).
Keep the profile off until those inputs and the resource budget are approved.
For a single-turn acceptance run use a new normal PAS chat with one named
synthetic prompt. Budget one native tokenize and one completion, then verify
the same prepared token IDs, bounded output, native ledger and zero further
sends during recovery. Record socket owner, model/build hashes, cold startup,
latency, peak RAM/CPU, disk and usage. The separate three-arm task benchmark
uses its own call budget and provides per-arm trace observations.

## Decision record

Complete one packet per exact host/account or local/hosted route. Use opaque
references for credentials, accounts and source identities.

```text
Pilot ID and lane:
PAS commit/tree, package hashes, and run receipts:
Engineering readiness and independent verdict:
Operator/account ownership, rights, region, eligibility and verification date:
Host/surface/model/endpoint, operation and exact permitted recipient:
Issuer/client/resource and purpose-bound source or inference grant:
Named synthetic data and consent, retention settings and expiry:
Call cap, quota scope/units, hard no-charge proof:
Hosting/hardware budget and isolated verification topology:
Stop/disable/revoke/unlink/cleanup owner:
Owner decision and timestamp (APPROVE exact pilot / DEFER / REJECT):
Actual execution and acceptance (NOT_RUN until observed):
General release decision (separate):
```

## Optional subscription checks

Use the [subscription integration procedure](subscription-integration.md) to
inspect the separate native host, local plan and developer credit authorities.
The local plan candidate uses explicit original-key confirmation and pinned
fixture transport. Inspect its PAS status together with the matching protected
receipt. Treat expiry, changed authority and unknown delivery as reasons to stop
that turn. API credit acceptance tests end at eligibility and carry no spend
authority. Consult the [dated verification](evidence/2026-12-01-subscription-entitlements.md)
for native accounting, release holds and outstanding owner decisions.


### Inspect private fixture preferences

Leave the owner policy in `free_only` for zero optional allowance use. For an
authorized synthetic subscription test, write an exact custom route with the
current owner revision, then narrow it to the app and workspace. Inspect
`requires_preflight` for a selected strict-free fixture and
`owner_confirmation_required` for a current local offer. A missing choice
means the fixture lacks current authority or capacity. Check the exact route
revision, current registration and model observation, included-only controls,
app cap and quota evidence at their owning surfaces. The projection does not
refresh these observations.

An unsupported requested effort has no effective native setting. Proceed
with the direct fixture only when that is acceptable. Confirm a local offer
under its original key. For an uncertain receipt or expired proof use
original-key recovery with a fresh pairing. When no eligible route remains,
use the manual workflow. Paid credit eligibility remains read-only.

Run the offline local selection, confirmation, and recovery example from the
repository root.

```sh
TMPDIR=/dev/shm make backend-test-offline PLATFORM_PYTHON=backend/.venv/bin/python \
  BACKEND_TEST_ARGS='-q tests/test_chatgpt_local_turn.py -k included_plan_preview'
```

See the [capability and context witness](evidence/2026-12-01-inference-capabilities.md)
for the native strict-free example, measured context scenarios and release holds.
