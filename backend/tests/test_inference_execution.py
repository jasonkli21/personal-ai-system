"""provider isolation composition/admission abuse tests. All provider responses are synthetic."""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from pydantic import ValidationError

from personal_ai.applications.contracts import ApplicationContextRequest
from personal_ai.applications.registry import default_application_registry
from personal_ai.auth.contracts import AuthenticatedPrincipal
from personal_ai.auth.scope import (
    ApplicationScope,
    RequestScope,
    bind_request_scope,
    bind_verified_principal,
    reset_request_scope,
    reset_verified_principal,
)
from personal_ai.context import ContextAssembler
from personal_ai.entities import Conversation
from personal_ai.llm.client import ChatMessage, InferenceContext, ProviderIdentity
from personal_ai.llm.disclosure import bind_disclosure_guard
from personal_ai.llm.errors import (
    LLMError,
    LLMInvalidConfigurationError,
    LLMInvalidRequestError,
    LLMUnsupportedCapabilityError,
)
from personal_ai.llm.execution import (
    LocalFakeCounter,
    SelectedGeneration,
    SendAccounting,
    compose_memory,
    compose_pair,
    compose_summary,
)
from personal_ai.llm.fake import FakeLLMClient
from personal_ai.llm.preparation import prepare_bounded_input
from personal_ai.llm.strict_free import FIXTURE_KEY, GeminiFixture, payload_digest
from personal_ai.memory.extraction import MemoryCandidateExtractor
from personal_ai.routing.configured import build_initial_endpoint_profiles
from personal_ai.routing.owner_policy import (
    ExactRoute,
    OwnerInferencePolicy,
    OwnerInferenceSettings,
    RouteGrant,
)
from personal_ai.routing.registry import EndpointRegistry
from personal_ai.services import ChatTurnService
from personal_ai.settings import Settings
from personal_ai.storage import InMemoryConversationRepository, InMemoryMessageRepository
from personal_ai.usage.contracts import UsageAdmissionDenied
from personal_ai.usage.profiles import EndpointProfileResolver

CTX = InferenceContext("personal", "sensitive", "test-policy-v1")
MESSAGES = (ChatMessage("user", "Unicode: ☕ 漢字 😺 \" quotes \\ slash"),)

PUBLIC = InferenceContext("public", "public", "test-policy-v1")


def settings(**changes):
    return Settings(_env_file=None, ai_provider="fake", ai_model="unused", **changes)


@pytest.fixture
def anyio_backend():
    return "asyncio"


def scope():
    registration = default_application_registry().registration("personal_ai")
    return ApplicationContextRequest(
        scope=RequestScope(
            owner_id="local", acting_user_id="local", application_id="personal_ai", request_id="execution-test"
        ),
        definition=registration.definition,
    )


@pytest.mark.anyio
@pytest.mark.parametrize("profile", ["offline_fake", "offline_fake_alt"])
async def test_two_backends_use_canonical_chat_and_exact_local_count(profile):
    config = settings(inference_profile=profile)
    pair = compose_pair(config)
    conversations = InMemoryConversationRepository()
    messages = InMemoryMessageRepository(conversations)
    now = datetime.now(UTC)
    conversation = conversations.create(Conversation(
        id=uuid4(), owner_id="local", title="offline profile", created_at=now, updated_at=now
    ))
    service = ChatTurnService(
        conversations, messages, pair.generator, owner_id="local", application_context=scope(),
        model=pair.generator.identity.model_id, context_assembler=ContextAssembler(config, pair.counter),
    )
    events = [event async for event in service.send(conversation.id, "hello", request_id="execution-test")]
    assert events[-1].__class__.__name__ == "TurnCompleted"
    assert len(pair.generator.delegate.requests) == 1
    assert pair.generator.identity.provider_id == profile
    assert pair.counter.identity == pair.generator.identity
    assert pair.generator.delegate.generation_metadata[-1].usage.confidence == "estimated"
    from personal_ai.contracts.execution import ContinuationRequest

    request = ContinuationRequest.model_validate({
        "content": "continue with original key", "idempotency_key": str(uuid4()),
        "choice": {"mode": "automatic"},
    })
    first = [event async for event in service.continue_turn(conversation.id, request)]
    replay = [event async for event in service.continue_turn(conversation.id, request)]
    assert first[-1] == replay[-1]
    assert len(pair.generator.delegate.requests) == 2


def test_alternate_fake_cannot_be_selected_in_strict_free_mode():
    with pytest.raises(LLMInvalidConfigurationError, match="explicitly offline"):
        compose_pair(settings(inference_profile="offline_fake_alt", inference_cost_mode="strict_free"))


