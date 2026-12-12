"""
Middleware for request tracing, execution timing, and structured request logging.
"""

import json
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from robo_market_api.app.core.config import settings
from robo_market_api.app.core.credentials import credential_scope, credential_values
from robo_market_api.app.core.logging import logger


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware that adds X-Request-ID and X-Process-Time headers
    and logs request path, method, status, and duration.
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        values = [settings.OPENAI_API_KEY or "", settings.ROBO_AGENT_KEY or ""]
        for header in ("Authorization", "X-API-Key", "X-OpenAI-API-Key", "X-Gemini-API-Key", "X-Anthropic-API-Key"):
            value = request.headers.get(header, "")
            values.append(value)
            if header == "Authorization" and value.lower().startswith("bearer "):
                values.append(value[7:].strip())
        if request.url.path.startswith(f"{settings.API_V1_PREFIX}/agent/"):
            try:
                payload = json.loads(await request.body())
            except (ValueError, UnicodeError):
                payload = None
            if isinstance(payload, dict):
                values.extend(credential_values(payload.get("api_key")))
                config = payload.get("openai_config")
                if isinstance(config, dict):
                    values.extend(credential_values(config.get("api_key")))
                    values.extend(credential_values(config.get("extra_headers")))
        with credential_scope(values):
            return await self._dispatch(request, call_next)

    async def _dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        start_time = time.time()

        logger.info(f"--> [{request_id}] {request.method} {request.url.path}")

        try:
            response = await call_next(request)
            process_time = time.time() - start_time
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = f"{process_time:.4f}s"

            logger.info(
                f"<-- [{request_id}] {request.method} {request.url.path} "
                f"Status: {response.status_code} Duration: {process_time:.4f}s"
            )
            return response
        except Exception as exc:
            process_time = time.time() - start_time
            logger.error("Request %s failed after %.4fs (%s)", request_id, process_time, type(exc).__name__)
            raise
