import uuid
from time import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.core.config import AUTH_RATE_LIMIT, AUTH_WINDOW, PUBLIC_PATHS, RATE_LIMIT, WINDOW

rate_limit_store = {}
auth_rate_limit_store = {}

# Middleware
class RequestMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        request.state.request_id = str(uuid.uuid4())
        response = await call_next(request)
        response.headers['X-Request-ID'] = request.state.request_id

        return response


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        start = time()
        method = request.method
        path = request.url.path

        response = await call_next(request)

        now = time()
        duration = round((now - start), 4)

        print(f'{method} {path} {response.status_code} {duration}s', flush=True)

        return response


class TimingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        start_time = time()

        response = await call_next(request)

        now = time()
        duration = now - start_time
        response.headers['X-Process-Time'] = str(round(duration, 4))

        return response


class RateLimiterMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        path = request.url.path
        client_ip = request.client.host

        if path in PUBLIC_PATHS:
            return await call_next(request)

        if path.startswith('/auth/'):
            now = time()
            timestamps = auth_rate_limit_store.get(client_ip, [])
            timestamps = [t for t in timestamps if now - t < AUTH_WINDOW]

            if len(timestamps) >= AUTH_RATE_LIMIT:
                return JSONResponse(
                    status_code=429,
                    headers={'Retry-After': str(AUTH_WINDOW)},
                    content={'error': {'code': 'RATE_LIMITED', 'message': 'Too many attempts.'}}
                )

            timestamps.append(now)
            auth_rate_limit_store[client_ip] = timestamps
            return await call_next(request)

        now = time()
        timestamps = rate_limit_store.get(client_ip, [])
        timestamps = [t for t in timestamps if now - t < WINDOW]

        if len(timestamps) >= RATE_LIMIT:
            return JSONResponse(
                status_code=429,
                headers={'Retry-After': str(WINDOW)},
                content={'error': {'code': 'RATE_LIMITED', 'message': 'Too many requests'}}
            )

        timestamps.append(now)
        rate_limit_store[client_ip] = timestamps

        return await call_next(request)
