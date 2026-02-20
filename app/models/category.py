"""
Category MongoDB document model
"""
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from bson import ObjectId
from .user import PyObjectId


class CategoryDocument(BaseModel):
    """MongoDB Category document model"""
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    name: str = Field(..., description="Category name")
    color: str = Field(..., description="Category color (hex code)")
    user_id: str = Field(..., description="User UID who created the category")
    dashboard_id: str = Field(..., description="Dashboard ID this category belongs to")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "name": "Custom Work",
                "color": "#3B82F6",
                "user_id": "user_123456",
                "dashboard_id": "dashboard_123456",
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }
    }


class CategoryCreate(BaseModel):
    """Category creation model"""
    name: str = Field(
        ..., 
        min_length=1, 
        max_length=50,
        description="Category name (1-50 characters)"
    )
    color: str = Field(
        ..., 
        pattern=r"^#[0-9A-Fa-f]{6}$",
        description="Category color as hex code (e.g., #3B82F6)"
    )

    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        """Validate category name"""
        if not v.strip():
            raise ValueError('Category name cannot be empty or only whitespace')
        return v.strip()

    @field_validator('color')
    @classmethod
    def validate_color(cls, v):
        """Validate color format"""
        if not v.startswith('#'):
            raise ValueError('Color must start with #')
        if len(v) != 7:
            raise ValueError('Color must be in format #RRGGBB')
        return v.upper()

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "Work",
                "color": "#3B82F6"
            }
        }
    }


class CategoryResponse(BaseModel):
    """Category response model"""
    id: str
    name: str
    color: str
    user_id: str
    dashboard_id: str
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "name": "Work",
                "color": "#3B82F6",
                "user_id": "user_abc123",
                "dashboard_id": "dash_xyz789",
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }
    }


class CategoryUpdate(BaseModel):
    """Category update model"""
    name: Optional[str] = Field(
        None, 
        min_length=1, 
        max_length=50,
        description="Updated category name (1-50 characters)"
    )
    color: Optional[str] = Field(
        None, 
        pattern=r"^#[0-9A-Fa-f]{6}$",
        description="Updated category color as hex code (e.g., #3B82F6)"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "Updated Category",
                "color": "#EF4444"
            }
        }
    }