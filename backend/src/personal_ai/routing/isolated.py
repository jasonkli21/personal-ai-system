"""Internal, source-free composition. Application factories never construct it."""

import hashlib
import hmac
import json
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timedelta
from typing import TYPE_CHECKING
from uuid import NAMESPACE_URL, UUID, uuid5

from personal_ai.auth.scope import ApplicationScope
from personal_ai.llm.errors import LLMError
from personal_ai.reasoning.policy import EFFORTS, Effort

from .capability_status import FixtureCapabilityStatus
from .contracts import Sensitivity
from .decision_models import PreparationIdentity, RoutingEvent
from .owner_policy import ExactRoute, PolicyDenied, order_candidates, read_policy
from .price import PaidExposure
from .registry import EndpointRegistryError
from .service import ISOLATED_RUN_PREFIX, RoutingFinalizationError
from .subscription_entitlements import IncludedPlanEvidence

if TYPE_CHECKING:
    from personal_ai.auth.dispatch_grants import SignedDispatchGrant
    from personal_ai.local_bridge.runtime import LocalChatInstallation, SelectedModelObservation

OPERATION = "bounded_generation"
NO_ROUTE = "no_authorized_external_inference_route"
# These are candidate-specific facts known before claim. Ambiguous authority failures stop.
ADVANCE_REASONS = frozenset(
    {
        "provider_quota_exhausted",
        "endpoint_quota_exhausted",
        "endpoint_health_unavailable",
        "quota-exhausted",
        "provider_endpoint_cooling_down",
        "inference_budget_exhausted",
        "required_quality_floor_not_met",
        "required_quality_evidence_stale_or_missing",
        "endpoint_disabled_or_unconfigured",
        "strict_free_attestation_expired",
    }
)


def _hash(value):
    return hashlib.sha256(
        json.dumps(value, separators=(",", ":"), sort_keys=True).encode()
    ).hexdigest()


@dataclass(frozen=True)
class SyntheticTransport:
    """Fixture adapter with one write entry point, without retries or network discovery."""

    write: Callable

    def __call__(self, profile, invocation, attempt, payload):
        return self.write(profile, invocation, attempt, payload)


@dataclass(frozen=True)
class _Admission:
    coordinator: "IsolatedInferenceRouting"
    root_id: UUID
    scope: ApplicationScope
    owner_id: str
    actor_id: str
    payload_sha256: str
    plan_sha256: str
    deadline: datetime
    revision: int
    candidate: int
    route: ExactRoute
    exposure: PaidExposure | None
    sensitivity: Sensitivity
    payload: bytes = field(default=b"", repr=False)

    @property
    def run_id(self):
        return f"{ISOLATED_RUN_PREFIX}{self.root_id}:{self.candidate}"

    @property
    def paid_endpoint(self):
        return self.route.profile if self.exposure is not None else None

    def root(self, connection, now, *, state="open", allow_expired=False):
        row = self.coordinator.repository.root(connection, self.root_id, self.owner_id)
        if (
            row is None
            or row[:5]
            != (
                self.payload_sha256,
                self.plan_sha256,
                self.deadline,
                self.candidate,
                state,
            )
            or (not allow_expired and now >= self.deadline)
        ):
            raise PolicyDenied("inference_request_fenced")
        return row

    def require(self, connection, now, *, decision=None, preparation=None, state="open"):
        row = self.root(connection, now, state=state)
        scope = self.coordinator.settings.verified_scope()
        if (
            (scope.owner_id, scope.acting_user_id, scope.application_id, scope.workspace_id)
            != (self.owner_id, self.actor_id, self.scope.application_id, self.scope.workspace_id)
            or (
                decision is not None
                and (
                    decision.request.run_id != self.run_id
                    or decision.selected != self.route.profile
                )
            )
            or (
                preparation is not None
                and (
                    preparation.prepared_input_sha256 != self.payload_sha256
                    or preparation.source_reference_sha256s
                )
            )
        ):
            raise PolicyDenied("inference_binding_changed")
        self.coordinator.require_authority(connection, self, now)
        return row

    def change(self, connection, *, state="open", attempt_id=None, advance=False):
        self.coordinator.repository.change_root(
            connection,
            root_id=self.root_id,
            owner_id=self.owner_id,
            candidate=self.candidate + int(advance),
            state=state,
            attempt_id=attempt_id,
        )

    def reserve(self, connection, usage, invocation, attempt_id, now):
        row = self.require(connection, now)
        if row[5] is not None:
            raise PolicyDenied("inference_request_fenced")
        if self.exposure is not None:
            usage.reserve_money_in_transaction(
                connection, invocation, attempt_id, self.root_id, self.exposure, now
            )
        self.change(connection, attempt_id=attempt_id)

    def require_reservation(self, connection, usage, invocation, attempt_id, now, *, claim=False):
        row = self.require(connection, now)
        if row[5] != attempt_id:
            raise PolicyDenied("inference_reservation_changed")
        if self.exposure is not None:
            usage.require_money_in_transaction(
                connection, invocation, attempt_id, self.root_id, self.exposure, now, claim=claim
            )
        if claim:
            self.change(connection, state="fenced", attempt_id=attempt_id)

    def before_send(self, routing, record, profile):
        with routing.observations.transaction(owner_id=self.owner_id) as connection:
            now = routing.observations.current_time(connection)
            self.require(connection, now, decision=record.decision, state="fenced")
            requirements = record.decision.request.requirements
            current = routing.registry._revalidate_selected(
                profile.ref,
                requirements,
                now=now,
                connection=connection,
                synthetic_paid=self.paid_endpoint,
            )
            if not self.route.matches(current):
                raise PolicyDenied("inference_binding_changed")
            routing._authorize(
                connection, self.owner_id, self.scope, profile.ref, record.decision.request, (), now
            )
            if routing.observations.current_time(connection) >= self.deadline:
                raise PolicyDenied("inference_deadline_expired")


