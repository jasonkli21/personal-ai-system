"""Synthetic credit eligibility evidence stops before transport or ledger admission."""

from datetime import timedelta
from hashlib import sha256
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from personal_ai.routing.contracts import CounterCompatibility
from personal_ai.routing.owner_policy import FREE_ONLY, PolicyDenied
from personal_ai.routing.subscription_entitlements import (
    CreditBinding,
    CreditConsent,
    CreditObservation,
)
from tests.test_isolated_inference import (
    NOW,
    PAYLOAD,
    Authority,
    binding,
    paid_profile,
    policy,
    price,
)


@pytest.fixture(
    params=[
        ("openai_api_grant", "openai"),
        ("claude_console_monthly", "anthropic"),
        ("google_cloud_benefit", "gemini"),
    ]
)
def credit(request):
    program, provider = request.param
    profile = paid_profile().model_copy(
        update={
            "provider_id": provider,
            "project_scope_id": "fixture-project",
            "tier_id": "fixture-grant",
        }
    )
    counter = CounterCompatibility(
        endpoint_profile_id=profile.endpoint_profile_id,
        endpoint_id=profile.endpoint_id,
        deployment_id=profile.deployment_id,
        credential_scope_id=profile.credential_scope_id,
        account_scope_id=profile.account_scope_id,
        provider_id=provider,
        model_id=profile.model_id,
        serializer_id=profile.serializer_id,
        counter_id="fixture-authoritative",
        confidence="authoritative",
        approved=True,
        provenance_reference="fixture-counter-only",
    )
    profile = profile.model_copy(
        update={"counter": counter, "capabilities": profile.capabilities | {"token_counting"}}
    )
    route = binding(profile, "paid_api")
    expected = CreditBinding(
        route=route,
        program=program,
        grant_ref="fixture-grant",
        beneficiary="fixture-beneficiary",
        billing_account="fixture-billing",
        organization="fixture-org",
        project=profile.project_scope_id,
        region="fixture-region",
        tier=profile.tier_id,
        authentication="developer_api_key",
        counter_revision=counter.counter_id,
        price_source_sha256="d" * 64,
        purpose="synthetic_developer_verification",
        payer_key="f" * 64,
        grant_expires_at=NOW + timedelta(days=1),
    )
    consent = CreditConsent(
        funding="subscription_api_credit",
        binding=expected,
        evidence_revision=2,
        owner_id="owner",
        actor_id="fixture|owner",
        payload_sha256=sha256(PAYLOAD).hexdigest(),
        gross_cap_micros=8,
        valid_until=NOW + timedelta(minutes=2),
    )
    observation = CreditObservation(
        binding=expected,
        provenance="fixture",
        state="active",
        revision=2,
        observed_at=NOW - timedelta(minutes=1),
        valid_until=NOW + timedelta(minutes=1),
        remaining_micros=12,
        charge_path="credit_only_hard_stop",
        external_spend="exclusive",
    )
    grant, _ = Authority().current(
        None,
        SimpleNamespace(
            route=route,
            owner_id="owner",
            actor_id="fixture|owner",
            payload_sha256=consent.payload_sha256,
        ),
        NOW,
    )
    return observation, {
        "now": NOW,
        "current": observation,
        "consent": consent,
        "grant": grant,
        "policy": policy(route, cap=8),
        "profile": profile,
        "exposure": price(route, NOW, consent_sha256=consent.fingerprint),
    }


def test_exact_credit_only_fixture_eligibility_has_no_execution_permit(credit):
    observation, facts = credit
    assert observation.assess(**facts) == "eligible_fixture"
    assert observation.require(**facts) is None
    # Redacted status is the projection exposed to the operator.
    assert "fixture-beneficiary" not in repr(observation)
    assert "fixture-project" not in repr(facts["consent"])


