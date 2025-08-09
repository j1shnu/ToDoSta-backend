"""
MongoDB document models and Pydantic schemas
"""
from .user import (
    UserDocument,
    UserCreate,
    UserResponse,
    UserUpdate,
    UserLogin,
    TokenResponse,
    RefreshTokenRequest,
    AuthResponse,
    PyObjectId
)
from .dashboard import (
    DashboardDocument,
    DashboardCreate,
    DashboardResponse,
    DashboardUpdate
)
from .category import (
    CategoryDocument,
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate
)
from .task import (
    TaskDocument,
    TaskCreate,
    TaskResponse,
    TaskUpdate,
    ChecklistItem
)
from .common import (
    ValidationError,
    ErrorResponse,
    SuccessResponse,
    PaginationParams,
    PaginatedResponse
)
from .websocket import (
    WebSocketEvent,
    TaskEvent,
    DashboardEvent,
    CategoryEvent,
    ConnectionEvent,
    EventType
)

__all__ = [
    # User models
    "UserDocument",
    "UserCreate",
    "UserResponse",
    "UserUpdate",
    "UserLogin",
    "TokenResponse",
    "RefreshTokenRequest",
    "AuthResponse",
    "PyObjectId",
    # Dashboard models
    "DashboardDocument",
    "DashboardCreate",
    "DashboardResponse",
    "DashboardUpdate",
    # Category models
    "CategoryDocument",
    "CategoryCreate",
    "CategoryResponse",
    "CategoryUpdate",
    # Task models
    "TaskDocument",
    "TaskCreate",
    "TaskResponse",
    "TaskUpdate",
    "ChecklistItem",
    # Common models
    "ValidationError",
    "ErrorResponse",
    "SuccessResponse",
    "PaginationParams",
    "PaginatedResponse",
    # WebSocket models
    "WebSocketEvent",
    "TaskEvent",
    "DashboardEvent",
    "CategoryEvent",
    "ConnectionEvent",
    "EventType",
]