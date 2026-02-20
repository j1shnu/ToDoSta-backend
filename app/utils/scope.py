"""
API Scope validation utilities for FastAPI dependencies
"""
from typing import Optional, List
from fastapi import HTTPException, Request, status, Depends
from app.models.user import APIScope


def get_api_scope(request: Request) -> Optional[List[APIScope]]:
    """
    Get the API scopes from the request state.
    This is set by the auth middleware when authenticating via API key.
    Returns a list of scopes.
    """
    return getattr(request.state, 'api_scope', None)


def get_auth_method(request: Request) -> Optional[str]:
    """
    Get the authentication method from the request state.
    Returns 'api_key' or 'jwt'.
    """
    return getattr(request.state, 'auth_method', None)


def _has_permission(api_scopes: List[APIScope], required_scope: APIScope) -> bool:
    """
    Check if any of the API key scopes has the required permission.
    
    Permission hierarchy:
    - DELETE: Can do everything (read, write, delete)
    - WRITE: Can read and write (but not delete)
    - READ: Can only read
    - TASKS_ONLY: Can do everything for tasks only
    - DASHBOARDS_ONLY: Can do everything for dashboards only
    """
    for api_scope in api_scopes:
        # If the required scope is in the API scopes, allow
        if api_scope == required_scope:
            return True
        
        # DELETE scope can do everything
        if api_scope == APIScope.DELETE:
            return True
        
        # WRITE scope can do read and write (not delete)
        if api_scope == APIScope.WRITE:
            if required_scope in [APIScope.READ, APIScope.WRITE]:
                return True
        
        # READ scope can only read
        if api_scope == APIScope.READ:
            if required_scope == APIScope.READ:
                return True
        
        # TASKS_ONLY can do everything but only for tasks
        if api_scope == APIScope.TASKS_ONLY:
            if required_scope in [APIScope.READ, APIScope.WRITE, APIScope.DELETE]:
                return True
        
        # DASHBOARDS_ONLY can do everything but only for dashboards
        if api_scope == APIScope.DASHBOARDS_ONLY:
            if required_scope in [APIScope.READ, APIScope.WRITE, APIScope.DELETE]:
                return True
    
    return False


def require_scope(required_scope: APIScope):
    """
    Dependency factory that creates a scope checker.
    
    Usage:
        @router.post("/tasks")
        async def create_task(
            current_user: UserDocument = Depends(get_current_active_user),
            _: None = Depends(require_scope(APIScope.WRITE))
        ):
            ...
    """
    async def check_scope(request: Request) -> None:
        api_scopes = get_api_scope(request)
        auth_method = get_auth_method(request)
        
        # JWT tokens always have full access
        if auth_method == "jwt":
            return
        
        # No scope means no API key was used (shouldn't happen if auth passed)
        if api_scopes is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Authentication method does not support scope checking"
            )
        
        # Check if any of the API key scopes allows the required operation
        if not _has_permission(api_scopes, required_scope):
            scope_values = [s.value for s in api_scopes]
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"API key scopes {scope_values} do not allow this operation. Required scope: '{required_scope.value}'"
            )
    
    return check_scope


def require_tasks_scope(required_scope: APIScope = APIScope.READ):
    """
    Dependency for task endpoints that checks if the API key has permission.
    
    For TASKS_ONLY scope, allows all operations.
    For other scopes, checks against the required permission.
    """
    async def check_tasks_scope(request: Request) -> None:
        api_scopes = get_api_scope(request)
        auth_method = get_auth_method(request)
        
        # JWT tokens always have full access
        if auth_method == "jwt":
            return
        
        # No scope means no API key was used
        if api_scopes is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Authentication method does not support scope checking"
            )
        
        # TASKS_ONLY scope allows all operations on tasks
        if APIScope.TASKS_ONLY in api_scopes:
            return
        
        # Check if any of the scopes allows the required permission
        if not _has_permission(api_scopes, required_scope):
            scope_values = [s.value for s in api_scopes]
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"API key scopes {scope_values} do not allow this task operation. Required scope: '{required_scope.value}'"
            )
    
    return check_tasks_scope


def require_dashboards_scope(required_scope: APIScope = APIScope.READ):
    """
    Dependency for dashboard endpoints that checks if the API key has permission.
    
    For DASHBOARDS_ONLY scope, allows all operations.
    For other scopes, checks against the required permission.
    """
    async def check_dashboards_scope(request: Request) -> None:
        api_scopes = get_api_scope(request)
        auth_method = get_auth_method(request)
        
        # JWT tokens always have full access
        if auth_method == "jwt":
            return
        
        # No scope means no API key was used
        if api_scopes is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Authentication method does not support scope checking"
            )
        
        # DASHBOARDS_ONLY scope allows all operations on dashboards
        if APIScope.DASHBOARDS_ONLY in api_scopes:
            return
        
        # Check if any of the scopes allows the required permission
        if not _has_permission(api_scopes, required_scope):
            scope_values = [s.value for s in api_scopes]
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"API key scopes {scope_values} do not allow this dashboard operation. Required scope: '{required_scope.value}'"
            )
    
    return check_dashboards_scope
