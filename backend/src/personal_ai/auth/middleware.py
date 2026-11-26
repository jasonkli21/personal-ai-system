"""Application-wide authentication and safe request telemetry middleware."""

from __future__ import annotations

import asyncio
import json
import logging
import re
import threading
import time
from functools import partial
from uuid import uuid4

import anyio
from fastapi import Request
from fastapi.responses import JSONResponse, Response
from starlette.datastructures import MutableHeaders
from starlette.routing import Match

from personal_ai.api.request_safeguards import (
    RequestAdmission,
)
from personal_ai.api.request_safeguards import (
    provider_reservation as _provider_reservation,  # noqa: F401
)
from personal_ai.api.request_safeguards import (
    provider_switch_is_on as _provider_switch_is_on,
)
from personal_ai.applications.registry import (
    ApplicationNotRegisteredError,
    application_registry_for,
)
from personal_ai.auth.application_clients import (
    ClientApplicationDenied,
    ClientPolicyUnavailable,
    bind_client_authority,
    client_binding_namespace,
    external_operation_allowed,
    require_client_application,
    reset_client_authority,
)
from personal_ai.auth.contracts import AuthenticatedPrincipal
from personal_ai.auth.directory import (
    IdentityDirectoryUnavailable,
    IdentityMappingConflict,
    InMemoryPrincipalDirectory,
    PrincipalDirectory,
)
from personal_ai.auth.safeguards import (
    InMemorySafeguardStore,
    SafeguardDenied,
    SafeguardStore,
    SafeguardUnavailable,
)
from personal_ai.auth.scope import (
    RequestScope,
    bind_request_scope,
    bind_verified_principal,
    bind_verified_user_identity_token,
    reset_request_scope,
    reset_verified_principal,
    reset_verified_user_identity_token,
)
from personal_ai.auth.verification import (
    IdentityProviderUnavailable,
    InvalidIdentityToken,
    principal_from_google_token,
)
from personal_ai.contracts.private_dispatch import MEDIA_TYPE as PRIVATE_DISPATCH_MEDIA_TYPE
from personal_ai.persistence.factory import persistence_factory
from personal_ai.settings import ContextBudgetInvalidError, Settings, get_settings

