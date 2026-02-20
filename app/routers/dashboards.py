"""
Dashboard management router for CRUD operations
"""
from typing import List, Dict
from fastapi import APIRouter, Depends, HTTPException, status
from bson import ObjectId
from bson.errors import InvalidId

from app.models.dashboard import DashboardResponse, DashboardCreate, DashboardUpdate, DashboardDocument, ShareDashboardRequest
from app.models.user import UserDocument, APIScope
from app.models.common import ErrorResponse
from app.database.repositories import DashboardRepository
from app.middleware.auth import get_current_active_user
from app.services.websocket_service import websocket_service
from app.utils.scope import require_dashboards_scope

router = APIRouter(prefix="/dashboards", tags=["dashboards"])


def get_dashboard_repository() -> DashboardRepository:
    """Dependency to get DashboardRepository instance"""
    return DashboardRepository()


async def get_dashboard_with_access_check(
    dashboard_id: str,
    current_user: UserDocument,
    dashboard_repo: DashboardRepository
) -> DashboardDocument:
    """
    Get dashboard and verify user access (creator or shared user)
    """
    # Validate ObjectId format
    try:
        ObjectId(dashboard_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid dashboard ID format"
        )
    
    # Get dashboard
    dashboard = await dashboard_repo.get_dashboard_by_id(dashboard_id)
    if not dashboard:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dashboard not found"
        )
    
    # Check access (creator or shared user)
    can_access = await dashboard_repo.can_user_access_dashboard(
        dashboard_id, current_user.uid, current_user.email
    )
    if not can_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to access this dashboard"
        )
    
    return dashboard


async def get_dashboard_with_creator_check(
    dashboard_id: str,
    current_user: UserDocument,
    dashboard_repo: DashboardRepository
) -> DashboardDocument:
    """
    Get dashboard and verify user is the creator
    """
    # Validate ObjectId format
    try:
        ObjectId(dashboard_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid dashboard ID format"
        )
    
    # Get dashboard
    dashboard = await dashboard_repo.get_dashboard_by_id(dashboard_id)
    if not dashboard:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dashboard not found"
        )
    
    # Check if user is creator
    if dashboard.created_by != current_user.uid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the dashboard creator can perform this action"
        )
    
    return dashboard


async def get_dashboard_with_modification_check(
    dashboard_id: str,
    current_user: UserDocument,
    dashboard_repo: DashboardRepository,
    action: str = "modify"
) -> DashboardDocument:
    """
    Get dashboard and verify it can be modified (not a default dashboard)
    """
    dashboard = await get_dashboard_with_creator_check(dashboard_id, current_user, dashboard_repo)
    
    # Check if it's a default dashboard
    if dashboard.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Default dashboard 'My Dashboard' cannot be {action}d"
        )
    
    return dashboard


@router.get("/", response_model=List[DashboardResponse],
            responses={401: {"model": ErrorResponse, "description": "Not authenticated"}},
            summary="List user dashboards",
            operation_id="listDashboards")
async def get_user_dashboards(
    current_user: UserDocument = Depends(get_current_active_user),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository)
) -> List[DashboardResponse]:
    """
    Get all dashboards for the current user (created by them or shared with them)
    """
    dashboards = await dashboard_repo.get_user_dashboards(current_user.uid, current_user.email)
    
    return [
        DashboardResponse(
            id=str(dashboard.id),
            name=dashboard.name,
            owners=dashboard.owners,
            shared_users=dashboard.shared_users,
            created_by=dashboard.created_by,
            is_default=dashboard.is_default,
            created_at=dashboard.created_at,
            updated_at=dashboard.updated_at
        )
        for dashboard in dashboards
    ]


@router.post("/", response_model=DashboardResponse, status_code=status.HTTP_201_CREATED,
             responses={
                 400: {"model": ErrorResponse, "description": "Failed to create dashboard"},
                 401: {"model": ErrorResponse, "description": "Not authenticated"},
             },
             summary="Create dashboard",
             operation_id="createDashboard")
async def create_dashboard(
    dashboard_data: DashboardCreate,
    current_user: UserDocument = Depends(get_current_active_user),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository),
    _: None = Depends(require_dashboards_scope(APIScope.WRITE))
) -> DashboardResponse:
    """
    Create a new dashboard for the current user
    """
    # Create dashboard
    dashboard = await dashboard_repo.create_dashboard(dashboard_data, current_user.uid)
    if not dashboard:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create dashboard"
        )
    
    dashboard_response = DashboardResponse(
        id=str(dashboard.id),
        name=dashboard.name,
        owners=dashboard.owners,
        shared_users=dashboard.shared_users,
        created_by=dashboard.created_by,
        is_default=dashboard.is_default,
        created_at=dashboard.created_at,
        updated_at=dashboard.updated_at
    )
    
    # Broadcast dashboard created event
    await websocket_service.broadcast_dashboard_created(dashboard_response, current_user.uid)
    
    return dashboard_response


