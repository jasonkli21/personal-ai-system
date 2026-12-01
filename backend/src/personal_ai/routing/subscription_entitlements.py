"""Private evidence contracts for optional funding. No provider I/O."""

import hashlib
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .contracts import EndpointProfile
from .owner_policy import ExactRoute, OwnerInferencePolicy, PolicyDenied, RouteGrant
from .price import MAX_MICROS, PaidExposure

EvidenceStatus = Literal[
    "eligible_fixture", "unverified", "exhausted", "changed", "unsupported", "approval_required"
]
Provenance = Literal["fixture", "documented", "approved_account"]
CreditProgram = Literal["openai_api_grant", "claude_console_monthly", "google_cloud_benefit"]
_CREDIT_PROVIDERS = {
    "openai_api_grant": "openai",
    "claude_console_monthly": "anthropic",
    "google_cloud_benefit": "gemini",
}


class _ExactEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, hide_input_in_errors=True)


class EntitlementObservation(_ExactEvidence):
    provenance: Provenance
    revision: int = Field(ge=1)
    observed_at: datetime
    valid_until: datetime
    state: Literal["active", "exhausted", "revoked", "unknown", "unsupported"]

    @model_validator(mode="after")
    def bounded_observation(self):
        if (
            self.observed_at.utcoffset() is None
            or self.valid_until.utcoffset() is None
            or not timedelta(0) < self.valid_until - self.observed_at <= timedelta(minutes=5)
        ):
            raise ValueError("inference_entitlement_window_invalid")
        return self

    def status(self, now: datetime) -> EvidenceStatus:
        if now.utcoffset() is None or not self.observed_at <= now < self.valid_until:
            return "unverified"
        if self.provenance == "documented":
            return "unverified"
        if self.provenance == "approved_account":
            return "approval_required"
        return {
            "active": "eligible_fixture",
            "exhausted": "exhausted",
            "revoked": "changed",
            "unknown": "unverified",
            "unsupported": "unsupported",
        }[self.state]


class IncludedPlanEvidence(EntitlementObservation):
    """Trusted observations for one exact, source-free user-local SIWC offer."""

    route: ExactRoute = Field(repr=False)
    program: Literal["siwc_open_source", "siwc_commercial", "unknown"]
    topology: Literal["user_local", "managed", "unknown"]
    registration_sha256: str = Field(pattern=r"^[a-f0-9]{64}$", repr=False)
    package_sha256: str = Field(pattern=r"^[a-f0-9]{64}$", repr=False)
    caller_id: UUID = Field(repr=False)
    application_cap: Literal["verified", "unknown", "exhausted"]
    credit_control: Literal["disabled", "enabled", "unknown"]

    @model_validator(mode="after")
    def plan_route(self):
        if self.route.route_class != "subscription":
            raise ValueError("inference_plan_entitlement_invalid")
        return self

    def status(self, now: datetime) -> EvidenceStatus:
        status = super().status(now)
        if status != "eligible_fixture":
            return status
        if self.topology != "user_local" or self.program == "siwc_commercial":
            return "unsupported"
        if self.application_cap == "exhausted":
            return "exhausted"
        if (
            self.program != "siwc_open_source"
            or self.application_cap != "verified"
            or self.credit_control != "disabled"
        ):
            return "unverified"
        return "eligible_fixture"


class CreditBinding(_ExactEvidence):
    """Symbolic billing and wire identities issued by independent authorities."""

    route: ExactRoute
    program: CreditProgram
    grant_ref: str = Field(min_length=1, max_length=200, repr=False)
    beneficiary: str = Field(min_length=1, max_length=200, repr=False)
    billing_account: str = Field(min_length=1, max_length=200, repr=False)
    organization: str = Field(min_length=1, max_length=200, repr=False)
    project: str = Field(min_length=1, max_length=200, repr=False)
    tier: str = Field(min_length=1, max_length=100)
    authentication: Literal["developer_api_key"]
    price_source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$", repr=False)
    region: str = Field(min_length=1, max_length=100)
    counter_revision: str = Field(min_length=1, max_length=200)
    purpose: Literal["synthetic_developer_verification"]
    payer_key: str = Field(pattern=r"^[a-f0-9]{64}$", repr=False)
    grant_expires_at: datetime

    @model_validator(mode="after")
    def paid_route(self):
        if self.route.route_class != "paid_api" or self.grant_expires_at.utcoffset() is None:
            raise ValueError("inference_credit_binding_invalid")
        return self


