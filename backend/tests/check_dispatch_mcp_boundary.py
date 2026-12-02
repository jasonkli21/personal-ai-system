"""Explicit pytest target for the optional MCP and private-dispatch composition."""

import asyncio

from app_context_support.fixtures import TRAVEL
from context_host import ISSUER, RESOURCE, TRAVEL_CLIENT, SyntheticHost
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from personal_ai_mcp_context.contracts import ContextMCPProfile
from test_context_server import handle, http, lookups, reads, rpc

from personal_ai.auth import verification
from tests.app_context_support.gemini_receiver import gemini_loopback_receiver  # noqa: F401
from tests.app_context_support.routed_gemini import PROMPT, RoutedGemini
from tests.app_context_support.shared import READING_APP, TRAVEL_APP
from tests.persistence.conftest import isolated_postgres_dsn  # noqa: F401
from tests.persistence.test_shared_application_service_postgres import (
    query,
    shared_db,  # noqa: F401
    shared_factory,  # noqa: F401
)
from tests.test_health_plan_preview import AUDIENCE, setup  # noqa: F401
from tests.test_private_dispatch import (
    MEDIA_TYPE,
    LoopbackReceiver,
    inspect,
    install,
    pending,
    receiver,  # noqa: F401
    send,
)
from tests.test_shared_application_service import A, B, body, create, post, provision


def test_crossed_credentials_deny_before_source_access(setup, tmp_path):  # noqa: F811
    host = setup(runtime_options={"model": "fake", "maximum_sensitivity": "restricted"})
    transport = LoopbackReceiver(1, Ed25519PrivateKey.generate().public_key())
    _, creates, _, phases = install(host, transport, tmp_path)
    with TestClient(host.app) as client:
        _, post, _, confirmation, _ = pending(host, client, creates)
        previous = list(phases)
        calls = list(host.reverse.calls)
        for family in ("chatgpt", "claude", "gemini"):
            client_id = TRAVEL_CLIENT if family == "chatgpt" else f"{family}-travel"
            profile = ContextMCPProfile(
                host_family=family,
                recipient=f"{family}-mcp",
                issuer=ISSUER,
                resource=RESOURCE if family == "chatgpt" else f"{RESOURCE}/{family}",
                approved_clients=frozenset({client_id}),
            )
            mcp = SyntheticHost(profile=profile)
            mcp.connect("a", TRAVEL, client_id)
            response = client.post(
                post,
                content=confirmation,
                headers=host.headers
                | {
                    "authorization": f"Bearer {mcp.token(client=client_id)}",
                    "content-type": MEDIA_TYPE,
                },
            )
            assert response.status_code in {401, 403, 404}
            assert phases == previous and host.reverse.calls == calls

            async def check_mcp(mcp, profile):
                before = reads(mcp)
                async with http(
                    mcp, host.headers["authorization"].removeprefix("Bearer ")
                ) as client:
                    for name, arguments in (
                        ("search", {"query": "Demo"}),
                        ("fetch", {"id": "synthetic"}),
                    ):
                        response = await rpc(
                            client,
                            "tools/call",
                            {"name": name, "arguments": arguments},
                            resource=profile.resource,
                        )
                        assert response.status_code == 401
                assert reads(mcp) == before

            asyncio.run(check_mcp(mcp, profile))


