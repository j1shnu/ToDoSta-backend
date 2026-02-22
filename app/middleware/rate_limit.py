"""
In-memory rate limiting middleware using sliding window approach.
No external dependencies (Redis, etc.) required.
"""
import time
import logging
from collections import defaultdict
from typing import Dict, List, Tuple

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Simple sliding window rate limiter.
    Tracks requests per client IP with configurable limit per minute.
    """

    def __init__(self, app, requests_per_minute: int = None):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute or settings.RATE_LIMIT_PER_MINUTE
        self.window_seconds = 60
        # {client_ip: [(timestamp, ...), ...]}
        self._requests: Dict[str, List[float]] = defaultdict(list)
        self._last_cleanup = time.time()
        self._cleanup_interval = 300  # Clean up stale entries every 5 minutes

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request. Only trusts X-Forwarded-For from trusted proxies."""
        direct_ip = request.client.host if request.client else "unknown"
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for and direct_ip in settings.trusted_proxy_set:
            return forwarded_for.split(",")[0].strip()
        return direct_ip

    def _cleanup_stale_entries(self, now: float):
        """Remove entries older than the window to prevent memory leaks."""
        if now - self._last_cleanup < self._cleanup_interval:
            return

        stale_keys = []
        for ip, timestamps in self._requests.items():
            # Remove old timestamps
            self._requests[ip] = [t for t in timestamps if now - t < self.window_seconds]
            if not self._requests[ip]:
                stale_keys.append(ip)

        for key in stale_keys:
            del self._requests[key]

        self._last_cleanup = now

    async def dispatch(self, request: Request, call_next) -> Response:
        # Skip rate limiting for health checks and OpenAPI schema
        if request.url.path in ("/health", "/", "/openapi.json", "/docs", "/redoc"):
            return await call_next(request)

        now = time.time()
        client_ip = self._get_client_ip(request)

        # Periodic cleanup
        self._cleanup_stale_entries(now)

        # Remove timestamps outside the current window
        self._requests[client_ip] = [
            t for t in self._requests[client_ip]
            if now - t < self.window_seconds
        ]

        # Check if rate limit exceeded
        if len(self._requests[client_ip]) >= self.requests_per_minute:
            logger.warning(f"Rate limit exceeded for {client_ip}")
            return JSONResponse(
                status_code=429,
                content={
                    "error": "RATE_LIMIT_EXCEEDED",
                    "message": f"Too many requests. Limit is {self.requests_per_minute} requests per minute.",
                },
                headers={
                    "Retry-After": "60",
                    "X-RateLimit-Limit": str(self.requests_per_minute),
                    "X-RateLimit-Remaining": "0",
                },
            )

        # Record this request
        self._requests[client_ip].append(now)
        remaining = self.requests_per_minute - len(self._requests[client_ip])

        # Process request
        response = await call_next(request)

        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(max(0, remaining))

        return response
