import asyncio
import json
from dataclasses import FrozenInstanceError, replace
from datetime import timedelta
from itertools import permutations

import jwt
import pytest
from app_context_support.fences import side_effect_fence  # noqa: F401
from app_context_support.fixtures import TRAVEL, Composition
from context_host import (
    CITATION_RESOURCE,
    ISSUER,
    RESOURCE,
    TRAVEL_CLIENT,
    SyntheticHost,
)
from fastapi import FastAPI
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from personal_ai_mcp_context import server
from personal_ai_mcp_context.contracts import RECIPIENT, ContextMCPProfile, Identity
from starlette.routing import Mount
from test_context_server import (
    REVISION,
    assert_denied,
    assert_schema,
    http,
    reads,
    rpc,
    tool,
)

pytestmark = pytest.mark.usefixtures("side_effect_fence")
_HOSTS = ("chatgpt", "claude", "gemini")
_PAIRS = tuple(permutations(_HOSTS, 2))


@pytest.fixture
def hosts():
    pas = Composition()
    result = {}
    for family in _HOSTS:
        client_id = TRAVEL_CLIENT if family == "chatgpt" else f"{family}-travel"
        profile = ContextMCPProfile(
            host_family=family, recipient=f"{family}-mcp", issuer=ISSUER,
            resource=RESOURCE if family == "chatgpt" else f"{RESOURCE}/{family}",
            approved_clients=frozenset({client_id}),
        )
        host = SyntheticHost(profile=profile, pas=pas)
        host.connect("a", TRAVEL, client_id)
        result[family] = host
    assert len({host.resource for host in result.values()}) == len(result)
    assert len(set.union(*(host.clients for host in result.values()))) == len(result)
    pas.authority.counts.clear()
    return result


def _identity(host):
    client_id, = host.profile.approved_clients
    return Identity(host.issuer, "subject-a", client_id)


def _token(host, **claims):
    return host.token(client=_identity(host).client_id, **claims)


async def _search(client, host):
    result = await tool(client, "search", {"query": "Demo"}, resource=host.resource)
    hit, = result["structuredContent"]["results"]
    return hit["id"]


def _metadata_url(host):
    return host.resource.replace("/mcp", "/.well-known/oauth-protected-resource/mcp", 1)


@pytest.mark.parametrize("family", _HOSTS)
def test_sdk_discovery_and_exact_recipient_projection(hosts, family):
    host = hosts[family]
    connection, = host.connections[_identity(host)]
    grants = host.pas.authority.grants
    if family == "claude":
        grant = grants[connection.grant_id]
        grants[grant.id] = replace(grant, fields=("title", "platform"))

    async def run():
        async with (
            http(host, _token(host)) as client,
            Client(streamable_http_client(host.resource, http_client=client, terminate_on_close=False),
                   cache=None) as mcp,
        ):
            assert mcp.protocol_version == REVISION
            definitions = {entry.name: entry for entry in (await mcp.list_tools()).tools}
            assert set(definitions) == {"search", "fetch"}
            for entry in definitions.values():
                assert entry.annotations.read_only_hint is True
                assert entry.annotations.destructive_hint is False
                assert entry.annotations.open_world_hint is False
            result = await mcp.session.call_tool("search", {"query": "Demo"})
            hit, = assert_schema(definitions["search"], result)["results"]
            assert set(hit) == {"id", "title"}
            result = await mcp.session.call_tool("fetch", {"id": hit["id"]})
            record = assert_schema(definitions["fetch"], result)
            assert set(record) == {"id", "title", "text", "source", "revision", "observed_at", "fresh_until"}
            assert record["id"] == hit["id"] and record["revision"] == "v7"
            expected = dict(host.pas.records["trip-a"].values)
            fields = grants[connection.grant_id].fields
            assert json.loads(record["text"]) == {field: expected[field] for field in fields}
            assert result.meta and len(result.model_dump_json(by_alias=True).encode()) <= server.MAX_BYTES

    asyncio.run(run())
    assert reads(host) == 2
    assert [dict(budget.calls) for budget in host.budgets] == [{"search": 1}, {"fetch": 1}]


@pytest.mark.parametrize("source,target", _PAIRS)
def test_crossed_credentials_and_paths_fail_before_authority(hosts, publications, source, target):
    sender, receiver = hosts[source], hosts[target]
    # The issuer recognizes both clients. The edge must reject each wrong claim
    # independently, even when the other audience or client claim is correct.
    receiver.clients.update(sender.clients)
    candidates = (
        _token(sender),
        _token(sender, aud=receiver.resource),
        _token(receiver, aud=sender.resource),
        _token(receiver, iss="https://other.invalid"),
    )

    async def run():
        async with http(receiver, _token(receiver)) as client:
            for wrong in candidates:
                response = await rpc(
                    client, "tools/call", {"name": "search", "arguments": {"query": "Demo"}},
                    resource=receiver.resource, Authorization=f"Bearer {wrong}",
                )
                assert response.status_code == 401 and response.content == b""
                assert 'error="invalid_token"' in response.headers["www-authenticate"]
                metadata = _metadata_url(receiver)
                assert f'resource_metadata="{metadata}"' in response.headers["www-authenticate"]
                discovery = await client.get(metadata)
                assert discovery.json()["resource"] == receiver.resource
            assert (await rpc(client, "tools/list", resource=sender.resource)).status_code == 404
            assert not receiver.pas.authority.counts and reads(receiver) == 0 and not publications
            assert await _search(client, receiver)

    asyncio.run(run())
    assert reads(receiver) == 1 and publications == [(1, 0)]


