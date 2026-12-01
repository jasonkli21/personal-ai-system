"""Source-free Gemini completion in the private shared application fixture."""

from datetime import UTC, datetime, timedelta
from time import monotonic
from uuid import uuid5

import httpx

from personal_ai.auth.scope import ApplicationScope, current_request_scope
from personal_ai.context import ContextAssembler
from personal_ai.context.providers import ContextPreparationError
from personal_ai.context.tokens import FakeTokenCounter
from personal_ai.llm.client import ChatMessage, GenerationEvent
from personal_ai.llm.disclosure import current_disclosure_source_references, revalidate_disclosure
from personal_ai.llm.errors import LLMError
from personal_ai.llm.execution import compose_pair, execute_claimed_gemini_fixture
from personal_ai.llm.litellm.gateway import _load_litellm
from personal_ai.llm.preparation import PreparedModelInput
from personal_ai.llm.strict_free import GeminiFixture, payload_digest
from personal_ai.persistence.postgres.auth import PostgresPrincipalDirectory
from personal_ai.persistence.postgres.inference_policy import PostgresInferencePolicy
from personal_ai.persistence.postgres.routing import PostgresEndpointRegistryRepository
from personal_ai.persistence.postgres.routing_observations import PostgresRoutingDecisionRepository
from personal_ai.persistence.postgres.usage.accounting import PostgresProviderUsageAccounting
from personal_ai.routing import EndpointRegistry, PreparationIdentity
from personal_ai.routing.contracts import CountRequirement, EndpointCandidateRequirements
from personal_ai.routing.decision_models import (
    CascadePolicy,
    RoutingRequestFacts,
    RoutingTaskProfile,
)
from personal_ai.routing.owner_policy import (
    ExactRoute,
    OwnerInferencePolicy,
    OwnerInferenceSettings,
    RouteGrant,
    read_policy,
)
from personal_ai.routing.registry import EndpointRegistryError
from personal_ai.routing.service import RoutingDecisionService, RoutingFinalizationError
from personal_ai.storage.async_io import sync_call
from personal_ai.usage.context import current_usage_context
from personal_ai.usage.contracts import UsageAdmissionDenied
from personal_ai.usage.profiles import EndpointProfileResolver, build_initial_endpoint_profiles
from personal_ai.validation.tasks import ValidationResult
from tests.test_inference_execution import gemini_fixture_settings

from .shared import READING_APP, hold_worker_slot
from .shared_inference import NO_AI, OPERATION, RecipientAuthority

PROMPT = "List three imaginary landmarks in Demo City."
PUBLIC_MESSAGES = (ChatMessage("user", PROMPT),)


