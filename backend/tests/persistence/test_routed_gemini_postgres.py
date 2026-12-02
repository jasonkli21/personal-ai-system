"""Native joined witness through the authenticated shared consumer entry point."""

import json
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from threading import Barrier
from uuid import uuid4, uuid5

import httpx
import pytest

from personal_ai.llm.client import InferenceContext
from personal_ai.llm.errors import LLMInvalidRequestError
from tests.app_context_support.gemini_receiver import gemini_loopback_receiver
from tests.app_context_support.routed_gemini import PROMPT, PUBLIC_MESSAGES, RoutedGemini
from tests.app_context_support.shared import READING_APP, TRAVEL_APP
from tests.persistence.test_shared_application_service_postgres import (
    RecoveryWitness,
    query,
    shared_db,
    shared_factory,
    snapshot_database,
)
from tests.test_inference_execution import response
from tests.test_shared_application_service import B, body, create, post, provision, status

__all__ = ["gemini_loopback_receiver", "shared_db", "shared_factory"]
pytestmark = pytest.mark.persistence_integration


def make_host(shared_factory, shared_db, receiver, **kwargs):
    host = shared_factory(
        selected=(READING_APP, TRAVEL_APP),
        public_fixture=READING_APP.app,
        generation=lambda host: RoutedGemini(host, shared_db, receiver, **kwargs),
    )
    target = provision(host, READING_APP, workspace=None, grant=False)
    host.generation.approve(target.principal)
    return host, target


def attempts(database):
    return query(
        database,
        """
        SELECT i.operation, a.status, a.dispatch_claimed_at IS NOT NULL, a.reserved_tokens,
               a.input_tokens, a.output_tokens, a.usage_confidence
        FROM provider_attempts a JOIN provider_invocations i USING (invocation_id)
        ORDER BY a.started_at
    """,
    )


def test_joined_completion_and_original_key_replay(
    shared_factory, shared_db, monkeypatch, record_property
):
    arrivals = []

    def receiver(request):
        arrivals.append((
            request.url,
            json.loads(request.content),
            sha256(request.content).hexdigest(),
        ))
        return response(request)

    host, target = make_host(shared_factory, shared_db, receiver)
    fixture_type = type(host.generation.fixture)
    select = fixture_type.select

    def select_without_publication(fixture, *args, **kwargs):
        selected = select(fixture, *args, **kwargs)
        assert selected == host.generation.route
        assert not arrivals and not attempts(shared_db)
        for table in ("routing_decisions", "provider_quota_bucket_windows"):
            assert query(shared_db, f"SELECT COUNT(*) FROM {table}") == [(0,)]
        return selected

    monkeypatch.setattr(fixture_type, "select", select_without_publication)
    conversation = create(host, target)
    payload = body(content=PROMPT)
    first = post(host, target, conversation, "continue", payload)
    assert first.status_code == 200 and "response.completed" in first.text, first.text
    observed = status(host, target, conversation, payload)
    assert observed.status_code == 200 and observed.json()["state"] == "completed"
    replayed = post(host, target, conversation, "continue", payload)
    assert replayed.status_code == 200 and "response.completed" in replayed.text
    assert len(arrivals) == 2
    (count_url, counted, count_wire_sha256), (generate_url, generated, generate_wire_sha256) = arrivals
    assert count_url.path.endswith(":countTokens") and generate_url.path.endswith(
        ":generateContent"
    )
    assert count_url.host == generate_url.host == "generativelanguage.googleapis.com"
    assert counted["generateContentRequest"]["contents"] == generated["contents"]
    assert count_wire_sha256 != generate_wire_sha256
    # Keep the positive receiver witness joined to the exact native
    # preparation/count event and terminal below. Digests are safe to retain;
    # request contents are synthetic and are not emitted as test properties.
    record_property("joined_count_wire_sha256", count_wire_sha256)
    record_property("joined_generate_wire_sha256", generate_wire_sha256)
    message, = generated["contents"]
    part, = message["parts"]
    assert message["role"] == "user" and part == {"text": PROMPT}
    prepared_sha256 = sha256(json.dumps(
        {"messages": [[message["role"], part["text"]]], "schema": None},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    ).encode()).hexdigest()
    (root, count_event), (_, authorization), (_, dispatched) = query(
        shared_db,
        """
        SELECT decision_id, payload FROM routing_decision_events
        WHERE kind IN ('auxiliary', 'authorized', 'dispatched') ORDER BY sequence
        """,
    )
    count_event_id = uuid5(root, f"exact-count:{prepared_sha256}")
    assert count_event["event_id"] == str(count_event_id)
    record_property("joined_normalized_input_sha256", prepared_sha256)
    record_property("joined_count_event_id", str(count_event_id))
    count_invocation_id = uuid5(root, f"auxiliary:{count_event_id}")
    count_attempt_id = uuid5(count_invocation_id, "provider-attempt:1")
    assert authorization["preparation"]["prepared_input_sha256"] == prepared_sha256
    assert authorization["preparation"]["input_tokens"] == 35
    assert authorization["permit"]["attempt_id"] == dispatched["attempt_id"]
    assert query(
        shared_db,
        """
        SELECT i.operation, a.attempt_id::text
        FROM provider_attempts a JOIN provider_invocations i USING (invocation_id)
        WHERE a.status = 'success' ORDER BY a.started_at
        """,
    ) == [
        ("token_counting", str(count_attempt_id)),
        ("bounded_generation", dispatched["attempt_id"]),
    ]
    assert attempts(shared_db) == [
        ("token_counting", "success", True, 128, 35, None, "exact"),
        ("bounded_generation", "success", True, 135, 35, 1, "exact"),
    ]
    assert query(shared_db, "SELECT status, auxiliary_calls_used FROM routing_decisions") == [
        ("closed", 1)
    ]
    assert query(
        shared_db,
        """
        SELECT state, settled_units FROM provider_quota_reservations ORDER BY settled_units
    """,
    ) == [("settled", 1), ("settled", 1), ("settled", 35), ("settled", 36)]
    wrong = provision(host, READING_APP, B, workspace=None, grant=False)
    host.generation.approve(wrong.principal)
    assert status(host, wrong, conversation, payload).status_code == 404
    crossed = provision(host, TRAVEL_APP, grant=False)
    assert post(host, crossed, conversation, "continue", payload).status_code == 403
    host.generation.grants = ()
    assert status(host, target, conversation, payload).status_code == 403
    assert post(host, target, conversation, "continue", payload).status_code == 403
    assert len(arrivals) == 2


