"""
Authentication service for user registration, login, and token management
"""
import uuid
from typing import Optional, Tuple
from datetime import datetime, timedelta

from app.core.security import (
    verify_password, 
    get_password_hash, 
    create_access_token, 
    create_refresh_token
)
from app.database.repositories import UserRepository, DashboardRepository
from app.models.user import UserCreate, UserDocument, UserLogin
from app.models.dashboard import DashboardCreate


class AuthService:
    """Service for handling authentication operations"""
    
    def __init__(self, user_repo: UserRepository, dashboard_repo: Optional[DashboardRepository] = None):
        self.user_repo = user_repo
        self.dashboard_repo = dashboard_repo or DashboardRepository()
    
    async def register_user(self, user_data: UserCreate) -> Optional[UserDocument]:
        """
        Register a new user and create default dashboard
        """
        # Check if user already exists
        existing_user = await self.user_repo.get_user_by_email(user_data.email)
        if existing_user:
            return None
        
        # Generate unique user ID
        uid = f"user_{uuid.uuid4().hex[:12]}"
        
        # Hash password
        hashed_password = get_password_hash(user_data.password)
        
        # Create user
        user = await self.user_repo.create_user(user_data, hashed_password, uid)
        if not user:
            return None
        
        # Create default dashboard for new user
        try:
            default_dashboard_data = DashboardCreate(name="My Dashboard")
            await self.dashboard_repo.create_dashboard(default_dashboard_data, user.uid, is_default=True)
        except Exception as e:
            # Log error but don't fail user registration
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to create default dashboard for user {user.uid}: {e}")
        
        return user
    
    async def authenticate_user(self, login_data: UserLogin) -> Optional[UserDocument]:
        """
        Authenticate user with email and password
        """
        # Get user by email
        user = await self.user_repo.get_user_by_email(login_data.email)
        if not user:
            return None
        
        # Verify password
        if not verify_password(login_data.password, user.hashed_password):
            return None
        
        return user
    
    def create_tokens(self, user: UserDocument) -> Tuple[str, str]:
        """
        Create access and refresh tokens for user
        """
        token_data = {
            "sub": user.uid,
            "email": user.email,
            "name": user.name
        }
        
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)
        
        return access_token, refresh_token
    
    async def refresh_access_token(self, refresh_token: str) -> Optional[Tuple[str, str]]:
        """
        Create new access token using refresh token
        """
        from app.middleware.auth import verify_refresh_token
        
        # Verify refresh token
        user_uid = verify_refresh_token(refresh_token)
        if not user_uid:
            return None
        
        # Get user
        user = await self.user_repo.get_user_by_uid(user_uid)
        if not user:
            return None
        
        # Create new tokens
        return self.create_tokens(user)