logger = logging.getLogger(__name__)
PUBLIC_PATHS = {"/health", "/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}
_store_initialization_lock = threading.Lock()
MAX_ITINERARY_PROPOSAL_REQUEST_BYTES = 262_144
MAX_BOOKING_EXTRACTION_REQUEST_BYTES = 1_300_000


def _settings_for_request(request: Request) -> Settings:
    """Honor FastAPI's settings override in tests without weakening production config."""
    override = request.app.dependency_overrides.get(get_settings)
    return override() if override is not None else get_settings()


def _identity_token(request: Request) -> str | None:
    forwarded = request.headers.get("x-user-id-token")
    authorization = request.headers.get("authorization", "")
    if forwarded:
        return forwarded.removeprefix("Bearer ").strip()
    if authorization.startswith("Bearer "):
        return authorization[7:].strip()
    return None


def _has_matching_route(request: Request) -> bool:
    """Let the router return a safe 404/405 without requiring app config."""
    for route in request.app.router.routes:
        match, _ = route.matches(request.scope)
        if match in {Match.FULL, Match.PARTIAL}:
            return True
    return False


def _directory(request: Request, settings: Settings) -> PrincipalDirectory:
    configured = getattr(request.app.state, "principal_directory", None)
    if configured is not None:
        return configured
    with _store_initialization_lock:
        configured = getattr(request.app.state, "principal_directory", None)
        if configured is None:
            if settings.app_environment in {"local", "test"}:
                configured = InMemoryPrincipalDirectory()
            else:
                try:
                    configured = persistence_factory(settings).principal_directory()
                except Exception as error:
                    raise IdentityDirectoryUnavailable from error
            request.app.state.principal_directory = configured
        return configured


def _safeguards(request: Request, settings: Settings) -> SafeguardStore:
    configured = getattr(request.app.state, "safeguard_store", None)
    if configured is not None:
        return configured
    with _store_initialization_lock:
        configured = getattr(request.app.state, "safeguard_store", None)
        if configured is None:
            if settings.app_environment in {"local", "test"}:
                configured = InMemorySafeguardStore()
            else:
                try:
                    configured = persistence_factory(settings).safeguard_store()
                except Exception as error:
                    raise SafeguardUnavailable from error
            request.app.state.safeguard_store = configured
        return configured


_request_admission = RequestAdmission(_safeguards)


def _ensure_active_principal(
    request, settings, principal, correlation_id, *, lookup_only=False
) -> None:
    # Client construction may discover credentials, so it belongs in the same
    # worker thread as the first blocking persistence call.
    directory = _directory(request, settings)
    if lookup_only:
        require_existing = getattr(directory, "require_existing", None)
        if require_existing is None:
            raise IdentityDirectoryUnavailable
        require_existing(principal)
    else:
        directory.ensure_active(principal, correlation_id=correlation_id)
    is_fenced = getattr(directory, "owner_is_fenced", lambda owner_id: False)
    if not request.url.path.startswith("/v1/account/deletion") and is_fenced(principal.owner_id):
        raise IdentityMappingConflict


def _safeguard_error(
    request: Request,
    correlation_id: str,
    status_code: int,
    code: str,
    message: str,
    *,
    retry_after: int | None = None,
) -> JSONResponse:
    response_headers = {"Retry-After": str(retry_after)} if retry_after is not None else None
    return _error(
        status_code,
        code,
        message,
        request=request,
        correlation_id=correlation_id,
        headers=response_headers,
    )


def _error(
    status_code: int,
    code: str,
    message: str,
    *,
    challenge: bool = False,
    request: Request | None = None,
    correlation_id: str | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    response_headers = {
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
    }
    if challenge:
        response_headers["WWW-Authenticate"] = "Bearer"
    if headers:
        response_headers.update(headers)
    response = JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}},
        headers=response_headers,
    )
    return (
        _harden_response(response, request, correlation_id)
        if request and correlation_id
        else response
    )


def _validate_origin(request: Request, settings: Settings, correlation_id: str) -> Response | None:
    """Apply browser origin policy before identity or request-body access."""
    origin = request.headers.get("origin")
    if origin:
        allowed_origins = settings.allowed_web_origins
        if origin not in allowed_origins:
            logger.info("request_rejected reason=origin_denied")
            return _error(
                403,
                "origin_denied",
                "This request origin is not allowed.",
                request=request,
                correlation_id=correlation_id,
            )
        if request.method == "OPTIONS":
            allowed_methods = {"GET", "POST", "OPTIONS"}
            requested_method = request.headers.get("access-control-request-method", "").upper()
            allowed_headers = {
                "authorization",
                "content-type",
                "last-event-id",
                "x-request-id",
                "x-application-id",
                "x-workspace-id",
                "x-client-capabilities",
                "x-client-context",
            }
            requested_headers = {
                header.strip().lower()
                for header in request.headers.get("access-control-request-headers", "").split(",")
                if header.strip()
            }
            if (
                requested_method and requested_method not in allowed_methods
            ) or not requested_headers.issubset(allowed_headers):
                logger.info("request_rejected reason=preflight_denied")
                return _error(
                    403,
                    "origin_denied",
                    "This request origin is not allowed.",
                    request=request,
                    correlation_id=correlation_id,
                )
            response = Response(status_code=204)
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Methods"] = ", ".join(sorted(allowed_methods))
            response.headers["Access-Control-Allow-Headers"] = (
                "Authorization, Content-Type, Last-Event-ID, X-Request-ID, "
                "X-Application-ID, X-Workspace-ID, X-Client-Capabilities, X-Client-Context"
            )
            response.headers["Access-Control-Max-Age"] = "600"
            response.headers["Vary"] = "Origin"
            return _harden_response(response, request, correlation_id)
        request.state.allowed_origin = origin
    return None


