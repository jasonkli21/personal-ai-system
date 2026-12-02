"""Tests for the currently implemented OpenAPI surface."""

import asyncio
import json
from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from personal_ai.api.chat_stream import sse_frames
from personal_ai.api.consumer_contract import consumer_openapi
from personal_ai.api.dependencies import (
    get_chat_turn_service,
    get_context_permission_revalidator,
    get_context_runtime_registry,
    get_conversation_service,
)
from personal_ai.entities import Conversation, Message
from personal_ai.entities.turn_execution import TurnReservation
from personal_ai.main import app, create_app
from personal_ai.services.chat.events import TurnCompleted, TurnMessageCreated
from personal_ai.settings import Settings, get_settings


def test_openapi_documents_health_response() -> None:
    """The existing readiness endpoint remains present in generated OpenAPI."""
    schema = TestClient(app).get("/openapi.json").json()

    assert schema["paths"]["/health"]["get"]["responses"]["200"]
    assert schema["info"]["title"] == "Personal AI System"


def test_openapi_documents_non_streaming_conversation_routes() -> None:
    """The generated schema exposes the documented conversation API route contracts."""
    schema = TestClient(app).get("/openapi.json").json()

    routes = schema["paths"]
    assert routes["/v1/conversations"]["post"]["responses"]["201"]
    assert routes["/v1/conversations"]["get"]["responses"]["200"]
    assert routes["/v1/conversations/{conversation_id}"]["get"]["responses"]["200"]
    assert routes["/v1/conversations/execution-options"]["get"]["responses"]["200"]
    assert routes["/v1/conversations/{conversation_id}/external-turns/prepare"]["post"][
        "responses"
    ]["200"]
    assert (
        "text/event-stream"
        in routes["/v1/conversations/{conversation_id}/continue"]["post"]["responses"]["200"][
            "content"
        ]
    )


def test_openapi_documents_sse_and_safe_stream_errors() -> None:
    schema = TestClient(app).get("/openapi.json").json()
    operation = schema["paths"]["/v1/conversations/{conversation_id}/messages"]["post"]

    assert "text/event-stream" in operation["responses"]["200"]["content"]
    for status_code in ("404", "422", "503"):
        error_schema = operation["responses"][status_code]["content"]["application/json"]["schema"]
        assert error_schema == {"$ref": "#/components/schemas/ErrorResponse"}


def test_routing_bindings_stay_private_in_conversation_http_and_sse() -> None:
    now = datetime.now(UTC)
    root, key = uuid4(), uuid4()
    bindings = {
        "routing_root": root,
        "routing_operation_key": key,
        "required_routing_root": root,
        "required_routing_operation_key": key,
    }
    reservation = TurnReservation(
        reservation_id=uuid4(),
        request_digest="a" * 64,
        mode="connected_provider",
        state="completed",
        package_fingerprint="b" * 64,
        branch_digest="c" * 64,
        authority_digest="d" * 64,
        policy_version="test",
        effective_sensitivity="public",
        expires_at=now,
        max_output_bytes=1024,
        provider_id="test",
        model_id="test",
        connection_id=uuid4(),
        connection_revision=1,
        endpoint_profile_id="test",
        profile_version=1,
        profile_digest="e" * 64,
        caller_id=uuid4(),
        audience=uuid4(),
        completion_digest="f" * 64,
        **bindings,
    )
    conversation = Conversation(
        id=uuid4(), owner_id="local", title="Routing projection", created_at=now, updated_at=now
    )
    message = Message(
        id=uuid4(),
        conversation_id=conversation.id,
        owner_id=conversation.owner_id,
        role="assistant",
        content="a completed turn",
        status="completed",
        created_at=now,
        execution=reservation,
    )

    class ConversationService:
        def get_conversation(self, conversation_id, *, permission_revalidator):
            assert conversation_id == conversation.id
            return conversation, [message]

    local_app = create_app(selected_contributions=())
    local_app.dependency_overrides[get_settings] = lambda: Settings(
        ai_provider="fake", ai_model="test"
    )
    local_app.dependency_overrides[get_conversation_service] = ConversationService
    local_app.dependency_overrides[get_context_permission_revalidator] = lambda: None
    local_app.dependency_overrides[get_chat_turn_service] = lambda: None
    local_app.dependency_overrides[get_context_runtime_registry] = lambda: None
    client = TestClient(local_app)
    response = client.get(f"/v1/conversations/{conversation.id}")
    assert response.status_code == 200
    detail = response.json()["messages"][0]

    async def events():
        yield TurnMessageCreated(message)
        yield TurnCompleted(message)

    async def collect():
        return [frame async for frame in sse_frames(events())]

    frames = asyncio.run(collect())
    assert [frame.splitlines()[0] for frame in frames] == [
        "event: message.created",
        "event: response.completed",
    ]
    private_wire = message.model_dump_json()
    assert Message.model_validate_json(private_wire) == message
    private_fields = json.loads(private_wire)["execution"]
    assert {name: private_fields[name] for name in bindings} == {
        name: str(value) for name, value in bindings.items()
    }
    for payload in [
        detail,
        *(json.loads(frame.splitlines()[1][6:])["message"] for frame in frames),
    ]:
        assert payload["id"] == str(message.id)
        assert payload["content"] == message.content
        assert payload["execution"] == {
            name: value for name, value in private_fields.items() if name not in bindings
        }

    public = consumer_openapi()
    assert (
        public["components"]["schemas"]["TurnReservation"]["properties"].keys().isdisjoint(bindings)
    )
    assert all("external-turns" not in path for path in public["paths"])
    denied = client.post(
        f"/v1/conversations/{conversation.id}/continue",
        json={
            "content": "test",
            "idempotency_key": str(key),
            **{k: str(v) for k, v in bindings.items()},
        },
    )
    assert denied.status_code == 422
    assert denied.json()["error"]["code"] == "validation_error"