class CreditConsent(_ExactEvidence):
    """Credit-only authorization, scoped to one payload and evidence revision."""

    funding: Literal["subscription_api_credit"]
    binding: CreditBinding = Field(repr=False)
    evidence_revision: int = Field(ge=1)
    owner_id: str = Field(repr=False)
    actor_id: str = Field(repr=False)
    payload_sha256: str = Field(pattern=r"^[a-f0-9]{64}$", repr=False)
    gross_cap_micros: int = Field(ge=1, le=MAX_MICROS)
    valid_until: datetime

    @property
    def fingerprint(self):
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()


class CreditObservation(EntitlementObservation):
    binding: CreditBinding = Field(repr=False)
    remaining_micros: int = Field(ge=0, le=MAX_MICROS)
    charge_path: Literal[
        "credit_only_hard_stop", "purchased", "auto_reload", "invoice", "postpaid", "unknown"
    ]
    external_spend: Literal["exclusive", "shared", "unknown"]

    def assess(
        self,
        *,
        now: datetime,
        current: "CreditObservation",
        consent: CreditConsent,
        grant: RouteGrant,
        policy: OwnerInferencePolicy,
        profile: EndpointProfile,
        exposure: PaidExposure,
    ) -> EvidenceStatus:
        """Evaluate synthetic eligibility before any wire or ledger operation.

        The operator supplies current observation, grant and price independently
        of consent. This result confers no permit to reserve, count or send.
        """
        status = self.status(now)
        if status != "eligible_fixture":
            return status
        if self != current or self.binding != consent.binding:
            return "changed"
        binding = self.binding
        if (
            profile.provider_id != _CREDIT_PROVIDERS[binding.program]
            or not binding.route.matches(profile)
            or binding.route not in policy.allow
            or not profile.enabled
            or profile.billing_owner != "user"
            or profile.credential_source not in {"environment", "secret_manager", "user_runtime"}
            or (profile.access_policy is not None and profile.access_policy.auth_mode != "service")
            or profile.project_scope_id != binding.project
            or profile.tier_id != binding.tier
            or profile.counter is None
            or not profile.counter.approved
            or profile.counter.confidence != "authoritative"
            or profile.counter.counter_id != binding.counter_revision
            or profile.data_use_policy.status != "approved"
        ):
            return "unsupported"
        if (
            consent.funding != "subscription_api_credit"
            or consent.evidence_revision != self.revision
            or consent.valid_until.utcoffset() is None
            or not now < min(consent.valid_until, binding.grant_expires_at)
            or grant.route != binding.route
            or not grant.permits(
                owner_id=consent.owner_id,
                actor_id=consent.actor_id,
                payload_sha256=consent.payload_sha256,
                sensitivity="public",
                now=now,
            )
            or exposure.route != binding.route
            or exposure.payer_key != binding.payer_key
            or exposure.authenticated_rate_source != binding.price_source_sha256
            or exposure.consent_sha256 != consent.fingerprint
            or exposure.owner_cap_micros != policy.owner_monthly_cap_micros
            or not exposure.price_start <= now < exposure.price_end
            or not exposure.period.start <= now < exposure.period.end
            or self.charge_path != "credit_only_hard_stop"
            or self.external_spend != "exclusive"
        ):
            return "unverified"
        if exposure.upstream_maximum_micros > min(
            self.remaining_micros,
            consent.gross_cap_micros,
            exposure.root_cap_micros,
            exposure.owner_cap_micros,
            exposure.payer_cap_micros,
        ):
            return "exhausted"
        return "eligible_fixture"

    def require(self, **facts) -> None:
        if self.assess(**facts) != "eligible_fixture":
            raise PolicyDenied("inference_credit_entitlement_unavailable")
