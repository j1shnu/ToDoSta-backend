"""
User MongoDB document model
"""
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, EmailStr, field_validator
from bson import ObjectId
import re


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

    model_config = {"from_attributes": True}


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


class RefreshTokenRequest(BaseModel):
    """Refresh token request model"""
    refresh_token: str


class AuthResponse(BaseModel):
    """Authentication response model"""
    user: UserResponse
    access_token: str
    refresh_token: str
    token_type: str = "bearer"