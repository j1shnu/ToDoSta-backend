"""
WebSocket service for broadcasting events to connected clients
"""
import logging
from typing import Dict, Any, Optional
from app.websocket.connection_manager import connection_manager
from app.models.websocket import TaskEvent, DashboardEvent, CategoryEvent
from app.models.task import TaskResponse
from app.models.dashboard import DashboardResponse

logger = logging.getLogger(__name__)


class WebSocketService:
    """Service for broadcasting WebSocket events"""
    
    @staticmethod
    async def broadcast_task_created(task: TaskResponse, user_id: str):
        """
        Broadcast task created event
        
        Args:
            task: Created task
            user_id: User who created the task
        """
        try:
            task_data = task.model_dump()
            event = TaskEvent.create_task_created(task_data, user_id, task.dashboard_id)
            
            # Broadcast to all users with access to this dashboard
            await connection_manager.broadcast_to_dashboard(event, task.dashboard_id)
            
            logger.info(f"Broadcasted task created event: {task.id} in dashboard {task.dashboard_id}")
        except Exception as e:
            logger.error(f"Error broadcasting task created event: {e}")
    
    @staticmethod
    async def broadcast_task_updated(task: TaskResponse, user_id: str):
        """
        Broadcast task updated event
        
        Args:
            task: Updated task
            user_id: User who updated the task
        """
        try:
            task_data = task.model_dump()
            event = TaskEvent.create_task_updated(task_data, user_id, task.dashboard_id)
            
            # Broadcast to all users with access to this dashboard
            await connection_manager.broadcast_to_dashboard(event, task.dashboard_id)
            
            logger.info(f"Broadcasted task updated event: {task.id} in dashboard {task.dashboard_id}")
        except Exception as e:
            logger.error(f"Error broadcasting task updated event: {e}")
    
    @staticmethod
    async def broadcast_task_deleted(task_id: str, dashboard_id: str, user_id: str):
        """
        Broadcast task deleted event
        
        Args:
            task_id: ID of deleted task
            dashboard_id: Dashboard ID the task belonged to
            user_id: User who deleted the task
        """
        try:
            event = TaskEvent.create_task_deleted(task_id, user_id, dashboard_id)
            
            # Broadcast to all users with access to this dashboard
            await connection_manager.broadcast_to_dashboard(event, dashboard_id)
            
            logger.info(f"Broadcasted task deleted event: {task_id} in dashboard {dashboard_id}")
        except Exception as e:
            logger.error(f"Error broadcasting task deleted event: {e}")
    
    @staticmethod
    async def broadcast_dashboard_created(dashboard: DashboardResponse, user_id: str):
        """
        Broadcast dashboard created event
        
        Args:
            dashboard: Created dashboard
            user_id: User who created the dashboard
        """
        try:
            dashboard_data = dashboard.model_dump()
            event = DashboardEvent.create_dashboard_created(dashboard_data, user_id)
            
            # Send to all owners of the dashboard
            for owner_id in dashboard.owners:
                await connection_manager.send_personal_message(event, owner_id)
            
            logger.info(f"Broadcasted dashboard created event: {dashboard.id}")
        except Exception as e:
            logger.error(f"Error broadcasting dashboard created event: {e}")
    
    @staticmethod
    async def broadcast_dashboard_updated(dashboard: DashboardResponse, user_id: str):
        """
        Broadcast dashboard updated event
        
        Args:
            dashboard: Updated dashboard
            user_id: User who updated the dashboard
        """
        try:
            dashboard_data = dashboard.model_dump()
            event = DashboardEvent.create_dashboard_updated(dashboard_data, user_id)
            
            # Broadcast to all users with access to this dashboard
            await connection_manager.broadcast_to_dashboard(event, dashboard.id)
            
            logger.info(f"Broadcasted dashboard updated event: {dashboard.id}")
        except Exception as e:
            logger.error(f"Error broadcasting dashboard updated event: {e}")
    
    @staticmethod
    async def broadcast_dashboard_deleted(dashboard_id: str, user_id: str, owner_ids: list[str]):
        """
        Broadcast dashboard deleted event
        
        Args:
            dashboard_id: ID of deleted dashboard
            user_id: User who deleted the dashboard
            owner_ids: List of user IDs who were owners of the dashboard
        """
        try:
            event = DashboardEvent.create_dashboard_deleted(dashboard_id, user_id)
            
            # Send to all former owners of the dashboard
            for owner_id in owner_ids:
                await connection_manager.send_personal_message(event, owner_id)
            
            logger.info(f"Broadcasted dashboard deleted event: {dashboard_id}")
        except Exception as e:
            logger.error(f"Error broadcasting dashboard deleted event: {e}")
    
    @staticmethod
    async def broadcast_category_created(category_data: Dict[str, Any], user_id: str, dashboard_id: str):
        """
        Broadcast category created event
        
        Args:
            category_data: Created category data
            user_id: User who created the category
            dashboard_id: Dashboard ID the category belongs to
        """
        try:
            event = CategoryEvent.create_category_created(category_data, user_id, dashboard_id)
            
            # Broadcast to all users with access to this dashboard
            await connection_manager.broadcast_to_dashboard(event, dashboard_id)
            
            logger.info(f"Broadcasted category created event: {category_data.get('id')} in dashboard {dashboard_id}")
        except Exception as e:
            logger.error(f"Error broadcasting category created event: {e}")
    
    @staticmethod
    async def broadcast_category_updated(category_data: Dict[str, Any], user_id: str, dashboard_id: str):
        """
        Broadcast category updated event
        
        Args:
            category_data: Updated category data
            user_id: User who updated the category
            dashboard_id: Dashboard ID the category belongs to
        """
        try:
            event = CategoryEvent.create_category_updated(category_data, user_id, dashboard_id)
            
            # Broadcast to all users with access to this dashboard
            await connection_manager.broadcast_to_dashboard(event, dashboard_id)
            
            logger.info(f"Broadcasted category updated event: {category_data.get('id')} in dashboard {dashboard_id}")
        except Exception as e:
            logger.error(f"Error broadcasting category updated event: {e}")
    
    @staticmethod
    async def broadcast_category_deleted(category_id: str, dashboard_id: str, user_id: str):
        """
        Broadcast category deleted event
        
        Args:
            category_id: ID of deleted category
            dashboard_id: Dashboard ID the category belonged to
            user_id: User who deleted the category
        """
        try:
            event = CategoryEvent.create_category_deleted(category_id, user_id, dashboard_id)
            
            # Broadcast to all users with access to this dashboard
            await connection_manager.broadcast_to_dashboard(event, dashboard_id)
            
            logger.info(f"Broadcasted category deleted event: {category_id} in dashboard {dashboard_id}")
        except Exception as e:
            logger.error(f"Error broadcasting category deleted event: {e}")
    
    @staticmethod
    async def update_user_dashboard_subscriptions(user_id: str, dashboard_ids: list[str]):
        """
        Update dashboard subscriptions for a connected user
        
        Args:
            user_id: User ID
            dashboard_ids: New list of dashboard IDs the user has access to
        """
        try:
            connection_manager.update_user_dashboards(user_id, dashboard_ids)
            logger.info(f"Updated dashboard subscriptions for user {user_id}")
        except Exception as e:
            logger.error(f"Error updating dashboard subscriptions: {e}")


# Global WebSocket service instance
websocket_service = WebSocketService()