@dataclass(frozen=True)
class PlanOfferEvidence:
    """Independent fixture observations for consent, program and allowance."""

    route: ExactRoute
    prepared_sha256: str
    installation_id: UUID
    connection_id: UUID
    connection_revision: int
    valid_until: datetime
    owner_plan_consent: bool
    distribution_eligible: bool
    account_model_verified: bool
    included_only_verified: bool

    def matches(self, admission, package, choice):
        return (
            self.route == admission.route
            and self.prepared_sha256 == package.fingerprint
            and self.installation_id == choice.audience
            and self.connection_id == package.connection_id
            and self.connection_revision == package.connection_revision
        )

    def eligible(self, now):
        return (
            self.valid_until.utcoffset() is not None
            and now < self.valid_until
            and self.owner_plan_consent is True
            and self.distribution_eligible is True
            and self.account_model_verified is True
            and self.included_only_verified is True
        )


@dataclass(frozen=True)
class SyntheticOffer:
    """An already prepared external turn and its trusted account eligibility check."""

    issuer: object
    conversation_id: object
    prepared: object
    choice: object
    installation: "LocalChatInstallation | None" = field(default=None, repr=False)
    model_observation: "SelectedModelObservation | None" = field(default=None, repr=False)
    requested_effort: Effort | None = None
    bridge: object | None = field(default=None, repr=False)


def _model_observation_current(offer, now):
    from personal_ai.local_bridge.runtime import SelectedModelObservation

    observation = offer.model_observation
    package = offer.prepared.connected_package
    return type(observation) is SelectedModelObservation and observation.current(
        registration_binding=offer.installation.registration_binding,
        caller_id=offer.choice.caller_id,
        model_id=package.model_id,
        now=now.timestamp(),
    )


