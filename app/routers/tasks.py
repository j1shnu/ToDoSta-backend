"""
Task management router for CRUD operations
"""
from typing import List, Dict, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from bson import ObjectId
from bson.errors import InvalidId

from app.models.task import TaskResponse, TaskCreate, TaskUpdate, TaskDocument
from app.models.user import UserDocument, APIScope
from app.models.common import ErrorResponse
from app.database.repositories import TaskRepository, DashboardRepository
from app.database.connection import get_default_categories
from app.middleware.auth import get_current_active_user
from app.services.websocket_service import websocket_service
from app.utils.scope import require_tasks_scope

router = APIRouter(prefix="/tasks", tags=["tasks"])


def get_task_repository() -> TaskRepository:
    """Dependency to get TaskRepository instance"""
    return TaskRepository()


def get_dashboard_repository() -> DashboardRepository:
    """Dependency to get DashboardRepository instance"""
    return DashboardRepository()


async def get_task_with_authorization_check(
    task_id: str,
    current_user: UserDocument,
    task_repo: TaskRepository,
    dashboard_repo: DashboardRepository
) -> TaskDocument:
    """
    Get task and verify user authorization (owner or shared dashboard access)
    """
    # Validate ObjectId format
    try:
        ObjectId(task_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid task ID format"
        )
    
    # Get task
    task = await task_repo.get_task_by_id(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check authorization - user must own the task OR have access to the dashboard
    if task.user_id == current_user.uid:
        # User owns the task
        return task
    
    # Check if user has access to the dashboard containing this task
    can_access = await dashboard_repo.can_user_access_dashboard(
        task.dashboard_id, current_user.uid, current_user.email
    )
    if not can_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to access this task"
        )
    
    return task


async def verify_dashboard_access(
    dashboard_id: str,
    current_user: UserDocument,
    dashboard_repo: DashboardRepository
) -> None:
    """
    Verify user has access to the dashboard
    """
    # Validate ObjectId format
    try:
        ObjectId(dashboard_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid dashboard ID format"
        )
    
    # Check if user can access the dashboard
    can_access = await dashboard_repo.can_user_access_dashboard(dashboard_id, current_user.uid, current_user.email)
    if not can_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to access this dashboard"
        )


@router.get("/dashboards/{dashboard_id}/tasks", response_model=List[TaskResponse],
            responses={
                400: {"model": ErrorResponse, "description": "Invalid dashboard ID or priority filter"},
                401: {"model": ErrorResponse, "description": "Not authenticated"},
                403: {"model": ErrorResponse, "description": "No access to dashboard"},
                404: {"model": ErrorResponse, "description": "Dashboard not found"},
            },
            summary="List dashboard tasks",
            operation_id="listDashboardTasks")
