"""
Authentication router for user registration, login, and token management
"""
from typing import Dict
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer

from app.models.user import (
    UserCreate, UserLogin, UserResponse, UserDocument,
    AuthResponse, TokenResponse, RefreshTokenRequest
)
from app.services.auth_service import AuthService
from app.database.repositories import UserRepository, DashboardRepository
from app.middleware.auth import get_current_active_user, verify_refresh_token

router = APIRouter(prefix="/auth", tags=["authentication"])
security = HTTPBearer()


def get_user_repository() -> UserRepository:
    """Dependency to get UserRepository instance"""
    return UserRepository()


def get_dashboard_repository() -> DashboardRepository:
    """Dependency to get DashboardRepository instance"""
    return DashboardRepository()


def get_auth_service(
    user_repo: UserRepository = Depends(get_user_repository),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository)
) -> AuthService:
    """Dependency to get AuthService instance"""
    return AuthService(user_repo, dashboard_repo)


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_data: UserCreate,
    auth_service: AuthService = Depends(get_auth_service)
) -> AuthResponse:
    """
    Register a new user
    """
    # Register user
    user = await auth_service.register_user(user_data)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )
    
    # Create tokens
    access_token, refresh_token = auth_service.create_tokens(user)
    
    # Return user data and tokens
    return AuthResponse(
        user=UserResponse(
            uid=user.uid,
            email=user.email,
            name=user.name,
            created_at=user.created_at,
            updated_at=user.updated_at
        ),
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer"
    )


@router.post("/login", response_model=AuthResponse)
async def login_user(
    login_data: UserLogin,
    auth_service: AuthService = Depends(get_auth_service)
) -> AuthResponse:
    """
    Login user with email and password
    """
    # Authenticate user
    user = await auth_service.authenticate_user(login_data)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create tokens
    access_token, refresh_token = auth_service.create_tokens(user)
    
    # Return user data and tokens
    return AuthResponse(
        user=UserResponse(
            uid=user.uid,
            email=user.email,
            name=user.name,
            created_at=user.created_at,
            updated_at=user.updated_at
        ),
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer"
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_token_data: RefreshTokenRequest,
    auth_service: AuthService = Depends(get_auth_service)
) -> TokenResponse:
    """
    Refresh access token using refresh token
    """
    # Create new tokens
    tokens = await auth_service.refresh_access_token(refresh_token_data.refresh_token)
    if not tokens:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token, new_refresh_token = tokens
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer"
    )


@router.post("/logout", response_model=Dict[str, str])
async def logout_user(
    current_user: UserDocument = Depends(get_current_active_user)
) -> Dict[str, str]:
    """
    Logout user (client should discard tokens)
    """
    # In a more sophisticated implementation, you might want to:
    # 1. Add tokens to a blacklist
    # 2. Store active sessions in Redis
    # 3. Implement token revocation
    
    # For now, we just return success - client should discard tokens
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: UserDocument = Depends(get_current_active_user)
) -> UserResponse:
    """
    Get current user information
    """
    return UserResponse(
        uid=current_user.uid,
        email=current_user.email,
        name=current_user.name,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at
    )