@pytest.mark.parametrize(
    "mismatch", ["count-event-link", "wire-payload", "successful-count-wrong-digest"]
)
def test_committed_preparation_mismatch_never_generates_or_completes(
    shared_factory, shared_db, gemini_loopback_receiver, mismatch, monkeypatch, record_property,
):
    receiver, observed = gemini_loopback_receiver
    host, target = make_host(shared_factory, shared_db, receiver)
    if mismatch == "count-event-link":
        host.generation.count_event_id_override = uuid4()
    elif mismatch == "successful-count-wrong-digest":
        # Let the real count request settle successfully, then ask the native
        # routing repository to authorize a different prepared payload. The
        # foreign digest is deterministic synthetic evidence, independent of
        # the successful count's root and payload.
        from hashlib import sha256

        finalize = host.generation.routing.finalize
        foreign_digest = sha256(b"independent synthetic payload").hexdigest()

        def finalize_with_foreign_digest(*args, preparation, **kwargs):
            assert preparation.prepared_input_sha256 != foreign_digest
            return finalize(
                *args,
                preparation=preparation.model_copy(
                    update={"prepared_input_sha256": foreign_digest}
                ),
                **kwargs,
            )

        monkeypatch.setattr(host.generation.routing, "finalize", finalize_with_foreign_digest)
    else:
        from personal_ai.llm.client import ChatMessage

        host.generation.generation_messages_override = (ChatMessage("user", "different payload"),)
    conversation = create(host, target)
    payload = body(content=PROMPT)
    first = post(host, target, conversation, "continue", payload)
    assert "response.completed" not in first.text
    arrivals = observed()
    rows = attempts(shared_db)
    replay = post(host, target, conversation, "continue", payload)
    assert "response.completed" not in replay.text
    assert [operation for operation, _ in arrivals] == (
        [] if mismatch == "count-event-link" else ["countTokens"]
    )
    assert observed() == []
    assert attempts(shared_db) == rows
    assert len(rows) == (1 if mismatch == "count-event-link" else 2)
    if mismatch == "successful-count-wrong-digest":
        assert rows[0][:6] == ("token_counting", "success", True, 128, 35, None)
        assert rows[1][:3] == ("bounded_generation", "rejected", False)
        assert query(
            shared_db,
            """
            SELECT q.unit, q.state, q.settled_units
            FROM provider_quota_reservations q
            JOIN provider_attempts a USING (attempt_id)
            JOIN provider_invocations i USING (invocation_id)
            WHERE i.operation = 'bounded_generation' ORDER BY q.unit
            """,
        ) == [("requests", "settled", 0), ("tokens", "settled", 0)]
    if mismatch == "wire-payload":
        assert rows[-1][1:3] == ("unknown", True)
    record_property("gemini_receiver", arrivals)
    record_property("original_key_replay_sends", 0)
    record_property("attempt_operation_status_claimed_units", rows)