@router.get("/{dashboard_id}", response_model=DashboardResponse,
            responses={
                401: {"model": ErrorResponse, "description": "Not authenticated"},
                403: {"model": ErrorResponse, "description": "No access to dashboard"},
                404: {"model": ErrorResponse, "description": "Dashboard not found"},
            },
            summary="Get dashboard",
            operation_id="getDashboard")
async def get_dashboard(
    dashboard_id: str,
    current_user: UserDocument = Depends(get_current_active_user),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository)
) -> DashboardResponse:
    """
    Get a specific dashboard by ID (only if user has access)
    """
    dashboard = await get_dashboard_with_access_check(
        dashboard_id, current_user, dashboard_repo
    )
    
    return DashboardResponse(
        id=str(dashboard.id),
        name=dashboard.name,
        owners=dashboard.owners,
        shared_users=dashboard.shared_users,
        created_by=dashboard.created_by,
        is_default=dashboard.is_default,
        created_at=dashboard.created_at,
        updated_at=dashboard.updated_at
    )


@router.put("/{dashboard_id}", response_model=DashboardResponse,
            responses={
                400: {"model": ErrorResponse, "description": "Cannot modify default dashboard or update failed"},
                401: {"model": ErrorResponse, "description": "Not authenticated"},
                403: {"model": ErrorResponse, "description": "Only the creator can update"},
                404: {"model": ErrorResponse, "description": "Dashboard not found"},
            },
            summary="Update dashboard",
            operation_id="updateDashboard")
async def update_dashboard(
    dashboard_id: str,
    dashboard_update: DashboardUpdate,
    current_user: UserDocument = Depends(get_current_active_user),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository),
    _: None = Depends(require_dashboards_scope(APIScope.WRITE))
) -> DashboardResponse:
    """
    Update a dashboard (only if user is the creator and not a default dashboard)
    """
    # Verify creator access and that it's not a default dashboard
    await get_dashboard_with_modification_check(dashboard_id, current_user, dashboard_repo, "update")
    
    # Update dashboard
    updated_dashboard = await dashboard_repo.update_dashboard(dashboard_id, dashboard_update)
    if not updated_dashboard:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update dashboard"
        )
    
    dashboard_response = DashboardResponse(
        id=str(updated_dashboard.id),
        name=updated_dashboard.name,
        owners=updated_dashboard.owners,
        shared_users=updated_dashboard.shared_users,
        created_by=updated_dashboard.created_by,
        is_default=updated_dashboard.is_default,
        created_at=updated_dashboard.created_at,
        updated_at=updated_dashboard.updated_at
    )
    
    # Broadcast dashboard updated event
    await websocket_service.broadcast_dashboard_updated(dashboard_response, current_user.uid)
    
    return dashboard_response


@router.delete("/{dashboard_id}", response_model=Dict[str, str],
               responses={
                   400: {"model": ErrorResponse, "description": "Cannot delete default dashboard or deletion failed"},
                   401: {"model": ErrorResponse, "description": "Not authenticated"},
                   403: {"model": ErrorResponse, "description": "Only the creator can delete"},
                   404: {"model": ErrorResponse, "description": "Dashboard not found"},
               },
               summary="Delete dashboard",
               operation_id="deleteDashboard")
async def delete_dashboard(
    dashboard_id: str,
    current_user: UserDocument = Depends(get_current_active_user),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository),
    _: None = Depends(require_dashboards_scope(APIScope.DELETE))
) -> Dict[str, str]:
    """
    Delete a dashboard (only if user is the creator and not a default dashboard)
    """
    # Verify creator access and that it's not a default dashboard
    dashboard = await get_dashboard_with_modification_check(dashboard_id, current_user, dashboard_repo, "delete")
    shared_users = dashboard.shared_users.copy()
    
    # Delete dashboard
    success = await dashboard_repo.delete_dashboard(dashboard_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to delete dashboard"
        )
    
    # Broadcast dashboard deleted event
    await websocket_service.broadcast_dashboard_deleted(dashboard_id, current_user.uid, shared_users)
    
    return {"message": "Dashboard deleted successfully"}


@router.post("/{dashboard_id}/share", response_model=DashboardResponse,
             responses={
                 400: {"model": ErrorResponse, "description": "Already shared or sharing failed"},
                 401: {"model": ErrorResponse, "description": "Not authenticated"},
                 403: {"model": ErrorResponse, "description": "Only the creator can share"},
                 404: {"model": ErrorResponse, "description": "Dashboard not found"},
             },
             summary="Share dashboard",
             operation_id="shareDashboard")