@dataclass(frozen=True, repr=False)
class LocalPlanPreview:
    """One private source-free offer. The local runtime rechecks it under its send fence."""

    admission: _Admission
    offer: SyntheticOffer
    evidence: IncludedPlanEvidence
    original_key: UUID
    requested_effort: Effort | None = None
    bridge: object | None = field(default=None, repr=False)
    _proof: "SignedDispatchGrant | None" = None
    _confirmed: bool = False

    @property
    def confirmation(self):
        return _hash(
            [
                str(self.original_key),
                str(self.admission.root_id),
                self.offer.prepared.connected_package.fingerprint,
                self.offer.installation.registration_binding,
                self.evidence.model_dump(mode="json"),
                self.offer.model_observation.observed_at,
                asdict(self.offer.prepared.local_context_budget),
                self.requested_effort,
                self.offer.bridge.lifecycle.current_usage(
                    str(self.offer.installation.connection_id),
                    self.offer.installation.connection_revision,
                ).model_dump(mode="json"),
            ]
        )

    def _require_owner(self):
        scope = self.admission.coordinator.settings.verified_scope()
        if (
            scope.owner_id,
            scope.acting_user_id,
            scope.application_id,
            scope.workspace_id,
        ) != (
            self.admission.owner_id,
            self.admission.actor_id,
            self.admission.scope.application_id,
            self.admission.scope.workspace_id,
        ):
            raise PolicyDenied(NO_ROUTE)

    def capability_status(
        self, *, bridge, origin, authorization,
    ):
        """Inspect this exact prepared offer without contacting the bridge or provider."""
        self._require_owner()
        try:
            self._require_current(state="open")
            if bridge is not self.offer.bridge or bridge.installation != self.offer.installation:
                raise PolicyDenied(NO_ROUTE)
            bridge.require_foreground_preview(
                self.offer.prepared.connected_package,
                caller_id=self.evidence.caller_id,
                origin=origin,
                authorization=authorization,
            )
        except Exception:  # noqa: BLE001 - keep local account and package details private
            raise PolicyDenied(NO_ROUTE) from None
        budget = self.offer.prepared.local_context_budget
        return FixtureCapabilityStatus(
            "subscription", self.admission.route.model, "owner_confirmation_required",
            requested_effort=self.requested_effort,
            estimated_input_tokens=budget.selected_total,
            input_ceiling_tokens=budget.input_budget,
        )

    def _require_current(
        self, *, state="fenced", check_proof_expiry=True, current_usage=None,
    ):
        admission = self.admission
        coordinator = admission.coordinator
        package = self.offer.prepared.connected_package
        with coordinator.routing.observations.transaction(owner_id=admission.owner_id) as conn:
            now = coordinator.routing.observations.current_time(conn)
            row = admission.root(
                conn, now, state=state, allow_expired=not check_proof_expiry
            )
            if check_proof_expiry:
                coordinator.require_authority(conn, admission, now)
            else:
                coordinator.require_recovery_authority(conn, admission, now)
            current = coordinator.authority.plan_offer(
                conn, admission, package, self.offer.choice, now
            )
            usage = current_usage or self.offer.bridge.lifecycle.current_usage(
                str(self.offer.installation.connection_id), self.offer.installation.connection_revision,
            )
            if (
                row[5] is not None
                or type(current) is not IncludedPlanEvidence
                or current != self.evidence
                or (check_proof_expiry and current.status(now) != "eligible_fixture")
                or (check_proof_expiry and not _model_observation_current(self.offer, now))
                or (
                    check_proof_expiry
                    and
                    usage.state in {"limit", "unavailable"}
                    and usage.observed_at is not None
                    and usage.observed_at >= current.observed_at.timestamp()
                )
                or (
                    check_proof_expiry
                    and self._proof is not None
                    and now.timestamp() >= self._proof.claims.expires_at
                )
            ):
                raise PolicyDenied(NO_ROUTE)
        issuer = self.offer.issuer
        _, reservation = issuer._current(
            self.offer.conversation_id, package.reservation_id, package.fingerprint
        )
        issuer._recheck(
            self.offer.conversation_id, reservation, self.offer.choice, source_free=True
        )
        profile = issuer._profile(self.offer.choice, package.effective_sensitivity)
        if check_proof_expiry:
            issuer._require_local_context_budget(self.offer.prepared, profile)
        if not admission.route.matches(profile) or not any(
            candidate == profile for candidate in coordinator.routing.registry.refresh().profiles
        ):
            raise PolicyDenied(NO_ROUTE)

    def confirm(self, original_key: UUID, confirmation: str):
        self._require_owner()
        if (
            original_key != self.original_key
            or type(confirmation) is not str
            or not confirmation.isascii()
            or not hmac.compare_digest(confirmation, self.confirmation)
        ):
            raise PolicyDenied(NO_ROUTE)
        if self._confirmed:
            return self
        issuer = self.offer.issuer
        package = self.offer.prepared.connected_package
        profile = issuer._profile(self.offer.choice, package.effective_sensitivity)
        issuer._require_local_context_budget(self.offer.prepared, profile)
        admission = self.admission
        with admission.coordinator.routing.observations.transaction(
            owner_id=admission.owner_id
        ) as conn:
            now = admission.coordinator.routing.observations.current_time(conn)
            current_root = admission.coordinator.repository.root(
                conn, admission.root_id, admission.owner_id,
            )
            if current_root is None or current_root[4] not in {"open", "fenced"}:
                raise PolicyDenied(NO_ROUTE)
            row = admission.root(conn, now, state=current_root[4])
            grant = admission.coordinator.require_authority(conn, admission, now)
            if row[5] is not None:
                raise PolicyDenied(NO_ROUTE)
            current = admission.coordinator.authority.plan_offer(
                conn, admission, self.offer.prepared.connected_package,
                self.offer.choice, now,
            )
            usage = self.offer.bridge.lifecycle.current_usage(
                str(self.offer.installation.connection_id),
                self.offer.installation.connection_revision,
            )
            if (
                type(current) is not IncludedPlanEvidence
                or current != self.evidence
                or current.status(now) != "eligible_fixture"
                or not _model_observation_current(self.offer, now)
                or (
                    usage.state in {"limit", "unavailable"}
                    and usage.observed_at is not None
                    and usage.observed_at >= current.observed_at.timestamp()
                )
            ):
                raise PolicyDenied(NO_ROUTE)
            if current_root[4] == "open":
                admission.change(connection=conn, state="fenced")
        proof = issuer.dispatch(
            self.offer.conversation_id,
            self.offer.prepared,
            self.offer.choice,
            offer_deadline=min(
                admission.deadline, grant.valid_until, self.evidence.valid_until,
                datetime.fromtimestamp(
                    self.offer.model_observation.expires_at, tz=now.tzinfo,
                ),
            ),
            routing_root=admission.root_id,
            routing_operation_key=self.original_key,
        )
        return replace(self, _proof=proof, _confirmed=True)

    @property
    def proof(self):
        if not self._confirmed or self._proof is None:
            raise PolicyDenied(NO_ROUTE)
        return self._proof

    def authorize(self, *, root_id, package, claims, installation, session):
        return self._authorize(
            root_id=root_id, package=package, claims=claims,
            installation=installation, session=session,
        )

    def authorize_at_send(
        self, *, root_id, package, claims, installation, session, registration,
    ):
        """Use the protected store's in-transaction usage snapshot at send-start."""
        return self._authorize(
            root_id=root_id, package=package, claims=claims,
            installation=installation, session=session, registration=registration,
        )

    def _authorize(
        self, *, root_id, package, claims, installation, session, registration=None,
    ):
        if (
            not self._confirmed
            or root_id != self.admission.root_id
            or package != self.offer.prepared.connected_package
            or self._proof is None
            or claims != self._proof.claims
            or claims.routing_operation_key != self.original_key
            or installation != self.offer.installation
            or session.caller_id != claims.caller_id
            or session.origin != installation.origin
            or session.connection_id != claims.connection_id
            or session.connection_revision != installation.connection_revision
            or (
                registration is not None
                and (
                    registration.connection_id != str(installation.connection_id)
                    or registration.revision != installation.connection_revision
                    or registration.state != "connected"
                )
            )
        ):
            return False
        self._require_current(
            current_usage=registration.usage if registration is not None else None,
        )
        return True

    def local_record(self, package, *, outcome="pending", output_sha256=None):
        """Create an issuer-signed local send/terminal identity for the protected receipt."""
        from personal_ai.local_bridge.store import LocalBridgeRecord

        if (
            not self._confirmed
            or self._proof is None
            or package != self.offer.prepared.connected_package
            or self._proof.claims.routing_root != self.admission.root_id
            or self._proof.claims.routing_operation_key != self.original_key
            or self._proof.claims.package_hash != package.fingerprint
            or outcome not in {"pending", "success", "rejected"}
            or (outcome == "pending") != (output_sha256 is None)
        ):
            raise PolicyDenied(NO_ROUTE)
        installation = self.offer.installation
        payload = {
            "schema_version": 1,
            "owner_id": package.owner_id,
            "application_id": package.application_id,
            "workspace_id": package.workspace_id,
            "original_key": str(self.original_key),
            "root_id": str(self.admission.root_id),
            "package_fingerprint": package.fingerprint,
            "runtime_id": str(installation.runtime_id),
            "connection_id": str(installation.connection_id),
            "connection_revision": installation.connection_revision,
            "registration_binding": installation.registration_binding,
            "producer": "bridge_observed",
            "outcome": outcome,
            "output_sha256": output_sha256,
        }
        key_id = self.offer.issuer.signer.key_id
        signature = self.offer.issuer.signer.sign_local_terminal(payload)
        return LocalBridgeRecord(**payload, key_id=key_id, signature=signature)

    def status(self, original_key: UUID, *, bridge, origin, authorization):
        """Reauthorize original-key status without opening a new execution."""
        self._require_owner()
        self._require_current(check_proof_expiry=False)
        try:
            receipt = bridge.foreground_recovery_receipt(
                self.original_key,
                root_id=self.admission.root_id,
                package=self.offer.prepared.connected_package,
                registration_binding=self.offer.installation.registration_binding,
                origin=origin,
                authorization=authorization,
            )
        except Exception:  # noqa: BLE001 - keep receipt and registration details private
            raise PolicyDenied(NO_ROUTE) from None
        try:
            state = self.offer.issuer.reconcile(self.offer.conversation_id, original_key)
        except Exception:  # noqa: BLE001 - keep receipt and registration details private
            raise PolicyDenied(NO_ROUTE) from None
        record = receipt.local_record
        if record is None or record.key_id != self.offer.issuer.signer.key_id or not (
            self.offer.issuer.signer.verify_local_terminal(
                record.signed_payload(), record.signature
            )
        ):
            raise PolicyDenied(NO_ROUTE)
        if (
            record.original_key != original_key
            or record.root_id != self.admission.root_id
            or record.package_fingerprint != self.offer.prepared.connected_package.fingerprint
            or record.registration_binding != self.offer.installation.registration_binding
            or record.owner_id != self.admission.owner_id
            or record.application_id != self.admission.scope.application_id
            or record.workspace_id != self.admission.scope.workspace_id
        ):
            raise PolicyDenied(NO_ROUTE)
        if record.outcome == "success":
            result = {**state, "state": "completed", "receipt_outcome": "success"}
        elif record.outcome == "rejected":
            result = {**state, "state": "rejected", "receipt_outcome": "rejected"}
        else:
            result = {**state, "state": "unknown", "receipt_outcome": "unknown"}
        if (
            original_key != self.original_key
            or state.get("package_fingerprint") != self.offer.prepared.connected_package.fingerprint
            or state.get("state") not in {"dispatched", "completed", "unknown"}
        ):
            raise PolicyDenied(NO_ROUTE)
        return result

    def finalize(self, completion, *, bridge, origin, authorization, latency_ms=None):
        if not self._confirmed or self._proof is None:
            raise PolicyDenied(NO_ROUTE)
        receipt = bridge.foreground_recovery_receipt(
            self.original_key,
            root_id=self.admission.root_id,
            package=self.offer.prepared.connected_package,
            registration_binding=self.offer.installation.registration_binding,
            origin=origin,
            authorization=authorization,
        )
        record = receipt.local_record
        try:
            expected = hashlib.sha256(
                completion.text.encode("utf-8", errors="strict")
            ).hexdigest()
        except (AttributeError, UnicodeEncodeError):
            from personal_ai.storage.errors import ConversationConflictError

            raise ConversationConflictError("local_terminal_receipt_mismatch") from None
        if (
            record is None
            or record.outcome != "success"
            or record.output_sha256 != expected
            or record.original_key != self.original_key
            or record.root_id != self.admission.root_id
            or record.package_fingerprint != self.offer.prepared.connected_package.fingerprint
            or record.registration_binding != self.offer.installation.registration_binding
            or not self.offer.issuer.signer.verify_local_terminal(
                record.signed_payload(), record.signature
            )
        ):
            from personal_ai.storage.errors import ConversationConflictError

            raise ConversationConflictError("local_terminal_receipt_mismatch")
        return self.offer.issuer.finalize(
            self.offer.conversation_id,
            self.offer.prepared.message_id,
            self.offer.prepared.reservation.package_fingerprint,
            completion,
            latency_ms=latency_ms,
            local_record=record,
        )


