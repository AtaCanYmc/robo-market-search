"""Optional workspace API key authentication and usage metering middleware."""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from robo_market_api.app.core.config import settings
from robo_market_api.app.models.responses import ErrorResponse
from robo_market_api.app.services.metering import UsageMeter
from robo_market_api.app.services.workspaces import WorkspaceStore

if TYPE_CHECKING:
    from fastapi import Request
    from starlette.responses import Response


class WorkspaceAuthAndMeteringMiddleware(BaseHTTPMiddleware):
    """Enforce workspace auth when enabled or when X-Workspace-Key is supplied, and meter usage."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        path = request.url.path
        raw_key = request.headers.get("X-Workspace-Key")
        is_api_route = path.startswith(settings.API_V1_PREFIX) and not path.endswith("/health")
        require_auth = bool(getattr(request.app.state, "require_workspace_auth", settings.ROBO_REQUIRE_WORKSPACE_AUTH))

        if not raw_key and not (require_auth and is_api_route):
            return await call_next(request)

        store = getattr(request.app.state, "workspaces", None)
        if not isinstance(store, WorkspaceStore):
            if require_auth:
                payload = ErrorResponse(message="Workspace authentication store is unavailable", error="AUTH_UNAVAILABLE")
                return JSONResponse(status_code=503, content=payload.model_dump())
            return await call_next(request)

        principal = store.authenticate_key(raw_key or "")
        if principal is None:
            payload = ErrorResponse(message="Invalid or missing X-Workspace-Key", error="UNAUTHORIZED")
            return JSONResponse(status_code=401, content=payload.model_dump())

        request.state.workspace_principal = principal
        meter = getattr(request.app.state, "usage_meter", None)
        quota = None
        if isinstance(meter, UsageMeter):
            quota = meter.check_quota(
                principal.workspace_id,
                principal.key_id,
                rate_limit_per_minute=principal.rate_limit_per_minute,
                monthly_quota=principal.monthly_quota,
            )
            if not quota.allowed:
                payload = ErrorResponse(
                    message="Workspace API rate limit or monthly quota exceeded",
                    error=quota.reason or "QUOTA_EXCEEDED",
                )
                return JSONResponse(
                    status_code=429,
                    content=payload.model_dump(),
                    headers={"Retry-After": "60"},
                )

        response = await call_next(request)

        if isinstance(meter, UsageMeter) and quota is not None:
            meter.record(principal.workspace_id, principal.key_id, request.method, path, response.status_code)
            response.headers["X-RateLimit-Remaining"] = str(max(0, quota.minute_limit - quota.minute_used - 1))
            response.headers["X-Quota-Remaining"] = str(max(0, quota.month_limit - quota.month_used - 1))

        return response
