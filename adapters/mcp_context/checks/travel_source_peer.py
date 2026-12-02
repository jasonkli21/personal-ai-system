"""Synthetic PAS peer driven by the native Travel source regression."""

import asyncio
import json
import socket
import ssl
import sys
from contextlib import AsyncExitStack
from datetime import UTC, datetime
from time import monotonic, time

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from mcp import types
from personal_ai.auth.contracts import AuthenticatedPrincipal
from personal_ai.auth.delegation import delegated_user_assertion
from personal_ai.auth.scope import ApplicationScope
from personal_ai_mcp_context import travel
from personal_ai_mcp_context.contracts import (
    ContextMCPProfile,
    Identity,
    SourceBinding,
    SourceInstallation,
    VerifiedAccess,
)
from personal_ai_mcp_context.server import context_mcp_app


class Budget:
    def __init__(self, deadline):
        self.deadline = deadline
        self.size = 0
        self.tokens = 0

    def check(self):
        if monotonic() >= self.deadline or self.size > 8192 or self.tokens > 8192:
            raise ValueError("budget exhausted")

    def charge_bytes(self, raw):
        self.size += len(raw)
        self.check()

    def charge_tokens(self, raw):
        # One UTF-8 byte per token is a conservative bound for this fixture.
        self.tokens += len(raw)
        self.check()


def fence():
    attempts = []

    def guard(event, args):
        if (
            (event == "socket.getaddrinfo" and args[0] != "127.0.0.1")
            or (
                event in {"socket.connect", "socket.bind"} and args[1][0] != "127.0.0.1"
            )
            or event in {"socket.sendto", "socket.sendmsg"}
        ):
            attempts.append(event)
            raise PermissionError("synthetic network fence")

    sys.addaudithook(guard)
    try:
        socket.getaddrinfo("egress-sentinel.invalid", 443)
    except PermissionError:
        pass
    assert attempts == ["socket.getaddrinfo"]
    attempts.clear()
    return attempts


async def main():
    attempts = fence()
    config = json.loads(input())
    family = config["family"]
    profile = ContextMCPProfile(
        host_family=family,
        issuer=config["issuer"],
        resource=config["resource"],
        recipient=f"{family}-mcp",
        approved_clients=frozenset({config["client"]}),
    )
    key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(config["key"]))
    token_key = bytes.fromhex(config["access_key"])
    expiry = datetime.fromisoformat(config["expiry"])
    now = int(time())
    installation_id = "synthetic-travel-installation"
    source_id = "travel-answer-context"
    tenants = frozenset(
        SourceInstallation(f"tenant-{subject}", "travel", source_id, installation_id)
        for subject in config["grants"]
    )

    async def connection(identity, _operation):
        subject = identity.subject
        grant = config["grants"].get(subject)
        if grant is None:
            return None
        owner = f"pas-{subject}"
        return AuthenticatedPrincipal(
            identity.issuer,
            subject,
            owner,
            None,
            now,
            True,
            authenticated_at=now,
        ), SourceBinding(
            tenant=f"tenant-{subject}",
            scope=ApplicationScope(application_id="travel", workspace_id=None),
            owner_id=owner,
            acting_user_id=owner,
            connection_id=config["connection"],
            connection_generation=1,
            source_id=source_id,
            installation_revision=config["registration"],
            installation_epoch=1,
            grant_id=grant,
            grant_version=1,
            grant_epoch=1,
            policy_version="travel-answer-context/1",
            recipient=profile.recipient,
            purpose="answer-context",
            fields=("title", "start_date", "end_date"),
            expires_at=expiry,
            installation_id=installation_id,
        )

    async def verify(token):
        claims = jwt.decode(
            token, token_key, algorithms=["HS256"], audience=profile.resource
        )
        return VerifiedAccess(
            Identity(claims["iss"], claims["sub"], claims["client"]),
            claims["aud"],
            claims["kind"],
            frozenset({"context:read"}),
            datetime.fromtimestamp(claims["exp"], UTC),
            None,
            True,
            True,
        )

    def sign(principal, body):
        return delegated_user_assertion(
            principal=principal,
            request_body=body,
            private_key=key,
            issuer=config["delegation_issuer"],
            audience=config["service_audience"],
            key_id="answer-context",
            lifetime_seconds=10,
        )

    reader = travel.TravelAnswerContextReader(
        profile=profile,
        endpoint=config["endpoint"],
        tls=ssl.create_default_context(cafile=config["cert"]),
        installation_id=installation_id,
        registration=config["registration"],
        resolve_connection=connection,
        new_budget=Budget,
        service_token=lambda: config["service_token"],
        sign_request=sign,
    )

    def app():
        return context_mcp_app(
            verify_access=verify,
            reader=reader,
            enabled=True,
            environment="test",
            profile=profile,
            workspace_less_sources=tenants,
            native_wire_enabled=family in {"claude", "gemini"},
        )

    async with AsyncExitStack() as lifetime:
        active = app()
        await lifetime.enter_async_context(active.router.lifespan_context(active))
        print(
            json.dumps({"origin": travel.__file__, "fence_sentinel": True}), flush=True
        )
        for line in sys.stdin:
            call = json.loads(line)
            if grant_change := call.get("set_grant"):
                subject, grant = grant_change
                config["grants"][subject] = grant
                print(json.dumps({"binding_updated": True}), flush=True)
                continue
            if call.get("restart"):
                await lifetime.aclose()
                active = app()
                await lifetime.enter_async_context(
                    active.router.lifespan_context(active)
                )
                print(json.dumps({"restarted": True}), flush=True)
                continue
            if call.get("stop"):
                assert attempts == []
                return
            headers = {
                "Accept": "application/json, text/event-stream",
                "MCP-Protocol-Version": "2025-11-25",
                "Authorization": f"Bearer {call['access']}",
            }
            params = {"name": call["name"], "arguments": call["arguments"]}
            if family == "chatgpt":
                version = "2026-07-28"
                headers |= {
                    "MCP-Protocol-Version": version,
                    "MCP-Method": "tools/call",
                    "MCP-Name": call["name"],
                }
                params["_meta"] = {
                    types.PROTOCOL_VERSION_META_KEY: version,
                    types.CLIENT_CAPABILITIES_META_KEY: {},
                }
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=active),
                trust_env=False,
            ) as client:
                response = await client.post(
                    profile.resource,
                    headers=headers,
                    json={
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": params,
                    },
                )
            result = response.json().get("result") if response.is_success else None
            print(
                json.dumps({"status": response.status_code, "result": result}),
                flush=True,
            )


asyncio.run(main())