class RoutedGemini:
    """One allowlisted public turn through the consumer handler, with no alternate route."""

    requires_inference_context = False

    def __init__(self, host, database, receiver, *, quota_limit=20, recovery_current=lambda: True):
        self.settings = gemini_fixture_settings(
            quota_buckets=[
                {
                    "bucket_id": bucket,
                    "authority_scope_id": "test-project",
                    "operations": ["token_counting", OPERATION],
                    "unit": unit,
                    "source": "operator_attestation",
                    "confidence": "verified",
                    "evidence_reference": "test:quota",
                    "limit": limit,
                    "window_seconds": 3600,
                }
                for bucket, unit, limit in (
                    ("test:requests", "requests", quota_limit),
                    ("test:tokens", "tokens", 10_000),
                )
            ]
        )
        self.database = database
        self.recovery_current = recovery_current
        self.profile = next(
            profile
            for profile in build_initial_endpoint_profiles(self.settings)
            if profile.provider_id == "gemini"
        )
        self.preferences = PostgresInferencePolicy(database)
        catalog = PostgresEndpointRegistryRepository(database)
        registry = EndpointRegistry((self.profile,), repository=catalog)
        usage = PostgresProviderUsageAccounting(
            database, endpoint_profile_resolver=EndpointProfileResolver(registry, catalog)
        )
        authority = RecipientAuthority(
            self.profile,
            recovery_current=recovery_current,
            owner_policy=lambda connection, owner_id: self.preferences.read_in_transaction(
                connection, owner_id
            )[1],
        )
        self.routing = RoutingDecisionService(
            registry,
            PostgresRoutingDecisionRepository(database),
            usage=usage,
            authorization=authority,
        )
        self.scope = ApplicationScope(application_id=READING_APP.app)
        self.route = ExactRoute(
            route_class="free_api",
            profile=self.profile.ref,
            model=self.profile.model_id,
            credential=self.profile.credential_scope_id,
            account=self.profile.account_scope_id,
            recipient="gemini-developer-fixture",
            price_revision=None,
            scope=self.scope,
            operation=OPERATION,
        )
        self.grants = ()
        self.digest = payload_digest(PUBLIC_MESSAGES, None)
        self.fixture = GeminiFixture(
            OwnerInferenceSettings(self.preferences, registry, is_member=lambda _: False),
            self.route,
            lambda: self.grants,
            frozenset({self.route}),
            httpx.MockTransport(receiver),
            developer_use_verified=True,
            adult_use_verified=True,
        )
        self.pair = compose_pair(self.settings, usage, gemini_fixture=self.fixture)
        # Load the pinned SDK at fixture setup, outside the request deadline.
        _load_litellm()
        self.identity = self.pair.generator.identity
        self.before_claim = lambda **_: None
        self.before_wire = lambda _: None
        self.generation_messages_override = None
        self.count_event_id_override = None
        host.directory.native = PostgresPrincipalDirectory(database)
        allows_request = host.app.state.external_conversation_access

        def access(scope, binding):
            if (
                not allows_request(scope, binding)
                or scope.application_id != self.scope.application_id
                or scope.workspace_id is not None
                or not self.recovery_current()
                or self.settings.external_providers_kill_switch_enabled
            ):
                return False
            # Identity/lifecycle is checked by the consumer host. This read can
            # run inside routing's owner lock via the current disclosure guard.
            with self.database.transaction() as connection:
                _, payload = self.preferences.read_in_transaction(connection, scope.owner_id)
            policy, diagnostic = read_policy(payload)
            return (
                not diagnostic
                and self.route in policy.allow
                and "free_api" in policy.routes
                and any(
                    grant.permits(
                        owner_id=scope.owner_id,
                        actor_id=scope.acting_user_id,
                        payload_sha256=self.digest,
                        sensitivity="public",
                        now=datetime.now(UTC),
                    )
                    for grant in self.grants
                )
            )

        host.app.state.external_conversation_access = access

    def approve(self, principal):
        policy = OwnerInferencePolicy(
            schema_version="inference-policy-v2",
            mode="free_only",
            routes=("free_api",),
            allow=(self.route,),
            owner_monthly_cap_micros=None,
        )
        self.preferences.replace(principal.owner_id, 0, policy)
        self.grants += (
            RouteGrant(
                route=self.route,
                owner_id=principal.owner_id,
                actor_id=f"{principal.issuer}|{principal.subject}",
                payload_sha256=self.digest,
                valid_until=datetime.now(UTC) + timedelta(minutes=3),
                maximum_sensitivity="public",
                operator_enabled=True,
                credential_owner_verified=True,
                installation_verified=True,
                privacy_region_verified=True,
                prepared_fields_verified=True,
                counter_verified=True,
                source_free=True,
                foreground=True,
            ),
        )

    def _execute(self, messages, output, timeout, envelope):
        current = current_request_scope()
        correlation = current_usage_context()
        messages = tuple(messages)
        if (
            current is None
            or correlation is None
            or envelope is None
            or (current.application_id, current.workspace_id) != (self.scope.application_id, None)
            or messages != PUBLIC_MESSAGES
            or envelope.effective_sensitivity != "public"
            or current_disclosure_source_references()
        ):
            raise ContextPreparationError(NO_AI)
        owner_scope = {"owner_id": current.owner_id, "scope": self.scope}
        local_counter = FakeTokenCounter()
        context = ContextAssembler(self.settings, local_counter).with_input_ceiling(
            context_tokens=self.profile.context_limit_tokens,
            output_reserve=output,
            input_ceiling=128,
        )
        input_limit = context.input_budget()
        if local_counter.count(messages).tokens > input_limit:
            raise ContextPreparationError(NO_AI)
        deadline = monotonic() + timeout
        requirements = EndpointCandidateRequirements(
            required_capabilities={OPERATION, "token_counting"},
            execution_mode="STRICT_FREE",
            automatic=True,
            sensitivity="public",
            input_tokens=input_limit,
            output_tokens=output,
            count=CountRequirement(minimum_confidence="authoritative"),
        )
        count_requirements = EndpointCandidateRequirements(
            required_capabilities={"token_counting"},
            execution_mode="STRICT_FREE",
            sensitivity="public",
            input_tokens=input_limit,
            count=requirements.count,
        )
        request = RoutingRequestFacts(
            request_id=correlation.request_id,
            operation=OPERATION,
            requirements=requirements,
            policy_version=envelope.policy_version,
        )
        task = RoutingTaskProfile(
            task_id="public-fixture-chat",
            profile_id="public-fixture-chat:v1",
            profile_version=1,
            task_type="chat",
            required_capabilities={OPERATION},
            validator_id="public-fixture-text",
            validator_version="v1",
            cascade_allowed=True,
            max_physical_attempts=2,
            max_auxiliary_calls=1,
            deadline_ms=max(1, int(timeout * 1000)),
            cascade_policy=CascadePolicy(
                endpoint_order=(self.profile.endpoint_profile_id,),
                input_contract_id="public-text",
                output_contract_id="public-text",
                max_reserved_tokens=2 * input_limit + output,
                quota_limits={
                    bucket.bucket_id: 2 if bucket.unit == "requests" else 2 * input_limit + output
                    for bucket in self.profile.quota_buckets
                },
                max_output_bytes=2048,
            ),
        )
        admission = self.pair.generator.admission
        revalidate_disclosure()
        admission.check(requirements, self.digest)
        admission.check(count_requirements, self.digest)
        selected = self.fixture.select(self.routing, request, task, self.digest, self.settings)
        if selected is None:
            raise ContextPreparationError(NO_AI)
        decision = self.routing.route(**owner_scope, task=task, request=request)
        if decision.selected != selected.profile:
            raise ContextPreparationError(NO_AI)
        decision_id = decision.routing_decision_id
        event_id = self.count_event_id_override or uuid5(
            decision_id, f"exact-count:{self.digest}"
        )

        def physical(invocation, attempt, bounds, *, permit=None, preparation=None):
            self.before_wire(invocation.operation)

            def guard():
                with self.routing.observations.transaction(owner_id=current.owner_id) as c:
                    now = self.routing.observations.current_time(c)
                    record = self.routing.observations.lock_root(
                        c, **owner_scope, decision_id=decision_id
                    )
                    last = record.events[-1]
                    if record.decision != decision or now >= decision.root_deadline_at:
                        raise ContextPreparationError(NO_AI)
                    if permit is None:
                        if (
                            record.status != "selected"
                            or last.kind != "auxiliary"
                            or last.event_id != event_id
                        ):
                            raise ContextPreparationError(NO_AI)
                        self.routing.registry.revalidate_selected(
                            self.profile.ref,
                            bounds,
                            now=now,
                            connection=c,
                        )
                        self.routing._authorize(
                            c,
                            current.owner_id,
                            self.scope,
                            self.profile.ref,
                            request.model_copy(update={"requirements": bounds}),
                            (),
                            now,
                        )
                    elif (
                        record.status != "dispatched"
                        or last.attempt_id != permit.attempt_id
                        or now >= permit.expires_at
                    ):
                        raise ContextPreparationError(NO_AI)
                    else:
                        self.routing._check_dispatch(
                            c,
                            current.owner_id,
                            self.scope,
                            record,
                            preparation,
                            OPERATION,
                        )

            return execute_claimed_gemini_fixture(
                self.pair,
                invocation,
                attempt,
                messages=(
                    self.generation_messages_override
                    if invocation.operation == OPERATION
                    and self.generation_messages_override is not None
                    else messages
                ),
                requirements=bounds,
                timeout_seconds=deadline - monotonic(),
                inference_context=envelope,
                revalidate=guard,
            )

        counted = self.routing.dispatch_auxiliary(
            **owner_scope,
            decision_id=decision_id,
            event_id=event_id,
            operation="token_counting",
            input_tokens=input_limit,
            source_references=(),
            send=lambda _, invocation, attempt: physical(invocation, attempt, count_requirements),
        )
        prepared = PreparedModelInput(messages, counted, input_limit)
        preparation = PreparationIdentity(
            endpoint=decision.selected,
            serializer_id=self.profile.serializer_id,
            counter_id=self.profile.counter.counter_id,
            input_tokens=prepared.token_count.tokens,
            count_source="provider",
            count_confidence="authoritative",
            prepared_input_sha256=payload_digest(prepared.messages, None),
            source_reference_sha256s=(),
            prepared_at=self.routing.current_time(owner_id=current.owner_id),
        )
        admission.check(requirements, self.digest)
        permit = self.routing.finalize(
            **owner_scope,
            decision_id=decision_id,
            preparation=preparation,
            operation=OPERATION,
        )
        self.before_claim(**owner_scope, permit=permit)
        return self.routing.dispatch(
            **owner_scope,
            permit=permit,
            operation=OPERATION,
            send=lambda _, invocation, attempt: physical(
                invocation,
                attempt,
                requirements.model_copy(
                    update={
                        "input_tokens": prepared.token_count.tokens,
                        "required_capabilities": frozenset({OPERATION}),
                        "count": None,
                    }
                ),
                permit=permit,
                preparation=preparation,
            ),
            validate=lambda value: ValidationResult(
                accepted=0 < len(value.text.encode()) <= task.cascade_policy.max_output_bytes,
                reasons=()
                if 0 < len(value.text.encode()) <= task.cascade_policy.max_output_bytes
                else ("output_budget_exceeded",),
            ),
            require_count_binding=True,
        )

    def _run(self, messages, output, timeout, envelope):
        with hold_worker_slot():
            try:
                result = self._execute(messages, output, timeout, envelope)
                if result is not None:
                    return result
            except (
                EndpointRegistryError,
                LLMError,
                RoutingFinalizationError,
                UsageAdmissionDenied,
            ):
                pass
        raise ContextPreparationError(NO_AI)

    async def stream_events(
        self, messages, *, max_output_tokens, timeout_seconds, inference_context
    ):
        result = await sync_call(
            self._run,
            messages,
            max_output_tokens,
            timeout_seconds,
            inference_context,
        )
        if not self.recovery_current():
            raise ContextPreparationError(NO_AI)
        yield GenerationEvent.text_delta(result.text)
        yield GenerationEvent.terminal(result.metadata)
