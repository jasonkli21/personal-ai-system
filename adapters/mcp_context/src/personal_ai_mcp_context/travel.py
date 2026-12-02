"""Synthetic Travel source reader using its separate authenticated HTTP seam."""

import json
import re
import ssl
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from urllib.parse import urlsplit
from uuid import UUID

import httpx
from personal_ai.auth.contracts import AuthenticatedPrincipal
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictBool, StrictInt

from .contracts import (
    PURPOSE,
    AuthorizedRead,
    ContextMCPProfile,
    FetchedRecord,
    Identity,
    Operation,
    ReadBudget,
    SearchHit,
    SearchPage,
    Selection,
    SourceBinding,
)

PATH = "/internal/answer-context/v1"
MAX_BYTES = 2048
FIELDS = {("title",), ("title", "start_date", "end_date")}
ResolveConnection = Callable[
    [Identity, Operation],
    Awaitable[tuple[AuthenticatedPrincipal, SourceBinding] | None],
]
SignRequest = Callable[[AuthenticatedPrincipal, dict[str, object]], str]


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate field")
    return result


class _Current(BaseModel):
    model_config = ConfigDict(extra="forbid")
    record_ref: str = Field(pattern="^[0-9a-f]{64}$")
    revision: StrictInt = Field(ge=0)


class _Read(_Current):
    matched: StrictBool
    expires_at: AwareDatetime | None = None
    observed_at: AwareDatetime | None = None
    payload: dict[str, str] | None = None