@pytest.mark.parametrize("family", ["claude", "gemini"])
def test_explicit_profile_requires_current_human_access_token(hosts, publications, family):
    host = hosts[family]
    revoked = _token(host)
    host.revocation_state.add(jwt.decode(revoked, options={"verify_signature": False})["jti"])
    cases = (
        (revoked, 401),
        (_token(host, exp=int(host.pas.now.timestamp())), 401),
        (_token(host, human=False), 401),
        (_token(host, token_kind="id_token"), 401),
        (_token(host, scope="unrelated:read"), 403),
    )

    async def run():
        async with http(host, _token(host)) as client:
            for credential, status in cases:
                response = await rpc(
                    client, "tools/list", resource=host.resource, Authorization=f"Bearer {credential}",
                )
                assert response.status_code == status and not response.content
                assert response.headers["cache-control"] == "no-store"
            assert not host.pas.authority.counts and reads(host) == 0 and not publications
            assert await _search(client, host)

    asyncio.run(run())
    assert reads(host) == 1 and publications == [(1, 0)]


@pytest.mark.parametrize("source,target", _PAIRS)
def test_crossed_grants_and_selectors_deny_before_source_read(hosts, publications, source, target):
    sender, receiver = hosts[source], hosts[target]
    identity = _identity(receiver)
    foreign, = sender.connections[_identity(sender)]
    own, = receiver.connections[identity]

    async def run():
        async with http(sender, _token(sender)) as client:
            foreign_id = await _search(client, sender)
        async with http(receiver, _token(receiver)) as client:
            own_id = await _search(client, receiver)
            assert own_id != foreign_id
            assert_denied(await tool(client, "fetch", {"id": foreign_id}, resource=receiver.resource))
            receiver.connections[identity] = (replace(own, grant_id=foreign.grant_id),)
            assert_denied(await tool(client, "search", {"query": "Demo"}, resource=receiver.resource))
            assert reads(receiver) == 2 and publications == [(1, 0), (1, 0)]
            receiver.connections[identity] = (own,)
            result = await tool(client, "fetch", {"id": own_id}, resource=receiver.resource)
            assert result["structuredContent"]["id"] == own_id

    asyncio.run(run())
    assert reads(receiver) == 3


@pytest.mark.parametrize("family", ["claude", "gemini"])
@pytest.mark.parametrize("change", ["recipient", "purpose"])
@pytest.mark.parametrize("when", ["initial", "after-read"])
def test_edge_checks_binding_independently_of_host_authority(hosts, publications, monkeypatch, family, change, when):
    host = hosts[family]
    original = host.resolve
    wrong = {change: RECIPIENT if change == "recipient" else "manual-export"}

    async def resolve(identity, operation):
        binding = await original(identity, operation)
        return replace(binding, **wrong) if when == "initial" or reads(host) else binding

    monkeypatch.setattr(host, "resolve", resolve)

    async def run():
        async with http(host, _token(host)) as client:
            assert_denied(await tool(client, "search", {"query": "Demo"}, resource=host.resource))

    asyncio.run(run())
    assert reads(host) == (when == "after-read") and not publications


@pytest.mark.parametrize("change", ["recipient", "epoch", "connection", "fields", "revocation"])
@pytest.mark.parametrize("operation", ["search", "fetch"])
def test_synthetic_host_withholds_late_results(hosts, publications, change, operation):
    host = hosts["gemini"]
    identity = _identity(host)
    token = _token(host)
    connection, = host.connections[identity]
    grants = host.pas.authority.grants
    grant = grants[connection.grant_id]

    async def run():
        async with http(host, token) as client:
            arguments = (
                {"id": await _search(client, host)} if operation == "fetch" else {"query": "Demo"}
            )
            previous = list(publications)

            async def invalidate():
                if change == "revocation":
                    host.revocation_state.add(jwt.decode(token, options={"verify_signature": False})["jti"])
                elif change == "connection":
                    host.connections[identity] = (replace(connection, generation=connection.generation + 1),)
                else:
                    updates = {
                        "recipient": {"recipient": RECIPIENT},
                        "epoch": {"epoch": grant.epoch + 1},
                        "fields": {"fields": ("title", "platform")},
                    }
                    grants[grant.id] = replace(grant, **updates[change])

            host.before_release = invalidate
            result = await tool(client, operation, arguments, resource=host.resource)
            assert_denied(
                result, challenge='error="invalid_token"' if change == "revocation" else None,
                metadata_url=_metadata_url(host),
            )
            assert publications == previous

    asyncio.run(run())
    assert reads(host) == (2 if operation == "fetch" else 1)


