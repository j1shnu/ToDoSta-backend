"""
User MongoDB document model
"""
from datetime import datetime, timezone
from typing import Optional, List
from pydantic import BaseModel, Field, EmailStr, field_validator
from bson import ObjectId
import re
from enum import Enum


class APIScope(str, Enum):
    """API key scope enumeration"""
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    TASKS_ONLY = "tasks_only"
    DASHBOARDS_ONLY = "dashboards_only"

    model_config = {
        "json_schema_extra": {
            "example": {
                "read": "Read-only access (GET requests)",
                "write": "Read + Create + Update access",
                "delete": "Full access including delete",
                "tasks_only": "Only task-related operations",
                "dashboards_only": "Only dashboard-related operations"
            }
        }
    }


class PyObjectId(ObjectId):
    """Custom ObjectId type for Pydantic v2"""
    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler):
        from pydantic_core import core_schema
        return core_schema.no_info_plain_validator_function(cls.validate)

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

    @classmethod
    def __get_pydantic_json_schema__(cls, field_schema):
        field_schema.update(type="string")
        return field_schema


class UserDocument(BaseModel):
    """MongoDB User document model"""
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    uid: str = Field(..., description="Unique user identifier")
    email: EmailStr = Field(..., description="User email address")
    name: str = Field(..., description="User display name")
    hashed_password: str = Field(..., description="Hashed password")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "uid": "user_123456",
                "email": "user@example.com",
                "name": "John Doe",
                "hashed_password": "$2b$12$...",
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }
    }


class UserCreate(BaseModel):
    """User creation model"""
    email: EmailStr = Field(..., description="Valid email address")
    password: str = Field(
        ..., 
        min_length=8, 
        max_length=128,
        description="Password must be at least 8 characters long",
        json_schema_extra={
            "example": "securePassword123"
        }
    )
    name: str = Field(
        ..., 
        min_length=1, 
        max_length=100,
        description="User display name (1-100 characters)",
        json_schema_extra={
            "example": "John Doe"
        }
    )

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        """Validate password strength"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not re.search(r'[A-Za-z]', v):
            raise ValueError('Password must contain at least one letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one number')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>\-_=+\[\]\\;\'`~/]', v):
            raise ValueError('Password must contain at least one special character')
        return v

    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        """Validate name format"""
        if not v.strip():
            raise ValueError('Name cannot be empty or only whitespace')
        if len(v.strip()) != len(v):
            raise ValueError('Name cannot have leading or trailing whitespace')
        return v.strip()

    model_config = {
        "json_schema_extra": {
            "example": {
                "email": "user@example.com",
                "password": "securePassword123",
                "name": "John Doe"
            }
        }
    }


class UserResponse(BaseModel):
    """User response model"""
    uid: str
    email: EmailStr
    name: str
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "uid": "user_abc123",
                "email": "john@example.com",
                "name": "John Doe",
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }
    }


class UserUpdate(BaseModel):
    """User update model"""
    name: Optional[str] = Field(
        None, 
        min_length=1, 
        max_length=100,
        description="Updated user display name (1-100 characters)"
    )
    email: Optional[EmailStr] = Field(
        None,
        description="Updated email address"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "John Smith",
                "email": "john.smith@example.com"
            }
        }
    }


class UserLogin(BaseModel):
    """User login model"""
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., description="User password")

    model_config = {
        "json_schema_extra": {
            "example": {
                "email": "user@example.com",
                "password": "securePassword123"
            }
        }
    }


class TokenResponse(BaseModel):
    """Token response model"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

    model_config = {
        "json_schema_extra": {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer"
            }
        }
    }


class RefreshTokenRequest(BaseModel):
    """Refresh token request model"""
    refresh_token: str

    model_config = {
        "json_schema_extra": {
            "example": {
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
            }
        }
    }


class AuthResponse(BaseModel):
    """Authentication response model"""
    user: UserResponse
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

    model_config = {
        "json_schema_extra": {
            "example": {
                "user": {
                    "uid": "user_abc123",
                    "email": "john@example.com",
                    "name": "John Doe",
                    "created_at": "2024-01-01T00:00:00Z",
                    "updated_at": "2024-01-01T00:00:00Z"
                },
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer"
            }
        }
    }


class APIKeyDocument(BaseModel):
    """MongoDB API Key document model"""
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    key_hash: str = Field(..., description="Hashed API key for secure storage")
    user_uid: str = Field(..., description="UID of the user who owns this API key")
    name: str = Field(..., description="User-friendly name for the API key", max_length=100)
    prefix: str = Field(..., description="First 8 characters of the API key for identification")
    scope: List[APIScope] = Field(default=[APIScope.READ], description="API key scopes/permission levels")
    last_used_at: Optional[datetime] = Field(default=None, description="Last time the API key was used")
    expires_at: Optional[datetime] = Field(default=None, description="Optional expiration date for the API key")
    is_active: bool = Field(default=True, description="Whether the API key is active")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "key_hash": "$2b$12$...",
                "user_uid": "user_123456",
                "name": "My API Key",
                "prefix": "tdsk_abc",
                "scope": ["read", "write"],
                "is_active": True,
                "created_at": "2024-01-01T00:00:00Z"
            }
        }
    }


class APIKeyCreate(BaseModel):
    """API key creation model"""
    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="User-friendly name for the API key",
        json_schema_extra={"example": "My API Key"}
    )
    scope: List[APIScope] = Field(
        default=[APIScope.READ],
        description="API key scopes/permission levels"
    )
    expires_in_days: Optional[int] = Field(
        default=None,
        ge=1,
        le=365,
        description="Number of days until the API key expires (optional, max 365 days)"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "My API Key",
                "scope": ["read", "write"],
                "expires_in_days": 90
            }
        }
    }


class APIKeyResponse(BaseModel):
    """API key response model (includes the raw key only on creation)"""
    id: str
    name: str
    prefix: str
    scope: List[APIScope]
    last_used_at: Optional[datetime]
    expires_at: Optional[datetime]
    is_active: bool
    created_at: datetime
    # The raw key is only included when first created
    raw_key: Optional[str] = Field(default=None, description="The raw API key (only shown once on creation)")

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "name": "My API Key",
                "prefix": "tdsk_abc",
                "scope": ["read", "write"],
                "last_used_at": None,
                "expires_at": "2024-04-01T00:00:00Z",
                "is_active": True,
                "created_at": "2024-01-01T00:00:00Z",
                "raw_key": "tdsk_abc123xyz..."
            }
        }
    }


class APIKeyListResponse(BaseModel):
    """API key list response model"""
    api_keys: List[APIKeyResponse]
    total: int

    model_config = {
        "json_schema_extra": {
            "example": {
                "api_keys": [
                    {
                        "id": "507f1f77bcf86cd799439011",
                        "name": "My API Key",
                        "prefix": "tdsk_abc",
                        "scope": ["read", "write"],
                        "last_used_at": None,
                        "expires_at": "2024-04-01T00:00:00Z",
                        "is_active": True,
                        "created_at": "2024-01-01T00:00:00Z",
                        "raw_key": None
                    }
                ],
                "total": 1
            }
        }
    }