class IsolatedInferenceRouting:
    """One bounded logical request across the canonical decision/attempt lifecycle.

    The injected authority supplies exact grants and optional price facts from
    independent fixture state. It must fail closed on restore, revoke or drift.
    """

    def __init__(self, routing, settings, *, authority):
        self.routing = routing
        self.settings = settings
        self.repository = settings.repository
        self.authority = authority

    def preference_status(
        self, *, narrowing, local_plan=None, bridge=None, origin=None, authorization=None,
        strict_free=None, request=None, task=None, digest=None, generation_settings=None,
    ) -> tuple[FixtureCapabilityStatus, ...]:
        """Order already checked private offers under the current owner's exact policy.

        The two fixture ports remain explicit. This projection confers no send authority.
        """
        identity = self.settings.verified_scope()
        revision, raw = self.repository.read(identity.owner_id)
        policy, diagnostic = read_policy(raw)
        if diagnostic or type(narrowing) is not frozenset:
            raise PolicyDenied(NO_ROUTE)
        scope = ApplicationScope(
            application_id=identity.application_id, workspace_id=identity.workspace_id,
        )
        allowed = tuple(route for route in policy.allow if route.scope == scope and route in narrowing)
        statuses = {}
        if local_plan is not None and local_plan.admission.coordinator is self:
            route = local_plan.admission.route
            if route in allowed:
                try:
                    statuses[route] = local_plan.capability_status(
                        bridge=bridge, origin=origin, authorization=authorization,
                    )
                except PolicyDenied:
                    pass
        if (
            strict_free is not None
            and strict_free.owner_settings is self.settings
            and strict_free.route in allowed
        ):
            try:
                route = strict_free.select(self.routing, request, task, digest, generation_settings)
                if route is not None:
                    now = self.routing.current_time(owner_id=identity.owner_id)
                    profile = self.routing.registry.revalidate_selected(
                        route.profile, request.requirements, now=now,
                    )
                    statuses[route] = strict_free.capability_status(
                        profile, request.requirements, digest, generation_settings, now,
                    )
            except (LLMError, EndpointRegistryError):
                pass
        if self.repository.read(identity.owner_id) != (revision, raw):
            raise PolicyDenied(NO_ROUTE)
        return tuple(
            statuses[route]
            for route_class in policy.routes
            for route in allowed
            if route.route_class == route_class and route in statuses
        )

    def require_authority(self, connection, admission, now):
        if self.authority.recovery_current(connection) is not True:
            raise PolicyDenied("inference_financial_reconciliation_required")
        revision, raw = self.repository.read_in_transaction(connection, admission.owner_id)
        policy, diagnostic = read_policy(raw)
        if diagnostic or revision != admission.revision or admission.route not in policy.allow:
            raise PolicyDenied("inference_policy_changed")
        grant, exposure = self.authority.current(connection, admission, now)
        if (
            grant is None
            or grant.route != admission.route
            or not grant.permits(
                owner_id=admission.owner_id,
                actor_id=admission.actor_id,
                payload_sha256=admission.payload_sha256,
                sensitivity=admission.sensitivity,
                now=now,
            )
            or exposure != admission.exposure
            or (
                exposure is not None
                and (
                    exposure.route != admission.route
                    or exposure.owner_cap_micros != policy.owner_monthly_cap_micros
                    or not exposure.price_start <= now < exposure.price_end
                    or not exposure.period.start <= now < exposure.period.end
                )
            )
        ):
            raise PolicyDenied("inference_authority_changed")
        return grant

    def require_recovery_authority(self, connection, admission, now):
        """Recheck read authority and immutable route identity without send-proof expiry."""
        if self.authority.recovery_current(connection) is not True:
            raise PolicyDenied("inference_financial_reconciliation_required")
        revision, raw = self.repository.read_in_transaction(connection, admission.owner_id)
        policy, diagnostic = read_policy(raw)
        if diagnostic or revision != admission.revision or admission.route not in policy.allow:
            raise PolicyDenied("inference_policy_changed")
        grant, exposure = self.authority.current(connection, admission, now)
        if (
            grant is None
            or grant.route != admission.route
            or not grant.permits(
                owner_id=admission.owner_id,
                actor_id=admission.actor_id,
                payload_sha256=admission.payload_sha256,
                sensitivity=admission.sensitivity,
                now=now,
            )
            or exposure != admission.exposure
        ):
            raise PolicyDenied("inference_authority_changed")
        return grant

    def _open(self, *, request, task, payload, ranked, recipient, narrowing):
        payload_sha256 = hashlib.sha256(payload).hexdigest()
        identity = self.settings.verified_scope()
        scope = ApplicationScope(
            application_id=identity.application_id, workspace_id=identity.workspace_id
        )
        if (
            request.operation not in {None, OPERATION}
            or request.source_reference_sha256s
            or request.run_id is not None
            or (request.requirements.execution_mode, request.requirements.automatic)
            != ("STRICT_FREE", True)
            or request.requirements.required_capabilities != {OPERATION}
            or request.requirements.sensitivity == "restricted"
            or request.requirements.input_tokens is None
            or request.requirements.output_tokens is None
            or not 0 < request.requirements.output_tokens
            or request.requirements.input_tokens + request.requirements.output_tokens > 200_000
            or task.cascade_policy is not None
            or task.max_auxiliary_calls != 0
            or task.max_physical_attempts != 1
            or len(ranked) > 16
        ):
            raise PolicyDenied(NO_ROUTE)
        root_id = uuid5(
            NAMESPACE_URL,
            _hash(
                [
                    "isolated-inference",
                    identity.owner_id,
                    scope.application_id,
                    OPERATION,
                    request.request_id,
                ]
            ),
        )
        with self.routing.observations.transaction(owner_id=identity.owner_id) as connection:
            now = self.routing.observations.current_time(connection)
            revision, raw = self.repository.read_in_transaction(connection, identity.owner_id)
            policy, diagnostic = read_policy(raw)
            if diagnostic:
                raise PolicyDenied(NO_ROUTE)
            if self.authority.recovery_current(connection) is not True:
                raise PolicyDenied(NO_ROUTE)
            snapshot = self.routing.registry.candidates(
                request.requirements, now=now, connection=connection
            )
            profiles = tuple(assessment.profile for assessment in snapshot.assessments)
            # The existing strategy supplies the within-class rank; the current
            # canonical routing path still rechecks eligibility, quality and capacity.
            ranked = tuple(
                route
                for route in ranked
                if any(
                    route.matches(profile) and profile.data_use_policy.status == "approved"
                    for profile in profiles
                )
            )
            facts = {}
            for route in ranked:
                probe = _Admission(
                    self,
                    root_id,
                    scope,
                    identity.owner_id,
                    identity.acting_user_id,
                    payload_sha256,
                    "",
                    now,
                    revision,
                    0,
                    route,
                    None,
                    request.requirements.sensitivity,
                )
                grant, exposure = self.authority.current(connection, probe, now)
                if grant is not None and (
                    (route.route_class == "paid_api") == (exposure is not None)
                ):
                    facts[route] = grant, exposure
            ordered = order_candidates(
                policy,
                ranked=ranked,
                grants=tuple(grant for grant, _ in facts.values()),
                owner_id=identity.owner_id,
                actor_id=identity.acting_user_id,
                scope=scope,
                recipient=recipient,
                payload_sha256=payload_sha256,
                narrowing=narrowing,
                sensitivity=request.requirements.sensitivity,
                now=now,
            )
            if not ordered:
                raise PolicyDenied(NO_ROUTE)
            plan_sha256 = _hash(
                [
                    revision,
                    identity.acting_user_id,
                    scope.model_dump(),
                    recipient,
                    request.model_dump(mode="json"),
                    task.model_dump(mode="json"),
                    [
                        [
                            route.model_dump(mode="json"),
                            facts[route][1].fingerprint if facts[route][1] else None,
                        ]
                        for route in ordered
                    ],
                ]
            )
            row = self.repository.open_root(
                connection,
                root_id=root_id,
                owner_id=identity.owner_id,
                payload=payload_sha256,
                plan=plan_sha256,
                deadline=now + timedelta(milliseconds=task.deadline_ms),
            )
            if row[4] != "open" or now >= row[2]:
                raise PolicyDenied("inference_request_fenced")
            return tuple(
                _Admission(
                    self,
                    root_id,
                    scope,
                    identity.owner_id,
                    identity.acting_user_id,
                    payload_sha256,
                    plan_sha256,
                    row[2],
                    revision,
                    index,
                    route,
                    facts[route][1],
                    request.requirements.sensitivity,
                    payload,
                )
                for index, route in enumerate(ordered)
                if index >= row[3]
            )

    def _advance(self, admission, *, permit=None):
        identity = self.settings.verified_scope()
        if (
            identity.owner_id != admission.owner_id
            or identity.acting_user_id != admission.actor_id
            or identity.application_id != admission.scope.application_id
            or identity.workspace_id != admission.scope.workspace_id
        ):
            raise PolicyDenied(NO_ROUTE)
        with self.routing.observations.transaction(owner_id=admission.owner_id) as connection:
            now = self.routing.observations.current_time(connection)
            may_advance = True
            if permit is None:
                row = admission.require(connection, now)
                if row[5] is not None:
                    raise PolicyDenied("inference_request_fenced")
            else:
                if self.authority.recovery_current(connection) is not True:
                    raise PolicyDenied("inference_financial_reconciliation_required")
                row = admission.root(connection, now, allow_expired=True)
                try:
                    admission.require(connection, now)
                except PolicyDenied:
                    # The exact unclaimed attempt can be released. Changed authority
                    # or expiry prevents progression to another candidate.
                    may_advance = False
                record = self.routing.observations.lock_root(
                    connection,
                    owner_id=admission.owner_id,
                    scope=admission.scope,
                    decision_id=permit.decision_id,
                )
                if (
                    row[5] != permit.attempt_id
                    or record.status != "authorized"
                    or record.events[-1].permit != permit
                    or record.decision.request.run_id != admission.run_id
                ):
                    raise PolicyDenied("inference_request_fenced")
                self.routing.usage.cancel_unclaimed_in_transaction(
                    connection,
                    permit,
                    root_id=admission.root_id,
                    paid=admission.exposure is not None,
                    now=now,
                )
                self.routing.observations.append_in_transaction(
                    connection,
                    scope=admission.scope,
                    record=record,
                    event=RoutingEvent(
                        kind="failed",
                        occurred_at=now,
                        reason="inference_definitive_no_send",
                        attempt_id=permit.attempt_id,
                    ),
                )
            admission.change(
                connection,
                state="open" if may_advance else "stopped",
                advance=may_advance,
            )

    def preview_plan(
        self, *, route, request, task, payload, prepare_candidate, narrowing,
        bridge, requested_effort: Effort | None = None,
    ):
        """Offer a single explicit local route, with no other candidate to advance to."""
        if (
            route.route_class != "subscription" or type(narrowing) is not frozenset
            or bridge is None
            or (
                requested_effort is not None
                and (type(requested_effort) is not str or requested_effort not in EFFORTS)
            )
        ):
            raise PolicyDenied(NO_ROUTE)

        def prepare_local(candidate, decision):
            bounds = request.requirements
            offer = prepare_candidate(
                candidate, decision, input_ceiling=bounds.input_tokens,
                output_reserve=bounds.output_tokens,
            )
            if (
                type(offer) is not SyntheticOffer
                or offer.installation is None
                or offer.prepared.local_input_ceiling != bounds.input_tokens
                or offer.prepared.local_output_reserve != bounds.output_tokens
            ):
                raise PolicyDenied(NO_ROUTE)
            return replace(
                offer, requested_effort=requested_effort, bridge=bridge,
            )

        return self.prepare(
            request=request,
            task=task,
            payload=payload,
            ranked=(route,),
            recipient=route.recipient,
            prepare_candidate=prepare_local,
            narrowing=narrowing,
        )

    def _offer(self, admission, offer):
        from personal_ai.local_bridge.runtime import LocalChatInstallation
        from personal_ai.services.external_turns.service import ExternalTurnService

        if (
            type(offer) is not SyntheticOffer
            or type(offer.issuer) is not ExternalTurnService
            or offer.prepared.connected_package is None
        ):
            raise PolicyDenied(NO_ROUTE)
        package = offer.prepared.connected_package
        reservation = offer.prepared.reservation
        if (
            package.owner_id != admission.owner_id
            or package.application_id != admission.scope.application_id
            or package.workspace_id != admission.scope.workspace_id
            or package.execution_profile.endpoint != admission.route.profile
            or package.model_id != admission.route.model
            or package.effective_sensitivity != admission.sensitivity
            or reservation.request_digest != admission.payload_sha256
            or reservation.selected_memory_ids
            or offer.issuer.local_chat is None
            or offer.issuer.local_chat.scope.actor_id != admission.actor_id
        ):
            raise PolicyDenied("inference_binding_changed")
        with self.routing.observations.transaction(owner_id=admission.owner_id) as connection:
            now = self.routing.observations.current_time(connection)
            row = admission.require(connection, now)
            grant = self.require_authority(connection, admission, now)
            evidence = self.authority.plan_offer(connection, admission, package, offer.choice, now)
            if row[5] is not None:
                raise PolicyDenied(NO_ROUTE)
            installation = offer.installation
            if installation is None:
                # Historical fixture authority. The explicit preview entry point
                # requires the exact observation and cannot select this branch.
                if type(evidence) is not PlanOfferEvidence or not evidence.matches(
                    admission, package, offer.choice
                ):
                    raise PolicyDenied(NO_ROUTE)
                if not evidence.eligible(now):
                    admission.change(connection, advance=True)
                    return None
            else:
                if offer.bridge is None or offer.bridge.installation != installation:
                    raise PolicyDenied(NO_ROUTE)
                if (
                    type(installation) is not LocalChatInstallation
                    or type(evidence) is not IncludedPlanEvidence
                    or evidence.route != admission.route
                    or evidence.package_sha256 != package.fingerprint
                    or evidence.registration_sha256 != installation.registration_binding
                    or evidence.caller_id != offer.choice.caller_id
                    or installation.scope != offer.issuer.local_chat.scope
                    or installation.connection_id != package.connection_id
                    or installation.connection_revision != package.connection_revision
                    or installation.runtime_id != offer.choice.audience
                    or installation.signer_key_id != offer.issuer.signer.key_id
                    or reservation.source_snapshots
                    or evidence.status(now) != "eligible_fixture"
                    or not _model_observation_current(offer, now)
                ):
                    raise PolicyDenied(NO_ROUTE)
                original_key = UUID(json.loads(admission.payload)["idempotency_key"])
                usage = offer.bridge.lifecycle.current_usage(
                    str(installation.connection_id), installation.connection_revision
                )
                if (
                    usage.state in {"limit", "unavailable"}
                    and usage.observed_at is not None
                    and usage.observed_at >= evidence.observed_at.timestamp()
                ):
                    raise PolicyDenied(NO_ROUTE)
            if installation is None:
                admission.change(connection, state="fenced")
        if installation is None:
            # Historical fixture composition retains its pre-confirm dispatch contract.
            return offer.issuer.dispatch(
                offer.conversation_id,
                offer.prepared,
                offer.choice,
                offer_deadline=min(admission.deadline, grant.valid_until, evidence.valid_until),
                routing_root=admission.root_id,
            )
        profile = offer.issuer._profile(offer.choice, package.effective_sensitivity)
        offer.issuer._require_local_context_budget(offer.prepared, profile)
        reservation = offer.issuer.bind_routing_requirement(
            offer.conversation_id,
            offer.prepared,
            routing_root=admission.root_id,
            routing_operation_key=original_key,
        )
        offer = replace(offer, prepared=replace(offer.prepared, reservation=reservation))
        return LocalPlanPreview(
            admission, offer, evidence, original_key,
            requested_effort=offer.requested_effort,
            bridge=offer.bridge,
        )

    def prepare(
        self,
        *,
        request,
        task,
        payload,
        ranked,
        recipient,
        prepare_candidate,
        quality_evidence=(),
        routing_signals=(),
        narrowing=None,
    ):
        """Reserve a candidate or issue an executable local offer only after fencing."""
        try:
            return self._prepare(
                request=request,
                task=task,
                payload=payload,
                ranked=ranked,
                recipient=recipient,
                prepare_candidate=prepare_candidate,
                quality_evidence=quality_evidence,
                routing_signals=routing_signals,
                narrowing=narrowing,
            )
        except PolicyDenied:
            raise
        except Exception:  # noqa: BLE001 - source and provider details are private
            raise PolicyDenied(NO_ROUTE) from None

    def _prepare(
        self,
        *,
        request,
        task,
        payload,
        ranked,
        recipient,
        prepare_candidate,
        quality_evidence=(),
        routing_signals=(),
        narrowing=None,
    ):
        if type(payload) is not bytes or not 0 < len(payload) <= 262144:
            raise PolicyDenied(NO_ROUTE)
        candidates = self._open(
            request=request,
            task=task,
            payload=payload,
            ranked=ranked,
            recipient=recipient,
            narrowing=narrowing,
        )
        for admission in candidates:
            with self.routing.observations.transaction(owner_id=admission.owner_id) as connection:
                admission.require(connection, self.routing.observations.current_time(connection))
            if admission.route.route_class == "subscription":
                offer = prepare_candidate(admission.route, None)
                if offer is None:
                    self._advance(admission)
                    continue
                proof = self._offer(admission, offer)
                if proof is not None:
                    return proof
                continue
            requirements = request.requirements
            if admission.exposure is not None:
                requirements = type(requirements).model_validate(
                    {
                        **requirements.model_dump(),
                        "execution_mode": "EXPLICIT_BYOK",
                        "automatic": False,
                    }
                )
            scoped_request = type(request).model_validate(
                {
                    **request.model_dump(),
                    "request_id": f"{admission.root_id}:{admission.candidate}",
                    "run_id": admission.run_id,
                    "operation": OPERATION,
                    "requirements": requirements.model_dump(),
                }
            )
            decision = self.routing._route(
                owner_id=admission.owner_id,
                scope=admission.scope,
                task=task,
                request=scoped_request,
                quality_evidence=quality_evidence,
                routing_signals=routing_signals,
                admission=admission,
            )
            if decision.selected is None:
                reasons = {
                    code
                    for candidate in decision.candidates
                    for code in candidate.rejection_reasons
                }
                if reasons and reasons <= ADVANCE_REASONS:
                    self._advance(admission)
                    continue
                raise PolicyDenied(NO_ROUTE)
            preparation = prepare_candidate(admission.route, decision)
            if preparation is None:
                self._advance(admission)
                continue
            if not isinstance(preparation, PreparationIdentity):
                raise PolicyDenied(NO_ROUTE)
            try:
                permit = self.routing._finalize(
                    owner_id=admission.owner_id,
                    scope=admission.scope,
                    decision_id=decision.routing_decision_id,
                    preparation=preparation,
                    operation=OPERATION,
                    admission=admission,
                )
            except RoutingFinalizationError as error:
                if error.code not in ADVANCE_REASONS:
                    raise PolicyDenied(NO_ROUTE) from None
                self._advance(admission)
                continue
            return admission, permit
        raise PolicyDenied(NO_ROUTE)

    def abandon_unclaimed(self, prepared):
        admission, permit = prepared
        if admission.coordinator is not self:
            raise PolicyDenied(NO_ROUTE)
        self._advance(admission, permit=permit)

    def dispatch(self, prepared, *, transport):
        admission, permit = prepared
        if (
            admission.coordinator is not self
            or type(transport) is not SyntheticTransport
            or hashlib.sha256(admission.payload).hexdigest() != admission.payload_sha256
        ):
            raise PolicyDenied(NO_ROUTE)
        try:
            return self.routing._dispatch(
                owner_id=admission.owner_id,
                scope=admission.scope,
                permit=permit,
                operation=OPERATION,
                send=lambda profile, invocation, attempt: transport(
                    profile,
                    invocation,
                    attempt,
                    admission.payload,
                ),
                admission=admission,
            )
        except Exception:  # noqa: BLE001 - transport and authority errors stay content-free
            # Failure after commit never makes the logical root executable again.
            raise PolicyDenied("inference_execution_unavailable") from None
