"""Closed operator composition over canonical inference, endpoint and usage ports.

No routing, retries, dynamic imports, paid admission or additional ledger lives here.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from contextlib import aclosing, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from functools import partial
from hashlib import sha256
from time import monotonic
from uuid import UUID, uuid4, uuid5

import anyio
import httpx
from pydantic import SecretStr

from personal_ai.auth.scope import current_request_scope
from personal_ai.llm import synthetic_reasoning
from personal_ai.llm.client import (
    BoundedTextStream,
    ChatMessage,
    ProviderCapabilities,
    ProviderIdentity,
    TokenCount,
)
from personal_ai.llm.disclosure import revalidate_disclosure
from personal_ai.llm.errors import LLMInvalidConfigurationError, LLMInvalidRequestError
from personal_ai.llm.fake import FakeLLMClient
from personal_ai.llm.litellm.profiles import _validate_inference_context
from personal_ai.llm.litellm.transport import _bounded_timeout
from personal_ai.llm.preparation import prepare_bounded_input, require_matching_endpoint
from personal_ai.llm.strict_free import FIXTURE_KEY, GeminiFixture, payload_digest
from personal_ai.llm.workflow_fixture import fixture_attempt
from personal_ai.reasoning.policy import Ceilings, deny, resolve_policy
from personal_ai.routing.contracts import CountRequirement, EndpointCandidateRequirements
from personal_ai.routing.registry import EndpointRegistryError
from personal_ai.usage.accounting import unit_reservations
from personal_ai.usage.context import ClaimedProviderSend, current_claimed_provider_send
from personal_ai.usage.contracts import AttemptResult
from personal_ai.usage.profiles import from_profile
from personal_ai.usage.trace import Event, Reason, State, emit

PROFILE_VERSION = "pi3-execution-v1"
# Code-reviewed installed factories only. Neither requests nor manifests extend this set.
PROFILES = frozenset({"offline_fake", "offline_fake_alt", "legacy_gemini", "local_llama"})
_send_authority: ContextVar[tuple | None] = ContextVar("execution_send_authority", default=None)


@dataclass(slots=True)
class RoutedFixtureCall:
    claim: ClaimedProviderSend
    accounting: SendAccounting
    digest: str
    revalidate: Callable[[], None]
    result: AttemptResult | None = None
    bound: bool = False

    def consume(self) -> None:
        self.revalidate()
        self.accounting.check_send(self.claim.invocation)
        if current_claimed_provider_send() is not self.claim or not self.claim.consume():
            raise LLMInvalidRequestError("strict-free fixture claim is unavailable")


_routed_fixture_call: ContextVar[RoutedFixtureCall | None] = ContextVar(
    "strict_free_routed_fixture_call", default=None,
)


def schema_identity(schema):
    if schema is None:
        return None
    return "sha256:" + sha256(json.dumps(
        schema, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()).hexdigest()


class LocalFakeCounter:
    """Exact bytes of the local fake's declared serialization; NOT vendor tokens."""

    requires_inference_context = True
    count_confidence = "authoritative"
    capabilities = ProviderCapabilities(frozenset({"token_counting"}))

    def __init__(self, identity):
        self.identity = identity

    def count(self, messages, *, response_schema=None, inference_context=None):
        _validate_inference_context(inference_context)
        fixture = fixture_attempt.get()
        if fixture is not None:
            fixture.require_endpoint(self.identity)
            revalidate_disclosure()
            fixture.reserve_count()
        wire = json.dumps({
            "messages": [(m.role, m.content) for m in messages],
            "schema": response_schema,
        }, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
        size = len(wire.encode())
        if fixture is not None:
            fixture.observe_count(size)
        return TokenCount(
            size, "provider", self.identity.provider_id,
            self.identity.model_id, self.identity.serializer_id, "authoritative",
        )


class LocalFakeGeneration(FakeLLMClient):
    requires_inference_context = True

    async def stream_reasoning(
        self, messages, *, observation, max_output_tokens, timeout_seconds, inference_context,
    ):
        revalidate_disclosure()
        if timeout_seconds <= 0:
            raise LLMInvalidRequestError("generation bounds are invalid")
        mapping = synthetic_reasoning.native_setting(
            self.endpoint_profile, self.identity, observation.policy.ceiling, max_output_tokens,
        )
        wire_messages = messages
        fixture = fixture_attempt.get()
        if mapping:
            version, setting = mapping
            wire = synthetic_reasoning.serialize(
                messages, self.identity.model_id, setting.wire_value, max_output_tokens,
            )
            if len(wire) > observation.policy.budget.max_input_tokens:
                raise LLMInvalidRequestError("synthetic reasoning input exceeds budget")
            received = synthetic_reasoning.consume_wire(wire)
            synthetic_reasoning.verify_wire(
                wire, messages, self.identity.model_id, setting.wire_value, max_output_tokens,
            )
            revalidate_disclosure()
            observation.effective = setting.effort
            observation.capability = version
            observation.native_applied = True
            wire_messages = tuple(
                ChatMessage(role, content) for role, content in received["messages"]
            )
        if fixture is not None:
            fixture.require_endpoint(self.identity)
            if not mapping:
                raise LLMInvalidRequestError("workflow fixture wire is unavailable")
            fixture.dispatch(len(wire))
            revalidate_disclosure()
            if fixture.respond is not None:
                response = fixture.respond(wire_messages)
                if len(response.encode()) > max_output_tokens:
                    raise LLMInvalidRequestError("workflow fixture output exceeds budget")
                self.deltas = (response,)
        emit(Event.DISPATCH, State.OK, operation="streaming", units="fake_bytes")
        async with aclosing(super().stream_events(
            wire_messages,
            max_output_tokens=max_output_tokens,
            timeout_seconds=timeout_seconds, inference_context=inference_context,
        )) as events:
            async for event in events:
                if event.kind == "terminal":
                    if fixture is None:
                        event = replace(event, metadata=replace(
                            event.metadata,
                            invocation_id=str(uuid4()),
                            attempt_ids=(str(uuid4()),),
                        ))
                    else:
                        output_bytes = len("".join(self.deltas).encode())
                        usage = replace(
                            event.metadata.usage, input_tokens=len(wire), output_tokens=output_bytes,
                            total_tokens=len(wire) + output_bytes, source="provider", confidence="reported",
                        )
                        event = replace(event, metadata=replace(
                            event.metadata, invocation_id=str(fixture.child_key),
                            attempt_ids=(str(fixture.attempt_id),), usage=usage,
                        ))
                yield event


class SendAccounting:
    """Recheck disclosure at physical reservation, then use the existing quota ledger."""

    def __init__(self, ledger, *, fixture_only=False):
        self.fixture_only = fixture_only
        self.ledger = ledger
        self.endpoint_profile_resolver = ledger.endpoint_profile_resolver

    def __getattr__(self, name):
        return getattr(self.ledger, name)

    def check_send(self, invocation):
        authority = _send_authority.get()
        if authority is None:
            raise LLMInvalidRequestError("inference send authority is required")
        revalidate_disclosure()
        admission, requirements, digest = authority
        current = admission.check(requirements, digest)
        if (
            invocation.endpoint.endpoint_profile_id != current.endpoint_profile_id
            or invocation.endpoint.profile_version != current.profile_version
            or invocation.operation not in requirements.required_capabilities
        ):
            raise LLMInvalidRequestError("inference send authority mismatch")
        if self.fixture_only:
            scope = current_request_scope()
            if (invocation.owner_id, invocation.application_id, invocation.workspace_id) != (
                scope.owner_id, scope.application_id, scope.workspace_id,
            ):
                raise LLMInvalidRequestError("inference accounting scope mismatch")
        return requirements

    def routed_call(self, invocation, messages, response_schema):
        call = _routed_fixture_call.get()
        if call is None:
            if current_claimed_provider_send() is not None:
                raise LLMInvalidRequestError("strict-free fixture requires the current routing claim")
            return None
        if (
            not self.fixture_only
            or call.accounting is not self
            or call.bound
            or invocation.operation != call.claim.invocation.operation
            or (invocation.output_tokens_bound or 0) != call.claim.invocation.output_tokens_bound
            or replace(invocation.endpoint, registry_version=None, registry_revision=None)
            != call.claim.invocation.endpoint
            or payload_digest(messages, response_schema) != call.digest
        ):
            raise LLMInvalidRequestError("strict-free fixture claim does not match the request")
        call.bound = True
        return call

    def reserve_attempt(self, invocation, attempt, *, max_attempts):
        requirements = self.check_send(invocation)
        # Reserve the prepared bound, not the transport's character estimate. Count
        # operations reserve the entire approved input ceiling. Unknown outcomes
        # retain quota's existing conservative reservations.
        units = unit_reservations(
            input_tokens=requirements.input_tokens,
            output_tokens=requirements.output_tokens or 0,
        )
        if (
            invocation.endpoint.execution_mode == "LOCAL_ONLY"
            and invocation.operation == "token_counting"
        ):
            work_bytes = dict(attempt.reservation_units).get("tokenizer_request_bytes")
            if type(work_bytes) is not int or not 1 <= work_bytes <= 4096:
                raise LLMInvalidRequestError("local tokenizer work reservation is invalid")
            units = tuple(sorted({**dict(units), "tokenizer_request_bytes": work_bytes}.items()))
        attempt = replace(
            attempt, reservation_units=units,
            reserved_tokens=(requirements.input_tokens or 0) + (requirements.output_tokens or 0),
        )
        return self.ledger.reserve_attempt(invocation, attempt, max_attempts=max_attempts)


class Admission:
    def __init__(
        self, profile, usage, *, credential_getter=None, credential_fingerprint=None,
        local=False, fixture=None, settings=None,
    ):
        self.profile = profile
        self.usage = usage
        self.bound = None
        self.local = local
        self.fixture = fixture
        self.settings = settings
        self.credential_getter = credential_getter
        self.credential_fingerprint = credential_fingerprint

    def check(self, requirements, digest=None):
        try:
            current = self._check(requirements, digest)
        except Exception:
            emit(
                Event.ADMISSION, State.DENIED, reason=Reason.ENDPOINT_POLICY,
                operation=next(iter(requirements.required_capabilities)),
            )
            raise
        emit(Event.ADMISSION, State.OK, operation=next(iter(requirements.required_capabilities)))
        return current

    def _check(self, requirements, digest):
        # A mutable Settings object can be rotated after composition. Do not
        # allow the endpoint facts captured for one credential to authorize a
        # later physical count/send using another value. Keep only a one-way
        # process-local fingerprint; never persist or log it.
        if self.credential_getter is not None:
            current_secret = self.credential_getter()
            current_fingerprint = sha256(current_secret.encode()).digest()
            if (
                not current_secret
                or self.credential_fingerprint is None
                or current_fingerprint != self.credential_fingerprint
            ):
                raise LLMInvalidConfigurationError("inference credential changed; refresh admission")
        if self.usage is None or self.usage.endpoint_profile_resolver is None:
            raise LLMInvalidConfigurationError("canonical inference accounting is required")
        registry = self.usage.endpoint_profile_resolver.endpoint_registry
        profiles = registry.refresh().profiles
        current = next((p for p in profiles if p.endpoint_profile_id == self.profile.endpoint_profile_id), None)
        if current is None or current.model_dump(exclude={"profile_version"}) != self.profile.model_dump(
            exclude={"profile_version"}
        ) or (self.bound is not None and current.ref != self.bound):
            raise LLMInvalidConfigurationError("inference endpoint policy changed")
        if self.local:
            try:
                registry.revalidate_explicit(
                    current.ref, sensitivity=requirements.sensitivity,
                    required_capabilities=requirements.required_capabilities,
                    credential_runtime="none", model_discovery="configured",
                )
            except EndpointRegistryError:
                raise LLMInvalidConfigurationError("local inference endpoint is not admissible") from None
            self.bound = current.ref
            return current
        try:
            registry.revalidate_selected(current.ref, requirements)
        except EndpointRegistryError:
            raise LLMInvalidConfigurationError("inference endpoint is not admissible") from None
        now = datetime.now(UTC)
        if (
            self.fixture is None
            or current.data_use_policy.status != "approved"
            or not current.data_use_policy.policy_reference
        ):
            raise LLMInvalidConfigurationError("current inference preflight is required")
        self.fixture.check(current, requirements, digest, self.settings, now)
        self.bound = current.ref
        return current

    @contextmanager
    def authorize(self, requirements, digest=None):
        self.check(requirements, digest)
        token = _send_authority.set((self, requirements, digest))
        try:
            yield
        finally:
            _send_authority.reset(token)


class SelectedCounter:
    requires_inference_context = True
    count_confidence = "authoritative"

    def __init__(self, counter, admission=None):
        self.delegate = counter
        self.identity = counter.identity
        self.capabilities = counter.capabilities
        self.admission = admission

    def count(self, messages, *, response_schema=None, inference_context=None):
        return self.count_with_timeout(
            messages, None, response_schema=response_schema, inference_context=inference_context
        )

    def count_with_timeout(self, messages, timeout_seconds, *, response_schema=None, inference_context=None):
        _validate_inference_context(inference_context)
        revalidate_disclosure()
        self.capabilities.require("token_counting")
        kwargs = {"response_schema": response_schema, "inference_context": inference_context}
        if self.admission is None:
            emit(Event.DISPATCH, State.OK, operation="token_counting", units="fake_bytes")
            result = self.delegate.count(messages, **kwargs)
            emit(Event.COUNT, State.OK, operation="token_counting", input_tokens=result.tokens,
                 units="fake_bytes")
            return result
        profile = self.admission.profile
        schema_id = schema_identity(response_schema)
        requirements = EndpointCandidateRequirements(
            sensitivity=inference_context.effective_sensitivity,
            required_capabilities=frozenset({"token_counting"}),
            input_tokens=profile.context_limit_tokens,
            count=CountRequirement(structured_schema_id=schema_id),
        )
        digest = None
        if self.admission.fixture:
            messages = tuple(messages)
            digest = payload_digest(messages, response_schema)
        with self.admission.authorize(requirements, digest):
            result = self.delegate.count_with_timeout(messages, timeout_seconds, **kwargs)
            if self.admission.fixture:
                revalidate_disclosure()
                self.admission.check(requirements, digest)
        emit(Event.COUNT, State.OK, input_tokens=result.tokens, units="reported")
        return result


class SelectedGeneration:
    """One chosen backend, exact bounded preparation, zero fallback."""

    requires_inference_context = True

    def __init__(self, generator, counter, settings, admission=None):
        self.delegate, self.counter, self.settings = generator, counter, settings
        self.identity, self.capabilities = generator.identity, generator.capabilities
        self.admission = admission
        require_matching_endpoint(self, counter)

    def _prepare(self, messages, operation, max_output_tokens, timeout_seconds, inference_context, schema=None, *, reasoning=None):
        _validate_inference_context(inference_context)
        self.capabilities.require(operation)
        if max_output_tokens < 1 or timeout_seconds <= 0:
            raise LLMInvalidRequestError("generation bounds are invalid")
        profile = self.admission.profile if self.admission else None
        if profile and (profile.context_limit_tokens is None or profile.max_output_tokens is None):
            raise LLMInvalidConfigurationError("endpoint token limits are required")
        input_limit = min(
            self.settings.max_context_tokens,
            profile.context_limit_tokens if profile else self.settings.max_context_tokens,
        ) - max_output_tokens - self.settings.context_safety_margin_tokens
        if reasoning is not None:
            input_limit = min(input_limit, reasoning.policy.budget.max_input_tokens)
        if input_limit < 1 or (profile and max_output_tokens > profile.max_output_tokens):
            raise LLMInvalidRequestError("generation bounds exceed endpoint limits")
        # Check generation permission before disclosing even to its counter.
        requirements = EndpointCandidateRequirements(
            sensitivity=inference_context.effective_sensitivity,
            required_capabilities=frozenset({operation}),
            input_tokens=max(1, input_limit), output_tokens=max_output_tokens,
            structured_schema_id=schema_identity(schema),
        )
        digest = payload_digest(messages, schema) if self.admission and self.admission.fixture else None
        if self.admission:
            self.admission.check(requirements, digest)
        prepared = prepare_bounded_input(
            messages, self.counter, generator=self, input_limit=input_limit,
            timeout_seconds=timeout_seconds, response_schema=schema,
            inference_context=inference_context,
        )
        return requirements.model_copy(update={"input_tokens": prepared.token_count.tokens}), prepared, digest

    def reasoning_policy(self, request):
        profile = self.admission.profile if self.admission else None
        if not self.settings.reasoning_enabled:
            deny(request, "policy_denied", "policy")
        if profile is None:
            if type(self.delegate) is not LocalFakeGeneration or self.settings.inference_cost_mode != "offline_fake":
                deny(request, "unsupported", "capability", unsupported=True)
        elif (
            not self.admission.local or self.settings.inference_cost_mode != "local_only"
            or profile.cost_class != "LOCAL_NO_CHARGE"
            or profile.context_limit_tokens is None or profile.max_output_tokens is None
            or not profile.enabled or "streaming" not in profile.capabilities
            or profile.counter is None or not profile.counter.approved
            or profile.quota_membership != "verified"
        ):
            deny(request, "unsupported", "capability", unsupported=True)
        # Scope-specific effort grants are not installed. Keep the live path at
        # low until trusted app, workspace and user ceilings can be resolved.
        return resolve_policy(
            request, enabled=True,
            ceilings=Ceilings(self.settings.reasoning_effort_ceiling, "low", "low", "low",
                              "low" if profile else "high"),
            input_limit=min(self.settings.max_context_tokens, profile.context_limit_tokens)
                if profile else self.settings.max_context_tokens,
            output_limit=min(self.settings.max_response_tokens, profile.max_output_tokens)
                if profile else self.settings.max_response_tokens,
            elapsed_limit=int(self.settings.request_timeout_seconds),
            count_reservation=profile.context_limit_tokens if profile else 0,
        )

    async def stream_events(
        self, messages, *, max_output_tokens, timeout_seconds, inference_context=None,
        reasoning=None,
    ):
        start = monotonic()
        if self.admission and self.admission.fixture:
            messages = tuple(messages)
            timeout_seconds = _bounded_timeout(max_output_tokens, timeout_seconds, self.settings)
        requirements, prepared, digest = await anyio.to_thread.run_sync(partial(
            self._prepare, messages, "streaming", max_output_tokens, timeout_seconds, inference_context,
            reasoning=reasoning,
        ))
        revalidate_disclosure()
        extra = {"prepared_input": prepared} if getattr(self.delegate, "uses_prepared_input", False) else {}
        stream = self.delegate.stream_events
        if reasoning is not None and type(self.delegate) is LocalFakeGeneration:
            stream = self.delegate.stream_reasoning
            extra["observation"] = reasoning
        iterator = stream(
            messages, max_output_tokens=max_output_tokens,
            timeout_seconds=max(0, timeout_seconds - (monotonic() - start)),
            inference_context=inference_context, **extra,
        )
        try:
            while True:
                try:
                    # Do not leave a ContextVar binding suspended across yield.
                    if self.admission:
                        with self.admission.authorize(requirements, digest):
                            if self.admission.fixture:
                                revalidate_disclosure()
                            event = await anext(iterator)
                            if self.admission.fixture:
                                revalidate_disclosure()
                                self.admission.check(requirements, digest)
                    else:
                        event = await anext(iterator)
                except StopAsyncIteration:
                    break
                yield event
        finally:
            await iterator.aclose()

    def stream_bounded(self, messages, **kwargs):
        return BoundedTextStream(self.stream_events(messages, **kwargs))

    def stream(self, messages, *, inference_context=None):
        return self.stream_bounded(
            messages, max_output_tokens=self.settings.max_response_tokens,
            timeout_seconds=self.settings.request_timeout_seconds, inference_context=inference_context,
        )

    def _complete(self, messages, *, max_output_tokens, timeout_seconds, inference_context=None, response_schema=None):
        start = monotonic()
        if self.admission and self.admission.fixture:
            messages = tuple(messages)
            timeout_seconds = _bounded_timeout(max_output_tokens, timeout_seconds, self.settings)
        operation = "structured_generation" if response_schema is not None else "bounded_generation"
        requirements, prepared, digest = self._prepare(
            messages, operation, max_output_tokens, timeout_seconds, inference_context, response_schema
        )
        kwargs = {
            "max_output_tokens": max_output_tokens,
            "timeout_seconds": max(0, timeout_seconds - (monotonic() - start)),
            "inference_context": inference_context,
        }
        revalidate_disclosure()
        if getattr(self.delegate, "uses_prepared_input", False):
            kwargs["prepared_input"] = prepared
        method = self.delegate.complete
        if response_schema is not None:
            method = self.delegate.generate_structured
            kwargs["response_schema"] = response_schema
        if self.admission:
            with self.admission.authorize(requirements, digest):
                result = method(messages, **kwargs)
                if self.admission.fixture:
                    revalidate_disclosure()
                    self.admission.check(requirements, digest)
                return result
        return method(messages, **kwargs)

    def complete(self, messages, **kwargs):
        return self._complete(messages, **kwargs)

    def generate_structured(self, messages, *, response_schema, **kwargs):
        from personal_ai.llm.litellm.profiles import _validate_schema

        self.capabilities.require("structured_generation")
        _validate_schema(response_schema)
        return self._complete(messages, response_schema=response_schema, **kwargs)


@dataclass(frozen=True)
class ExecutionPair:
    generator: SelectedGeneration
    counter: SelectedCounter


def compose_pair(settings, usage=None, *, profile=None, gemini_fixture: GeminiFixture | None = None):
    selected = profile or settings.inference_profile
    if settings.inference_cost_mode not in {"offline_fake", "strict_free", "local_only"}:
        raise LLMInvalidConfigurationError("paid dispatch requires enforceable monetary admission")
    if selected not in PROFILES:
        raise LLMInvalidConfigurationError("selected profile has no approved matching counter")
    admission = None
    if selected.startswith("offline_fake"):
        if settings.inference_cost_mode != "offline_fake":
            raise LLMInvalidConfigurationError("fake execution must be explicitly offline")
        generator = LocalFakeGeneration(
            ["Offline test response."], provider_id=selected, model_id=selected + "-v1"
        )
        generator.identity = ProviderIdentity(
            generator.identity.provider_id, generator.identity.model_id, "pi3-local-json-bytes-v1"
        )
        generator.endpoint_profile = synthetic_reasoning.offline_profile(generator.identity)
        counter = LocalFakeCounter(generator.identity)
    elif selected == "local_llama":
        from personal_ai.llm.local_endpoint import LocalEndpoint, local_profile

        if usage is None or getattr(usage, "endpoint_profile_resolver", None) is None:
            raise LLMInvalidConfigurationError("canonical inference accounting is required")
        configured = local_profile(settings)
        registry = usage.endpoint_profile_resolver.endpoint_registry
        current = next((item for item in registry.refresh().profiles if item.endpoint_profile_id ==
                        configured.endpoint_profile_id), None)
        if current is None or current.model_dump(exclude={"profile_version"}) != configured.model_dump(
            exclude={"profile_version"}
        ):
            raise LLMInvalidConfigurationError("local inference registry configuration mismatch")
        admission = Admission(current, usage, local=True)
        admission.bound = current.ref
        generator = counter = LocalEndpoint(settings, current, SendAccounting(usage))
    else:
        if settings.inference_cost_mode != "strict_free" or settings.ai_provider.lower() != "gemini":
            raise LLMInvalidConfigurationError("legacy profile requires explicit Gemini strict-free selection")
        from personal_ai.llm.gemini import GeminiLLMClient
        from personal_ai.llm.litellm import LiteLLMTokenCounter

        if usage is None or getattr(usage, "endpoint_profile_resolver", None) is None:
            raise LLMInvalidConfigurationError("canonical inference accounting is required")
        if gemini_fixture is None or type(gemini_fixture.transport) is not httpx.MockTransport:
            raise LLMInvalidConfigurationError("live strict-free Gemini admission is unavailable")
        fixture_settings = settings.model_copy(update={"ai_api_key": SecretStr(FIXTURE_KEY)})
        ledger = SendAccounting(usage, fixture_only=True)
        transport_factory = lambda: gemini_fixture.transport
        generator = GeminiLLMClient(
            fixture_settings, usage_accounting=ledger, sync_transport_factory=transport_factory,
            async_transport_factory=transport_factory,
        )
        counter = LiteLLMTokenCounter(
            fixture_settings, usage_accounting=ledger, sync_transport_factory=transport_factory,
        )
        credential = settings.ai_api_key.get_secret_value()
        admission = Admission(
            generator.endpoint_profile,
            usage,
            credential_getter=lambda: settings.ai_api_key.get_secret_value(),
            credential_fingerprint=sha256(credential.encode()).digest(),
            fixture=gemini_fixture, settings=settings,
        )
    selected_counter = SelectedCounter(counter, admission)
    return ExecutionPair(
        SelectedGeneration(generator, selected_counter, settings, admission), selected_counter
    )



def execute_claimed_gemini_fixture(
    pair, invocation, attempt, *, messages, requirements, timeout_seconds,
    inference_context, revalidate,
):
    """Execute one synchronous mock call under an already committed routing claim."""
    admission = pair.generator.admission
    if admission is None or admission.fixture is None:
        raise LLMInvalidRequestError("strict-free fixture admission is required")
    claim = current_claimed_provider_send()
    operation = invocation.operation
    messages = tuple(ChatMessage(message.role, message.content) for message in messages)
    if (
        claim is None
        or claim.invocation is not invocation
        or claim.attempt is not attempt
        or invocation.routing_decision_id is None
        or invocation.endpoint != from_profile(admission.profile)
        or operation not in {"token_counting", "bounded_generation"}
        or requirements.required_capabilities != {operation}
        or inference_context.effective_sensitivity != requirements.sensitivity
        or requirements.input_tokens != invocation.input_tokens_estimate
        or (requirements.output_tokens or 0) != invocation.output_tokens_bound
        or attempt.reservation_units != unit_reservations(
            input_tokens=invocation.input_tokens_estimate,
            output_tokens=invocation.output_tokens_bound,
        )
        or _routed_fixture_call.get() is not None
    ):
        raise LLMInvalidRequestError("strict-free fixture claim does not match the request")
    delegate = pair.counter.delegate if operation == "token_counting" else pair.generator.delegate
    digest = payload_digest(messages, None)
    if operation == "token_counting":
        if claim.auxiliary_event_id != uuid5(
            UUID(invocation.routing_decision_id), f"exact-count:{digest}"
        ):
            raise LLMInvalidRequestError("strict-free count payload does not match its event")
    else:
        preparation = claim.preparation
        if (
            preparation is None
            or claim.auxiliary_event_id != uuid5(
                UUID(invocation.routing_decision_id),
                f"exact-count:{preparation.prepared_input_sha256}",
            )
            or preparation.prepared_input_sha256 != digest
            or preparation.input_tokens != requirements.input_tokens
            or (
                preparation.endpoint.endpoint_profile_id,
                preparation.endpoint.profile_version,
            ) != (
                invocation.endpoint.endpoint_profile_id,
                invocation.endpoint.profile_version,
            )
            or preparation.serializer_id != invocation.endpoint.serializer_id
        ):
            raise LLMInvalidRequestError(
                "strict-free generation payload does not match its committed preparation"
            )
    call = RoutedFixtureCall(claim, delegate._usage_accounting, digest, revalidate)
    with admission.authorize(requirements, digest):
        token = _routed_fixture_call.set(call)
        try:
            if operation == "token_counting":
                value = delegate.count_with_timeout(
                    messages, timeout_seconds, inference_context=inference_context,
                )
            else:
                value = delegate.complete(
                    messages, max_output_tokens=invocation.output_tokens_bound,
                    timeout_seconds=timeout_seconds, inference_context=inference_context,
                )
            revalidate()
            call.accounting.check_send(invocation)
            if call.result is None or call.result.outcome != "success":
                raise LLMInvalidRequestError("strict-free fixture result is unavailable")
            return value, call.result
        finally:
            _routed_fixture_call.reset(token)

def compose_summary(settings, pair):
    if settings.inference_summary_profile == "disabled":
        return None
    if settings.inference_summary_profile != settings.inference_profile:
        raise LLMInvalidConfigurationError("summary must share the approved chat endpoint")
    from personal_ai.llm.context import ConversationSummarizer

    return ConversationSummarizer(settings, pair.generator)


class UnavailableEmbedding:
    """No approved exact embedding-input counter is installed. Never dispatch."""

    requires_inference_context = True
    capability_available = False

    def embed(self, *args, **kwargs):
        from personal_ai.llm.errors import LLMUnsupportedCapabilityError

        raise LLMUnsupportedCapabilityError("embedding input counter is not approved")


def compose_memory(settings, usage=None):
    if not settings.memory_enabled and not settings.memory_inspection_enabled:
        return None
    from personal_ai.llm.memory import MemoryAdapter

    extraction = None
    if settings.inference_extraction_profile != "disabled":
        extraction = compose_pair(settings, usage, profile=settings.inference_extraction_profile)
        extraction.generator.capabilities.require("structured_generation")
    # A different chat profile never implies Gemini embedding disclosure. Keep
    # old rows/spaces intact, refusing new remote vector work until exact input
    # counting is installed. Schema-3 lexical selection remains independent.
    return MemoryAdapter(settings, extraction, UnavailableEmbedding())
