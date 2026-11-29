"""Cross-provider isolation on the actual current and compatibility edges."""

import asyncio
import json
from dataclasses import replace
from itertools import permutations
from pathlib import Path

import pytest
from app_context_support.fences import side_effect_fence  # noqa: F401
from app_context_support.fixtures import TRAVEL, Composition
from context_host import ISSUER, RESOURCE, TRAVEL_CLIENT, SyntheticHost
from personal_ai_mcp_context import server
from personal_ai_mcp_context.contracts import ContextMCPProfile, Identity
from test_context_server import http, reads, rpc, tool
from test_native_context import (
    HEADERS,
    VERSION,
    invoke,
    make_host,
    native_app,
    post,
    token,
)

pytestmark = pytest.mark.usefixtures("side_effect_fence")
_SEARCH = {"name": "search", "arguments": {"query": "Demo"}}


@pytest.fixture
def hosts():
    pas = Composition()
    chatgpt = SyntheticHost(pas=pas, profile=ContextMCPProfile(
        host_family="chatgpt", recipient="chatgpt-mcp", issuer=ISSUER, resource=RESOURCE,
        approved_clients=frozenset({TRAVEL_CLIENT}),
    ))
    chatgpt.connect("a", TRAVEL, TRAVEL_CLIENT)
    return {family: make_host(family, pas=pas) for family in ("claude", "gemini")} | {"chatgpt": chatgpt}


def identity(host):
    client_id, = host.profile.approved_clients
    return Identity(host.issuer, "subject-a", client_id)


@pytest.mark.parametrize("sender,receiver", permutations(("claude", "gemini", "chatgpt"), 2))
def test_wire_credential_grant_and_selector_isolation(hosts, publications, sender, receiver):
    source, target = hosts[sender], hosts[receiver]
    own, = target.connections[identity(target)]
    foreign, = source.connections[identity(source)]
    target.clients.update(source.clients)

    def app(host):
        return host.app() if host.profile.host_family == "chatgpt" else native_app(host)

    async def call(client, host, name, **args):
        if host.profile.host_family == "chatgpt":
            return await tool(client, name, args, resource=host.resource)
        return await invoke(client, host.resource, name, **args)

    async def run():
        async with (
            http(source, token(source), app=app(source)) as origin,
            http(target, token(target), app=app(target)) as destination,
        ):
            for credential in (token(source), token(source, aud=target.resource),
                               token(target, aud=source.resource)):
                authorization = {"Authorization": f"Bearer {credential}"}
                response = (
                    await rpc(destination, "tools/call", _SEARCH, resource=target.resource, **authorization)
                    if receiver == "chatgpt" else
                    await post(destination, target.resource, "tools/call", _SEARCH,
                               headers=HEADERS | authorization | {"User-Agent": "Google"})
                )
                assert response.status_code == 401 and response.content == b""
                assert "invalid_token" in response.headers["www-authenticate"]
            assert not target.pas.authority.counts and reads(target) == 0 and not publications

            foreign_data = await call(origin, source, "search", query="Demo")
            own_data = await call(destination, target, "search", query="Demo")
            foreign_selector, = foreign_data["structuredContent"]["results"]
            own_selector, = own_data["structuredContent"]["results"]
            assert foreign_selector["id"] != own_selector["id"]
            denied = await call(destination, target, "fetch", id=foreign_selector["id"])
            assert denied["isError"] and "structuredContent" not in denied
            target.connections[identity(target)] = (replace(own, grant_id=foreign.grant_id),)
            denied = await call(destination, target, "search", query="Demo")
            assert denied["isError"] and "structuredContent" not in denied
            assert reads(target) == 2 and publications == [(1, 0), (1, 0)]
            target.connections[identity(target)] = (own,)
            found = await call(destination, target, "fetch", id=own_selector["id"])
            assert found["structuredContent"]["id"] == own_selector["id"]

    asyncio.run(run())
    assert reads(target) == 3


def test_gemini_contract_snapshot_and_modern_downgrade_denial(hosts):
    gemini = hosts["gemini"]
    chatgpt = hosts["chatgpt"]

    async def run():
        async with (
            http(gemini, token(gemini), app=native_app(gemini)) as google,
            http(chatgpt, token(chatgpt)) as modern,
        ):
            offer = {"protocolVersion": VERSION, "capabilities": {},
                     "clientInfo": {"name": "fixture-google", "version": "1"}}
            response = await post(modern, chatgpt.resource, "initialize", offer)
            assert "result" not in response.json()
            google.headers["User-Agent"] = "Google"
            response = await post(google, gemini.resource, "initialize", offer)
            assert response.status_code == 200
            assert (await post(google, gemini.resource, "initialize", offer,
                               headers=HEADERS | {"mcp-protocol-version": "2025-06-18"})).status_code == 400
            listing = await post(google, gemini.resource, "tools/list")
            snapshot = json.loads(Path(__file__).with_name("gemini-wire-schema.json").read_text())
            assert {"initialize": response.json()["result"], "tools/list": listing.json()["result"]} == snapshot
            assert reads(gemini) == 0
    asyncio.run(run())


def test_native_shared_subject_limit_across_approved_clients(hosts, monkeypatch, publications):
    gemini = hosts["gemini"]
    first = identity(gemini).client_id
    second = "gemini-other-fixture"
    gemini.profile = replace(gemini.profile, approved_clients=frozenset({first, second}))
    gemini.clients.add(second)
    gemini.connect("a", TRAVEL, second)
    monkeypatch.setattr(server, "CALLS_PER_MINUTE", 2)

    async def run():
        async with http(gemini, gemini.token(client=first), app=native_app(gemini)) as client:
            assert (await invoke(client, gemini.resource, query="Demo"))["structuredContent"]["results"]
            assert (await invoke(client, gemini.resource, query="Demo"))["structuredContent"]["results"]
            response = await post(client, gemini.resource, "tools/call", _SEARCH, headers=HEADERS | {
                "Authorization": f"Bearer {gemini.token(client=second)}",
            })
            assert response.status_code == 429 and response.content == b""
            assert response.headers["cache-control"] == "no-store"
        assert reads(gemini) == 2 and publications == [(1, 0), (1, 0)]

    asyncio.run(run())