@pytest.mark.parametrize("profile", ["groq", "cloudflare_workers_ai", "evil.module:factory", ""])
def test_unapproved_missing_counters_and_factories_fail_before_send(profile):
    config = settings().model_copy(update={
        "inference_profile": profile,
        "inference_cost_mode": "strict_free",
        "groq_adapter_enabled": True,
        "groq_free_tier_verified": True,
        "cloudflare_adapter_enabled": True,
        "cloudflare_free_tier_verified": True,
    })
    with pytest.raises(LLMInvalidConfigurationError):
        compose_pair(config)


@pytest.mark.parametrize("mode", ["explicit_paid", "mostly_free_opt_in"])
def test_paid_modes_disabled_even_with_operator_selection(mode):
    with pytest.raises(LLMInvalidConfigurationError, match="monetary"):
        compose_pair(settings(inference_cost_mode=mode))


def test_missing_counter_mismatched_identity_and_estimates_never_relax_strict_contract():
    from personal_ai.context.tokens import EstimatedTokenCounter

    pair = compose_pair(settings())
    for counter in [None, EstimatedTokenCounter(), LocalFakeCounter(ProviderIdentity("other", "m", "s"))]:
        with pytest.raises(LLMInvalidRequestError):
            SelectedGeneration(pair.generator.delegate, counter, settings())
    with pytest.raises(LLMInvalidRequestError, match="budget"):
        prepare_bounded_input(
            MESSAGES, pair.counter, generator=pair.generator, input_limit=1, inference_context=CTX
        )
    with pytest.raises(LLMInvalidRequestError):
        pair.counter.count(MESSAGES)


