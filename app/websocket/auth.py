"""
WebSocket authentication utilities
"""
import logging
from typing import Optional, List
from fastapi import WebSocket, WebSocketException, status
from app.core.security import verify_token
from app.database.repositories import UserRepository, DashboardRepository
from app.models.user import UserDocument

logger = logging.getLogger(__name__)


async def authenticate_websocket(websocket: WebSocket) -> Optional[UserDocument]:
    """
    Authenticate WebSocket connection using token from query parameters or headers
    
    Args:
        websocket: WebSocket connection
        
    Returns:
        UserDocument if authentication successful, None otherwise
    """
    token = None
    
    # Try to get token from query parameters first
    token = websocket.query_params.get("token")
    
    # If not in query params, try headers
    if not token:
        auth_header = websocket.headers.get("authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
    
    if not token:
        logger.warning("WebSocket authentication failed: No token provided")
        return None
    
    # Verify token
    payload = verify_token(token)
    if payload is None:
        logger.warning("WebSocket authentication failed: Invalid token")
        return None
    
    # Check token type
    token_type = payload.get("type")
    if token_type != "access":
        logger.warning("WebSocket authentication failed: Invalid token type")
        return None
    
    # Get user ID from token
    user_uid = payload.get("sub")
    if user_uid is None:
        logger.warning("WebSocket authentication failed: No user ID in token")
        return None
    
    # Get user from database
    user_repo = UserRepository()
    user = await user_repo.get_user_by_uid(user_uid)
    if user is None:
        logger.warning(f"WebSocket authentication failed: User not found: {user_uid}")
        return None
    
    logger.info(f"WebSocket authentication successful for user: {user_uid}")
    return user


async def get_user_dashboard_ids(user: UserDocument) -> List[str]:
    """
    Get list of dashboard IDs that the user has access to
    
    Args:
        user: Authenticated user
        
    Returns:
        List of dashboard IDs
    """
    dashboard_repo = DashboardRepository()
    dashboards = await dashboard_repo.get_user_dashboards(user.uid, user.email)
    return [str(dashboard.id) for dashboard in dashboards]


async def authorize_websocket_connection(websocket: WebSocket) -> tuple[Optional[UserDocument], List[str]]:
    """
    Authenticate and authorize WebSocket connection
    
    Args:
        websocket: WebSocket connection
        
    Returns:
        Tuple of (user, dashboard_ids) if successful, (None, []) otherwise
        
    Raises:
        WebSocketException: If authentication fails
    """
    try:
        # Authenticate user
        user = await authenticate_websocket(websocket)
        if user is None:
            raise WebSocketException(
                code=status.WS_1008_POLICY_VIOLATION,
                reason="Authentication failed"
            )
        
        # Get user's dashboard IDs
        dashboard_ids = await get_user_dashboard_ids(user)
        
        return user, dashboard_ids
    
    except WebSocketException:
        raise
    except Exception as e:
        logger.error(f"WebSocket authorization error: {e}")
        raise WebSocketException(
            code=status.WS_1011_INTERNAL_ERROR,
            reason="Internal server error during authentication"
        )