# Inference route policy

**DRAFT / NOT DEPLOYED.** This policy describes future route eligibility and billing requirements. Current implementation status is in [current state](../current-state.md). The production factory is not proof that an external free provider is available or authorized.

## Current behavior and default

The automatic `RoutingDecisionService.route()` currently accepts only automatic `STRICT_FREE` requests. The normal inference factory does not admit `explicit_paid`; SIWC uses a separately gated local bridge. Automatic subscription and paid route composition is future work and remains disabled. It must extend the same canonical endpoint registry, authorization, reservation/usage ledger, replay and dispatch lifecycle. Do not add a second router, bypass cost mode, or reclassify subscription/paid routes as free.

New owner policy is `free_only`. It opts into neither paid calls nor subscription allowance use. Routes are ordered user preferences, not provider permission. Eligibility is the intersection of immutable system/operator/provider rules, exact owner grant and recipient, current task capability/quality, account/price evidence and the app's narrowing request. Apps can narrow but never widen. A subscription-first order requires an explicit owner edit after that route is admitted.

If no verified free route exists, stop with an actionable, content-free `no_authorized_external_inference_route` state and zero provider sends. Distinguish these states:

| State | Meaning and behavior |
| --- | --- |
| `free_available` | At least one exact free endpoint is currently verified and eligible; normal strict-free selection may continue |
| `free_unverified` | A candidate lacks current evidence; do not call it |
| `free_exhausted` | Verified free capacity is unavailable/exhausted; stop or try another verified free route only |
| `offline_fake_test_only` | Synthetic local response for tests; never describe or account it as external inference |

Quota exhaustion does not trigger paid or plan fallback. A new account makes zero paid and subscription calls by default.

## Private strict-free execution witness

The [preflight fixture](strict-free-inference.md) validates exact `inference-policy-v2`
owner consent, current route grant, app narrowing, and verified synthetic profile
facts for a source-free public Gemini Developer API turn. It accounts separately
for count and generation. Normal selected-profile composition denies live Gemini
admission. Groq and Workers AI remain blocked by the exact preflight counter
requirement. No configuration flag grants live inference authority.

## Owner policy shape

The exact management document uses `inference-policy-v2`. This is the
default policy, with automatic evaluation of strict-free routes and no
optional fixture bindings.

```json
{
  "schema_version": "inference-policy-v2",
  "mode": "free_only",
  "routes": ["free_api"],
  "allow": [],
  "owner_monthly_cap_micros": null
}
```

The verified owner updates this document with the expected revision. A custom
policy may order `subscription` before `free_api` for display. Each of the at
most 16 allowed bindings names the exact profile version, model, credential
and account scope, recipient, app/workspace and operation. A billed binding
also requires a price revision and an owner monthly cap. Current profile,
grant, funding evidence and app narrowing still apply independently.

In the private fixture composition, strict-free offer selection uses the
canonical quality, deadline and quota inputs and the quota-aware deterministic
strategy. Its advisory quota read does not seed windows, reserve quota or
persist a routing decision. Execution reruns admission and accounts for each
physical attempt. The optional local plan offers use the explicit preview
entry point and require owner confirmation. Sorting these offers leaves each
execution entry point under its existing authority.

## SIWC eligibility is distinct from a preference

Three independent records must not be collapsed into a `plan_only` boolean:

1. **Owner preference:** this owner asks to use an eligible connected-app plan route for the exact app, operation and host, with separate explicit background consent.
2. **Provider-observed account/workspace/app evidence:** current account, workspace, model, usage state and whether included allowance can be exhausted without credits or another charge. Record evidence source, observation time, expiry and approver. Unknown or unobservable credit controls deny the route.
3. **Distribution and host eligibility:** verified connected-app/program approval and user control of the runtime and persistent credentials under current provider terms. A plan name or local byte/time limit is not evidence of no incremental spend or provider-side hard usage cap.

SIWC use must be user-controlled, for the authenticated user and connected application, never pooled. No charge or paid-upgrade prerequisite may gate eligible plan access. Credits and automatic purchases are separate charge paths. If zero incremental charge cannot be established, deny the candidate. See the [SIWC Terms](https://openai.com/policies/sign-in-with-chatgpt-terms/), [plan usage and credit controls](https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites), and current [provider limitations](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations). Unsupported provider fields such as `max_output_tokens` cannot be replaced by local truncation claims.

The local SIWC distribution is `BLOCKED_UNVERIFIED` pending exact app/user/workspace/host, program eligibility, credit settings, consent, serializer and terminal usage evidence. Generic PAS-managed multi-app execution is `BLOCKED_PENDING_APPROVAL` pending written authorization for that exact topology. No SIWC credentials belong on PAS centrally managed shared hosts.

## Holds, billing periods and dispatch lifecycle

Future paid calls must fit **both** independent limits:

- Owner budget: UTC calendar-month total across approved apps and payer accounts.
- Provider exposure: the specific payer account's actual provider billing period and its limit.

Both include committed spend, unsettled reservations and unknown sends from prior periods. If either billing calendar, enforced maximum, price, or account mapping is unavailable, paid dispatch denies. A promised hard cap requires evidence that the upstream charge cannot exceed the held maximum; a ledger alone cannot enforce unknown provider behavior. Keep USD micros and exact price revision pinned.

Lifecycle: `prepared → eligible/reserved → durable send claim → terminal` or `unknown`. A timeout, partial stream, disconnect, ambiguous 429, crash after claim, or lost receipt is unknown and remains pending reconciliation. Only authoritative proof of non-execution before send may release a hold and allow re-selection. No hidden SDK retry; unknown never falls back. Plan allowance records are distinct from the monetary ledger. Restore retains old holds, unknown-send fences and revocation epochs until independently reconciled.

## Candidate and accounting boundary

The private preference projection returns only the route class, allowed model label, fixture status and requested/effective effort. The underlying offer retains the exact account, registration, model, profile, recipient, policy revision and expiry. Reservation, claims, settlement and original-key recovery belong to the canonical execution lifecycle.

There is no hidden fallback. On zero eligible candidates, expose only the content-free state and required next action. Never expose private provider/account details through user-facing errors.
