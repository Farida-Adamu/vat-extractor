from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader
from app.core.config import get_settings
from app.core.logging_config import get_logger

logger = get_logger(__name__)

# API Key header
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(api_key_header)) -> str:
    """
    Verify API key from request header

    Args:
        api_key: API key from X-API-Key header

    Returns:
        str: The validated API key

    Raises:
        HTTPException: If API key is invalid or missing
    """
    settings = get_settings()

    # Skip auth if disabled
    if not settings.ENABLE_AUTH:
        return "auth_disabled"

    # Check if API key is provided
    if not api_key:
        logger.warning("API request without API key")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key is required. Provide it in X-API-Key header."
        )

    # Validate API key
    if api_key != settings.API_KEY:
        logger.warning(f"Invalid API key attempted: {api_key[:8]}...")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )

    logger.debug("API key validated successfully")
    return api_key


def get_optional_api_key(api_key: str = Security(api_key_header)) -> str:
    """
    Get API key without enforcing it (for optional auth endpoints)

    Args:
        api_key: API key from X-API-Key header

    Returns:
        str: The API key or empty string
    """
    return api_key or ""
