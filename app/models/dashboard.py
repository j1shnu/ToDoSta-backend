"""
Dashboard MongoDB document model
"""
from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator, EmailStr
from bson import ObjectId
from .user import PyObjectId


class DashboardDocument(BaseModel):
    """MongoDB Dashboard document model"""
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    name: str = Field(..., description="Dashboard name")
    owners: List[str] = Field(default_factory=list, description="List of user UIDs who own this dashboard")
    shared_users: List[str] = Field(default_factory=list, description="List of email addresses who have access to this dashboard")
    created_by: str = Field(..., description="UID of user who created the dashboard")
    is_default: bool = Field(default=False, description="Whether this is a default dashboard that cannot be modified/deleted/shared")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "name": "Personal Tasks",
                "owners": ["user_123456"],
                "shared_users": ["user@example.com"],
                "created_by": "user_123456",
                "is_default": False,
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }
    }


class DashboardCreate(BaseModel):
    """Dashboard creation model"""
    name: str = Field(
        ..., 
        min_length=1, 
        max_length=100,
        description="Dashboard name (1-100 characters)"
    )

    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        """Validate dashboard name"""
        if not v.strip():
            raise ValueError('Dashboard name cannot be empty or only whitespace')
        return v.strip()

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "Personal Tasks"
            }
        }
    }


class DashboardResponse(BaseModel):
    """Dashboard response model"""
    id: str
    name: str
    owners: List[str]
    shared_users: List[str]
    created_by: str
    is_default: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_document(cls, dashboard: "DashboardDocument") -> "DashboardResponse":
        return cls(
            id=str(dashboard.id),
            name=dashboard.name,
            owners=dashboard.owners,
            shared_users=dashboard.shared_users,
            created_by=dashboard.created_by,
            is_default=dashboard.is_default,
            created_at=dashboard.created_at,
            updated_at=dashboard.updated_at,
        )

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "name": "My Work Dashboard",
                "owners": ["user_abc123"],
                "shared_users": ["colleague@example.com"],
                "created_by": "user_abc123",
                "is_default": False,
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }
    }


class DashboardUpdate(BaseModel):
    """Dashboard update model"""
    name: Optional[str] = Field(
        None, 
        min_length=1, 
        max_length=100,
        description="Updated dashboard name (1-100 characters)"
    )
    shared_users: Optional[List[str]] = Field(
        None,
        description="Updated list of shared user email addresses"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "Updated Dashboard Name",
                "shared_users": ["user1@example.com", "user2@example.com"]
            }
        }
    }


class ShareDashboardRequest(BaseModel):
    """Share dashboard request model"""
    email: EmailStr = Field(..., description="Email address to share the dashboard with")

    model_config = {
        "json_schema_extra": {
            "example": {
                "email": "user@example.com"
            }
        }
    }