"""
WebSocket connection manager for handling multiple client connections
"""
import asyncio
import json
import logging
from typing import Dict, List, Set, Optional
from fastapi import WebSocket, WebSocketDisconnect
from app.models.websocket import WebSocketEvent, EventType
from app.models.user import UserDocument

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections and broadcasting"""
    
    def __init__(self):
        # Active connections: {user_id: {connection_id: websocket}}
        self.active_connections: Dict[str, Dict[str, WebSocket]] = {}
        # User dashboard subscriptions: {user_id: set(dashboard_ids)}
        self.user_dashboards: Dict[str, Set[str]] = {}
        # Connection metadata: {connection_id: user_data}
        self.connection_metadata: Dict[str, Dict] = {}
        self._connection_counter = 0
    
    def _generate_connection_id(self) -> str:
        """Generate unique connection ID"""
        self._connection_counter += 1
        return f"conn_{self._connection_counter}"
    
    async def connect(self, websocket: WebSocket, user: UserDocument, dashboard_ids: List[str]) -> str:
        """
        Accept a new WebSocket connection and register it
        
        Args:
            websocket: WebSocket connection
            user: Authenticated user
            dashboard_ids: List of dashboard IDs the user has access to
            
        Returns:
            Connection ID
        """
        await websocket.accept()
        
        connection_id = self._generate_connection_id()
        user_id = user.uid
        
        # Initialize user connections if not exists
        if user_id not in self.active_connections:
            self.active_connections[user_id] = {}
            self.user_dashboards[user_id] = set()
        
        # Store connection
        self.active_connections[user_id][connection_id] = websocket
        self.user_dashboards[user_id].update(dashboard_ids)
        self.connection_metadata[connection_id] = {
            "user_id": user_id,
            "user_name": user.name,
            "user_email": user.email,
            "dashboard_ids": dashboard_ids
        }
        
        logger.info(f"WebSocket connection established: {connection_id} for user {user_id}")
        
        # Send connection established event
        from app.models.websocket import ConnectionEvent
        event = ConnectionEvent.create_connection_established(user_id)
        await self.send_personal_message(event, user_id)
        
        return connection_id
    
    def disconnect(self, connection_id: str):
        """
        Remove a WebSocket connection
        
        Args:
            connection_id: Connection ID to remove
        """
        if connection_id not in self.connection_metadata:
            return
        
        user_id = self.connection_metadata[connection_id]["user_id"]
        
        # Remove connection
        if user_id in self.active_connections:
            self.active_connections[user_id].pop(connection_id, None)
            
            # If no more connections for user, clean up
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
                self.user_dashboards.pop(user_id, None)
        
        # Remove metadata
        del self.connection_metadata[connection_id]
        
        logger.info(f"WebSocket connection disconnected: {connection_id} for user {user_id}")
    
    async def send_personal_message(self, event: WebSocketEvent, user_id: str):
        """
        Send a message to all connections of a specific user
        
        Args:
            event: WebSocket event to send
            user_id: Target user ID
        """
        if user_id not in self.active_connections:
            return
        
        message = event.model_dump_json()
        disconnected_connections = []
        
        for connection_id, websocket in self.active_connections[user_id].items():
            try:
                await websocket.send_text(message)
            except Exception as e:
                logger.error(f"Error sending message to connection {connection_id}: {e}")
                disconnected_connections.append(connection_id)
        
        # Clean up disconnected connections
        for connection_id in disconnected_connections:
            self.disconnect(connection_id)
    
    async def broadcast_to_dashboard(self, event: WebSocketEvent, dashboard_id: str, exclude_user_id: Optional[str] = None):
        """
        Broadcast a message to all users who have access to a specific dashboard.
        Sends to all connections in parallel using asyncio.gather.

        Args:
            event: WebSocket event to send
            dashboard_id: Dashboard ID to broadcast to
            exclude_user_id: Optional user ID to exclude from broadcast
        """
        message = event.model_dump_json()
        send_tasks: list[tuple[str, asyncio.Task]] = []

        for user_id, dashboard_ids in self.user_dashboards.items():
            if exclude_user_id and user_id == exclude_user_id:
                continue
            if dashboard_id not in dashboard_ids:
                continue
            if user_id in self.active_connections:
                for connection_id, websocket in self.active_connections[user_id].items():
                    send_tasks.append((connection_id, websocket.send_text(message)))

        if not send_tasks:
            return

        connection_ids, coros = zip(*send_tasks)
        results = await asyncio.gather(*coros, return_exceptions=True)

        disconnected_connections = []
        for connection_id, result in zip(connection_ids, results):
            if isinstance(result, Exception):
                logger.error(f"Error broadcasting to connection {connection_id}: {result}")
                disconnected_connections.append(connection_id)

        for connection_id in disconnected_connections:
            self.disconnect(connection_id)
    
    async def broadcast_to_user_dashboards(self, event: WebSocketEvent, user_id: str):
        """
        Broadcast a message to all dashboards a user has access to
        
        Args:
            event: WebSocket event to send
            user_id: User ID whose dashboards to broadcast to
        """
        if user_id not in self.user_dashboards:
            return
        
        # Broadcast to each dashboard the user has access to
        for dashboard_id in self.user_dashboards[user_id]:
            await self.broadcast_to_dashboard(event, dashboard_id, exclude_user_id=user_id)
    
    def get_connection_count(self) -> int:
        """Get total number of active connections"""
        return sum(len(connections) for connections in self.active_connections.values())
    
    def get_user_connection_count(self, user_id: str) -> int:
        """Get number of connections for a specific user"""
        return len(self.active_connections.get(user_id, {}))
    
    def get_connected_users(self) -> List[str]:
        """Get list of connected user IDs"""
        return list(self.active_connections.keys())
    
    def is_user_connected(self, user_id: str) -> bool:
        """Check if a user has any active connections"""
        return user_id in self.active_connections and len(self.active_connections[user_id]) > 0
    
    def update_user_dashboards(self, user_id: str, dashboard_ids: List[str]):
        """
        Update the dashboard subscriptions for a user
        
        Args:
            user_id: User ID
            dashboard_ids: New list of dashboard IDs
        """
        if user_id in self.user_dashboards:
            self.user_dashboards[user_id] = set(dashboard_ids)
            logger.info(f"Updated dashboard subscriptions for user {user_id}: {dashboard_ids}")


# Global connection manager instance
connection_manager = ConnectionManager()