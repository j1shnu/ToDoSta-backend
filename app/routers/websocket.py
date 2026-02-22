"""
WebSocket router for real-time updates
"""
import logging
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, WebSocketException
from app.websocket.connection_manager import connection_manager
from app.websocket.auth import authorize_websocket_connection
from app.models.websocket import ConnectionEvent
from app.models.user import UserDocument
from app.middleware.auth import get_current_active_user

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time updates
    
    Authentication can be provided via:
    - Query parameter: /ws?token=your_jwt_token
    - Authorization header: Authorization: Bearer your_jwt_token
    
    Once connected, clients will receive real-time updates for:
    - Task changes (create, update, delete)
    - Dashboard changes (create, update, delete)
    - Category changes (create, update, delete)
    """
    connection_id = None
    user = None
    
    try:
        # Authenticate and authorize connection
        user, dashboard_ids = await authorize_websocket_connection(websocket)
        
        # Connect to connection manager
        connection_id = await connection_manager.connect(websocket, user, dashboard_ids)
        
        logger.info(f"WebSocket client connected: {connection_id} for user {user.uid}")
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Wait for messages from client
                data = await websocket.receive_text()
                
                # Echo back a simple acknowledgment (optional)
                # await websocket.send_text(json.dumps({"type": "ack", "message": "Message received"}))
                
            except WebSocketDisconnect:
                logger.info(f"WebSocket client disconnected normally: {connection_id}")
                break
            except Exception as e:
                logger.error(f"Error handling WebSocket message from {connection_id}: {e}")
                # Send error event to client
                error_event = ConnectionEvent.create_connection_error(
                    f"Error processing message: {str(e)}", 
                    user.uid if user else None
                )
                try:
                    await websocket.send_text(error_event.model_dump_json())
                except Exception:
                    break
    
    except WebSocketException as e:
        logger.warning(f"WebSocket connection rejected: {e.reason}")
        try:
            # Send authentication error before closing
            auth_error_event = ConnectionEvent.create_authentication_error(e.reason)
            await websocket.send_text(auth_error_event.model_dump_json())
            await websocket.close(code=e.code, reason=e.reason)
        except Exception:
            pass
    
    except Exception as e:
        logger.error(f"Unexpected error in WebSocket connection: {e}")
        try:
            error_event = ConnectionEvent.create_connection_error(
                "Internal server error",
                user.uid if user else None
            )
            await websocket.send_text(error_event.model_dump_json())
            await websocket.close(code=1011, reason="Internal server error")
        except Exception:
            pass
    
    finally:
        # Clean up connection
        if connection_id:
            connection_manager.disconnect(connection_id)
            logger.info(f"WebSocket connection cleaned up: {connection_id}")


@router.get("/ws/stats")
async def websocket_stats(
    current_user: UserDocument = Depends(get_current_active_user),
):
    """
    Get WebSocket connection statistics (for debugging/monitoring).
    Requires authentication.
    """
    return {
        "total_connections": connection_manager.get_connection_count(),
        "connected_users": len(connection_manager.get_connected_users()),
        "user_list": connection_manager.get_connected_users()
    }