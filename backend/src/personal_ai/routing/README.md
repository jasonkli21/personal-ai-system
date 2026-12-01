# Routing

This package owns provider-neutral endpoint eligibility, deterministic route decisions, integrity hashes, replay, quota-aware strategy evaluation, and dispatch coordination. It does not own the LiteLLM transport or Postgres SQL implementation.

## Entry points and boundaries

- `service.py` coordinates routing decisions and atomic authorization, reservation, and dispatch lifecycle operations.
- `contracts.py`, `decision_models.py`, `policy.py`, and `integrity.py` define stable records and rules.
- `registry.py`, `strategy.py`, `cascade.py`, and `configured.py` own profile and strategy behavior.
- Persistence implementations live in `personal_ai.persistence.postgres`; orchestration consumes an injected repository contract.

Routing tests live in `backend/tests/test_routing_*.py`, `backend/tests/test_provider_matrix.py`, and the usage suites. Decision persistence and replay retain their transaction and idempotency boundaries.

Adaptive routing adds shadow recommendations behind `RoutingStrategy`. The normal persistence factory composes the registry, quota accounting, explicit authorization, and configured strategy. Its default remains the quota-aware baseline; shadow evaluation cannot dispatch. No user workflow consumes adaptive routing while membership/revocation and provider-neutral dispatch acceptance remain open.

The synchronous strategy registry accepts only reviewed implementations declaring the bounded-pure execution contract. The measured 5 ms threshold is post-hoc and is not a timeout. Schema 6 records endpoint digests, bounded feature identity, and optional compact shadow metadata inside existing decision JSON. Historical schemas remain readable for deterministic replay and are excluded from feature training when decision-time identity is missing. No SQL schema change is needed. See the [ranking experiment](../../../../experiments/ranking/README.md).

The [strict-free preflight fixture](../../../../docs/context-inference-integration/strict-free-inference.md)
uses registry admission and exact owner/app narrowing for a single Gemini member.
The standalone selected pair owns its count and generation reservations. The
private shared application fixture instead uses a single-stage canonical route.
Its auxiliary count event and generation permit each authorize one mock send.
The transport consumes the current claim and returns neutral usage to the
router, which owns settlement. The isolated-root auxiliary denial and live
provider gate remain in force.


## Private offer selection

The joined strict-free fixture evaluates the exact authorized route through
the canonical registry and quota-aware deterministic strategy. Advisory
selection reads capacity without writing quota windows or decisions. The
private owner projection orders eligible fixture offers by the current CAS
policy and removes options outside exact app narrowing. Local included-plan
offers use a separate explicit preview and confirmation. Automatic routing
continues to accept only strict-free execution.
