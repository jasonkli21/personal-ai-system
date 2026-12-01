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

Run each row independently under a separately authorized eligible Free account.
Capture the account tier and date, surface, region, language, age eligibility,
connector availability, approved issuer/client/resource, prompt fixture ID,
lookup and publication counts, and result. Keep tokens, keys and raw payloads
out of the record. Both normal-chat checks are currently `NOT_RUN`.

| Host | Confirm before connecting | Actions in ordinary chat |
| --- | --- | --- |
| Claude Free | Custom remote MCP is documented with one custom connector on Free. Confirm a slot, actual account eligibility and supported OAuth registration. [Claude custom connectors](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) | In Settings → Connectors, add the approved HTTPS resource, authorize the exact client and start a new chat with the connector enabled. Verify bounded search, exact fetch, empty result, wrong-account denial, unlink and reconnect. |
| Gemini Free | The custom-app documentation requires age 18+, US location, a personal Google account and History enabled. Confirm actual Free availability and supported language. The user reviews retention and decides on History independently. [Custom apps](https://support.google.com/gemini/answer/17209137), [OAuth guide](https://developers.google.com/connected-apps/mcp/oauth) | In Gemini on the web, open Apps, add the approved MCP URL, and use the registered OAuth client details. In ordinary new chat, repeat the search, fetch, empty result and denial checks. Unlink and reconnect. Record mobile separately if approved. |

For each host, revoke the grant during a test and verify new lookups and
further publication fail. Confirm a stale selector and the ungranted trip
produce no result, and the dedicated API accepts no host token. Record
read-only search and fetch. Existing app-owned manual writes remain the way
to change records. The original native write-tool coverage is deferred.
At cleanup revoke the exact grant and client credential, unlink, disable
ingress, remove synthetic data per the approved retention policy and confirm
status from a new chat with the old grant. Revocation cannot recall bytes
already sent or stop every synchronous source read physically.

## Programmatic live feasibility

| Provider | Documented capability | Admission gap |
| --- | --- | --- |
| Gemini Developer API | Same-model input counting is documented. The terms restrict the API to professional or business purposes and restrict unpaid data. Paid Services are required for making API clients available to users in the EEA, Switzerland or UK. [Terms](https://ai.google.dev/gemini-api/terms), [counting](https://ai.google.dev/gemini-api/docs/tokens), [billing](https://ai.google.dev/gemini-api/docs/billing), [limits](https://ai.google.dev/gemini-api/docs/rate-limits) | One pinned synthetic Gemini fixture. Personal PAS use is ineligible. A separately approved professional or business pilot still needs a supported account, region, model, no billing linkage or trial or credits, verified project quota and provider-side zero-charge proof. |
| Groq | Free service limits and a completion API are documented. [API reference](https://console.groq.com/docs/api-reference), [billing](https://console.groq.com/docs/billing-faqs), [limits](https://console.groq.com/docs/rate-limits) | PAS lacks an approved exact preflight counter for the request serializer and account-bound quota evidence. Post-response counts do not meet the preflight requirement. |
| Cloudflare Workers AI | The Free plan has a daily neuron allocation. Paid plans can charge beyond it, and some models require a paid billing method. [Pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/), [data usage](https://developers.cloudflare.com/workers-ai/platform/data-usage/) | PAS lacks both approved exact preflight counting and a verified model- and account-specific neuron reservation. |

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

Two independently eligible native Free accounts and two actually accepted
free APIs remain the product target. No live API or normal-chat Free account
has been accepted. Hosting cost and production admission are separate owner
decisions. [Delivery and acceptance](delivery-and-acceptance.md)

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
