import time
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.logging import new_trace_id, request_id_var, trace_id_var


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        trace_id = request.headers.get("X-Trace-Id") or new_trace_id()
        request_id = request.headers.get("X-Request-Id") or new_trace_id()
        trace_id_var.set(trace_id)
        request_id_var.set(request_id)

        start = time.perf_counter()
        response = await call_next(request)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)

        response.headers["X-Trace-Id"] = trace_id
        response.headers["X-Request-Id"] = request_id
        response.headers["X-Latency-Ms"] = str(latency_ms)
        request.state.latency_ms = latency_ms
        request.state.trace_id = trace_id
        return response
