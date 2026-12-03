"""URL validation and bounded response reading for reference context clients."""

from collections.abc import Iterator
from contextlib import contextmanager
from urllib.parse import urlsplit

import httpx
from personal_ai.context.providers import ContextProviderError
from pydantic import BaseModel


def context_base_url(base_url: str, *, invalid: str, allow_http: bool = False) -> str:
    parsed = urlsplit(base_url)
    schemes = ("http", "https") if allow_http else ("https",)
    if (
        parsed.scheme not in schemes
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(invalid)
    return base_url.rstrip("/")


@contextmanager
def bounded_context_response(
    url: str,
    request: BaseModel,
    *,
    headers: dict[str, str],
    timeout: float,
    transport: httpx.BaseTransport | None,
    maximum_bytes: int,
    too_large: str,
) -> Iterator[bytearray]:
    with (
        httpx.Client(
            timeout=httpx.Timeout(timeout),
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        ) as client,
        client.stream(
            "POST", url, json=request.model_dump(mode="json"), headers=headers
        ) as response,
    ):
        response.raise_for_status()
        encoded = bytearray()
        for chunk in response.iter_bytes(4096):
            encoded.extend(chunk)
            if len(encoded) > maximum_bytes:
                raise ContextProviderError(too_large)
        # Keep each client's decoder inside the stream's lifetime.
        yield encoded
