import { ApiError, applicationScopeHeaders, type ApplicationScopeRequest } from "./api/common";
import { authenticatedFetch } from "./auth";
import { readSseFrames } from "./sse";

export function createResearchRequest(basePath: string, unavailableMessage: string) {
  return async (path: string, init?: RequestInit, scope?: ApplicationScopeRequest) => {
    const response = await authenticatedFetch(`${basePath}${path}`, {
      ...init,
      cache: "no-store",
      headers: { "Content-Type": "application/json", ...applicationScopeHeaders(scope), ...init?.headers },
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new ApiError(error.error?.message ?? unavailableMessage, response.status);
    }
    return response;
  };
}

export function researchProgressFrames(response: Response) {
  if (!response.body || !response.headers.get("content-type")?.startsWith("text/event-stream")) {
    throw new ApiError("Research progress could not be read.");
  }
  return readSseFrames(response, { frameCharacters: 8192, totalBytes: 65536 });
}