@pytest.mark.parametrize(
    ("field", "value", "status"),
    [
        ("state", "exhausted", "exhausted"),
        ("state", "revoked", "changed"),
        ("state", "unsupported", "unsupported"),
        ("provenance", "documented", "unverified"),
        ("provenance", "approved_account", "approval_required"),
        ("charge_path", "auto_reload", "unverified"),
        ("charge_path", "purchased", "unverified"),
        ("charge_path", "invoice", "unverified"),
        ("charge_path", "postpaid", "unverified"),
        ("charge_path", "unknown", "unverified"),
        ("external_spend", "shared", "unverified"),
        ("external_spend", "unknown", "unverified"),
        ("remaining_micros", 0, "exhausted"),
    ],
)
def test_documented_offer_or_unsafe_billing_topology_cannot_admit_credit(
    credit, field, value, status
):
    observation, facts = credit
    observation = observation.model_copy(update={field: value})
    assert observation.assess(**(facts | {"current": observation})) == status
    with pytest.raises(PolicyDenied, match="credit_entitlement_unavailable"):
        observation.require(**(facts | {"current": observation}))


@pytest.mark.parametrize(
    "field",
    [
        "grant_ref",
        "beneficiary",
        "billing_account",
        "organization",
        "project",
        "region",
        "tier",
        "counter_revision",
        "credential",
        "account",
        "price_revision",
        "recipient",
        "model",
    ],
)
def test_refunding_or_crossed_credit_grant_requires_new_exact_consent(credit, field):
    observation, facts = credit
    bound = observation.binding
    if field in type(bound.route).model_fields:
        wrong = bound.model_copy(update={"route": bound.route.model_copy(update={field: "other"})})
    else:
        wrong = bound.model_copy(update={field: "other"})
    current = observation.model_copy(update={"binding": wrong})
    assert observation.assess(**(facts | {"current": current})) == "changed"
    with pytest.raises(PolicyDenied):
        current.require(**(facts | {"current": current}))


@pytest.mark.parametrize(
    ("target", "change"),
    [
        ("consent", {"evidence_revision": 1}),
        ("consent", {"owner_id": "other"}),
        ("consent", {"actor_id": "other"}),
        ("consent", {"payload_sha256": "a" * 64}),
        ("consent", {"funding": "ordinary_paid"}),
        ("consent", {"valid_until": NOW}),
        ("consent", {"gross_cap_micros": 1}),
        ("exposure", {"consent_sha256": "c" * 64}),
        ("exposure", {"payer_key": "0" * 64}),
        ("exposure", {"authenticated_rate_source": "0" * 64}),
        ("exposure", {"price_end": NOW}),
        ("exposure", {"upstream_maximum_micros": 9}),
        ("profile", {"provider_id": "native-mcp"}),
        ("profile", {"tier_id": "downgraded"}),
        ("profile", {"project_scope_id": "other"}),
        ("profile", {"counter": None}),
        ("profile", {"credential_source": "none"}),
        ("grant", {"valid_until": NOW}),
        ("grant", {"credential_owner_verified": False}),
        ("current", {"revision": 3}),
        ("current", {"remaining_micros": 8}),
    ],
)
def test_exact_owner_profile_and_price_are_independent_from_credit_facts(credit, target, change):
    observation, facts = credit
    modified = facts[target].model_copy(update=change)
    if target == "consent":
        # Even a new price binding cannot turn an incorrect consent into authority.
        facts["exposure"] = facts["exposure"].model_copy(
            update={"consent_sha256": modified.fingerprint}
        )
    facts[target] = modified
    with pytest.raises(PolicyDenied):
        observation.require(**facts)


def test_free_only_and_stale_or_expired_grant_fail_closed(credit):
    observation, facts = credit
    with pytest.raises(PolicyDenied):
        observation.require(**(facts | {"policy": FREE_ONLY}))
    with pytest.raises(PolicyDenied):
        observation.require(**(facts | {"now": observation.valid_until}))

    expired = observation.binding.model_copy(update={"grant_expires_at": NOW})
    current = observation.model_copy(update={"binding": expired})
    consent = facts["consent"].model_copy(update={"binding": expired})
    exposure = facts["exposure"].model_copy(update={"consent_sha256": consent.fingerprint})
    with pytest.raises(PolicyDenied):
        current.require(**(facts | {"current": current, "consent": consent, "exposure": exposure}))


def test_consumer_credentials_and_native_entitlement_cannot_describe_an_api_grant(credit):
    observation, _ = credit
    facts = observation.binding.model_dump()
    with pytest.raises(ValidationError):
        CreditBinding.model_validate(facts | {"authentication": "consumer_oauth"})
    with pytest.raises(ValidationError):
        CreditBinding.model_validate(facts | {"program": "native_host"})