async def share_dashboard(
    dashboard_id: str,
    share_request: ShareDashboardRequest,
    current_user: UserDocument = Depends(get_current_active_user),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository),
    _: None = Depends(require_dashboards_scope(APIScope.WRITE))
) -> DashboardResponse:
    """
    Share dashboard with another user by email (only creator can share, not default dashboards)
    """
    # Verify creator access and that it's not a default dashboard
    dashboard = await get_dashboard_with_modification_check(dashboard_id, current_user, dashboard_repo, "share")
    
    # Check if email is already in shared users
    if share_request.email in dashboard.shared_users:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dashboard is already shared with this email address"
        )
    
    # Add email to shared users list
    updated_shared_users = dashboard.shared_users + [share_request.email]
    dashboard_update = DashboardUpdate(shared_users=updated_shared_users)
    
    # Update dashboard
    updated_dashboard = await dashboard_repo.update_dashboard(dashboard_id, dashboard_update)
    if not updated_dashboard:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to share dashboard"
        )
    
    dashboard_response = DashboardResponse(
        id=str(updated_dashboard.id),
        name=updated_dashboard.name,
        owners=updated_dashboard.owners,
        shared_users=updated_dashboard.shared_users,
        created_by=updated_dashboard.created_by,
        is_default=updated_dashboard.is_default,
        created_at=updated_dashboard.created_at,
        updated_at=updated_dashboard.updated_at
    )
    
    # Broadcast dashboard updated event (sharing)
    await websocket_service.broadcast_dashboard_updated(dashboard_response, current_user.uid)
    
    return dashboard_response


@router.delete("/{dashboard_id}/share/{email}", response_model=DashboardResponse,
               responses={
                   400: {"model": ErrorResponse, "description": "Email not in shared list or unshare failed"},
                   401: {"model": ErrorResponse, "description": "Not authenticated"},
                   403: {"model": ErrorResponse, "description": "Only the creator can unshare"},
                   404: {"model": ErrorResponse, "description": "Dashboard not found"},
               },
               summary="Unshare dashboard",
               operation_id="unshareDashboard")
async def unshare_dashboard(
    dashboard_id: str,
    email: str,
    current_user: UserDocument = Depends(get_current_active_user),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository),
    _: None = Depends(require_dashboards_scope(APIScope.WRITE))
) -> DashboardResponse:
    """
    Remove an email from dashboard shared users (only creator can unshare, not default dashboards)
    """
    # Verify creator access and that it's not a default dashboard
    dashboard = await get_dashboard_with_modification_check(dashboard_id, current_user, dashboard_repo, "unshare")
    
    # Check if email is actually in shared users
    if email not in dashboard.shared_users:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is not in the shared users list"
        )
    
    # Remove email from shared users list
    updated_shared_users = [user_email for user_email in dashboard.shared_users if user_email != email]
    dashboard_update = DashboardUpdate(shared_users=updated_shared_users)
    
    # Update dashboard
    updated_dashboard = await dashboard_repo.update_dashboard(dashboard_id, dashboard_update)
    if not updated_dashboard:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to unshare dashboard"
        )
    
    dashboard_response = DashboardResponse(
        id=str(updated_dashboard.id),
        name=updated_dashboard.name,
        owners=updated_dashboard.owners,
        shared_users=updated_dashboard.shared_users,
        created_by=updated_dashboard.created_by,
        is_default=updated_dashboard.is_default,
        created_at=updated_dashboard.created_at,
        updated_at=updated_dashboard.updated_at
    )
    
    # Broadcast dashboard updated event (unsharing)
    await websocket_service.broadcast_dashboard_updated(dashboard_response, current_user.uid)
    
    return dashboard_response


@router.post("/default", response_model=DashboardResponse, status_code=status.HTTP_201_CREATED,
             responses={
                 400: {"model": ErrorResponse, "description": "User already has dashboards or creation failed"},
                 401: {"model": ErrorResponse, "description": "Not authenticated"},
             })
async def create_default_dashboard(
    current_user: UserDocument = Depends(get_current_active_user),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository)
) -> DashboardResponse:
    """
    Create a default dashboard for new users
    """
    # Check if user already has dashboards
    existing_dashboards = await dashboard_repo.get_user_dashboards(current_user.uid, current_user.email)
    if existing_dashboards:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already has dashboards"
        )
    
    # Create default dashboard
    default_dashboard_data = DashboardCreate(name="My Dashboard")
    dashboard = await dashboard_repo.create_dashboard(default_dashboard_data, current_user.uid, is_default=True)
    if not dashboard:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create default dashboard"
        )
    
    dashboard_response = DashboardResponse(
        id=str(dashboard.id),
        name=dashboard.name,
        owners=dashboard.owners,
        shared_users=dashboard.shared_users,
        created_by=dashboard.created_by,
        is_default=dashboard.is_default,
        created_at=dashboard.created_at,
        updated_at=dashboard.updated_at
    )
    
    # Broadcast dashboard created event
    await websocket_service.broadcast_dashboard_created(dashboard_response, current_user.uid)
    
    return dashboard_response