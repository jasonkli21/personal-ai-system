# Strict-free programmatic inference preflight

The Gemini Developer API candidate runs in a private offline composition. PAS
serializes and accounts for requests and delivers them to an injected
`httpx.MockTransport`. Normal `legacy_gemini` selection returns a
configuration error before count. The default for local development remains
`INFERENCE_PROFILE=offline_fake` and `INFERENCE_COST_MODE=offline_fake`.
Local llama keeps its separate development-only configuration.

## Run the fixture

From a clean checkout with the locked backend environment, run:

```sh
backend/.venv/bin/python -B backend/scripts/offline_test_runner.py -q backend/tests/test_inference_execution.py
```

The executable [fixture configuration](../../backend/tests/test_inference_execution.py)
constructs the canonical `Settings`, `EndpointProfile`, `OwnerInferencePolicy`
and `RouteGrant`. It runs `compose_pair(settings, ledger, gemini_fixture=fixture)`
inside a verified synthetic request scope. There is no HTTP entry point or
environment setting that supplies the fixture.

| Configuration | Synthetic example and constraints |
| --- | --- |
| `AI_PROVIDER`, `AI_MODEL`, `INFERENCE_PROFILE`, `INFERENCE_COST_MODE` | `gemini`, `gemini-3.1-flash-lite`, `legacy_gemini`, `strict_free`. The model is explicit in the fixture. |
| `GEMINI_ACCOUNT_SCOPE_ID`, `GEMINI_CREDENTIAL_SCOPE_ID` | `test-account`, `gemini-primary-key`. The registry records `env:AI_API_KEY` as a symbolic reference. The fixture substitutes a fixed synthetic marker before adapter initialization. |
| `GEMINI_FREE_TIER_VERIFIED`, `GEMINI_PREFLIGHT_REFERENCE`, `GEMINI_PRIVACY_APPROVED`, `GEMINI_PRIVACY_MAX_SENSITIVITY` | `true`, `test:free`, `true`, `public`. These seed a configured slot. The higher-version profile overlay supplies the evidence below. |
| `GEMINI_COUNTER_COMPATIBILITY_VERIFIED`, `GEMINI_COUNTER_PREFLIGHT_REFERENCE` | `true`, `test:counter`. The exact counter ID is `gemini-count-tokens-v1` for serializer `gemini-content-v1` and runtime `litellm-1.102.2`. |
| `GEMINI_ENDPOINT_CONTEXT_LIMIT_TOKENS`, `GEMINI_ENDPOINT_OUTPUT_LIMIT_TOKENS` | `32768`, `4096` in the fixture. The requested bound and PAS safety margin further narrow the usable context. |
| `GEMINI_QUOTA_MEMBERSHIP_VERIFIED`, `GEMINI_QUOTA_BUCKETS` | `true` and canonical bucket records. The fixture uses a verified hourly request bucket in `test-project` shared by count, completion, and streaming. Its synthetic ceiling carries no provider limit claim. |
| `INFERENCE_ADDITIONAL_ENDPOINT_PROFILES` | A complete canonical `gemini:generation` replacement with a higher integer `profile_version`, `project_scope_id: "test-project"`, and `strict_free_attestation` with provenance `synthetic_test`, zero-cost and paid-overflow-excluded flags, and aware past/current timestamps in a window of at most 24 hours. |
| Exact owner and recipient authorization | An `inference-policy-v2` `free_only` policy allows the exact profile, model, account, credential, scope, recipient, and bounded text operation. The private app narrows to that route. A current grant binds the verified owner and actor to the exact payload digest and public, source-free, foreground use. The fixture also requires simulated adult and developer-use approval. |

Keep `EXTERNAL_PROVIDERS_KILL_SWITCH_ENABLED=true` to close the fixture gate.
Profile, quota and consent evidence references carry opaque IDs. Keep keys,
payloads and personal data out of the registry, logs and evidence records.

The selected pair reserves count and generation separately. Count reserves the
approved input ceiling and one request. Generation reserves the exact prepared
input, bounded output and its own request. Quota exhaustion stops the turn.

The private shared application fixture also joins the canonical route decision
and the same pinned transport. It assembles the allowlisted public input
locally, opens one bounded route, makes one claimed count, finalizes the exact
prepared digest, and makes one claimed completion. The router owns both
physical reservations, claims and settlements. The transport revalidates the
fixture grant and the current route at the mock boundary and returns validated
neutral usage. The joined completion is buffered before the consumer handler
publishes it. Original-key status and replay use the existing consumer contract.
The separate selected-pair SSE fixture exercises actual Gemini SSE parsing.
[Free-first operator runbook](free-first-operator-runbook.md)

## Live acceptance prerequisites

- Verify a dedicated eligible account/project, hard-free tier with no billing linkage or paid spillover, exact model/API/operation, no trial, auto-top-up or credit path, and actual project-wide quota windows and units.
- Obtain provider and independent approval for the exact app topology, credential owner, recipient, region, age and developer purpose. Keep Gemini unpaid inputs public and nonconfidential. Consumer use remains ineligible under the documented Developer API terms. Health, clinical work and private sources remain outside this candidate.
- Demonstrate eligible owner-controlled credential custody, current authorization and provider-side no-charge and exhaustion behavior. External tier can change after the last observation. Establish an independently accepted method that preserves the hard-free bound across that race.
- With separate authorization, validate the actual count/generate/stream wire on a compliant account using public synthetic inputs. Validate exact model revision, counting semantics, output/thought accounting, provider 429 behavior, durable original-key replay, cancellation, recovery and a zero-charge record.
- Require independent source and installed acceptance before enabling external inference. Groq and Workers AI need authoritative same-serializer preflight counts before they can enter normal selection. Workers AI also needs a verified model/account neuron reservation contract.

[Verification and provider references](https://github.com/jasonkli21/personal-ai-system/blob/5cb442fd162c0d878adb0b0c15fb9f30c80d9377/docs/context-inference-integration/evidence/2026-11-30-strict-free-inference.md)
