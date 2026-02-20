"""
Authentication router for user registration, login, and token management
"""
from typing import Dict
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.models.user import (
    UserCreate, UserLogin, UserResponse, UserDocument,
    AuthResponse, TokenResponse, RefreshTokenRequest,
    APIKeyCreate, APIKeyResponse, APIKeyListResponse,
    APIKeyDocument, APIScope
)
from app.models.common import ErrorResponse
from app.services.auth_service import AuthService
from app.database.repositories import UserRepository, DashboardRepository, ApiKeyRepository
from app.middleware.auth import get_current_active_user, verify_refresh_token, blacklist_token
from app.core.security import generate_api_key, hash_api_key
from datetime import datetime, timezone, timedelta

router = APIRouter(prefix="/auth", tags=["authentication"])
security = HTTPBearer(auto_error=False)


def get_user_repository() -> UserRepository:
    """Dependency to get UserRepository instance"""
    return UserRepository()


def get_dashboard_repository() -> DashboardRepository:
    """Dependency to get DashboardRepository instance"""
    return DashboardRepository()


def get_api_key_repository() -> ApiKeyRepository:
    """Dependency to get ApiKeyRepository instance"""
    return ApiKeyRepository()


def get_auth_service(
    user_repo: UserRepository = Depends(get_user_repository),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository)
) -> AuthService:
    """Dependency to get AuthService instance"""
    return AuthService(user_repo, dashboard_repo)


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED,
             responses={400: {"model": ErrorResponse, "description": "User already exists or invalid data"}},
             summary="Register new user",
             operation_id="registerUser")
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


@router.post("/login", response_model=AuthResponse,
             responses={401: {"model": ErrorResponse, "description": "Invalid credentials"}},
             summary="Login user",
             operation_id="loginUser")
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


@router.post("/refresh", response_model=TokenResponse,
             responses={401: {"model": ErrorResponse, "description": "Invalid or expired refresh token"}},
             summary="Refresh access token",
             operation_id="refreshToken")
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


@router.post("/logout", response_model=Dict[str, str],
             responses={401: {"model": ErrorResponse, "description": "Not authenticated"}},
             summary="Logout user",
             operation_id="logoutUser")
async def logout_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    current_user: UserDocument = Depends(get_current_active_user)
) -> Dict[str, str]:
    """
    Logout user and invalidate the current access token
    """
    # Blacklist the current access token so it can't be reused
    if credentials and credentials.credentials:
        blacklist_token(credentials.credentials)
    
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=UserResponse,
            responses={401: {"model": ErrorResponse, "description": "Not authenticated"}},
            summary="Get current user",
            operation_id="getCurrentUser")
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


# ==================== API Key Management Endpoints ====================


@router.post("/api-keys", response_model=APIKeyResponse, status_code=status.HTTP_201_CREATED,
             responses={401: {"model": ErrorResponse, "description": "Not authenticated"}},
             summary="Create API key",
             operation_id="createApiKey")
async def create_api_key(
    api_key_data: APIKeyCreate,
    current_user: UserDocument = Depends(get_current_active_user),
    api_key_repo: ApiKeyRepository = Depends(get_api_key_repository)
) -> APIKeyResponse:
    """
    Create a new API key for the authenticated user.
    
    The raw API key will only be shown once upon creation. Make sure to copy it
    and store it securely, as you won't be able to retrieve it again.
    """
    # Generate a new API key
    raw_key, prefix = generate_api_key()
    
    # Hash the key for storage
    key_hash = hash_api_key(raw_key)
    
    # Calculate expiration date if provided
    expires_at = None
    if api_key_data.expires_in_days:
        expires_at = datetime.now(timezone.utc) + timedelta(days=api_key_data.expires_in_days)
    
    # Create API key document
    api_key_doc = APIKeyDocument(
        key_hash=key_hash,
        user_uid=current_user.uid,
        name=api_key_data.name,
        prefix=prefix,
        scope=api_key_data.scope,
        expires_at=expires_at,
        is_active=True,
        created_at=datetime.now(timezone.utc)
    )
    
    # Save to database
    created_key = await api_key_repo.create_api_key(api_key_doc)
    if not created_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create API key"
        )
    
    return APIKeyResponse(
        id=str(created_key.id),
        name=created_key.name,
        prefix=created_key.prefix,
        scope=created_key.scope,
        last_used_at=created_key.last_used_at,
        expires_at=created_key.expires_at,
        is_active=created_key.is_active,
        created_at=created_key.created_at,
        raw_key=raw_key  # Only returned on creation!
    )


@router.get("/api-keys", response_model=APIKeyListResponse,
            responses={401: {"model": ErrorResponse, "description": "Not authenticated"}},
            summary="List API keys",
            operation_id="listApiKeys")
async def list_api_keys(
    current_user: UserDocument = Depends(get_current_active_user),
    api_key_repo: ApiKeyRepository = Depends(get_api_key_repository)
) -> APIKeyListResponse:
    """
    List all API keys for the authenticated user.
    
    Note: The raw API key is never stored, so it cannot be retrieved after creation.
    Only the prefix (first 8 characters) is shown for identification.
    """
    api_keys = await api_key_repo.get_api_keys_by_user(current_user.uid)
    
    # Convert to response format (without raw_key)
    api_key_responses = [
        APIKeyResponse(
            id=str(key.id),
            name=key.name,
            prefix=key.prefix,
            scope=key.scope,
            last_used_at=key.last_used_at,
            expires_at=key.expires_at,
            is_active=key.is_active,
            created_at=key.created_at,
            raw_key=None
        )
        for key in api_keys
    ]
    
    return APIKeyListResponse(
        api_keys=api_key_responses,
        total=len(api_key_responses)
    )


@router.delete("/api-keys/{api_key_id}", status_code=status.HTTP_204_NO_CONTENT,
              responses={
                  401: {"model": ErrorResponse, "description": "Not authenticated"},
                  404: {"model": ErrorResponse, "description": "API key not found"}
              },
              summary="Revoke API key",
              operation_id="revokeApiKey")
async def revoke_api_key(
    api_key_id: str,
    current_user: UserDocument = Depends(get_current_active_user),
    api_key_repo: ApiKeyRepository = Depends(get_api_key_repository)
) -> None:
    """
    Revoke (delete) an API key for the authenticated user.
    
    This action cannot be undone. The API key will immediately become invalid.
    """
    # Check if the API key exists and belongs to the user
    api_key = await api_key_repo.get_api_key_by_id(api_key_id, current_user.uid)
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    
    # Deactivate the API key
    success = await api_key_repo.deactivate_api_key(api_key_id, current_user.uid)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to revoke API key"
        )