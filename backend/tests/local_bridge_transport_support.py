"""Shared synthetic fixtures for chatgpt bridge transport tests."""

import asyncio
import json
import time
from functools import partial
from uuid import UUID

import httpx
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from personal_ai.auth.dispatch_grants import (
    DispatchGrantVerifier,
    LocalChatScope,
)
from personal_ai.llm.chatgpt.responses import (
    ChatGPTResponses,
)
from personal_ai.llm.client import ChatMessage
from personal_ai.llm.external import (
    CHATGPT_PLAN_PROFILE,
)
from personal_ai.local_bridge.runtime import (
    CompatibilityGate,
    LocalChatGPTBridge,
    LocalChatInstallation,
)
from tests.test_chatgpt_local_lifecycle import connected_lifecycle
from tests.test_external_execution_contracts import execution_package, signed_grant


def created():
    return {"type": "response.created", "response": {"id": "synthetic-response"}}


def delta(text="A streamed answer"):
    return {"type": "response.output_text.delta", "delta": text}


def completed(**overrides):
    response = {
        "id": "synthetic-response",
        "model": "account-visible-model",
        "status": "completed",
        "usage": {"input_tokens": 5, "output_tokens": 4, "total_tokens": 9},
        "output": [
            {
                "type": "message",
                "role": "assistant",
                "content": [
                    {"type": "output_text", "text": "A streamed answer"},
                ],
            }
        ],
    }
    response.update(overrides)
    return {"type": "response.completed", "response": response}


def sse(events):
    return b"".join(b"data: " + json.dumps(event).encode() + b"\n\n" for event in events)


class ProviderFixture:
    def __init__(self):
        self.requests = []
        self.events = [created(), delta(), completed()]
        self.raw = None
        self.catalog_raw = None
        self.catalog = [
            {
                "slug": "account-visible-model",
                "display_name": "Account visible",
                "visibility": "list",
            }
        ]
        self.status = 200
        self.error = {}
        self.request_id = "req_synthetic_123"
        self.stream = None
        self.provider = ChatGPTResponses(transport=httpx.MockTransport(self.handle))

    def handle(self, request):
        self.requests.append(request)
        assert request.url.host == "api.openai.com"
        if request.url.path == "/v1/models":
            if self.catalog_raw is not None:
                return httpx.Response(200, content=self.catalog_raw)
            return httpx.Response(200, json={"models": self.catalog})
        assert request.url.path == "/v1/responses"
        if self.status != 200:
            return httpx.Response(
                self.status,
                json=self.error,
                headers={"x-request-id": self.request_id},
            )
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            **(
                {"stream": self.stream}
                if self.stream
                else {
                    "content": self.raw if self.raw is not None else sse(self.events),
                }
            ),
        )

    def sends(self):
        return [r for r in self.requests if r.url.path == "/v1/responses"]


async def collect(iterator):
    return [event async for event in iterator]


def transport_events(fixture, **kwargs):
    values = {
        "model": "account-visible-model",
        "access_token": "synthetic-access",
        "connection_id": "11111111-1111-4111-8111-111111111111",
        "invocation_id": "22222222-2222-4222-8222-222222222222",
        "max_output_bytes": 1024,
        "timeout_seconds": 2,
    }
    values.update(kwargs)
    return asyncio.run(collect(fixture.provider.stream([ChatMessage("user", "Hello")], **values)))


def bridge_fixture(tmp_path, *, gated=True):
    lifecycle, _oauth, connection = connected_lifecycle(tmp_path)
    provider = ProviderFixture()
    private = Ed25519PrivateKey.generate()
    with lifecycle.store.transaction() as tx:
        audience = UUID(tx.state.runtime_id)
        registration = tx.state.registrations[connection.connection_id]
        installation = LocalChatInstallation(
            scope=LocalChatScope(
                owner_id="synthetic-owner", actor_id="https://pas-identity.test|owner", workspace_id=None
            ),
            origin="http://127.0.0.1:3000",
            host_id=tx.state.host_id,
            runtime_id=audience,
            signer_key_id="key-v1",
            connection_id=UUID(connection.connection_id),
            connection_revision=connection.revision,
            client_id=registration.client_id,
            account_issuer=registration.issuer,
            account_subject=registration.subject,
        )
    verifier = DispatchGrantVerifier(
        issuer="synthetic-authorized-issuer",
        keys={"key-v1": private.public_key()},
        audience=audience,
    )
    now = int(time.time())
    gate = CompatibilityGate(
        connection_id=UUID(connection.connection_id),
        client_id="oaiapp_synthetic",
        distribution="local_personal",
        compatibility_reference="synthetic-offline-compatibility",
        plan_only_reference="synthetic-offline-plan-only",
        execution_profile=CHATGPT_PLAN_PROFILE,
        model_id="account-visible-model",
        plan_only_verified=True,
        verified_at=now,
        valid_until=now + 3600,
        data_use={
            "status": "approved",
            "max_sensitivity": "sensitive",
            "policy_reference": "synthetic-privacy-policy",
        },
    )
    bridge = LocalChatGPTBridge(
        lifecycle,
        provider.provider,
        verifier,
        installation=installation,
        gates=(gate,) if gated else (),
    )
    session = bridge.approve_pairing(installation.origin, connection.connection_id)
    package = execution_package(
        connection_id=session.connection_id, connection_revision=session.connection_revision
    )
    proof = sign_for_bridge(bridge, session, package, private, now=now)
    return bridge, provider, session, package, proof, private


def sign_for_bridge(bridge, session, package, private, **claims):
    claims.setdefault("caller_id", session.caller_id)
    claims.setdefault("audience", bridge.verifier.audience)
    claims.setdefault("now", int(time.time()))
    claims.setdefault("local_chat", bridge.installation.scope)
    return signed_grant(package, private, **claims)


FOREGROUND_PROMPT = "Reply with the word blue."


def run_bridge(bridge, session, package, proof, *, foreground_root=None):
    execute = bridge.execute
    if foreground_root is not None:
        execute = partial(bridge._execute, foreground_root=foreground_root)
    events = collect(
        execute(package, proof, origin=session.origin, authorization=session.authorization)
    )
    try:
        import uvloop
    except ImportError:
        return asyncio.run(events)
    return uvloop.run(events)


class SlowStream(httpx.AsyncByteStream):
    def __init__(self):
        self.closed = False

    async def __aiter__(self):
        yield sse([created(), delta()])
        await asyncio.sleep(1)
        yield sse([completed()])

    async def aclose(self):
        self.closed = True
