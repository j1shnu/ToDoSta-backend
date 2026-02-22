"""
Authentication middleware for FastAPI
Supports both JWT Bearer tokens and API Key authentication.
"""
import logging
import time
from typing import Optional
from datetime import datetime, timezone
from fastapi import HTTPException, status, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.security import verify_token, verify_api_key
from app.database.repositories import UserRepository, ApiKeyRepository
from app.models.user import UserDocument, APIScope

logger = logging.getLogger(__name__)

# HTTP Bearer token scheme (auto_error=False so we can fall back to API key)
security = HTTPBearer(auto_error=False)

# In-memory token blacklist with expiry timestamps (for logout invalidation)
# In production, consider using Redis for multi-process support
_token_blacklist: dict[str, float] = {}  # token -> expiry_unix_timestamp
_blacklist_last_cleanup: float = time.time()
_BLACKLIST_CLEANUP_INTERVAL: float = 300  # Clean up every 5 minutes


def _cleanup_expired_tokens() -> None:
    """Remove expired tokens from the blacklist to prevent unbounded growth."""
    global _blacklist_last_cleanup
    now = time.time()
    if now - _blacklist_last_cleanup < _BLACKLIST_CLEANUP_INTERVAL:
        return
    expired = [token for token, exp in _token_blacklist.items() if exp <= now]
    for token in expired:
        del _token_blacklist[token]
    _blacklist_last_cleanup = now


def blacklist_token(token: str, expires_at: Optional[float] = None) -> None:
    """Add a token to the blacklist. If no expiry given, defaults to 24 hours."""
    if expires_at is None:
        expires_at = time.time() + 86400  # 24 hours fallback
    _token_blacklist[token] = expires_at
    _cleanup_expired_tokens()


def is_token_blacklisted(token: str) -> bool:
    """Check if a token has been blacklisted (and not yet expired)."""
    _cleanup_expired_tokens()
    if token not in _token_blacklist:
        return False
    if _token_blacklist[token] <= time.time():
        del _token_blacklist[token]
        return False
    return True


def get_user_repository() -> UserRepository:
    """Dependency to get UserRepository instance"""
    return UserRepository()


def get_api_key_repository() -> ApiKeyRepository:
    """Dependency to get ApiKeyRepository instance"""
    return ApiKeyRepository()


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    user_repo: UserRepository = Depends(get_user_repository),
    api_key_repo: ApiKeyRepository = Depends(get_api_key_repository)
) -> UserDocument:
    """
    Get current authenticated user from JWT token or API key.
    
    Authentication methods (checked in order):
    1. X-API-Key header — user-specific API key (new) or global API key (legacy)
    2. Bearer JWT token — standard user authentication
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # --- Method 1: API Key authentication ---
    api_key = request.headers.get("x-api-key")
    if api_key:
        # Check if the key starts with our prefix (user API key)
        from app.core.security import API_KEY_PREFIX
        if api_key.startswith(API_KEY_PREFIX):
            # This is a user-specific API key
            # Extract prefix (first 8 characters) for efficient database lookup
            key_prefix = api_key[:8]
            
            # Look up API key by prefix (uses indexed field for fast lookup)
            api_key_doc = await api_key_repo.get_api_key_by_prefix(key_prefix)
            
            if api_key_doc and verify_api_key(api_key, api_key_doc.key_hash):
                # Check if the API key has expired
                if api_key_doc.expires_at:
                    # Ensure expires_at is timezone-aware
                    exp_time = api_key_doc.expires_at
                    if exp_time.tzinfo is None:
                        exp_time = exp_time.replace(tzinfo=timezone.utc)
                    if exp_time < datetime.now(timezone.utc):
                        raise HTTPException(
                            status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="API key has expired",
                        )
                # Update last used timestamp
                await api_key_repo.update_api_key_last_used(str(api_key_doc.id))
                user = await user_repo.get_user_by_uid(api_key_doc.user_uid)
                if user:
                    # Store API key scope and auth method in request state
                    request.state.api_scope = api_key_doc.scope
                    request.state.auth_method = "api_key"
                    logger.info(f"User API key auth: authenticated as {user.email} with scope {api_key_doc.scope}")
                    return user
            
            # If we get here, the API key is invalid
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid API key",
            )
        else:
            # Unknown key format
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid API key format",
            )
    
    # --- Method 2: JWT Bearer token authentication ---
    if not credentials:
        raise credentials_exception
    
    token = credentials.credentials
    
    # Check if token has been blacklisted (logged out)
    if is_token_blacklisted(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify token
    payload = verify_token(token)
    if payload is None:
        raise credentials_exception
    
    # Check token type
    token_type = payload.get("type")
    if token_type != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user ID from token
    user_uid: str = payload.get("sub")
    if user_uid is None:
        raise credentials_exception
    
    # Get user from database
    user = await user_repo.get_user_by_uid(user_uid)
    if user is None:
        raise credentials_exception
    
    # Store auth method in request state (JWT tokens have full access)
    request.state.api_scope = [APIScope.DELETE]  # JWT tokens have full access
    request.state.auth_method = "jwt"
    
    return user


async def get_current_active_user(
    current_user: UserDocument = Depends(get_current_user)
) -> UserDocument:
    """
    Get current active user (can be extended to check if user is active/disabled)
    """
    return current_user


def verify_refresh_token(token: str) -> Optional[str]:
    """
    Verify refresh token and return user UID
    """
    # Check blacklist
    if is_token_blacklisted(token):
        return None
    
    payload = verify_token(token)
    if payload is None:
        return None
    
    # Check token type
    token_type = payload.get("type")
    if token_type != "refresh":
        return None
    
    return payload.get("sub")