async def get_dashboard_tasks(
    dashboard_id: str,
    completed: Optional[bool] = Query(None, description="Filter by completion status"),
    category: Optional[str] = Query(None, description="Filter by category"),
    priority: Optional[str] = Query(None, description="Filter by priority (Low, Medium, High)"),
    sort_by: str = Query("created_at", description="Sort field (created_at, due_date, priority, title)"),
    sort_order: str = Query("desc", description="Sort order (asc, desc)"),
    skip: int = Query(0, ge=0, description="Number of tasks to skip for pagination"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of tasks to return"),
    current_user: UserDocument = Depends(get_current_active_user),
    task_repo: TaskRepository = Depends(get_task_repository),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository)
) -> List[TaskResponse]:
    """
    Get tasks for a specific dashboard with filtering, sorting, and pagination.
    
    Behavior:
    - If dashboard is shared with the requesting user: returns ALL tasks in the dashboard (for collaboration)
    - If requesting user is the creator and dashboard has shared users: returns ALL tasks (for collaboration)
    - Otherwise: returns only the requesting user's own tasks
    """
    # Verify dashboard access
    await verify_dashboard_access(dashboard_id, current_user, dashboard_repo)
    
    # Validate priority filter
    if priority and priority not in ["Low", "Medium", "High"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Priority must be one of: Low, Medium, High"
        )
    
    # Check if dashboard is shared with other users
    dashboard = await dashboard_repo.get_dashboard_by_id(dashboard_id)
    if not dashboard:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dashboard not found"
        )
    
    # Check if dashboard is shared with the requesting user
    is_creator = dashboard.created_by == current_user.uid
    is_shared_user = current_user.email in dashboard.shared_users if dashboard.shared_users else False
    
    # If dashboard is shared with the requesting user (or they're the creator), get ALL tasks for collaboration
    # If dashboard is not shared with the user, get only their own tasks
    if is_shared_user or (is_creator and dashboard.shared_users and len(dashboard.shared_users) > 0):
        # Dashboard is shared with this user - get ALL tasks for collaboration
        tasks = await task_repo.get_all_dashboard_tasks(
            dashboard_id=dashboard_id,
            completed=completed,
            category=category,
            priority=priority,
            sort_by=sort_by,
            sort_order=sort_order,
            skip=skip,
            limit=limit
        )
    else:
        # Dashboard is not shared with this user - get only user's own tasks
        tasks = await task_repo.get_dashboard_tasks(
            dashboard_id=dashboard_id,
            user_id=current_user.uid,
            completed=completed,
            category=category,
            priority=priority,
            sort_by=sort_by,
            sort_order=sort_order,
            skip=skip,
            limit=limit
        )
    
    # Convert to response models
    task_responses = [
        TaskResponse(
            id=str(task.id),
            title=task.title,
            description=task.description,
            priority=task.priority,
            category=task.category,
            due_date=task.due_date,
            has_checklist=task.has_checklist,
            checklist_items=task.checklist_items,
            user_id=task.user_id,
            dashboard_id=task.dashboard_id,
            completed=task.completed,
            created_at=task.created_at,
            updated_at=task.updated_at
        )
        for task in tasks
    ]
    
    # Apply custom sorting for priority (since MongoDB doesn't handle priority ordering)
    if sort_by == "priority":
        priority_order = {"High": 3, "Medium": 2, "Low": 1}
        task_responses.sort(
            key=lambda x: priority_order.get(x.priority, 0),
            reverse=(sort_order == "desc")
        )
    
    return task_responses


@router.post("/dashboards/{dashboard_id}/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED,
             responses={
                 400: {"model": ErrorResponse, "description": "Invalid data or creation failed"},
                 401: {"model": ErrorResponse, "description": "Not authenticated"},
                 403: {"model": ErrorResponse, "description": "No access to dashboard"},
             },
             summary="Create task",
             operation_id="createTask")
async def create_task(
    dashboard_id: str,
    task_data: TaskCreate,
    current_user: UserDocument = Depends(get_current_active_user),
    task_repo: TaskRepository = Depends(get_task_repository),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository),
    _: None = Depends(require_tasks_scope(APIScope.WRITE))
) -> TaskResponse:
    """
    Create a new task in the specified dashboard
    """
    # Verify dashboard access
    await verify_dashboard_access(dashboard_id, current_user, dashboard_repo)
    
    # Note: Default categories are no longer created in the database
    # They are handled purely on the frontend via the /api/categories/defaults endpoint
    
    # Create task
    task = await task_repo.create_task(task_data, current_user.uid, dashboard_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create task"
        )
    
    task_response = TaskResponse(
        id=str(task.id),
        title=task.title,
        description=task.description,
        priority=task.priority,
        category=task.category,
        due_date=task.due_date,
        has_checklist=task.has_checklist,
        checklist_items=task.checklist_items,
        user_id=task.user_id,
        dashboard_id=task.dashboard_id,
        completed=task.completed,
        created_at=task.created_at,
        updated_at=task.updated_at
    )
    
    # Broadcast task created event
    await websocket_service.broadcast_task_created(task_response, current_user.uid)
    

    return task_response



@router.get("/search", response_model=List[TaskResponse],
            responses={401: {"model": ErrorResponse, "description": "Not authenticated"}},
            summary="Search tasks",
            operation_id="searchTasks")
