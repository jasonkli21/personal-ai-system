"""JSON-only responses for one stateless MCP 2025-11-25 resource."""

import re

import anyio
from mcp import types
from mcp.shared.exceptions import MCPError
from pydantic import ValidationError
from starlette.responses import Response

REVISION = "2025-11-25"
_NO_STORE = {"Cache-Control": "no-store"}
_UNSUPPORTED_HEADERS = ("mcp-session-id", "mcp-method", "mcp-name", "last-event-id")
_ID = re.compile(r"[^\x00-\x1f\x7f]{1,128}")


def _accepts_streamable_http(header):
    accepted = set()
    for entry in header.split(","):
        media_type, *parameters = entry.split(";")
        weights = [value.strip().partition("=")[2] for value in parameters
                   if value.strip().partition("=")[0].strip().lower() == "q"]
        if not weights or (
            len(weights) == 1 and re.fullmatch(r"(?:0(?:\.[0-9]{0,3})?|1(?:\.0{0,3})?)", weights[0])
            and float(weights[0]) > 0
        ):
            accepted.add(media_type.strip().lower())
    return {"application/json", "text/event-stream"} <= accepted


async def dispatch_native(request, body, context, *, definitions, call_tool, instructions, encode):
    """Validate legacy framing before entering shared operations or publishing selectors."""
    headers = request.headers
    if any(name in headers for name in _UNSUPPORTED_HEADERS):
        return Response(status_code=400, headers=_NO_STORE)
    if not _accepts_streamable_http(",".join(headers.getlist("accept"))):
        return Response(status_code=406, headers=_NO_STORE)

    def response(payload, request_id=None):
        return Response(
            encode({"jsonrpc": "2.0", "id": request_id, **payload}),
            media_type="application/json", headers=_NO_STORE,
        )

    def error(code, message, request_id=None):
        return response({"error": {"code": code, "message": message}}, request_id)

    if (
        not isinstance(body, dict) or body.keys() - {"jsonrpc", "method", "id", "params"}
        or body.get("jsonrpc") != "2.0" or not isinstance(body.get("method"), str)
    ):
        return error(types.INVALID_REQUEST, "Invalid request")
    method = body["method"]
    request_id = body.get("id")
    notification = "id" not in body
    if not notification and not (
        type(request_id) is int and -(2**53) < request_id < 2**53
        or isinstance(request_id, str) and _ID.fullmatch(request_id)
    ):
        return error(types.INVALID_REQUEST, "Invalid request")
    version = headers.get("mcp-protocol-version")
    if version != REVISION and (version is not None or method != "initialize"):
        return Response(status_code=400, headers=_NO_STORE)
    params = body.get("params", {})
    if not isinstance(params, dict):
        return (Response(status_code=400, headers=_NO_STORE) if notification
                else error(types.INVALID_PARAMS, "Invalid parameters", request_id))
    if notification:
        # Stateless resources never issue session IDs or server requests. There
        # is no persisted lifecycle or cross-request cancellation channel.
        if method == "notifications/initialized":
            try:
                types.InitializedNotification.model_validate(
                    {"params": params}, by_alias=True, by_name=False,
                )
            except ValidationError:
                return Response(status_code=400, headers=_NO_STORE)
            return Response(status_code=202, headers=_NO_STORE)
        if method == "notifications/cancelled":
            try:
                types.CancelledNotificationParams.model_validate(params, by_alias=True, by_name=False)
            except ValidationError:
                return Response(status_code=400, headers=_NO_STORE)
            return Response(status_code=202, headers=_NO_STORE)
        return Response(status_code=400, headers=_NO_STORE)

    if method == "initialize":
        try:
            offer = types.InitializeRequestParams.model_validate(params, by_alias=True, by_name=False)
        except ValidationError:
            return error(types.INVALID_PARAMS, "Invalid parameters", request_id)
        if version is not None and offer.protocol_version != version:
            return Response(status_code=400, headers=_NO_STORE)
        result = {
            "protocolVersion": REVISION,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "personal-ai-mcp-context", "version": "0.1.0"},
            "instructions": instructions,
        }
    elif method in {"ping", "tools/list"} and not params.keys() - {"_meta"}:
        if "_meta" in params and not isinstance(params["_meta"], dict):
            return error(types.INVALID_PARAMS, "Invalid parameters", request_id)
        result = {"tools": definitions()} if method == "tools/list" else {}
    elif method == "tools/call":
        if (
            params.keys() - {"name", "arguments", "_meta"} or not isinstance(params.get("name"), str)
            or ("_meta" in params and not isinstance(params["_meta"], dict))
        ):
            return error(types.INVALID_PARAMS, "Invalid tool arguments", request_id)

        def render(result):
            legacy_result = result.model_dump(
                mode="json", by_alias=True, exclude_none=True, exclude={"result_type"},
            )
            return response({"result": legacy_result}, request_id)

        async def watch_disconnect(cancel_scope):
            while (await request.receive())["type"] != "http.disconnect":
                pass
            cancel_scope.cancel()

        result = None
        async with anyio.create_task_group() as tasks:
            tasks.start_soon(watch_disconnect, tasks.cancel_scope)
            try:
                result = await call_tool(context, params["name"], params.get("arguments"), render)
            except MCPError as exc:
                result = error(exc.error.code, exc.error.message, request_id)
            tasks.cancel_scope.cancel()
        if context.rate_limited:
            return Response(status_code=429, headers=_NO_STORE)
        if result is None:
            return None
        return result if isinstance(result, Response) else render(result)
    elif method in {"ping", "tools/list"}:
        return error(types.INVALID_PARAMS, "Invalid parameters", request_id)
    else:
        return error(types.METHOD_NOT_FOUND, "Method not found", request_id)
    return response({"result": result}, request_id)
