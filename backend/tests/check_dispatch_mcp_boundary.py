"""Explicit pytest target for the optional MCP and private-dispatch composition."""

import asyncio

from app_context_support.fixtures import TRAVEL
from context_host import ISSUER, RESOURCE, TRAVEL_CLIENT, SyntheticHost
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from personal_ai_mcp_context.contracts import ContextMCPProfile
from test_context_server import http, reads, rpc

from personal_ai.auth import verification
from tests.app_context_support.routed_gemini import RoutedGemini
from tests.app_context_support.shared import READING_APP, TRAVEL_APP
from tests.persistence.conftest import isolated_postgres_dsn  # noqa: F401
from tests.persistence.test_shared_application_service_postgres import (
    query,
    shared_db,  # noqa: F401
    shared_factory,  # noqa: F401
)
from tests.test_health_plan_preview import setup  # noqa: F401
from tests.test_inference_execution import response as gemini_response
from tests.test_private_dispatch import MEDIA_TYPE, LoopbackReceiver, install, pending
from tests.test_shared_application_service import A, B, body, create, provision


def test_crossed_credentials_deny_before_source_access(setup, tmp_path):  # noqa: F811
    host = setup(runtime_options={"model": "fake", "maximum_sensitivity": "restricted"})
    receiver = LoopbackReceiver(1, Ed25519PrivateKey.generate().public_key())
    _, creates, _, phases = install(host, receiver, tmp_path)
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
    tmp_path,
    shared_factory,  # noqa: F811
    shared_db,  # noqa: F811
    monkeypatch,
):
    inference_verifier = verification._verified_claims
    private = setup(runtime_options={"model": "fake", "maximum_sensitivity": "restricted"})
    private_receiver = LoopbackReceiver(1, Ed25519PrivateKey.generate().public_key())
    _, creates, _, phases = install(private, private_receiver, tmp_path)
    with TestClient(private.app) as client:
        _, private_path, _, confirmation, _ = pending(private, client, creates)

        async def deny_foreign_mcp_reads(token):
            host = SyntheticHost()
            async with http(host, token) as mcp_client:
                result = await rpc(
                    mcp_client,
                    "tools/call",
                    {"name": "search", "arguments": {"query": "Demo"}},
                )
                assert result.status_code == 401
            assert reads(host) == 0

        mcp = SyntheticHost()
        mcp_token = mcp.token(client=TRAVEL_CLIENT)
        private_token = private.headers["authorization"].removeprefix("Bearer ")
        arrivals = []

        def inference_receiver(request):
            arrivals.append(request.url.path)
            return gemini_response(request)

        # The private and inference hosts install different fixture verifiers.
        with monkeypatch.context() as inference_auth:
            inference_auth.setattr(verification, "_verified_claims", inference_verifier)
            inference = shared_factory(
                selected=(READING_APP, TRAVEL_APP),
                public_fixture=READING_APP.app,
                generation=lambda host: RoutedGemini(host, shared_db, inference_receiver),
            )
            target = provision(inference, READING_APP, workspace=None, grant=False)
            inference.generation.approve(target.principal)
            conversation = create(inference, target)
        payload = body()

        phases_before = list(phases)
        calls_before = list(private.reverse.calls)
        for token in (mcp_token, target.token):
            denied = client.post(
                private_path,
                content=confirmation,
                headers=private.headers | {
                    "authorization": f"Bearer {token}",
                    "content-type": MEDIA_TYPE,
                },
            )
            assert denied.status_code in {401, 403, 404}
        assert phases == phases_before and private.reverse.calls == calls_before

        with monkeypatch.context() as inference_auth:
            inference_auth.setattr(verification, "_verified_claims", inference_verifier)
            for token in (private_token, mcp_token):
                denied = inference.http.post(
                    f"/v1/conversations/{conversation}/continue",
                    headers=target.headers | {"Authorization": f"Bearer {token}"},
                    json=payload,
                )
                assert denied.status_code in {401, 403, 404}
            wrong_owner = inference.token(READING_APP, human=B)
            denied = inference.http.post(
                f"/v1/conversations/{conversation}/continue",
                headers=target.headers | {"Authorization": f"Bearer {wrong_owner}"},
                json=payload,
            )
            assert denied.status_code in {403, 404}
            wrong_client = inference.token(TRAVEL_APP, human=A)
            denied = inference.http.post(
                f"/v1/conversations/{conversation}/continue",
                headers=target.headers | {"Authorization": f"Bearer {wrong_client}"},
                json=payload,
            )
            assert denied.status_code in {401, 403, 404}
        assert arrivals == []
        assert query(shared_db, "SELECT count(*) FROM provider_attempts") == [(0,)]

        asyncio.run(deny_foreign_mcp_reads(private_token))
        asyncio.run(deny_foreign_mcp_reads(target.token))
