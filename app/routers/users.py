"""
User management router for profile operations
"""
from typing import Dict
from fastapi import APIRouter, Depends, HTTPException, status

from app.models.user import UserResponse, UserUpdate, UserDocument
from app.models.common import ErrorResponse
from app.database.repositories import UserRepository
from app.middleware.auth import get_current_active_user
from app.utils.scope import require_scope
from app.models.user import APIScope

router = APIRouter(prefix="/users", tags=["users"])


def get_user_repository() -> UserRepository:
    """Dependency to get UserRepository instance"""
    return UserRepository()


@router.get("/profile", response_model=UserResponse,
            responses={401: {"model": ErrorResponse, "description": "Not authenticated"}},
            summary="Get user profile",
            operation_id="getUserProfile")
async def get_user_profile(
    current_user: UserDocument = Depends(get_current_active_user)
) -> UserResponse:
    """
    Get current user profile information
    """
    return UserResponse(
        uid=current_user.uid,
        email=current_user.email,
        name=current_user.name,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at
    )


@router.put("/profile", response_model=UserResponse,
            responses={
                400: {"model": ErrorResponse, "description": "Invalid update data or email conflict"},
                401: {"model": ErrorResponse, "description": "Not authenticated"},
            },
            summary="Update user profile",
            operation_id="updateUserProfile")
async def update_user_profile(
    user_update: UserUpdate,
    current_user: UserDocument = Depends(get_current_active_user),
    user_repo: UserRepository = Depends(get_user_repository),
    _: None = Depends(require_scope(APIScope.WRITE))
) -> UserResponse:
    """
    Update current user profile information
    """
    # Check if email is being updated and if it already exists
    if user_update.email and user_update.email != current_user.email:
        existing_user = await user_repo.get_user_by_email(user_update.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists"
            )
    
    # Update user profile
    updated_user = await user_repo.update_user(current_user.uid, user_update)
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update user profile"
        )
    
    return UserResponse(
        uid=updated_user.uid,
        email=updated_user.email,
        name=updated_user.name,
        created_at=updated_user.created_at,
        updated_at=updated_user.updated_at
    )


@router.delete("/profile", response_model=Dict[str, str],
               responses={
                   400: {"model": ErrorResponse, "description": "Failed to delete"},
                   401: {"model": ErrorResponse, "description": "Not authenticated"},
               },
               summary="Delete user profile",
               operation_id="deleteUserProfile")
async def delete_user_profile(
    current_user: UserDocument = Depends(get_current_active_user),
    user_repo: UserRepository = Depends(get_user_repository),
    _: None = Depends(require_scope(APIScope.DELETE))
) -> Dict[str, str]:
    """
    Delete current user profile and all associated data
    """
    # Delete user
    success = await user_repo.delete_user(current_user.uid)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to delete user profile"
        )
    
    return {"message": "User profile deleted successfully"}