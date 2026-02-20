"""
Category management API endpoints
"""
import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status

from app.models import (
    CategoryDocument, CategoryCreate, CategoryResponse, CategoryUpdate,
    ErrorResponse, SuccessResponse
)
from app.database.repositories import CategoryRepository, DashboardRepository
from app.database.connection import get_default_categories
from app.middleware.auth import get_current_active_user
from app.models.user import UserDocument
from app.services.websocket_service import websocket_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/categories", tags=["categories"])

# Repository instances
category_repo = CategoryRepository()
dashboard_repo = DashboardRepository()


@router.get(
    "/categories/defaults",
    response_model=List[dict],
    summary="Get default categories",
    description="Get the list of default categories available for selection (not necessarily in database)",
    operation_id="getDefaultCategories"
)
async def get_default_categories_list():
    """Get default categories for frontend display"""
    return get_default_categories()


@router.get(
    "/dashboards/{dashboard_id}/categories",
    response_model=List[CategoryResponse],
    summary="Get custom categories for dashboard",
    description="Retrieve all custom categories that exist in database for a specific dashboard",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "No access to dashboard"},
    },
    operation_id="getDashboardCategories"
)
async def get_dashboard_categories(
    dashboard_id: str,
    current_user: UserDocument = Depends(get_current_active_user)
):
    """Get all custom categories that exist in database for a dashboard"""
    try:
        # Verify user has access to the dashboard
        if not await dashboard_repo.can_user_access_dashboard(dashboard_id, current_user.uid, current_user.email):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have access to this dashboard"
            )
        
        # Get custom categories for the dashboard
        categories = await category_repo.get_dashboard_categories(dashboard_id)
        
        # Convert to response models
        return [
            CategoryResponse(
                id=str(category.id),
                name=category.name,
                color=category.color,
                user_id=category.user_id,
                dashboard_id=category.dashboard_id,
                created_at=category.created_at,
                updated_at=category.updated_at
            )
            for category in categories
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting categories for dashboard {dashboard_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve categories"
        )


@router.post(
    "/dashboards/{dashboard_id}/categories",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create custom category",
    description="Create a new custom category for a dashboard",
    responses={
        400: {"model": ErrorResponse, "description": "Name conflict or creation failed"},
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "No access to dashboard"},
    },
    operation_id="createCategory"
)
async def create_category(
    dashboard_id: str,
    category_data: CategoryCreate,
    current_user: UserDocument = Depends(get_current_active_user)
):
    """Create a new custom category"""
    try:
        # Verify user has access to the dashboard
        if not await dashboard_repo.can_user_access_dashboard(dashboard_id, current_user.uid, current_user.email):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have access to this dashboard"
            )
        
        # Check if category name conflicts with default categories
        default_category_names = {cat["name"].lower() for cat in get_default_categories()}
        
        if category_data.name.lower() in default_category_names:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Category name '{category_data.name}' conflicts with a default category"
            )
        
        # Check if custom category with same name already exists
        existing_categories = await category_repo.get_dashboard_categories(dashboard_id)
        existing_names = {cat.name.lower() for cat in existing_categories}
        if category_data.name.lower() in existing_names:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Custom category with name '{category_data.name}' already exists"
            )
        
        # Create the category
        category = await category_repo.create_category(
            category_data, current_user.uid, dashboard_id
        )
        
        if not category:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to create category"
            )
        
        category_response = CategoryResponse(
            id=str(category.id),
            name=category.name,
            color=category.color,
            user_id=category.user_id,
            dashboard_id=category.dashboard_id,
            created_at=category.created_at,
            updated_at=category.updated_at
        )
        
        # Broadcast category created event
        await websocket_service.broadcast_category_created(
            category_response.model_dump(), current_user.uid, dashboard_id
        )
        
        return category_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating category: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create category"
        )