def test_linked_subject_rate_limit_is_per_resource(hosts, publications, monkeypatch):
    monkeypatch.setattr(server, "CALLS_PER_MINUTE", 1)
    saturated = hosts["claude"]

    async def run():
        async with http(saturated, _token(saturated)) as client:
            assert await _search(client, saturated)
            response = await rpc(
                client, "tools/call", {"name": "search", "arguments": {"query": "Demo"}},
                resource=saturated.resource,
            )
            assert response.status_code == 429 and response.content == b""
            assert reads(saturated) == 1 and publications == [(1, 0)]
        for family in ("chatgpt", "gemini"):
            host = hosts[family]
            async with http(host, _token(host)) as client:
                assert await _search(client, host)

    asyncio.run(run())
    assert reads(saturated) == 3 and publications == [(1, 0)] * 3


@pytest.mark.parametrize("change", [
    {"host_family": "unknown"}, {"recipient": RECIPIENT}, {"projection": "citations"},
    {"eligibility": "free"}, {"issuer": "https://FIXTURE-IDP.invalid"},
    {"issuer": "http://fixture-idp.invalid"}, {"resource": CITATION_RESOURCE},
    {"resource": RESOURCE + "?profile=gemini"}, {"approved_clients": frozenset()},
    {"approved_clients": {"mutable"}}, {"approved_clients": frozenset({""})},
])
def test_profile_rejects_unsupported_composition(hosts, change):
    with pytest.raises(ValueError, match="mcp_unavailable"):
        replace(hosts["gemini"].profile, **change)


def test_profile_is_immutable_and_requires_unambiguous_test_composition(hosts):
    host = hosts["gemini"]
    with pytest.raises(FrozenInstanceError):
        host.profile.recipient = RECIPIENT
    for override in (
        {"environment": "production"}, {"enabled": False}, {"process_count": 2},
        {"resource": host.resource}, {"issuer": ISSUER},
        {"approved_clients": host.profile.approved_clients}, {"verify_browser": host.verify_browser},
        {"profile": "gemini"}, {"profile": None},
    ):
        with pytest.raises(ValueError, match="mcp_unavailable"):
            host.app(**override)
    assert reads(host) == 0


def test_default_pas_api_has_no_outbound_context_resource():
    from personal_ai.applications.selection import selected_contribution_names
    from personal_ai.main import create_app

    paths = (
        "/mcp", "/mcp/claude", "/mcp/gemini", "/mcp-citations/v1", "/citations/v1",
        "/mcp/.well-known/oauth-protected-resource",
        "/mcp/claude/.well-known/oauth-protected-resource",
        "/mcp/gemini/.well-known/oauth-protected-resource",
    )

    def route_paths(routes, prefix=""):
        found = set()
        for route in routes:
            route_path = getattr(route, "path", None)
            if route_path is None and hasattr(route, "original_router"):
                found.update(route_paths(route.original_router.routes, prefix))
                continue
            if route_path is None:
                continue
            path = prefix + route_path
            if isinstance(route, Mount) and hasattr(route, "app") and hasattr(route.app, "routes"):
                found.update(route_paths(route.app.routes, path))
            else:
                found.add(path)
        return found

    def has_outbound_resource(routes):
        registered = route_paths(routes)
        return any(
            path == route or path.startswith(route.rstrip("/") + "/")
            for path in registered for route in paths
        )

    app = create_app()
    assert app.state.selection_from_environment is True
    assert app.state.contribution_selection == selected_contribution_names()
    assert "/health" in route_paths(app.routes)
    assert not has_outbound_resource(app.routes)

    offending = FastAPI()
    offending.add_api_route("/mcp", lambda: None)
    offending.mount("/mcp/claude", FastAPI())
    assert has_outbound_resource(offending.routes)

    empty_app = create_app(selected_contributions=())
    assert "/health" in route_paths(empty_app.routes)
    assert not has_outbound_resource(empty_app.routes)


def test_expired_recipient_grant_does_not_fall_back_to_legacy(hosts, publications):
    host = hosts["claude"]
    connection, = host.connections[_identity(host)]
    grants = host.pas.authority.grants
    grant = grants[connection.grant_id]
    grants[grant.id] = replace(grant, expires_at=host.pas.now - timedelta(seconds=1))

    async def run():
        async with http(host, _token(host)) as client:
            assert_denied(await tool(client, "search", {"query": "Demo"}, resource=host.resource))

    asyncio.run(run())
    assert reads(host) == 0 and not publications