def test_combined_mcp_private_dispatch_and_inference_authority_swaps(
    setup,  # noqa: F811
    receiver,  # noqa: F811
    tmp_path,
    shared_factory,  # noqa: F811
    shared_db,  # noqa: F811
    gemini_loopback_receiver,  # noqa: F811
    monkeypatch,
    record_property,
):
    inference_verifier = verification._verified_claims
    private = setup(runtime_options={"model": "fake", "maximum_sensitivity": "restricted"})
    private_verifier = verification._verified_claims
    private_receiver, private_arrivals, private_issued = receiver()
    _, creates, _, phases = install(private, private_receiver, tmp_path)
    with TestClient(private.app) as client:
        mcp = SyntheticHost()
        mcp_token = mcp.token(client=TRAVEL_CLIENT)

        async def deny_foreign_mcp_reads(token):
            async with http(mcp, token) as mcp_client:
                result = await rpc(
                    mcp_client,
                    "tools/call",
                    {"name": "search", "arguments": {"query": "Demo"}},
                )
                assert result.status_code == 401
            assert reads(mcp) == 0 and not lookups(mcp)
        private_token = private.headers["authorization"].removeprefix("Bearer ")
        inference_receiver, inference_arrivals = gemini_loopback_receiver

        # The private and inference hosts install different fixture verifiers.
        with monkeypatch.context() as inference_auth:
            inference_auth.setattr(verification, "_verified_claims", inference_verifier)
            inference = shared_factory(
                selected=(READING_APP, TRAVEL_APP),
                public_fixture=READING_APP.app,
                generation=lambda host: RoutedGemini(host, shared_db, inference_receiver),
            )
            target = provision(inference, READING_APP, workspace=None, grant=False)
            enrolled_other = provision(inference, READING_APP, human=B, workspace=None, grant=False)
            assert enrolled_other.principal.owner_id != target.principal.owner_id
            inference.generation.approve(target.principal)
            inference.generation.approve(enrolled_other.principal)
            conversation = create(inference, target)

        # Model a shared synthetic identity boundary: either issuer's already
        # verified claims are returned unchanged to each receiving policy.
        # This ensures the crossed-token assertions reach owner/client policy,
        # rather than passing only because the receiving fixture cannot find
        # the foreign token ID.
        verified_crossings = []

        def shared_verified_claims(token, audiences):
            if token == private_token:
                claims = private_verifier(token, AUDIENCE)
            else:
                claims = inference_verifier(token, audiences)
            verified_crossings.append(token)
            return claims

        payload = body(content=PROMPT)

        _, private_path, private_status, confirmation, _ = pending(private, client, creates)
        phases_before = list(phases)
        calls_before = list(private.reverse.calls)
        with monkeypatch.context() as shared_auth:
            shared_auth.setattr(verification, "_verified_claims", shared_verified_claims)
            for token in (mcp_token, target.token):
                denied = client.post(
                    private_path,
                    content=confirmation,
                    headers=private.headers | {
                        "authorization": f"Bearer {token}",
                        "content-type": MEDIA_TYPE,
                    },
                )
                # The foreign token audience is rejected by the private
                # receiving verifier; no later owner/client gate is claimed.
                assert denied.status_code == 401
        assert verified_crossings == [target.token]
        assert phases == phases_before and private.reverse.calls == calls_before
        assert private_issued == [] and not private_arrivals.poll()

        # Use the same preview before its cached package can expire.
        assert send(private, client, private_path, confirmation).status_code == 202
        assert private_arrivals.poll(2) and private_arrivals.recv()[0] == "/dispatch"
        assert len(private_issued) == 1 and not private_arrivals.poll()
        assert inspect(private, client, private_status).json()["state"] == "completed"

        with monkeypatch.context() as inference_auth:
            inference_auth.setattr(verification, "_verified_claims", shared_verified_claims)
            for token in (private_token, mcp_token):
                denied = inference.http.post(
                    f"/v1/conversations/{conversation}/continue",
                    headers=target.headers | {"Authorization": f"Bearer {token}"},
                    json=payload,
                )
                # The private-issued token has the wrong inference audience.
                assert denied.status_code == 401
            wrong_owner = enrolled_other.token
            denied = inference.http.post(
                f"/v1/conversations/{conversation}/continue",
                headers=target.headers | {"Authorization": f"Bearer {wrong_owner}"},
                json=payload,
            )
            assert denied.status_code == 404
            wrong_client = inference.token(TRAVEL_APP, human=A)
            denied = inference.http.post(
                f"/v1/conversations/{conversation}/continue",
                headers=target.headers | {"Authorization": f"Bearer {wrong_client}"},
                json=payload,
            )
            assert denied.status_code == 403
        assert verified_crossings == [target.token, private_token, wrong_owner, wrong_client]
        assert inference_arrivals() == []
        assert query(shared_db, "SELECT count(*) FROM provider_attempts") == [(0,)]

        asyncio.run(deny_foreign_mcp_reads(private_token))
        asyncio.run(deny_foreign_mcp_reads(target.token))

        # Exercise the same targets and request bodies with the issuing lane's authority.
        async def read_current_mcp_context():
            async with http(mcp, mcp_token) as mcp_client:
                assert await handle(mcp_client)
            assert reads(mcp) == 1 and len(lookups(mcp)) == 1

        asyncio.run(read_current_mcp_context())
        with monkeypatch.context() as inference_auth:
            inference_auth.setattr(verification, "_verified_claims", inference_verifier)
            completed = post(inference, target, conversation, "continue", payload)
        arrivals = inference_arrivals()
        assert [operation for operation, _ in arrivals] == [
            "countTokens", "generateContent",
        ]
        assert query(shared_db, "SELECT count(*) FROM provider_attempts WHERE status = 'success'") == [
            (2,)
        ]
        assert completed.status_code == 200 and "response.completed" in completed.text
        record_property("verified_google_crossings", len(verified_crossings))
        record_property("foreign_private_sends", 0)
        record_property("foreign_mcp_reads", 0)
        record_property("foreign_provider_attempts", 0)
        record_property("matching_private_dispatches", 1)
        record_property("matching_mcp_reads", reads(mcp))
        record_property("matching_gemini_receiver_operations", [operation for operation, _ in arrivals])