async def search_tasks(
    q: str = Query(..., min_length=1, description="Search query"),
    skip: int = Query(0, ge=0, description="Number of tasks to skip for pagination"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of tasks to return"),
    current_user: UserDocument = Depends(get_current_active_user),
    task_repo: TaskRepository = Depends(get_task_repository)
) -> List[TaskResponse]:
    """
    Search tasks by title and description
    """
    tasks = await task_repo.search_tasks(current_user.uid, q, skip, limit)
    
    return [
        TaskResponse(
            id=str(task.id),
            title=task.title,
            description=task.description,
            priority=task.priority,
            category=task.category,
            due_date=task.due_date,
            has_checklist=task.has_checklist,
            checklist_items=task.checklist_items,
            user_id=task.user_id,
            dashboard_id=task.dashboard_id,
            completed=task.completed,
            created_at=task.created_at,
            updated_at=task.updated_at
        )
        for task in tasks
    ]

@router.get("/{task_id}", response_model=TaskResponse,
            responses={
                400: {"model": ErrorResponse, "description": "Invalid task ID format"},
                401: {"model": ErrorResponse, "description": "Not authenticated"},
                403: {"model": ErrorResponse, "description": "No access to task"},
                404: {"model": ErrorResponse, "description": "Task not found"},
            },
            summary="Get task",
            operation_id="getTask")
async def get_task(
    task_id: str,
    current_user: UserDocument = Depends(get_current_active_user),
    task_repo: TaskRepository = Depends(get_task_repository),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository)
) -> TaskResponse:
    """
    Get a specific task by ID (if user owns the task or has access to the dashboard)
    """
    task = await get_task_with_authorization_check(task_id, current_user, task_repo, dashboard_repo)
    
    return TaskResponse(
        id=str(task.id),
        title=task.title,
        description=task.description,
        priority=task.priority,
        category=task.category,
        due_date=task.due_date,
        has_checklist=task.has_checklist,
        checklist_items=task.checklist_items,
        user_id=task.user_id,
        dashboard_id=task.dashboard_id,
        completed=task.completed,
        created_at=task.created_at,
        updated_at=task.updated_at
    )


@router.put("/{task_id}", response_model=TaskResponse,
            responses={
                400: {"model": ErrorResponse, "description": "Invalid data or update failed"},
                401: {"model": ErrorResponse, "description": "Not authenticated"},
                403: {"model": ErrorResponse, "description": "No access to task"},
                404: {"model": ErrorResponse, "description": "Task not found"},
            },
            summary="Update task",
            operation_id="updateTask")
async def update_task(
    task_id: str,
    task_update: TaskUpdate,
    current_user: UserDocument = Depends(get_current_active_user),
    task_repo: TaskRepository = Depends(get_task_repository),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository),
    _: None = Depends(require_tasks_scope(APIScope.WRITE))
) -> TaskResponse:
    """
    Update a task (if user owns the task or has access to the dashboard)
    """
    # Verify authorization first
    task = await get_task_with_authorization_check(task_id, current_user, task_repo, dashboard_repo)
    
    # Note: Default categories are no longer created in the database
    # They are handled purely on the frontend via the /api/categories/defaults endpoint
    
    # Update task
    updated_task = await task_repo.update_task(task_id, task_update)
    if not updated_task:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update task"
        )
    
    task_response = TaskResponse(
        id=str(updated_task.id),
        title=updated_task.title,
        description=updated_task.description,
        priority=updated_task.priority,
        category=updated_task.category,
        due_date=updated_task.due_date,
        has_checklist=updated_task.has_checklist,
        checklist_items=updated_task.checklist_items,
        user_id=updated_task.user_id,
        dashboard_id=updated_task.dashboard_id,
        completed=updated_task.completed,
        created_at=updated_task.created_at,
        updated_at=updated_task.updated_at
    )
    
    # Broadcast task updated event
    await websocket_service.broadcast_task_updated(task_response, current_user.uid)
    
    return task_response


@router.delete("/{task_id}", response_model=Dict[str, str],
               responses={
                   400: {"model": ErrorResponse, "description": "Deletion failed"},
                   401: {"model": ErrorResponse, "description": "Not authenticated"},
                   403: {"model": ErrorResponse, "description": "No access to task"},
                   404: {"model": ErrorResponse, "description": "Task not found"},
               },
               summary="Delete task",
               operation_id="deleteTask")
