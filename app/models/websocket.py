"""
WebSocket event models for real-time updates
"""
from datetime import datetime
from typing import Any, Dict, Optional, Union
from pydantic import BaseModel, Field
from enum import Enum


class EventType(str, Enum):
    """WebSocket event types"""
    # Task events
    TASK_CREATED = "task_created"
    TASK_UPDATED = "task_updated"
    TASK_DELETED = "task_deleted"
    
    # Dashboard events
    DASHBOARD_CREATED = "dashboard_created"
    DASHBOARD_UPDATED = "dashboard_updated"
    DASHBOARD_DELETED = "dashboard_deleted"
    
    # Category events
    CATEGORY_CREATED = "category_created"
    CATEGORY_UPDATED = "category_updated"
    CATEGORY_DELETED = "category_deleted"
    
    # Connection events
    CONNECTION_ESTABLISHED = "connection_established"
    CONNECTION_ERROR = "connection_error"
    AUTHENTICATION_ERROR = "authentication_error"


class WebSocketEvent(BaseModel):
    """Base WebSocket event model"""
    event_type: EventType = Field(..., description="Type of the event")
    data: Dict[str, Any] = Field(..., description="Event data payload")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Event timestamp")
    user_id: Optional[str] = Field(None, description="User ID associated with the event")
    dashboard_id: Optional[str] = Field(None, description="Dashboard ID associated with the event")

    model_config = {
        "json_schema_extra": {
            "example": {
                "event_type": "task_created",
                "data": {
                    "id": "task_123456",
                    "title": "New Task",
                    "dashboard_id": "dashboard_123456"
                },
                "timestamp": "2024-01-01T00:00:00Z",
                "user_id": "user_123456",
                "dashboard_id": "dashboard_123456"
            }
        }
    }


class TaskEvent(WebSocketEvent):
    """Task-specific WebSocket event"""
    event_type: EventType = Field(..., description="Task event type")
    
    @classmethod
    def create_task_created(cls, task_data: Dict[str, Any], user_id: str, dashboard_id: str):
        """Create a task created event"""
        return cls(
            event_type=EventType.TASK_CREATED,
            data=task_data,
            user_id=user_id,
            dashboard_id=dashboard_id
        )
    
    @classmethod
    def create_task_updated(cls, task_data: Dict[str, Any], user_id: str, dashboard_id: str):
        """Create a task updated event"""
        return cls(
            event_type=EventType.TASK_UPDATED,
            data=task_data,
            user_id=user_id,
            dashboard_id=dashboard_id
        )
    
    @classmethod
    def create_task_deleted(cls, task_id: str, user_id: str, dashboard_id: str):
        """Create a task deleted event"""
        return cls(
            event_type=EventType.TASK_DELETED,
            data={"id": task_id},
            user_id=user_id,
            dashboard_id=dashboard_id
        )


class DashboardEvent(WebSocketEvent):
    """Dashboard-specific WebSocket event"""
    event_type: EventType = Field(..., description="Dashboard event type")
    
    @classmethod
    def create_dashboard_created(cls, dashboard_data: Dict[str, Any], user_id: str):
        """Create a dashboard created event"""
        return cls(
            event_type=EventType.DASHBOARD_CREATED,
            data=dashboard_data,
            user_id=user_id,
            dashboard_id=dashboard_data.get("id")
        )
    
    @classmethod
    def create_dashboard_updated(cls, dashboard_data: Dict[str, Any], user_id: str):
        """Create a dashboard updated event"""
        return cls(
            event_type=EventType.DASHBOARD_UPDATED,
            data=dashboard_data,
            user_id=user_id,
            dashboard_id=dashboard_data.get("id")
        )
    
    @classmethod
    def create_dashboard_deleted(cls, dashboard_id: str, user_id: str):
        """Create a dashboard deleted event"""
        return cls(
            event_type=EventType.DASHBOARD_DELETED,
            data={"id": dashboard_id},
            user_id=user_id,
            dashboard_id=dashboard_id
        )


class CategoryEvent(WebSocketEvent):
    """Category-specific WebSocket event"""
    event_type: EventType = Field(..., description="Category event type")
    
    @classmethod
    def create_category_created(cls, category_data: Dict[str, Any], user_id: str, dashboard_id: str):
        """Create a category created event"""
        return cls(
            event_type=EventType.CATEGORY_CREATED,
            data=category_data,
            user_id=user_id,
            dashboard_id=dashboard_id
        )
    
    @classmethod
    def create_category_updated(cls, category_data: Dict[str, Any], user_id: str, dashboard_id: str):
        """Create a category updated event"""
        return cls(
            event_type=EventType.CATEGORY_UPDATED,
            data=category_data,
            user_id=user_id,
            dashboard_id=dashboard_id
        )
    
    @classmethod
    def create_category_deleted(cls, category_id: str, user_id: str, dashboard_id: str):
        """Create a category deleted event"""
        return cls(
            event_type=EventType.CATEGORY_DELETED,
            data={"id": category_id},
            user_id=user_id,
            dashboard_id=dashboard_id
        )


class ConnectionEvent(WebSocketEvent):
    """Connection-specific WebSocket event"""
    event_type: EventType = Field(..., description="Connection event type")
    
    @classmethod
    def create_connection_established(cls, user_id: str):
        """Create a connection established event"""
        return cls(
            event_type=EventType.CONNECTION_ESTABLISHED,
            data={"message": "WebSocket connection established successfully"},
            user_id=user_id
        )
    
    @classmethod
    def create_connection_error(cls, error_message: str, user_id: Optional[str] = None):
        """Create a connection error event"""
        return cls(
            event_type=EventType.CONNECTION_ERROR,
            data={"error": error_message},
            user_id=user_id
        )
    
    @classmethod
    def create_authentication_error(cls, error_message: str):
        """Create an authentication error event"""
        return cls(
            event_type=EventType.AUTHENTICATION_ERROR,
            data={"error": error_message}
        )


# Union type for all event types
WebSocketEventUnion = Union[TaskEvent, DashboardEvent, CategoryEvent, ConnectionEvent]