@router.get(
    "/categories/{category_id}",
    response_model=CategoryResponse,
    summary="Get category by ID",
    description="Retrieve a specific category by its ID",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "No access to category"},
        404: {"model": ErrorResponse, "description": "Category not found"},
    },
    operation_id="getCategory"
)
async def get_category(
    category_id: str,
    current_user: UserDocument = Depends(get_current_active_user)
):
    """Get a specific category by ID"""
    try:
        category = await category_repo.get_category_by_id(category_id)
        
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found"
            )
        
        # Verify user has access to the dashboard
        if not await dashboard_repo.can_user_access_dashboard(category.dashboard_id, current_user.uid, current_user.email):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have access to this category"
            )
        
        return CategoryResponse(
            id=str(category.id),
            name=category.name,
            color=category.color,
            user_id=category.user_id,
            dashboard_id=category.dashboard_id,
            created_at=category.created_at,
            updated_at=category.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting category {category_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve category"
        )


@router.put(
    "/categories/{category_id}",
    response_model=CategoryResponse,
    summary="Update custom category",
    description="Update a custom category (built-in categories cannot be updated)",
    responses={
        400: {"model": ErrorResponse, "description": "Name conflict or update failed"},
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "No access or not category owner"},
        404: {"model": ErrorResponse, "description": "Category not found"},
    },
    operation_id="updateCategory"
)
async def update_category(
    category_id: str,
    category_update: CategoryUpdate,
    current_user: UserDocument = Depends(get_current_active_user)
):
    """Update a custom category"""
    try:
        # Get the category first
        category = await category_repo.get_category_by_id(category_id)
        
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found"
            )
        
        # Verify user has access to the dashboard
        if not await dashboard_repo.can_user_access_dashboard(category.dashboard_id, current_user.uid, current_user.email):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have access to this category"
            )
        
        # Check if user owns this custom category
        if category.user_id != current_user.uid:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only update categories you created"
            )
        
        # If updating name, check for conflicts
        if category_update.name and category_update.name.lower() != category.name.lower():
            existing_categories = await category_repo.get_dashboard_categories(category.dashboard_id)
            existing_names = {cat.name.lower() for cat in existing_categories if str(cat.id) != category_id}
            
            if category_update.name.lower() in existing_names:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Category name '{category_update.name}' already exists in this dashboard"
                )
        
        # Update the category
        updated_category = await category_repo.update_category(category_id, category_update)
        
        if not updated_category:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update category"
            )
        
        category_response = CategoryResponse(
            id=str(updated_category.id),
            name=updated_category.name,
            color=updated_category.color,
            user_id=updated_category.user_id,
            dashboard_id=updated_category.dashboard_id,
            created_at=updated_category.created_at,
            updated_at=updated_category.updated_at
        )
        
        # Broadcast category updated event
        await websocket_service.broadcast_category_updated(
            category_response.model_dump(), current_user.uid, category.dashboard_id
        )
        
        return category_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating category {category_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update category"
        )


@router.delete(
    "/categories/{category_id}",
    response_model=SuccessResponse,
    summary="Delete custom category",
    description="Delete a custom category (built-in categories cannot be deleted)",
    responses={
        400: {"model": ErrorResponse, "description": "Deletion failed"},
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "No access or not category owner"},
        404: {"model": ErrorResponse, "description": "Category not found"},
    },
    operation_id="deleteCategory"
)
async def delete_category(
    category_id: str,
    current_user: UserDocument = Depends(get_current_active_user)
):
    """Delete a custom category"""
    try:
        # Get the category first
        category = await category_repo.get_category_by_id(category_id)
        
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found"
            )
        
        # Verify user has access to the dashboard
        if not await dashboard_repo.can_user_access_dashboard(category.dashboard_id, current_user.uid, current_user.email):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have access to this category"
            )
        
        # Check if user owns this custom category
        if category.user_id != current_user.uid:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only delete categories you created"
            )
        
        # Store dashboard_id for broadcasting before deletion
        dashboard_id = category.dashboard_id
        
        # Delete the category
        success = await category_repo.delete_category(category_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to delete category"
            )
        
        # Broadcast category deleted event
        await websocket_service.broadcast_category_deleted(
            category_id, dashboard_id, current_user.uid
        )
        
        return SuccessResponse(
            message="Category deleted successfully",
            data={"category_id": category_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting category {category_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete category"
        )