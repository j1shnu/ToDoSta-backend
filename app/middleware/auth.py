"""
Authentication middleware for FastAPI
"""
from typing import Optional
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.security import verify_token
from app.database.repositories import UserRepository
from app.models.user import UserDocument

# HTTP Bearer token scheme
security = HTTPBearer()


def get_user_repository() -> UserRepository:
    """Dependency to get UserRepository instance"""
    return UserRepository()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    user_repo: UserRepository = Depends(get_user_repository)
) -> UserDocument:
    """
    Get current authenticated user from JWT token
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # Verify token
    payload = verify_token(credentials.credentials)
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
    payload = verify_token(token)
    if payload is None:
        return None
    
    # Check token type
    token_type = payload.get("type")
    if token_type != "refresh":
        return None
    
    return payload.get("sub")