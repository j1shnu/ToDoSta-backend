"""
WebSocket package for real-time updates
"""
from .connection_manager import connection_manager
from .auth import authenticate_websocket, authorize_websocket_connection

__all__ = [
    "connection_manager",
    "authenticate_websocket", 
    "authorize_websocket_connection"
]