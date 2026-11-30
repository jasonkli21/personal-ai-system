"""Scripted in-memory issuer contract witness with a pre-approved fixture owner."""

import asyncio
from base64 import b64encode, urlsafe_b64encode
from datetime import timedelta
from hashlib import sha256
from hmac import compare_digest
from secrets import token_urlsafe
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx2
import jwt
import pytest
from app_context_support.fences import side_effect_fence  # noqa: F401
from test_context_server import http
from test_native_context import invoke, make_host, native_app, post

pytestmark = pytest.mark.usefixtures("side_effect_fence")


def challenge(verifier):
    return urlsafe_b64encode(sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")


class ScriptedIssuer:
    """Mock transport for one fixture registration and one outstanding code."""

    def __init__(self, host, redirect):
        self.host = host
        self.redirect = redirect
        self.client, = host.profile.approved_clients
        self.secret = token_urlsafe(24) if host.profile.host_family == "gemini" else None
        self.code = None
        self.issued_token = None

    def handle(self, request):
        common = {"client_id": self.client, "redirect_uri": self.redirect, "resource": self.host.resource}
        path = request.url.path
        if (request.method, path) == ("GET", "/.well-known/oauth-authorization-server"):
            return httpx2.Response(200, json={
                "issuer": self.host.issuer,
                "authorization_endpoint": f"{self.host.issuer}/authorize",
                "token_endpoint": f"{self.host.issuer}/token",
                "revocation_endpoint": f"{self.host.issuer}/revoke",
                "response_types_supported": ["code"],
                "grant_types_supported": ["authorization_code"],
                "code_challenge_methods_supported": ["S256"],
                "scopes_supported": ["context:read"],
                "token_endpoint_auth_methods_supported": ["client_secret_basic" if self.secret else "none"],
            })
        if (request.method, path) == ("GET", "/authorize"):
            params = dict(request.url.params)
            expected = common | {"response_type": "code", "scope": "context:read", "code_challenge_method": "S256"}
            if all(params.get(key) == value for key, value in expected.items()) and all(
                params.get(key) for key in ("state", "code_challenge")
            ):
                code = token_urlsafe(24)
                self.code = code, params["code_challenge"], self.host.pas.now + timedelta(seconds=30)
                return httpx2.Response(302, headers={"Location": self.redirect + "?" + urlencode({
                    "state": params["state"], "code": code,
                })})
        if self.secret and (request.method, path) in {("POST", "/token"), ("POST", "/revoke")}:
            expected = b"Basic " + b64encode(f"{self.client}:{self.secret}".encode("ascii"))
            presented = request.headers.get("authorization", "").encode("ascii")
            if not compare_digest(presented, expected):
                return httpx2.Response(401, json={"error": "invalid_client"})
        if (request.method, path) == ("POST", "/token"):
            params = parse_qs(request.content.decode("ascii"), strict_parsing=True)
            if self.code and params.get("grant_type") == ["authorization_code"] and all(
                params.get(key) == [value] for key, value in common.items()
            ):
                code, proof, expires = self.code
                verifier = params.get("code_verifier")
                if params.get("code") == [code] and verifier and len(verifier) == 1 and (
                    challenge(verifier[0]) == proof and self.host.pas.now < expires
                ):
                    self.code = None
                    self.issued_token = self.host.token(
                        client=self.client, exp=int((self.host.pas.now + timedelta(minutes=2)).timestamp()),
                    )
                    return httpx2.Response(200, json={
                        "access_token": self.issued_token, "token_type": "Bearer", "expires_in": 120,
                        "scope": "context:read",
                    }, headers={"Cache-Control": "no-store"})
        if (request.method, path) == ("POST", "/revoke"):
            params = parse_qs(request.content.decode("ascii"), strict_parsing=True)
            if self.issued_token and params == {"client_id": [self.client], "token": [self.issued_token]}:
                claims = jwt.decode(self.issued_token, options={"verify_signature": False})
                self.host.revocation_state.add(claims["jti"])
                self.issued_token = None
                return httpx2.Response(200)
        return httpx2.Response(400, json={"error": "invalid_request"})


@pytest.mark.parametrize("family", ["claude", "gemini"])
def test_scripted_issuer_contract(family):
    host = make_host(family)
    redirect = f"https://{family}.client.invalid/oauth/callback"
    issuer = ScriptedIssuer(host, redirect)

    async def run():
        async with (
            httpx2.AsyncClient(
                transport=httpx2.MockTransport(issuer.handle), trust_env=False,
            ) as oauth,
            http(host, app=native_app(host)) as resource,
        ):
            denied = await post(resource, host.resource, "tools/list")
            metadata_url = denied.headers["www-authenticate"].partition('"')[2].rstrip('"')
            provider, = (await resource.get(metadata_url)).json()["authorization_servers"]
            metadata = (await oauth.get(provider + "/.well-known/oauth-authorization-server")).json()
            assert metadata["issuer"] == provider == host.issuer
            assert metadata["code_challenge_methods_supported"] == ["S256"]
            assert "registration_endpoint" not in metadata

            verifier, state = token_urlsafe(48), token_urlsafe(24)
            registration = {"redirect_uri": redirect, "client_id": issuer.client, "resource": host.resource}
            authorize = metadata["authorization_endpoint"]
            auth = registration | {
                "response_type": "code", "scope": "context:read", "code_challenge_method": "S256",
                "code_challenge": challenge(verifier), "state": state,
            }
            for mismatch in ({"redirect_uri": redirect + "/other"}, {"resource": provider}, {"client_id": "other"},
                             {"code_challenge_method": "plain"}):
                failure = await oauth.get(authorize, params=auth | mismatch)
                assert failure.status_code == 400 and "location" not in failure.headers

            async def get_code():
                response = await oauth.get(authorize, params=auth)
                assert response.status_code == 302
                location = urlsplit(response.headers["location"])
                assert location._replace(query="").geturl() == redirect
                returned = parse_qs(location.query)
                assert returned["state"] == [state]
                return returned["code"][0]

            request = registration | {"grant_type": "authorization_code", "code_verifier": verifier}
            token_endpoint = metadata["token_endpoint"]
            code = await get_code()
            client_auth = (issuer.client, issuer.secret) if issuer.secret else None
            if issuer.secret:
                assert metadata["token_endpoint_auth_methods_supported"] == ["client_secret_basic"]
                failure = await oauth.post(token_endpoint, data=request | {"code": code},
                                           auth=(issuer.client, "wrong-secret"))
                assert failure.status_code == 401 and failure.json()["error"] == "invalid_client"
                missing = await oauth.post(token_endpoint, data=request | {"code": code})
                assert missing.status_code == 401 and missing.json()["error"] == "invalid_client"
            for mismatch in ({"client_id": "other"}, {"redirect_uri": redirect + "/other"},
                             {"resource": provider}, {"code_verifier": token_urlsafe(48)},
                             {"grant_type": "refresh_token"}):
                failure = await oauth.post(
                    token_endpoint, data=request | {"code": code} | mismatch, auth=client_auth,
                )
                assert failure.status_code == 400 and failure.json()["error"] == "invalid_request"
            host.pas.now += timedelta(seconds=30)
            assert (await oauth.post(token_endpoint, data=request | {"code": code}, auth=client_auth)).status_code == 400

            async def exchange():
                data = request | {"code": await get_code()}
                exchanged = await oauth.post(token_endpoint, data=data,
                                             auth=client_auth)
                assert exchanged.status_code == 200 and "refresh_token" not in exchanged.json()
                assert (await oauth.post(token_endpoint, data=data, auth=client_auth)).status_code == 400
                return exchanged.json()["access_token"]

            credential = await exchange()
            resource.headers["Authorization"] = f"Bearer {credential}"
            assert (await invoke(resource, host.resource, query="Demo"))["structuredContent"]["results"]
            assert (await oauth.post(metadata["revocation_endpoint"], data={
                "client_id": issuer.client, "token": credential,
            }, auth=client_auth)).status_code == 200
            assert (await post(resource, host.resource, "tools/list")).status_code == 401
            resource.headers["Authorization"] = f"Bearer {await exchange()}"
            assert (await invoke(resource, host.resource, query="Demo"))["structuredContent"]["results"]

    asyncio.run(run())