async def delete_task(
    task_id: str,
    current_user: UserDocument = Depends(get_current_active_user),
    task_repo: TaskRepository = Depends(get_task_repository),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository),
    _: None = Depends(require_tasks_scope(APIScope.DELETE))
) -> Dict[str, str]:
    """
    Delete a task (if user owns the task or has access to the dashboard)
    """
    # Verify authorization first and get task info for broadcasting
    task = await get_task_with_authorization_check(task_id, current_user, task_repo, dashboard_repo)
    dashboard_id = task.dashboard_id
    
    # Delete task
    success = await task_repo.delete_task(task_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to delete task"
        )
    
    # Broadcast task deleted event
    await websocket_service.broadcast_task_deleted(task_id, dashboard_id, current_user.uid)
    
    return {"message": "Task deleted successfully"}


@router.patch("/{task_id}/complete", response_model=TaskResponse,
              responses={
                  400: {"model": ErrorResponse, "description": "Toggle failed"},
                  401: {"model": ErrorResponse, "description": "Not authenticated"},
                  403: {"model": ErrorResponse, "description": "No access to task"},
                  404: {"model": ErrorResponse, "description": "Task not found"},
              },
              summary="Toggle task completion",
              operation_id="toggleTaskCompletion")
async def toggle_task_completion(
    task_id: str,
    current_user: UserDocument = Depends(get_current_active_user),
    task_repo: TaskRepository = Depends(get_task_repository),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository),
    _: None = Depends(require_tasks_scope(APIScope.WRITE))
) -> TaskResponse:
    """
    Toggle task completion status (if user owns the task or has access to the dashboard)
    """
    # Verify authorization first
    task = await get_task_with_authorization_check(task_id, current_user, task_repo, dashboard_repo)
    
    # Toggle completion status
    task_update = TaskUpdate(completed=not task.completed)
    updated_task = await task_repo.update_task(task_id, task_update)
    if not updated_task:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update task completion status"
        )
    
    task_response = TaskResponse(
        id=str(updated_task.id),
        title=updated_task.title,
        description=updated_task.description,
        priority=updated_task.priority,
        category=updated_task.category,
        due_date=updated_task.due_date,
        has_checklist=updated_task.has_checklist,
        checklist_items=updated_task.checklist_items,
        user_id=updated_task.user_id,
        dashboard_id=updated_task.dashboard_id,
        completed=updated_task.completed,
        created_at=updated_task.created_at,
        updated_at=updated_task.updated_at
    )
    
    # Broadcast task updated event
    await websocket_service.broadcast_task_updated(task_response, current_user.uid)
    
    return task_response


@router.patch("/{task_id}/priority", response_model=TaskResponse,
              responses={
                  400: {"model": ErrorResponse, "description": "Update failed"},
                  401: {"model": ErrorResponse, "description": "Not authenticated"},
                  403: {"model": ErrorResponse, "description": "No access to task"},
                  404: {"model": ErrorResponse, "description": "Task not found"},
              },
              summary="Update task priority",
              operation_id="updateTaskPriority")
async def update_task_priority(
    task_id: str,
    priority: str = Query(..., pattern="^(Low|Medium|High)$", description="New priority level"),
    current_user: UserDocument = Depends(get_current_active_user),
    task_repo: TaskRepository = Depends(get_task_repository),
    dashboard_repo: DashboardRepository = Depends(get_dashboard_repository),
    _: None = Depends(require_tasks_scope(APIScope.WRITE))
) -> TaskResponse:
    """
    Update task priority (if user owns the task or has access to the dashboard)
    """
    # Verify authorization first
    await get_task_with_authorization_check(task_id, current_user, task_repo, dashboard_repo)
    
    # Update priority
    task_update = TaskUpdate(priority=priority)
    updated_task = await task_repo.update_task(task_id, task_update)
    if not updated_task:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update task priority"
        )
    
    task_response = TaskResponse(
        id=str(updated_task.id),
        title=updated_task.title,
        description=updated_task.description,
        priority=updated_task.priority,
        category=updated_task.category,
        due_date=updated_task.due_date,
        has_checklist=updated_task.has_checklist,
        checklist_items=updated_task.checklist_items,
        user_id=updated_task.user_id,
        dashboard_id=updated_task.dashboard_id,
        completed=updated_task.completed,
        created_at=updated_task.created_at,
        updated_at=updated_task.updated_at
    )
    
    # Broadcast task updated event
    await websocket_service.broadcast_task_updated(task_response, current_user.uid)
    


    return task_response

