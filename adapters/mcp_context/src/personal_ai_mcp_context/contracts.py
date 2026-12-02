"""Trusted host seams for verified identity and authorized source projections."""

import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol
from urllib.parse import SplitResult, urlsplit

from personal_ai.auth.scope import ApplicationScope
from pydantic import AnyHttpUrl, ConfigDict, TypeAdapter
from starlette.requests import Request

Operation = Literal["search", "fetch"]
RECIPIENT = "chatgpt-mcp"
PURPOSE = "answer-context"
READ_SCOPE = "context:read"
MAX_HITS = 10
CITATION_RESOURCE_PATH = "/mcp-citations/v1"

HostFamily = Literal["chatgpt", "claude", "gemini"]
ToolProjection = Literal["url-free", "citations"]
_HTTPS_URL = TypeAdapter(AnyHttpUrl, config=ConfigDict(url_preserve_empty_path=True))


def _canonical_https(value: str) -> SplitResult:
    canonical = _HTTPS_URL.validate_python(value)
    url = urlsplit(value)
    if (
        value != str(canonical) or url.scheme != "https" or not url.hostname
        or url.username is not None or url.query or url.fragment
    ):
        raise ValueError("mcp_unavailable")
    return url


@dataclass(frozen=True, slots=True, kw_only=True)
class ContextMCPProfile:
    """One trusted resource registration and disclosure identity for a synthetic host."""

    host_family: HostFamily
    recipient: str
    issuer: str
    resource: str
    approved_clients: frozenset[str]
    projection: ToolProjection = "url-free"
    eligibility: Literal["synthetic-only"] = "synthetic-only"

    def __post_init__(self) -> None:
        if (
            (self.host_family, self.recipient) not in (
                ("chatgpt", RECIPIENT), ("claude", "claude-mcp"), ("gemini", "gemini-mcp"),
            )
            or self.eligibility != "synthetic-only"
            or self.projection not in ("url-free", "citations")
            or (self.projection == "citations" and self.host_family != "chatgpt")
            or not isinstance(self.approved_clients, frozenset) or not self.approved_clients
            or any(
                not isinstance(client, str) or not 1 <= len(client) <= 1024
                for client in self.approved_clients
            )
        ):
            raise ValueError("mcp_unavailable")
        try:
            _canonical_https(self.issuer)
            url = _canonical_https(self.resource)
        except (TypeError, ValueError):
            raise ValueError("mcp_unavailable") from None
        if (
            not re.fullmatch(r"/[a-zA-Z0-9_/-]*[a-zA-Z0-9_-]", url.path)
            or (url.path == CITATION_RESOURCE_PATH) != (self.projection == "citations")
            or (self.projection == "citations" and url.netloc != url.hostname)
        ):
            raise ValueError("mcp_unavailable")


@dataclass(frozen=True, slots=True)
class Identity:
    issuer: str
    subject: str
    client_id: str


@dataclass(frozen=True, slots=True)
class VerifiedAccess:
    """Claims from signature verification or introspection and current revocation state."""

    identity: Identity
    resource: str
    token_kind: str
    scopes: frozenset[str]
    expires_at: datetime
    not_before: datetime | None
    active: bool
    human: bool


VerifyAccess = Callable[[str], Awaitable[VerifiedAccess | None]]


@dataclass(frozen=True, slots=True)
class SourceInstallation:
    """An exact host registration, suitable for explicitly allowing null workspace."""

    tenant: str
    application_id: str
    source_id: str
    installation_id: str


@dataclass(frozen=True, slots=True)
class SourceBinding:
    """One current connection, installation and recipient grant selected by the host."""

    tenant: str
    scope: ApplicationScope
    owner_id: str
    acting_user_id: str | None
    connection_id: str
    connection_generation: int
    source_id: str
    installation_revision: str
    installation_epoch: int
    grant_id: str
    grant_version: int
    grant_epoch: int
    policy_version: str
    recipient: str
    purpose: str
    fields: tuple[str, ...]
    expires_at: datetime
    installation_id: str | None = None


@dataclass(frozen=True, slots=True)
class BrowserPrincipal:
    """Current human account from a separately authenticated browser session."""

    issuer: str
    subject: str
    tenant: str
    owner_id: str
    acting_user_id: str | None


VerifyBrowser = Callable[[Request], Awaitable[BrowserPrincipal | None]]


@dataclass(frozen=True, slots=True)
class Selection:
    record_ref: str
    revision: str
    watermark: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class SearchHit:
    record_ref: str
    revision: str
    title: str
    fresh_until: datetime


@dataclass(frozen=True, slots=True)
class SearchPage:
    watermark: str
    hits: tuple[SearchHit, ...]


@dataclass(frozen=True, slots=True)
class FetchedRecord:
    """Disclosure projection after source and PAS field/permission validation."""

    record_ref: str
    revision: str
    watermark: str
    source: str
    title: str
    text: str
    observed_at: datetime
    fresh_until: datetime


@dataclass(frozen=True, slots=True)
class AuthorizedRead:
    value: SearchPage | FetchedRecord
    # Recheck owning-source rights, projection, revision and freshness without a second read.
    revalidate: Callable[[], None | Awaitable[None]]


class ReadBudget(Protocol):
    def check(self) -> None: ...
    def charge_bytes(self, raw: bytes) -> None: ...
    def charge_tokens(self, raw: bytes) -> None: ...


class AuthorizedSourceReader(Protocol):
    """The composition owns PAS account mapping, application scope and source authority.

    Resolve raises or returns None for absent, revoked or ambiguous bindings and
    never searches records. Read issues at most one delegated source request,
    charges it and its results to budget, and never retries. Revalidation uses
    the same deadline. It may await one bounded authority-only exchange
    without fetching content again.
    Async calls must stop producing results on cancellation. If an implementation
    detaches synchronous work that cannot be physically cancelled, it must bound
    outstanding work and prevent late publication. Credentials stay in the verifier.
    For a registered workspace-less installation, resolve verifies the current
    domain owner and read/revalidate enforce that domain's record and field ACLs.
    """

    async def resolve(self, identity: Identity, operation: Operation) -> SourceBinding | None: ...
    def budget(self, deadline: float) -> ReadBudget: ...
    async def read(
        self,
        identity: Identity,
        binding: SourceBinding,
        selection: str | Selection,
        budget: ReadBudget,
    ) -> AuthorizedRead: ...