def test_local_serialization_covers_unicode_roles_and_schema():
    pair = compose_pair(settings())
    schema = {"type": "object", "properties": {"文字": {"type": "string"}}}
    count = pair.counter.count(MESSAGES, response_schema=schema, inference_context=CTX)
    assert count.tokens == len(json.dumps({
        "messages": [(m.role, m.content) for m in MESSAGES], "schema": schema,
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())
    assert count.confidence == "authoritative" and count.provider_id == "offline_fake"


def test_summary_and_memory_are_explicit_no_gemini_construction():
    config = settings()
    pair = compose_pair(config)
    assert compose_summary(config, pair) is None
    assert compose_memory(config) is None
    assert compose_summary(config.model_copy(update={
        "inference_summary_profile": "offline_fake"
    }), pair).generator is pair.generator
    with pytest.raises(LLMInvalidConfigurationError):
        compose_summary(config.model_copy(update={"inference_summary_profile": "legacy_gemini"}), pair)
    memory = compose_memory(settings(memory_enabled=True))
    with pytest.raises(LLMUnsupportedCapabilityError):
        memory.embed(["private input"], inference_context=CTX)
    with pytest.raises(LLMUnsupportedCapabilityError):
        memory.extract([], timeout=1, inference_context=CTX)


def test_extraction_checks_capability_before_counter_disclosure():
    generator = FakeLLMClient(supports_structured=False)
    class NoCounter:
        def count(self, *args, **kwargs):
            raise AssertionError("source disclosed to counter")
    from personal_ai.evaluation.memory import build_fixture, load_fixtures

    active = build_fixture(load_fixtures()[0])[4][0]
    with pytest.raises(LLMUnsupportedCapabilityError):
        MemoryCandidateExtractor(settings(), generator, NoCounter()).extract(
            active, timeout=10, inference_context=CTX
        )


class Ledger:
    """Test spy for the existing accounting port, not an alternate runtime ledger."""
    def __init__(self, registry):
        self.endpoint_profile_resolver = EndpointProfileResolver(registry)
        self.invocations, self.attempts, self.results = [], [], []
        self.denial = None

    def begin_invocation(self, invocation):
        self.invocations.append(invocation)

    def reserve_attempt(self, invocation, attempt, *, max_attempts):
        if self.denial:
            raise UsageAdmissionDenied(self.denial)
        self.attempts.append((invocation, attempt))
        return attempt

    def settle_attempt(self, invocation, attempt, result):
        self.results.append(result)

    def complete_invocation(self, *args, **kwargs):
        pass


@pytest.fixture
def legacy():
    principal = AuthenticatedPrincipal("synthetic-issuer", "synthetic-actor", "test-owner", None, 0, True)
    principal_token = bind_verified_principal(principal)
    request_token = bind_request_scope(RequestScope(
        owner_id="test-owner", acting_user_id="synthetic-issuer|synthetic-actor", request_id="fixture",
    ))
    try:
        yield gemini_fixture_pair
    finally:
        reset_request_scope(request_token)
        reset_verified_principal(principal_token)


def gemini_fixture_settings(*, quota_limit=1000, quota_buckets=None, **changes):
    default_quota_buckets = [{
        "bucket_id": "test:requests", "authority_scope_id": "test-project",
        "operations": ["token_counting", "bounded_generation", "streaming"],
        "unit": "requests", "source": "operator_attestation", "confidence": "verified",
        "evidence_reference": "test:quota", "limit": quota_limit, "window_seconds": 3600,
    }]
    config = Settings(
        _env_file=None, ai_provider="gemini", ai_model="gemini-3.1-flash-lite", ai_api_key="synthetic",
        inference_profile="legacy_gemini", inference_cost_mode="strict_free",
        gemini_account_scope_id="test-account", gemini_free_tier_verified=True,
        gemini_privacy_approved=True, gemini_privacy_max_sensitivity="public",
        gemini_preflight_reference="test:free", gemini_counter_compatibility_verified=True,
        gemini_counter_preflight_reference="test:counter", gemini_quota_membership_verified=True,
        gemini_endpoint_context_limit_tokens=32768, gemini_endpoint_output_limit_tokens=4096,
        gemini_quota_buckets=(
            default_quota_buckets if quota_buckets is None else quota_buckets
        ),
    )
    profile = build_initial_endpoint_profiles(config)[0].model_dump(mode="json")
    now = datetime.now(UTC)
    profile["strict_free_attestation"].update({
        "source": "synthetic_test",
        "verified_at": (now - timedelta(minutes=1)).isoformat(),
        "valid_until": (now + timedelta(hours=1)).isoformat(),
    })
    profile["project_scope_id"] = "test-project"
    profile.update(changes)
    config = config.model_copy(update={"inference_additional_endpoint_profiles": [
        {**profile, "profile_version": 2}
    ]})
    return config


def gemini_fixture_pair(
    *, payload=MESSAGES, usage_factory=None, quota_limit=1000, quota_buckets=None, **changes
):
    config = gemini_fixture_settings(
        quota_limit=quota_limit, quota_buckets=quota_buckets, **changes,
    )
    now = datetime.now(UTC)
    registry = EndpointRegistry(build_initial_endpoint_profiles(config))
    ledger = Ledger(registry)
    profile = next(p for p in registry.profiles if p.provider_id == "gemini")
    route = ExactRoute(
        route_class="free_api", profile=profile.ref, model=profile.model_id,
        credential=profile.credential_scope_id, account=profile.account_scope_id,
        recipient="gemini-developer-fixture", scope=ApplicationScope(),
        operation="bounded_generation", price_revision=None,
    )
    policy = OwnerInferencePolicy(
        schema_version="inference-policy-v2", mode="free_only", routes=("free_api",),
        allow=(route,), owner_monthly_cap_micros=None,
    )
    ledger.policy = policy.model_dump_json().encode()
    ledger.grants = (RouteGrant(
        route=route, owner_id="test-owner", actor_id="synthetic-issuer|synthetic-actor",
        payload_sha256=payload_digest(payload, None), valid_until=now + timedelta(hours=1),
        maximum_sensitivity="public", operator_enabled=True, credential_owner_verified=True,
        installation_verified=True, privacy_region_verified=True, prepared_fields_verified=True,
        counter_verified=True, source_free=True, foreground=True,
    ),)
    fixture = GeminiFixture(
        OwnerInferenceSettings(
            SimpleNamespace(read=lambda owner: (1, ledger.policy)), registry, is_member=lambda _: False,
        ),
        route, lambda: ledger.grants, frozenset({route}), httpx.MockTransport(response),
        developer_use_verified=True, adult_use_verified=True,
    )
    usage = usage_factory(registry) if usage_factory is not None else ledger
    return config, ledger, compose_pair(config, usage, gemini_fixture=fixture)


def install_transport(pair, handler):
    pair.counter.delegate._sync_transport_factory = lambda: httpx.MockTransport(handler)
    pair.generator.delegate._sync_transport_factory = lambda: httpx.MockTransport(handler)
    pair.generator.delegate._async_transport_factory = lambda: httpx.MockTransport(handler)


def response(request):
    if request.url.path.endswith(":countTokens"):
        return httpx.Response(200, json={"totalTokens": 35})
    return httpx.Response(200, json={
        "modelVersion": "gemini-3.1-flash-lite",
        "candidates": [{"content": {"role": "model", "parts": [{"text": "done"}]}, "finishReason": "STOP"}],
        "usageMetadata": {"promptTokenCount": 35, "candidatesTokenCount": 1, "totalTokenCount": 36},
    })


def test_explicit_legacy_uses_separate_count_and_generation_attempts_and_prepared_reservations(
    monkeypatch, legacy,
):
    # This case verifies reservation topology. Time-bound send denial is
    # exercised by the deadline cases, independently of provider import time.
    monkeypatch.setattr("personal_ai.llm.execution.monotonic", lambda: 0.0)
    _, ledger, pair = legacy()
    calls = []
    def handler(request):
        calls.append(request.url.path)
        return response(request)
    install_transport(pair, handler)
    result = pair.generator.complete(MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC)
    assert result.text == "done" and result.metadata.identity.provider_id == "gemini"
    assert len(calls) == len(ledger.attempts) == 2
    assert [i.operation for i, _ in ledger.attempts] == ["token_counting", "bounded_generation"]
    assert [a.reserved_tokens for _, a in ledger.attempts] == [32768, 45]
    assert ledger.results[-1].usage_confidence == "exact"


def test_fixture_requires_operation_specific_project_quota_membership(legacy):
    buckets = [
        {
            "bucket_id": "test:count-requests", "authority_scope_id": "test-project",
            "operations": ["token_counting"], "unit": "requests",
            "source": "operator_attestation", "confidence": "verified",
            "evidence_reference": "test:count-quota", "limit": 100, "window_seconds": 3600,
        },
        {
            "bucket_id": "test:generation-requests", "authority_scope_id": "test-project",
            "operations": ["bounded_generation", "streaming"], "unit": "requests",
            "source": "operator_attestation", "confidence": "verified",
            "evidence_reference": "test:generation-quota", "limit": 100,
            "window_seconds": 3600,
        },
    ]
    _, ledger, pair = legacy(quota_buckets=buckets)
    paths = []
    install_transport(pair, lambda request: (paths.append(request.url.path), response(request))[1])
    result = pair.generator.complete(
        MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC
    )
    assert result.require_success().text == "done"
    assert paths == [
        "/v1beta/models/gemini-3.1-flash-lite:countTokens",
        "/v1beta/models/gemini-3.1-flash-lite:generateContent",
    ]
    assert [invocation.operation for invocation, _ in ledger.attempts] == [
        "token_counting", "bounded_generation"
    ]

    _, denied_ledger, denied_pair = legacy(quota_buckets=buckets[:1])
    install_transport(denied_pair, lambda _: pytest.fail("generation without quota membership"))
    with pytest.raises(LLMError):
        denied_pair.generator.complete(
            MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC
        )
    assert not denied_ledger.invocations and not denied_ledger.attempts


@pytest.mark.parametrize("usage", [
    {"promptTokenCount": 35, "candidatesTokenCount": 0, "totalTokenCount": 35},
    {"promptTokenCount": 35, "candidatesTokenCount": 0, "thoughtsTokenCount": 2, "totalTokenCount": 37},
])
def test_fixture_rejects_nonempty_completion_without_candidate_usage(legacy, usage):
    _, ledger, pair = legacy()
    paths = []

    def handle(request):
        paths.append(request.url.path)
        if request.url.path.endswith(":countTokens"):
            return response(request)
        body = response(request).json()
        body["usageMetadata"] = usage
        return httpx.Response(200, json=body)

    install_transport(pair, handle)
    with pytest.raises(LLMError):
        pair.generator.complete(MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC)
    assert len(paths) == len(ledger.attempts) == 2
    assert [result.outcome for result in ledger.results] == ["success", "unknown"]


@pytest.mark.parametrize(
    "case", ["regressive", "decreasing_thoughts", "malformed", "missing_final"]
)
def test_strict_gemini_parser_rejects_inconsistent_stream_usage(legacy, case):
    from personal_ai.llm.errors import LLMInvalidResponseError
    from personal_ai.llm.litellm.streaming import _parse_generation_wire

    _, _, pair = legacy()
    profile = pair.generator.delegate._profile
    first = {
        "modelVersion": "gemini-3.1-flash-lite",
        "candidates": [{"content": {"parts": [{"text": "partial"}]}}],
        "usageMetadata": {
            "promptTokenCount": 35, "candidatesTokenCount": 20, "totalTokenCount": 55,
        },
    }
    final = {
        "modelVersion": "gemini-3.1-flash-lite",
        "candidates": [{
            "content": {"role": "model", "parts": [{"text": "done"}]},
            "finishReason": "STOP",
        }],
        "usageMetadata": {
            "promptTokenCount": 35, "candidatesTokenCount": 1, "totalTokenCount": 36,
        },
    }
    if case == "decreasing_thoughts":
        first["usageMetadata"].update(
            candidatesTokenCount=1, thoughtsTokenCount=20, totalTokenCount=56,
        )
        final["usageMetadata"].update(thoughtsTokenCount=2, totalTokenCount=38)
    elif case == "malformed":
        first["usageMetadata"]["candidatesTokenCount"] = "unknown"
    elif case == "missing_final":
        del final["usageMetadata"]

    with pytest.raises(LLMInvalidResponseError):
        raw = "".join(f"data: {json.dumps(item)}\n\n" for item in (first, final))
        raw += "data: [DONE]\n\n"
        _parse_generation_wire(
            profile, raw.encode(), streaming=True, require_completed=True, include_thoughts=True
        )


def test_strict_gemini_parser_accepts_monotone_usage_with_thoughts(legacy):
    from personal_ai.llm.litellm.streaming import _parse_generation_wire

    _, _, pair = legacy()
    payload = {
        "modelVersion": "gemini-3.1-flash-lite",
        "candidates": [{
            "content": {"role": "model", "parts": [{"text": "done"}]},
            "finishReason": "STOP",
        }],
        "usageMetadata": {
            "promptTokenCount": 35, "candidatesTokenCount": 1,
            "thoughtsTokenCount": 2, "totalTokenCount": 38,
        },
    }
    raw = f"data: {json.dumps(payload)}\n\ndata: [DONE]\n\n".encode()
    wire = _parse_generation_wire(
        pair.generator.delegate._profile,
        raw,
        streaming=True,
        require_completed=True,
        include_thoughts=True,
    )
    assert wire.status == "success"
    assert wire.usage is not None and wire.usage.output_tokens == 3


@pytest.mark.parametrize("change", [
    {"enabled": False}, {"tier_verified": False}, {"cost_class": "UNKNOWN"},
    {"strict_free_enabled": False}, {"data_use_policy": {"status": "unknown"}},
    {"data_use_policy": {"status": "approved", "max_sensitivity": "sensitive", "policy_reference": "test:p"}},
    {"quota_membership": "unknown"},
])
def test_strict_free_and_privacy_denial_precedes_count_network(change, legacy):
    _, ledger, pair = legacy(**change)
    install_transport(pair, lambda request: pytest.fail("unexpected network disclosure"))
    with pytest.raises((LLMError, ValueError, RuntimeError)):
        pair.generator.complete(MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC)
    assert not ledger.attempts


def test_stale_attestation_and_policy_change_after_count_block_generation(legacy):
    _, ledger, pair = legacy()
    profile = pair.generator.admission.profile
    expired = profile.strict_free_attestation.model_copy(update={
        "valid_until": datetime.now(UTC) - timedelta(seconds=1),
        "verified_at": datetime.now(UTC) - timedelta(hours=1),
    })
    pair.generator.admission.profile = profile.model_copy(update={"strict_free_attestation": expired})
    with pytest.raises((LLMError, RuntimeError)):
        pair.counter.count(MESSAGES, inference_context=PUBLIC)
    pair.generator.admission.profile = profile
    # Model a policy revision at exactly the count/send boundary.
    registry = ledger.endpoint_profile_resolver.registry
    def changed(request):
        registry.upsert(profile.model_copy(update={"enabled": False, "profile_version": 3}))
        return response(request)
    install_transport(pair, changed)
    with pytest.raises((LLMError, RuntimeError)):
        pair.generator.complete(MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC)
    assert len(ledger.attempts) == 1
    assert not next(p for p in registry.profiles if p.provider_id == "gemini").enabled


@pytest.mark.parametrize("denial", ["provider_quota_exhausted", "provider_outcome_unresolved"])
def test_reservation_denial_has_no_physical_send(denial, legacy):
    _, ledger, pair = legacy()
    ledger.denial = denial
    install_transport(pair, lambda request: pytest.fail("send after quota denial"))
    with pytest.raises(LLMError):
        pair.generator.complete(MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC)
    assert not ledger.attempts


def test_physical_accounting_requires_current_bound_authority(legacy):
    _, ledger, _ = legacy()
    with pytest.raises(LLMInvalidRequestError):
        SendAccounting(ledger).reserve_attempt(SimpleNamespace(), SimpleNamespace(), max_attempts=1)


def test_rotated_secret_cannot_reuse_composed_account_attestation(legacy):
    from pydantic import SecretStr

    config, _ledger, pair = legacy()
    config.ai_api_key = SecretStr("rotated-synthetic-key")
    with pytest.raises(LLMInvalidConfigurationError, match="credential changed"):
        pair.counter.count(MESSAGES, inference_context=PUBLIC)


@pytest.mark.anyio
async def test_source_revocation_during_additional_generation_count_blocks_send():
    pair = compose_pair(settings())
    current = True
    old = pair.counter.delegate.count
    def count(*args, **kwargs):
        nonlocal current
        result = old(*args, **kwargs)
        current = False
        return result
    pair.counter.delegate.count = count
    def guard():
        if not current:
            raise LLMInvalidRequestError("source revoked")
    with bind_disclosure_guard(guard), pytest.raises(LLMInvalidRequestError):
        _ = [event async for event in pair.generator.stream_events(
            MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC
        )]
    assert not pair.generator.delegate.requests


@pytest.mark.anyio
async def test_invalid_terminal_and_concurrent_profiles_keep_one_send_each():
    async def run(profile):
        pair = compose_pair(settings(inference_profile=profile))
        pair.generator.delegate.include_terminal = False
        with pytest.raises(LLMError):
            _ = [delta async for delta in pair.generator.stream_bounded(
                MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC
            )]
        assert len(pair.generator.delegate.requests) == 1
        return pair.generator.identity
    identities = await asyncio.gather(run("offline_fake"), run("offline_fake_alt"))
    assert identities[0] != identities[1]


def test_operator_profile_enum_rejects_dynamic_import():
    with pytest.raises(ValidationError):
        settings(inference_profile="module:factory")


@pytest.mark.parametrize("failure", [429, 503, "timeout"])
def test_ancillary_failure_never_falls_back_or_sends_generation(failure, legacy):
    _, ledger, pair = legacy()
    calls = []
    def handler(request):
        calls.append(request.url.path)
        if failure == "timeout":
            raise httpx.ReadTimeout("secret diagnostic")
        return httpx.Response(failure, json={"error": {"message": "secret diagnostic"}})
    install_transport(pair, handler)
    with pytest.raises(LLMError) as raised:
        pair.generator.complete(MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC)
    assert "secret diagnostic" not in str(raised.value)
    assert len(calls) == len(ledger.attempts) == 1
    assert calls[0].endswith(":countTokens")


def test_policy_revocation_after_preparation_before_physical_reservation_blocks_generation(legacy):
    _, ledger, pair = legacy()
    calls = []
    install_transport(pair, lambda request: (calls.append(request.url.path), response(request))[1])
    registry = ledger.endpoint_profile_resolver.registry
    def revoked_transport():
        profile = pair.generator.admission.profile
        registry.upsert(profile.model_copy(update={"profile_version": 3, "enabled": False}))
        return httpx.MockTransport(lambda _: pytest.fail("generation disclosure after revocation"))
    pair.generator.delegate._sync_transport_factory = revoked_transport
    with pytest.raises(LLMError):
        pair.generator.complete(MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC)
    assert len(ledger.attempts) == len(calls) == 1


@pytest.mark.parametrize("interval", ["expired", "unknown", "future"])
def test_attestation_time_is_required_and_current_before_counter(interval, legacy):
    _, ledger, pair = legacy()
    profile = pair.generator.admission.profile
    now = datetime.now(UTC)
    times = {
        "expired": {"verified_at": now - timedelta(hours=2), "valid_until": now - timedelta(hours=1)},
        "unknown": {"verified_at": None, "valid_until": None},
        "future": {"verified_at": now + timedelta(hours=1), "valid_until": now + timedelta(hours=2)},
    }[interval]
    profile = profile.model_copy(update={
        "strict_free_attestation": profile.strict_free_attestation.model_copy(update=times)
    })
    pair.generator.admission.profile = profile
    ledger.endpoint_profile_resolver.registry = EndpointRegistry([profile])
    install_transport(pair, lambda _: pytest.fail("counter disclosure with stale free facts"))
    with pytest.raises(LLMError):
        pair.counter.count(MESSAGES, inference_context=PUBLIC)
    assert not ledger.attempts


def test_summary_has_distinct_usage_task_and_own_exact_count(legacy):
    from personal_ai.context.assembler import summary_request
    from personal_ai.evaluation.context import build_fixture, load_fixtures

    source = build_fixture(load_fixtures()[0])[0][:2]
    config, ledger, pair = legacy(payload=summary_request(source, None))
    config = config.model_copy(update={"inference_summary_profile": "legacy_gemini"})
    draft = compose_summary(config, pair).summarize(source, None, inference_context=PUBLIC)
    assert draft.attribution.identity == pair.generator.identity
    assert [i.operation for i, _ in ledger.attempts] == ["token_counting", "bounded_generation"]
    assert all(i.task_id == "conversation_summary" for i, _ in ledger.attempts)


def test_structured_call_cannot_be_downgraded_to_plain_generation_by_null_schema():
    pair = compose_pair(settings())
    with pytest.raises(LLMInvalidRequestError):
        pair.generator.generate_structured(
            MESSAGES, response_schema=None, max_output_tokens=10, timeout_seconds=10,
            inference_context=CTX,
        )
    assert not pair.generator.delegate.requests


def test_summary_retains_full_preparation_sensitivity():
    from personal_ai.context.deadline import DeadlineCounter
    from personal_ai.context.tokens import FakeTokenCounter
    from personal_ai.evaluation.context import build_fixture, load_fixtures

    config = settings(summary_trigger_tokens=1)
    counter = DeadlineCounter(FakeTokenCounter(), None, InferenceContext("sensitive", "sensitive", "v1"))
    seen = []
    class Summary:
        def summarize(self, source, prior, *, inference_context):
            seen.append(inference_context)
            raise LLMInvalidRequestError("test stops before generation")
    assembler = ContextAssembler(config, counter, summarizer=Summary())
    history = build_fixture(load_fixtures()[0])[0]
    assembler._refresh(
        history, SimpleNamespace(selected_message_ids=()), None, [], application_context=scope()
    )
    assert seen and seen[0].effective_sensitivity == "sensitive"


@pytest.mark.anyio
async def test_selected_stream_cancellation_closes_single_delegate_without_retry():
    pair = compose_pair(settings())
    started, closed = asyncio.Event(), asyncio.Event()
    sends = []
    async def blocked(messages, **kwargs):
        sends.append(messages)
        try:
            from personal_ai.llm.client import GenerationEvent

            yield GenerationEvent.text_delta("partial")
            started.set()
            await asyncio.Event().wait()
        finally:
            closed.set()
    pair.generator.delegate.stream_events = blocked
    async def consume():
        return [event async for event in pair.generator.stream_events(
            MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=CTX
        )]
    pending = asyncio.create_task(consume())
    await asyncio.wait_for(started.wait(), 3)
    pending.cancel()
    with pytest.raises(asyncio.CancelledError):
        await pending
    assert closed.is_set() and len(sends) == 1


def test_operator_config_cannot_activate_live_gemini(legacy):
    config, ledger, pair = legacy()
    with pytest.raises(LLMInvalidConfigurationError, match="live strict-free"):
        compose_pair(config, ledger)
    fixture = pair.generator.admission.fixture
    from dataclasses import replace

    with pytest.raises(LLMInvalidConfigurationError, match="live strict-free"):
        compose_pair(config, ledger, gemini_fixture=replace(fixture, transport=httpx.HTTPTransport()))
    assert not ledger.invocations and not ledger.attempts


def test_fixture_wire_preserves_roles_model_and_exact_prepared_content(legacy):
    messages = (
        ChatMessage("system", "Compare two public shapes."),
        ChatMessage("user", "△ and ○"),
        ChatMessage("assistant", "Different."),
        ChatMessage("user", "Repeat."),
    )
    _, ledger, pair = legacy(payload=messages)
    seen = []

    def observe(request):
        seen.append((request.url, json.loads(request.content)))
        assert request.headers["x-goog-api-key"] == FIXTURE_KEY
        assert "synthetic" not in str(request.url)
        return response(request)

    install_transport(pair, observe)
    result = pair.generator.complete(
        messages, max_output_tokens=10, timeout_seconds=15, inference_context=PUBLIC,
    )
    assert result.require_success().text == "done"
    (count_url, count_request), (generate_url, generate_request) = seen
    assert count_url == "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:countTokens"
    assert generate_url == "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent"
    counted = count_request["generateContentRequest"]
    assert counted["model"] == "models/gemini-3.1-flash-lite"
    assert generate_request.get("system_instruction", generate_request.get("systemInstruction")) == counted["system_instruction"]
    assert generate_request["contents"] == counted["contents"]
    assert "△" in json.dumps(counted, ensure_ascii=False)
    assert "tools" not in counted and "tools" not in generate_request
    assert generate_request["generationConfig"]["max_output_tokens"] == 10
    assert [i.owner_id for i, _ in ledger.attempts] == ["test-owner"] * 2
    assert [i.endpoint.account_scope_id for i, _ in ledger.attempts] == ["test-account"] * 2
    assert len(set(result.metadata.attempt_ids)) == 1


def test_fixture_delegate_cannot_send_without_selected_wrapper_authority(legacy):
    _, ledger, pair = legacy()
    calls = []
    install_transport(pair, lambda request: (calls.append(request.url.path), response(request))[1])

    with pytest.raises(LLMError):
        pair.generator.delegate.complete(
            MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC
        )

    assert not calls and not ledger.attempts


@pytest.mark.parametrize("denial", [
    "owner", "actor", "app", "recipient", "policy", "expired_grant", "region",
    "payload", "sources", "personal", "operator", "schema", "quota_unit", "project",
    "adult", "purpose", "evidence_source", "wide_evidence",
])
def test_fixture_requires_current_exact_authority_before_any_attempt(legacy, denial):
    from contextlib import ExitStack
    from dataclasses import replace

    overlay = {}
    if denial == "project":
        overlay["project_scope_id"] = "different-project"
    if denial in {"evidence_source", "wide_evidence"}:
        _, _, positive = legacy()
        evidence = positive.generator.admission.profile.strict_free_attestation.model_dump(mode="json")
        if denial == "evidence_source":
            evidence["source"] = "operator_preflight"
        else:
            evidence["valid_until"] = (datetime.now(UTC) + timedelta(days=3)).isoformat()
        overlay["strict_free_attestation"] = evidence
    if denial == "quota_unit":
        _, _, positive = legacy()
        quota = positive.generator.admission.profile.quota_buckets[0]
        overlay["quota_buckets"] = [quota.model_dump(mode="json") | {"unit": "neurons"}]
    config, ledger, pair = legacy(**overlay)
    messages, context = MESSAGES, PUBLIC
    grant = ledger.grants[0]
    install_transport(pair, lambda _: pytest.fail("provider disclosure without fixture authority"))
    with ExitStack() as stack:
        if denial == "owner":
            ledger.grants = (grant.model_copy(update={"owner_id": "another-owner"}),)
        elif denial == "actor":
            ledger.grants = (grant.model_copy(update={"actor_id": "another-actor"}),)
        elif denial == "app":
            ledger.grants = (grant.model_copy(update={"route": grant.route.model_copy(
                update={"scope": ApplicationScope(application_id="travel")}
            )}),)
        elif denial == "recipient":
            ledger.grants = (grant.model_copy(update={"route": grant.route.model_copy(
                update={"recipient": "other-recipient"}
            )}),)
        elif denial == "policy":
            ledger.policy = None
        elif denial == "expired_grant":
            ledger.grants = (grant.model_copy(update={"valid_until": datetime.now(UTC)}),)
        elif denial == "region":
            ledger.grants = (grant.model_copy(update={"privacy_region_verified": False}),)
        elif denial == "payload":
            messages = (ChatMessage("user", "Different prompt."),)
        elif denial == "sources":
            stack.enter_context(bind_disclosure_guard(lambda: None, source_references=("source",)))
        elif denial == "personal":
            context = CTX
        elif denial == "operator":
            config.external_providers_kill_switch_enabled = True
        elif denial in {"adult", "purpose"}:
            admission = pair.generator.admission
            denied_fact = "adult_use_verified" if denial == "adult" else "developer_use_verified"
            admission.fixture = replace(admission.fixture, **{denied_fact: False})
        elif denial == "schema":
            with pytest.raises(LLMError):
                pair.generator.generate_structured(
                    messages, response_schema={"type": "object"}, max_output_tokens=10,
                    timeout_seconds=10, inference_context=context,
                )
        if denial != "schema":
            with pytest.raises(LLMError):
                pair.generator.complete(
                    messages, max_output_tokens=10, timeout_seconds=10, inference_context=context,
                )
    assert not ledger.invocations and not ledger.attempts


@pytest.mark.parametrize("failure", ["429", "timeout", "usage", "thoughts"])
def test_after_generation_send_ambiguity_retains_unknown_reservation(legacy, failure):
    _, ledger, pair = legacy()
    paths = []

    def handle(request):
        paths.append(request.url.path)
        if request.url.path.endswith(":countTokens"):
            return response(request)
        if failure == "429":
            return httpx.Response(429)
        if failure == "timeout":
            raise httpx.ReadTimeout("provider detail")
        body = response(request).json()
        if failure == "usage":
            del body["usageMetadata"]
        else:
            body["usageMetadata"].update(thoughtsTokenCount=10, totalTokenCount=46)
        return httpx.Response(200, json=body)

    install_transport(pair, handle)
    with pytest.raises(LLMError):
        pair.generator.complete(MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC)
    assert len(paths) == len(ledger.attempts) == 2
    assert [result.outcome for result in ledger.results] == ["success", "unknown"]


@pytest.mark.anyio
@pytest.mark.parametrize("revoke", [False, True])
async def test_fixture_stream_delivers_bounded_usage_or_stops_on_revocation(legacy, revoke):
    from contextlib import aclosing

    _, ledger, pair = legacy()
    paths = []

    def handle(request):
        paths.append(request.url.path)
        if request.url.path.endswith(":countTokens"):
            return response(request)
        data = response(request).json()
        data["usageMetadata"].update(thoughtsTokenCount=2, totalTokenCount=38)
        return httpx.Response(
            200, headers={"content-type": "text/event-stream"}, text=f"data: {json.dumps(data)}\n\n",
        )

    install_transport(pair, handle)
    async with aclosing(pair.generator.stream_events(
        MESSAGES, max_output_tokens=10, timeout_seconds=15, inference_context=PUBLIC,
    )) as stream:
        assert (await anext(stream)).delta == "done"
        if revoke:
            ledger.policy = None
            with pytest.raises(LLMError):
                await anext(stream)
        else:
            assert (await anext(stream)).metadata.usage.output_tokens == 3
            with pytest.raises(StopAsyncIteration):
                await anext(stream)
    assert len(paths) == len(ledger.attempts) == 2
    assert paths[-1].endswith(":streamGenerateContent")
    assert ledger.results[-1].outcome == ("unknown" if revoke else "success")


def test_fixture_rejects_serializer_drift_before_generation_reservation(legacy, monkeypatch):
    from personal_ai.llm.litellm.gateway import _load_litellm

    _, ledger, pair = legacy()
    sdk = _load_litellm()
    completion = sdk.completion

    def changed(**kwargs):
        kwargs["max_tokens"] += 1
        return completion(**kwargs)

    monkeypatch.setattr(sdk, "completion", changed)
    paths = []

    def handle(request):
        paths.append(request.url.path)
        return response(request)

    install_transport(pair, handle)
    with pytest.raises(LLMInvalidConfigurationError):
        pair.generator.complete(MESSAGES, max_output_tokens=10, timeout_seconds=10, inference_context=PUBLIC)
    assert len(paths) == len(ledger.attempts) == 1
    assert paths[0].endswith(":countTokens")