@pytest.mark.parametrize(
    "fault", ["changed-input", "revoke-after-count", "ambiguous", "usage", "quota"]
)
def test_partial_turn_cannot_repeat_physical_send(shared_factory, shared_db, fault):
    arrivals = []
    local = {}

    def receiver(request):
        operation = request.url.path.split(":")[-1]
        arrivals.append(operation)
        if fault == "revoke-after-count":
            local["host"].generation.grants = ()
        if operation == "generateContent":
            if fault == "ambiguous":
                raise httpx.ReadTimeout("synthetic response lost")
            if fault == "usage":
                returned = response(request).json()
                del returned["usageMetadata"]
                return httpx.Response(200, json=returned)
        return response(request)

    host, target = make_host(
        shared_factory, shared_db, receiver, quota_limit=1 if fault == "quota" else 20
    )
    local["host"] = host
    conversation = create(host, target)
    payload = body(content="Different synthetic content." if fault == "changed-input" else PROMPT)
    first = post(host, target, conversation, "continue", payload)
    assert "response.completed" not in first.text
    observed = status(host, target, conversation, payload)
    assert observed.status_code == 403 or observed.json()["state"] == "unknown"
    again = post(host, target, conversation, "continue", payload)
    assert "response.completed" not in again.text
    expected = {
        "changed-input": [],
        "revoke-after-count": ["countTokens"],
        "ambiguous": ["countTokens", "generateContent"],
        "usage": ["countTokens", "generateContent"],
        "quota": ["countTokens"],
    }
    assert arrivals == expected[fault]
    rows = attempts(shared_db)
    assert len(rows) == len(arrivals)
    if fault in {"ambiguous", "usage", "revoke-after-count"}:
        assert rows[-1][1:3] == ("unknown", True)
        assert query(
            shared_db,
            """
            SELECT settled_units FROM provider_quota_reservations
                WHERE unit = 'tokens' AND state = 'uncertain'
        """,
        ) == [(128 if fault == "revoke-after-count" else 135,)]


def test_native_shared_project_contention_never_oversubscribes(shared_factory, shared_db):
    arrivals = []
    both_counts = Barrier(2, timeout=4)

    def receiver(request):
        operation = request.url.path.split(":")[-1]
        arrivals.append(operation)
        if operation == "countTokens":
            both_counts.wait()
        return response(request)

    host, first = make_host(shared_factory, shared_db, receiver, quota_limit=3)
    host.add_binding(READING_APP.app, audience="reading-second-client")
    other = host.token(READING_APP, B, audience="reading-second-client")
    second = provision(host, READING_APP, B, workspace=None, grant=False, token=other)
    host.generation.approve(second.principal)
    cases = [(target, create(host, target), body(content=PROMPT)) for target in (first, second)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = [
            pool.submit(post, host, target, conversation, "continue", payload)
            for target, conversation, payload in cases
        ]
        assert (
            sum("response.completed" in future.result(timeout=15).text for future in pending) == 1
        )
    assert arrivals == ["countTokens", "countTokens", "generateContent"]
    assert len(attempts(shared_db)) == 3
    assert query(
        shared_db,
        """
        SELECT consumed_units, reserved_units FROM provider_quota_bucket_windows
        WHERE unit = 'requests'
    """,
    ) == [(len(arrivals), 0)]


def test_joined_restore_quarantines_original_key(
    shared_factory,
    shared_db,
    isolated_postgres_dsn,
    tmp_path,
):
    witness = RecoveryWitness(tmp_path / "outside-database.json", shared_db)
    arrivals = []

    def receiver(request):
        operation = request.url.path.split(":")[-1]
        arrivals.append(operation)
        if operation == "generateContent":
            [(attempt_id,)] = query(
                shared_db,
                """
                SELECT attempt_id FROM provider_attempts a JOIN provider_invocations i USING (invocation_id)
                WHERE i.operation = 'bounded_generation' AND a.dispatch_claimed_at IS NOT NULL
            """,
            )
            witness.write({"attempt": str(attempt_id), "tombstone": None})
            raise httpx.ReadTimeout("synthetic reply lost")
        return response(request)

    host, target = make_host(shared_factory, shared_db, receiver, recovery_current=witness.current)
    conversation, payload = create(host, target), body(content=PROMPT)
    with snapshot_database(shared_db, isolated_postgres_dsn) as restored:
        assert (
            "response.completed" not in post(host, target, conversation, "continue", payload).text
        )
        assert status(host, target, conversation, payload).json()["state"] == "unknown"
        assert attempts(restored) == []
        assert attempts(shared_db)[-1][1:3] == ("unknown", True)
        witness.database = restored
        assert status(host, target, conversation, payload).status_code == 403
        assert post(host, target, conversation, "continue", payload).status_code == 403
    assert arrivals == ["countTokens", "generateContent"]


def test_nested_selected_count_is_denied_before_a_second_reservation(shared_factory, shared_db):
    arrivals = []

    def receiver(request):
        arrivals.append(request.url.path.split(":")[-1])
        return response(request)

    host, target = make_host(shared_factory, shared_db, receiver)
    denied = []

    def nested(operation):
        if operation == "token_counting":
            with pytest.raises(LLMInvalidRequestError, match="current routing claim"):
                host.generation.pair.counter.count(
                    PUBLIC_MESSAGES,
                    inference_context=InferenceContext(
                        effective_sensitivity="public",
                        maximum_sensitivity="public",
                        policy_version="test",
                    ),
                )
            denied.append(operation)

    host.generation.before_wire = nested
    result = post(host, target, create(host, target), "continue", body(content=PROMPT))
    assert "response.completed" in result.text
    assert denied == ["token_counting"]
    assert arrivals == ["countTokens", "generateContent"]
    assert len(attempts(shared_db)) == 2