async def authenticate_request(request: Request) -> Response | None:
    """Validate a request before dispatch; ``None`` lets the ASGI app handle it."""
    correlation_id = request.headers.get("x-request-id", "").strip()
    if not re.fullmatch(r"[A-Za-z0-9._:-]{1,100}", correlation_id):
        correlation_id = str(uuid4())
    request.state.correlation_id = correlation_id
    if request.url.path in PUBLIC_PATHS and not request.headers.get("origin"):
        return None

    if request.method != "OPTIONS" and not _has_matching_route(request):
        return None

    try:
        settings = _settings_for_request(request)
    except ContextBudgetInvalidError:
        logger.error("request_rejected reason=context_budget_invalid")
        return _error(
            503,
            "context_budget_invalid",
            "The context budget is invalid.",
            request=request,
            correlation_id=correlation_id,
        )
    except Exception as error:  # noqa: BLE001 - configuration errors fail closed
        logger.error(
            "request_rejected reason=configuration_unavailable error_class=%s", type(error).__name__
        )
        return _error(
            503,
            "service_configuration_unavailable",
            "The service is temporarily unavailable.",
            request=request,
            correlation_id=correlation_id,
        )

    origin_response = _validate_origin(request, settings, correlation_id)
    if origin_response is not None:
        return origin_response

    verified_user_token: str | None = None
    isolated_conversations = (
        settings.app_environment == "test"
        and getattr(request.app.state, "isolate_external_conversations", False)
    )
    private_application_plan = any(
        route.matches(request.scope)[0] == Match.FULL
        for route in getattr(request.app.state, "private_application_plan_routes", ())
    )
    private_dispatch = any(
        route.matches(request.scope)[0] == Match.FULL
        for route in getattr(request.app.state, "private_dispatch_read_routes", ())
    ) or (
        request.headers.getlist("content-type") == [PRIVATE_DISPATCH_MEDIA_TYPE]
        and any(
            route.matches(request.scope)[0] == Match.FULL
            for route in getattr(request.app.state, "private_dispatch_post_routes", ())
        )
    )
    lookup_only_principal = private_application_plan and (
        private_dispatch or getattr(request.app.state, "lookup_only_application_plan_principal", False)
    )
    if private_application_plan and not isolated_conversations:
        return _error(404, "not_found", "The requested resource was not found.")
    if private_application_plan and (
        len(request.headers.getlist("authorization")) > 1
        or len(request.headers.getlist("x-application-id")) != 1
        or len(request.headers.getlist("x-workspace-id")) > 1
        or "x-client-context" in request.headers
        or "x-client-capabilities" in request.headers
    ):
        return _error(
            400, "request_scope_invalid", "The request scope is invalid.",
            request=request, correlation_id=correlation_id,
        )
    if request.url.path not in PUBLIC_PATHS:
        if isolated_conversations and any(
            name in request.headers for name in ("x-user-id-token", "x-user-delegation")
        ):
            return _error(
                401, "invalid_identity", "Sign in again to continue.", challenge=True,
                request=request, correlation_id=correlation_id,
            )
        if settings.auth_mode == "development" and settings.app_environment in {"local", "test"}:
            request.state.principal = AuthenticatedPrincipal.development()
        else:
            token = _identity_token(request)
            if token is None:
                logger.info("request_rejected reason=missing_identity")
                return _error(
                    401,
                    "authentication_required",
                    "Sign in to continue.",
                    challenge=True,
                    request=request,
                    correlation_id=correlation_id,
                )
            try:
                if request.headers.get("x-user-delegation"):
                    # Consume only a bounded task-control body and replay it to
                    # the router below. No assertion or token is persisted.
                    from personal_ai.auth.task_identity import task_principal

                    raw = bytearray()
                    try:
                        with anyio.fail_after(3):
                            async for chunk in request.stream():
                                raw.extend(chunk)
                                if len(raw) > 32768:
                                    raise InvalidIdentityToken
                        payload = json.loads(raw) if raw else None
                    except (ValueError, TypeError, TimeoutError, RecursionError) as error:
                        raise InvalidIdentityToken from error
                    request.state.task_auth_body = bytes(raw)
                    principal = await anyio.to_thread.run_sync(
                        task_principal, request, settings, payload
                    )
                else:
                    principal = await anyio.to_thread.run_sync(
                        principal_from_google_token, token, settings
                    )
            except InvalidIdentityToken:
                logger.info("request_rejected reason=invalid_identity")
                return _error(
                    401,
                    "invalid_identity",
                    "Sign in again to continue.",
                    challenge=True,
                    request=request,
                    correlation_id=correlation_id,
                )
            except (IdentityProviderUnavailable, ClientPolicyUnavailable) as error:
                logger.info(
                    "request_rejected reason=identity_provider_unavailable error_class=%s",
                    type(error).__name__,
                )
                return _error(
                    503,
                    "authentication_unavailable",
                    "Authentication is temporarily unavailable.",
                    request=request,
                    correlation_id=correlation_id,
                )

            try:
                await anyio.to_thread.run_sync(
                    partial(
                        _ensure_active_principal,
                        request,
                        settings,
                        principal,
                        correlation_id,
                        lookup_only=lookup_only_principal,
                    )
                )
            except IdentityMappingConflict:
                logger.info("request_rejected reason=inactive_principal")
                return _error(
                    403,
                    "access_denied",
                    "This account is not enabled for this application.",
                    request=request,
                    correlation_id=correlation_id,
                )
            except IdentityDirectoryUnavailable as error:
                logger.error(
                    "request_rejected reason=identity_directory_unavailable error_class=%s",
                    type(error).__name__,
                )
                return _error(
                    503,
                    "authentication_unavailable",
                    "Authentication is temporarily unavailable.",
                    request=request,
                    correlation_id=correlation_id,
                )
            request.state.principal = principal
            if not request.headers.get("x-user-delegation"):
                verified_user_token = token
    request.state.verified_user_identity_token = verified_user_token

    if request.url.path not in PUBLIC_PATHS:
        principal = getattr(request.state, "principal", None)
        if principal is None:
            return _error(
                401,
                "authentication_required",
                "Sign in to continue.",
                challenge=True,
                request=request,
                correlation_id=correlation_id,
            )
        application_id = request.headers.get("x-application-id", "personal_ai").strip()
        workspace_id = request.headers.get("x-workspace-id")
        if workspace_id is not None:
            workspace_id = workspace_id.strip()
        if not re.fullmatch(r"^[a-z][a-z0-9_-]{1,40}$", application_id):
            logger.info("request_rejected reason=application_scope_invalid")
            return _error(
                400,
                "application_scope_invalid",
                "The application scope is invalid.",
                request=request,
                correlation_id=correlation_id,
            )

        if not request.headers.get("x-user-delegation"):
            try:
                external = require_client_application(principal, settings, application_id)
            except ClientApplicationDenied:
                return _error(
                    403,
                    "application_client_denied",
                    "This client cannot access this application.",
                    request=request,
                    correlation_id=correlation_id,
                )
            except ClientPolicyUnavailable:
                return _error(
                    503,
                    "application_client_policy_unavailable",
                    "Client authorization is unavailable.",
                    request=request,
                    correlation_id=correlation_id,
                )
            if isolated_conversations and not external:
                return _error(
                    403, "application_client_denied", "This client cannot access this application.",
                    request=request, correlation_id=correlation_id,
                )
            if external:
                if any(name in request.headers for name in ("x-owner-id", "x-acting-user-id")):
                    return _error(
                        403,
                        "client_identity_override_denied",
                        "Identity overrides are not allowed.",
                        request=request,
                        correlation_id=correlation_id,
                    )
                if not private_application_plan and not external_operation_allowed(
                    request.method, request.url.path
                ):
                    return _error(
                        403,
                        "client_operation_denied",
                        "This operation is not available to this client.",
                        request=request,
                        correlation_id=correlation_id,
                    )
                request.state.external_client = True

        capabilities_header = request.headers.get("x-client-capabilities", "")
        capabilities = tuple(
            item.strip() for item in capabilities_header.split(",") if item.strip()
        )
        client_context_header = request.headers.get("x-client-context", "")
        try:
            client_context = json.loads(client_context_header) if client_context_header else {}
            if not isinstance(client_context, dict):
                raise TypeError("client context must be an object")
            request_scope = RequestScope(
                owner_id=principal.owner_id,
                acting_user_id=f"{principal.issuer}|{principal.subject}",
                request_id=correlation_id,
                application_id=application_id,
                workspace_id=workspace_id,
                capabilities=capabilities,
                client_context=client_context,
            )
        except (TypeError, ValueError):
            logger.info("request_rejected reason=request_scope_invalid")
            return _error(
                400,
                "request_scope_invalid",
                "The request scope is invalid.",
                request=request,
                correlation_id=correlation_id,
            )

        try:
            application_definition = application_registry_for(request).get(application_id)
        except ApplicationNotRegisteredError:
            logger.info("request_rejected reason=application_not_registered")
            return _error(
                404,
                "application_not_registered",
                "The requested application is not registered.",
                request=request,
                correlation_id=correlation_id,
            )
        if application_definition.workspace_kind == "unsupported" and workspace_id is not None:
            return _error(
                400,
                "application_workspace_unsupported",
                "This application does not support workspace scope.",
                request=request,
                correlation_id=correlation_id,
            )
        if application_definition.workspace_kind == "required" and workspace_id is None:
            return _error(
                400,
                "application_workspace_required",
                "This application requires workspace scope.",
                request=request,
                correlation_id=correlation_id,
            )
        if request_scope.workspace_id is not None:
            authorizer = application_registry_for(request).workspace_authorizer
            try:
                allowed = authorizer.is_member(
                    principal, request_scope.application_id, request_scope.workspace_id
                )
            except Exception as error:  # noqa: BLE001 - workspace authority fails closed
                logger.info(
                    "request_rejected reason=workspace_authority_unavailable error_class=%s",
                    type(error).__name__,
                )
                return _error(
                    503,
                    "workspace_authority_unavailable",
                    "Workspace access is temporarily unavailable.",
                    request=request,
                    correlation_id=correlation_id,
                )
            if not allowed:
                logger.info("request_rejected reason=workspace_not_authorized")
                return _error(
                    403,
                    "workspace_not_authorized",
                    "This workspace is not available to this account.",
                    request=request,
                    correlation_id=correlation_id,
                )
        external_lane = getattr(request.state, "external_client", False)
        namespace = None
        conversation_access = None
        if external_lane and isolated_conversations:
            namespace = client_binding_namespace(principal, application_id)
            conversation_access = getattr(request.app.state, "external_conversation_access", None)
            try:
                allowed = callable(conversation_access) and await anyio.to_thread.run_sync(
                    conversation_access, request_scope, namespace
                )
            except Exception:  # noqa: BLE001 - unavailable private authority denies access
                allowed = False
            if allowed is not True:
                return _error(
                    403, "access_denied", "This account is not enabled for this application.",
                    request=request, correlation_id=correlation_id,
                )

        def current_source_authority():
            current_settings = _settings_for_request(request)
            if require_client_application(principal, current_settings, application_id) != external_lane:
                raise ClientApplicationDenied
            _ensure_active_principal(
                request, current_settings, principal, correlation_id,
                lookup_only=lookup_only_principal,
            )
            registry = application_registry_for(request)
            if registry.get(application_id) != application_definition and namespace is not None:
                raise ClientApplicationDenied
            if conversation_access and conversation_access(request_scope, namespace) is not True:
                raise ClientApplicationDenied
            if workspace_id is not None and not registry.workspace_authorizer.is_member(
                principal, application_id, workspace_id
            ):
                raise ClientApplicationDenied

        def current_profile_share_authority():
            current_source_authority()
            if not _settings_for_request(request).profile_sharing_enabled:
                raise ClientApplicationDenied
            return application_registry_for(request)

        request.state.source_authority = current_source_authority
        request.state.profile_share_authority = current_profile_share_authority
        if external_lane:
            request.state.client_authority = current_source_authority
            if isolated_conversations:
                request.state.conversation_namespace = namespace
        request.state.request_scope = request_scope
        if _provider_switch_is_on(request, settings):
            return _safeguard_error(
                request,
                correlation_id,
                503,
                "provider_disabled",
                "This capability is temporarily disabled.",
            )
        # Local and test defaults stay friction-free; focused tests can inject an
        # explicit store to exercise enforcement. Staging and production always
        # use durable counters and fail closed if persistence is unavailable.
        enforce_safeguards = (
            settings.app_environment not in {"local", "test"}
            or getattr(request.app.state, "safeguard_store", None) is not None
        )
        if not enforce_safeguards:
            return None
        try:
            await anyio.to_thread.run_sync(
                partial(_request_admission.check_request, request, settings, principal)
            )
        except SafeguardDenied as error:
            logger.info("request_rejected reason=%s", error.code)
            return _safeguard_error(
                request,
                correlation_id,
                429,
                error.code,
                "A request limit has been reached. Please retry later.",
                retry_after=error.retry_after,
            )
        except SafeguardUnavailable as error:
            logger.error(
                "request_rejected reason=safeguard_unavailable error_class=%s", type(error).__name__
            )
            return _safeguard_error(
                request,
                correlation_id,
                503,
                "safety_limits_unavailable",
                "The service is temporarily unavailable.",
            )

    return None


