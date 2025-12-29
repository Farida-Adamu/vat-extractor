from fastapi import Request, Response
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.core.config import get_settings
from app.core.logging_config import get_logger
import time

logger = get_logger(__name__)


# Initialize rate limiter
def get_limiter():
    """Get configured rate limiter instance"""
    settings = get_settings()

    if settings.RATE_LIMIT_ENABLED:
        limiter = Limiter(
            key_func=get_remote_address,
            default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"]
        )
        logger.info(f"Rate limiting enabled: {settings.RATE_LIMIT_PER_MINUTE} requests/minute")
    else:
        limiter = Limiter(key_func=get_remote_address, enabled=False)
        logger.info("Rate limiting disabled")

    return limiter


limiter = get_limiter()


async def log_requests_middleware(request: Request, call_next):
    """
    Middleware to log all requests and their processing time

    Args:
        request: The incoming request
        call_next: The next middleware/route handler

    Returns:
        Response: The response from the next handler
    """
    start_time = time.time()

    # Log request
    logger.info(
        f"Request started",
        extra={
            "method": request.method,
            "path": request.url.path,
            "client": request.client.host if request.client else "unknown"
        }
    )

    # Process request
    response = await call_next(request)

    # Calculate processing time
    process_time = time.time() - start_time

    # Log response
    logger.info(
        f"Request completed",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "process_time_ms": round(process_time * 1000, 2)
        }
    )

    # Add custom headers
    response.headers["X-Process-Time"] = str(process_time)

    return response