class TravelAnswerContextReader:
    def __init__(
        self,
        *,
        profile: ContextMCPProfile,
        endpoint: str,
        tls: ssl.SSLContext,
        installation_id: str,
        registration: str,
        resolve_connection: ResolveConnection,
        new_budget: Callable[[float], ReadBudget],
        service_token: Callable[[], str],
        sign_request: SignRequest,
    ) -> None:
        url = urlsplit(endpoint)
        if (
            url.scheme != "https"
            or url.hostname not in {"127.0.0.1", "::1"}
            or url.path != PATH
            or url.username is not None
            or url.query
            or url.fragment
            or not re.fullmatch(r"[0-9a-f]{64}", registration)
            or not tls.check_hostname
            or tls.verify_mode != ssl.CERT_REQUIRED
        ):
            raise ValueError("invalid synthetic source registration")
        self.profile = profile
        self.endpoint = endpoint
        self.tls = tls
        self.installation_id = installation_id
        self.registration = registration
        self.resolve_connection = resolve_connection
        self.new_budget = new_budget
        self.service_token = service_token
        self.sign_request = sign_request

    async def _resolve(
        self,
        identity: Identity,
        operation: Operation,
    ) -> tuple[AuthenticatedPrincipal, SourceBinding] | None:
        if (
            identity.issuer != self.profile.issuer
            or identity.client_id not in self.profile.approved_clients
        ):
            return None
        result = await self.resolve_connection(identity, operation)
        if result is None:
            return None
        principal, binding = result
        if (
            not principal.authenticated
            or (principal.issuer, principal.subject)
            != (identity.issuer, identity.subject)
            or (
                principal.owner_id,
                binding.scope.application_id,
                binding.scope.workspace_id,
            )
            != (binding.owner_id, "travel", None)
            or binding.installation_id != self.installation_id
            or binding.installation_revision != self.registration
            or binding.recipient != self.profile.recipient
            or binding.purpose != PURPOSE
            or binding.fields not in FIELDS
            or binding.expires_at <= datetime.now(UTC)
        ):
            return None
        return result

    async def resolve(
        self, identity: Identity, operation: Operation
    ) -> SourceBinding | None:
        resolved = await self._resolve(identity, operation)
        return None if resolved is None else resolved[1]

    def budget(self, deadline: float) -> ReadBudget:
        return self.new_budget(deadline)

    async def _exchange(
        self,
        identity: Identity,
        principal: AuthenticatedPrincipal,
        binding: SourceBinding,
        budget: ReadBudget,
        **request: object,
    ) -> bytes:
        body = {
            "protocol": "travel-answer-context/1",
            "path": PATH,
            "method": "POST",
            "purpose": PURPOSE,
            "registration": self.registration,
            "client": identity.client_id,
            "resource": self.profile.resource,
            "recipient": binding.recipient,
            "installation": self.installation_id,
            "connection": binding.connection_id,
            "generation": binding.connection_generation,
            "grant_id": str(UUID(binding.grant_id)),
            "version": binding.grant_version,
            **request,
        }
        raw = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
        budget.charge_bytes(raw)
        budget.charge_tokens(raw)
        budget.check()
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.service_token()}",
            "X-User-Delegation": self.sign_request(principal, body),
        }
        async with (
            httpx.AsyncClient(
                verify=self.tls,
                trust_env=False,
                follow_redirects=False,
                timeout=1.4,
                limits=httpx.Limits(max_connections=1, max_keepalive_connections=0),
            ) as client,
            client.stream(
                "POST", self.endpoint, content=raw, headers=headers
            ) as response,
        ):
            if (
                response.status_code != 200
                or response.headers.get_list("content-type") != ["application/json"]
                or "content-encoding" in response.headers
            ):
                raise ValueError("unavailable")
            received = bytearray()
            async for chunk in response.aiter_raw():
                if len(received) + len(chunk) > MAX_BYTES:
                    raise ValueError("unavailable")
                received.extend(chunk)
                budget.charge_bytes(chunk)
                budget.check()
        data = bytes(received)
        budget.charge_tokens(data)
        return data

    async def read(
        self,
        identity: Identity,
        binding: SourceBinding,
        selection: str | Selection,
        budget: ReadBudget,
    ) -> AuthorizedRead:
        operation: Operation = "search" if isinstance(selection, str) else "fetch"
        resolved = await self._resolve(identity, operation)
        if resolved is None or resolved[1] != binding:
            raise ValueError("unavailable")
        principal, _ = resolved
        selector = (
            {"query": selection}
            if isinstance(selection, str)
            else {
                "record_ref": selection.record_ref,
                "revision": int(selection.revision),
            }
        )
        raw = await self._exchange(
            identity, principal, binding, budget, operation=operation, **selector
        )
        read = _Read.model_validate(
            json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
        )
        revision = str(read.revision)
        value: SearchPage | FetchedRecord
        if not read.matched:
            if operation != "search" or any(
                item is not None
                for item in (read.payload, read.observed_at, read.expires_at)
            ):
                raise ValueError("unavailable")
            value = SearchPage(revision, ())
        else:
            if (
                read.payload is None
                or read.observed_at is None
                or read.expires_at is None
            ):
                raise ValueError("unavailable")
            fields = (
                {"trip_title", "start_date", "end_date"}
                if operation == "fetch"
                and binding.fields == ("title", "start_date", "end_date")
                else {"trip_title"}
            )
            if (
                set(read.payload) != fields
                or not 1 <= len(read.payload["trip_title"]) <= 200
            ):
                raise ValueError("unavailable")
            title = read.payload["trip_title"]
            expiry = min(read.expires_at, binding.expires_at)
            if isinstance(selection, str):
                value = SearchPage(
                    revision, (SearchHit(read.record_ref, revision, title, expiry),)
                )
            else:
                if (selection.record_ref, selection.revision) != (
                    read.record_ref,
                    revision,
                ):
                    raise ValueError("unavailable")
                text = title
                if "start_date" in fields:
                    text = f"{title}\nDates: {read.payload['start_date']} to {read.payload['end_date']}"
                value = FetchedRecord(
                    read.record_ref,
                    revision,
                    revision,
                    binding.source_id,
                    title,
                    text,
                    read.observed_at,
                    expiry,
                )

        async def revalidate() -> None:
            current = await self._resolve(identity, operation)
            if current is None or current[1] != binding:
                raise ValueError("unavailable")
            raw_current = await self._exchange(
                identity,
                current[0],
                binding,
                budget,
                operation="verify",
                record_ref=read.record_ref,
                revision=read.revision,
            )
            verified = _Current.model_validate(
                json.loads(raw_current.decode("utf-8"), object_pairs_hook=_unique)
            )
            if (verified.record_ref, verified.revision) != (
                read.record_ref,
                read.revision,
            ):
                raise ValueError("unavailable")

        return AuthorizedRead(value, revalidate)