class AuthenticationMiddleware:
    """Pure ASGI middleware that preserves cancellation for streamed responses."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)
        started = time.monotonic()
        response = await authenticate_request(request)
        if response is not None and 400 <= response.status_code < 500 and any(
            route.matches(scope)[0] == Match.FULL
            for route in getattr(request.app.state, "private_dispatch_read_routes", ())
        ):
            response = Response(status_code=404, headers={"cache-control": "no-store"})
        verified_user_token = getattr(request.state, "verified_user_identity_token", None)
        correlation_id = getattr(request.state, "correlation_id", str(uuid4()))
        status_code = 500
        app_receive = receive

        if response is None and hasattr(request.state, "task_auth_body"):
            task_payload = request.state.task_auth_body
            task_first = True

            async def replay_task_body():
                nonlocal task_first
                if task_first:
                    task_first = False
                    return {"type": "http.request", "body": task_payload, "more_body": False}
                return await receive()

            app_receive = replay_task_body

        if (
            response is None
            and scope.get("method") == "POST"
            and (
                getattr(request.state, "external_client", False)
                or scope.get("path") in {"/v1/retrieval/query", "/v1/tools/retrieval.query.v1/invoke"}
                or scope.get("path")
                in {
                    "/v1/travel/itinerary-proposals",
                    "/v1/travel/booking-extractions",
                }
            )
        ):
            is_extraction_request = scope.get("path") == "/v1/travel/booking-extractions"
            settings = _settings_for_request(request)
            body_limit = (
                131_072
                if getattr(request.state, "external_client", False)
                or scope.get("path") in {"/v1/retrieval/query", "/v1/tools/retrieval.query.v1/invoke"}
                else MAX_BOOKING_EXTRACTION_REQUEST_BYTES
                if scope.get("path") == "/v1/travel/booking-extractions"
                else MAX_ITINERARY_PROPOSAL_REQUEST_BYTES
            )
            content_length = request.headers.get("content-length")
            too_large = False
            if content_length is not None:
                try:
                    too_large = int(content_length) > body_limit
                except ValueError:
                    too_large = True
            chunks: list[bytes] = []
            received = 0
            disconnected = False
            body_timed_out = False
            operation_timeout = (
                10.0
                if getattr(request.state, "external_client", False)
                or scope.get("path") in {"/v1/retrieval/query", "/v1/tools/retrieval.query.v1/invoke"}
                else settings.booking_extraction_timeout_seconds
                if is_extraction_request
                else settings.itinerary_proposal_timeout_seconds
            )
            deadline = time.monotonic() + operation_timeout
            if is_extraction_request:
                request.state.booking_extraction_deadline = deadline
            while not too_large:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    body_timed_out = True
                    break
                try:
                    message = await asyncio.wait_for(receive(), timeout=remaining)
                except TimeoutError:
                    body_timed_out = True
                    break
                if message["type"] == "http.disconnect":
                    disconnected = True
                    break
                chunk = message.get("body", b"")
                received += len(chunk)
                if received > body_limit:
                    too_large = True
                    break
                chunks.append(chunk)
                if not message.get("more_body", False):
                    break
            if too_large:
                code, message = (
                    ("proposal_request_too_large", "The proposal request exceeds its size limit.")
                    if scope.get("path") == "/v1/travel/itinerary-proposals"
                    else ("request_body_too_large", "The request exceeds its size limit.")
                )
                response = _error(
                    413,
                    code,
                    message,
                    request=request,
                    correlation_id=correlation_id,
                )
            elif body_timed_out:
                response = _error(
                    408,
                    "request_body_timeout"
                    if getattr(request.state, "external_client", False)
                    or scope.get("path") in {"/v1/retrieval/query", "/v1/tools/retrieval.query.v1/invoke"}
                    else "booking_extraction_deadline_exceeded",
                    "The request exceeded its total time limit.",
                    request=request,
                    correlation_id=correlation_id,
                )
            else:
                payload = b"".join(chunks)
                first = True

                async def replay_limited_body():
                    nonlocal first
                    if first:
                        first = False
                        return {"type": "http.request", "body": payload, "more_body": False}
                    if disconnected:
                        return {"type": "http.disconnect"}
                    return await receive()

                app_receive = replay_limited_body

        async def harden_send(message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                headers = MutableHeaders(scope=message)
                headers.setdefault("X-Request-ID", correlation_id)
                headers.setdefault("X-Content-Type-Options", "nosniff")
                headers.setdefault("Referrer-Policy", "no-referrer")
                headers.setdefault("Cache-Control", "no-store")
                allowed_origin = getattr(request.state, "allowed_origin", None)
                if allowed_origin:
                    headers.setdefault("Access-Control-Allow-Origin", allowed_origin)
                    headers.setdefault("Vary", "Origin")
                if scope.get("scheme") == "https":
                    headers.setdefault(
                        "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
                    )
            await send(message)

        try:
            request_scope = getattr(request.state, "request_scope", None)
            scope_token = (
                bind_request_scope(request_scope) if response is None and request_scope else None
            )
            identity_token = (
                bind_verified_user_identity_token(verified_user_token) if response is None else None
            )
            principal_token = (
                bind_verified_principal(getattr(request.state, "principal", None))
                if response is None
                else None
            )
            client_authority_token = bind_client_authority(
                getattr(request.state, "client_authority", None) if response is None else None,
                getattr(request.state, "conversation_namespace", None) if response is None else None,
            )
            if response is None:
                await self.app(scope, app_receive, harden_send)
            else:
                await response(scope, receive, harden_send)
        finally:
            route = scope.get("route")
            route_template = getattr(route, "path", "protected")
            elapsed_ms = max(0, round((time.monotonic() - started) * 1000))
            logger.info(
                "api_request method=%s route=%s status=%d duration_ms=%d request_id=%s "
                "application_id=%s workspace_id=%s",
                scope.get("method", "GET"),
                route_template,
                status_code,
                elapsed_ms,
                correlation_id,
                getattr(getattr(request.state, "request_scope", None), "application_id", "unknown"),
                (None if getattr(request.state, "external_client", False) else
                 getattr(getattr(request.state, "request_scope", None), "workspace_id", None))
                or "none",
            )
            if "client_authority_token" in locals():
                reset_client_authority(client_authority_token)
            if "scope_token" in locals() and scope_token is not None:
                reset_request_scope(scope_token)
            if "identity_token" in locals() and identity_token is not None:
                reset_verified_user_identity_token(identity_token)
            if "principal_token" in locals() and principal_token is not None:
                reset_verified_principal(principal_token)


def _harden_response(response: Response, request: Request, correlation_id: str) -> Response:
    response.headers.setdefault("X-Request-ID", correlation_id)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Cache-Control", "no-store")
    allowed_origin = getattr(request.state, "allowed_origin", None)
    if allowed_origin:
        response.headers.setdefault("Access-Control-Allow-Origin", allowed_origin)
        response.headers.setdefault("Vary", "Origin")
    if request.url.scheme == "https":
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return response
