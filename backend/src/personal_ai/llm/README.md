# Inference

This package defines the provider-neutral generation, streaming, embedding, counting, attribution,
and preparation contracts used by services. Provider SDK and transport details stay behind adapters.

## Entry points and boundaries

- `__init__.py` and the contracts expose the shared inference interface.
- `litellm/` implements the pinned LiteLLM transport, request shaping, streaming, profiles, and attempt accounting.
- Product workflows depend on the neutral contracts; they should not import LiteLLM types.
- `personal_ai.llm.litellm` exposes the transport clients used by provider adapters.

Gateway and provider contract tests live in `backend/tests/test_litellm_gateway.py`, `backend/tests/test_llm_*.py`, and related usage tests. Offline fakes do not establish live provider compatibility.

## Operator-selected execution profiles

Normal API chat/context, research synthesis and the memory worker use
`execution.py`; the API caches one generation/count pair per request. This is a
closed installed factory catalog, not a router, plugin import path or public
provider-selection field. `AI_PROVIDER`/`AI_MODEL` still configure transport
settings; they no longer implicitly authorize the normal inference profile.

| Operator setting | Default / supported behavior |
| --- | --- |
| `INFERENCE_PROFILE` | `offline_fake`; also `offline_fake_alt` and development-only `local_llama`; `legacy_gemini` is held for live use, and Groq/Cloudflare lack approved exact counters |
| `INFERENCE_COST_MODE` | `offline_fake`; remote requires `strict_free`; `mostly_free_opt_in` and `explicit_paid` always deny because USD reservations/caps are absent |
| `INFERENCE_SUMMARY_PROFILE` | `disabled`; explicit same chat profile only |
| `INFERENCE_EXTRACTION_PROFILE` | `disabled`; legacy selection unavailable in normal composition |
| `INFERENCE_EMBEDDING_PROFILE` | `disabled`; reserved legacy selection remains unavailable pending an approved exact embedding-input counter |

Offline fakes need no credentials, examples or provider ledger/database. They
report distinct fake identities, exact local JSON-byte input units (serializer
the persisted local JSON counter identity), and estimated synthetic output usage. These units are
not a token bound for any remote model. Fake research retains its existing
literal-excerpt synthesizer and estimated local counter.

The private [strict-free preflight fixture](../../../../docs/context-inference-integration/strict-free-inference.md)
uses `legacy_gemini` with canonical endpoint, owner and app authorization and the
pinned LiteLLM GenerateContent serializer. Its synthetic profile and transport are
explicit Python inputs. The transport accepts only a mock handler and substitutes
a synthetic credential. The selected pair authorizes public source-free foreground
text, including bounded completion and streaming. Live selection and structured
inference are unavailable in this composition.

The fixture revalidates the endpoint, credential, owner grant, source scope and
kill switch at preparation and the physical-attempt boundary. Count reserves the
input ceiling, and generation reserves the exact prepared input plus the requested
output bound. Both consume a request from the project quota. Gemini reported
output includes thought tokens when present. Ambiguous sends retain unknown
reservations. Streaming revocation stops further PAS output. An in-flight
disclosure cannot be recalled.

Normal composition does not dispatch new memory embeddings. The original direct
Gemini embedder and persisted space (`google_genai`, configured model/dimensions,
L2, RETRIEVAL_DOCUMENT/RETRIEVAL_QUERY, v1) remain unchanged; existing compatibility
and mismatch checks still own persisted vectors. No fake vectors or re-embedding
fallback is installed. Legacy vector retrieval/extraction requiring an embedding
will be unavailable through normal composition; schema-3 lexical selection is
independent. Existing memory flags remain default-off.

Direct adapter constructors remain for compatibility tests and explicitly gated
provider evaluation/cascade paths. They are not normal workflow composition and
do not inherit operator-selected execution profiles admission merely by existing. Manual/connected external turns
retain their separate default-off explicit contracts. No adaptive/shadow promotion.

`make provider-isolation-check` runs an inspected offline suite in a macOS OS network sandbox
(including native TCP/IPv6/Unix probes) plus the Python audit fence. Other operating
systems need an equivalent OS fence; this target fails rather than silently
claiming native isolation. `make consumer-contract-check` separately exercises installed artifacts
and loopback HTTP; that legacy target's Python fence is not a native sandbox.

Rollback: stop/drain new sends; disable the selected profile or explicitly select the offline development profile for new local work. Reconcile original continuation/task keys;
retain unknown reservations, messages/branches, receipts, source fences and vector
identities. Never reinterpret an uncertain send as a reason to generate a new key.

## Private local inference

The `local_llama` profile is an explicit development-only option. The
[operator guide](../../../../docs/harness-excellence/local-inference.md) covers
private socket setup, the pinned native protocol, conservative usage limits,
and the synthetic evaluation command. The default inference profile remains
`offline_fake`.


## Automatic continuation effort

The [effort contract](../../../../docs/reasoning-engine/continuation-effort.md)
uses the installed generation and counter pair. Until trusted scope-specific
effort grants are installed, the selected runtime caps application, workspace
and user ceilings at `low`. The synthetic adapter parses the serialized bytes
at its E1 receiving boundary against an exact immutable profile proof. The
local adapter uses its existing bounded plain-completion protocol and
accounting. Hosted profiles have no eligible effort mapping or bounded opt-in
fallback.


Native effort proof binds the exact profile, SDK and operation. The resolver
rejects conflicting, expired and invalid evidence before mapping a setting,
and checks the selected output bound. The Gemini and SIWC fixtures use
direct text with unsupported native effort. Their local context estimates
are distinct from Gemini's accounted exact count and from SIWC's opaque
provider usage.
