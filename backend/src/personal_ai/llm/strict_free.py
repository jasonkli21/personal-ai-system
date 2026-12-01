"""Private offline evidence for the Gemini Developer API execution pair."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from hashlib import sha256
from typing import Literal

import httpx

from personal_ai.auth.scope import ApplicationScope
from personal_ai.llm.disclosure import current_disclosure_source_references
from personal_ai.llm.errors import LLMInvalidConfigurationError, LLMInvalidRequestError
from personal_ai.routing.capability_status import FixtureCapabilityStatus
from personal_ai.routing.owner_policy import (
    ExactRoute,
    OwnerInferenceSettings,
    RouteGrant,
    order_candidates,
    read_policy,
)

# The offline composition replaces any operator key before initializing LiteLLM.
FIXTURE_KEY = "pas-offline-gemini-fixture"
_MAX_EVIDENCE_AGE = timedelta(hours=24)
_QUOTA_UNITS = {"requests", "input_tokens", "output_tokens", "tokens"}


def payload_digest(messages, schema):
    try:
        body = json.dumps(
            {"messages": [(m.role, m.content) for m in messages], "schema": schema},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode()
    except (AttributeError, ValueError, TypeError):
        raise LLMInvalidRequestError("strict-free fixture payload is invalid") from None
    if len(body) > 2_097_152:
        raise LLMInvalidRequestError("strict-free fixture payload exceeds the byte limit")
    return sha256(body).hexdigest()


@dataclass(frozen=True, slots=True)
class GeminiFixture:
    """Trusted Python-only inputs. No HTTP or settings entry point installs this."""

    owner_settings: OwnerInferenceSettings
    route: ExactRoute
    grants: Callable[[], tuple[RouteGrant, ...]]
    narrowing: frozenset[ExactRoute]
    transport: httpx.MockTransport
    developer_use_verified: Literal[True]
    adult_use_verified: Literal[True]

    def check(self, profile, requirements, digest, settings, now):
        evidence = profile.strict_free_attestation
        if (
            settings.external_providers_kill_switch_enabled
            or settings.inference_cost_mode != "strict_free"
            or settings.ai_provider.lower() != "gemini"
            or settings.ai_model != profile.model_id
            or self.developer_use_verified is not True
            or self.adult_use_verified is not True
            or profile.endpoint_profile_id != "gemini:generation"
            or profile.endpoint_id != "gemini-generate-content-v1beta"
            or profile.deployment_id != "generativelanguage.googleapis.com-v1beta"
            or profile.credential_source != "environment"
            or profile.credential_reference != "env:AI_API_KEY"
            or profile.project_scope_id is None
            or profile.serializer_id != "gemini-content-v1"
            or profile.runtime_id != "litellm-1.102.2"
            or profile.counter is None
            or profile.counter.counter_id != "gemini-count-tokens-v1"
            or evidence is None
            or evidence.source != "synthetic_test"
            or evidence.tier_id != "free"
            or evidence.zero_cost_verified is not True
            or evidence.paid_overflow_excluded is not True
            or evidence.verified_at is None
            or evidence.valid_until is None
            or evidence.verified_at.utcoffset() is None
            or evidence.valid_until.utcoffset() is None
            or not evidence.verified_at <= now < evidence.valid_until
            or evidence.valid_until - evidence.verified_at > _MAX_EVIDENCE_AGE
        ):
            raise LLMInvalidConfigurationError("strict-free fixture evidence is unavailable")
        if (
            digest is None
            or requirements.sensitivity != "public"
            or current_disclosure_source_references()
            or profile.data_use_policy.max_sensitivity != "public"
        ):
            raise LLMInvalidRequestError(
                "strict-free fixture requires approved source-free public data"
            )
        for operation in requirements.required_capabilities:
            buckets = [bucket for bucket in profile.quota_buckets if operation in bucket.operations]
            if not any(bucket.unit == "requests" for bucket in buckets) or any(
                bucket.unit not in _QUOTA_UNITS
                or bucket.confidence != "verified"
                or bucket.limit is None
                or bucket.window_seconds is None
                or bucket.authority_scope_id != profile.project_scope_id
                for bucket in buckets
            ):
                raise LLMInvalidConfigurationError("strict-free fixture quota is unverified")

        # Re-read the canonical owner record and grant on every check. The
        # existing text route grant covers auxiliary count and stream of the
        # same supported text operation. This fixture has no structured grant.
        try:
            scope = self.owner_settings.verified_scope()
            _, data = self.owner_settings.repository.read(scope.owner_id)
            policy, diagnostic = read_policy(data)
            grants = self.grants()
        except Exception:  # noqa: BLE001 - authority may fail through storage or policy ports.
            raise LLMInvalidRequestError(
                "strict-free fixture route authority is unavailable"
            ) from None
        if (
            diagnostic
            or not self.route.matches(profile)
            or self.route.route_class != "free_api"
            or scope.application_id == "health"
            or "structured_generation" in requirements.required_capabilities
            or requirements.structured_schema_id is not None
            or (
                requirements.count is not None
                and requirements.count.structured_schema_id is not None
            )
            or not order_candidates(
                policy,
                ranked=(self.route,),
                grants=grants,
                owner_id=scope.owner_id,
                actor_id=scope.acting_user_id,
                scope=ApplicationScope(
                    application_id=scope.application_id,
                    workspace_id=scope.workspace_id,
                ),
                recipient=self.route.recipient,
                payload_sha256=digest,
                sensitivity="public",
                now=now,
                narrowing=self.narrowing,
            )
        ):
            raise LLMInvalidRequestError("strict-free fixture route is unauthorized")
        return self.route

    def capability_status(
        self, profile, requirements, digest, settings, now, *, requested_effort=None
    ):
        """Project exact fixture eligibility. Runtime quota still requires routing."""
        route = self.check(profile, requirements, digest, settings, now)
        self.owner_settings.registry.revalidate_selected(route.profile, requirements, now=now)
        return FixtureCapabilityStatus(
            "free_api", route.model, "requires_preflight", requested_effort=requested_effort,
        )

    def select(self, routing, request, task, digest, settings):
        """Read-only selection for the private joined fixture."""
        identity = self.owner_settings.verified_scope()
        scope = ApplicationScope(
            application_id=identity.application_id, workspace_id=identity.workspace_id,
        )
        now = routing.current_time(owner_id=identity.owner_id)
        profile = self.owner_settings.registry.revalidate_selected(
            self.route.profile, request.requirements, now=now,
        )
        self.check(profile, request.requirements, digest, settings, now)
        ranking = routing._route(
            owner_id=identity.owner_id,
            scope=scope,
            task=task,
            request=request,
            preview_routes=(self.route,),
        )
        if not ranking or ranking[0].endpoint != self.route.profile:
            return None
        # Re-read both owner authority and the exact profile before returning a status.
        self.capability_status(
            profile, request.requirements, digest, settings,
            routing.current_time(owner_id=identity.owner_id),
        )
        return self.route
