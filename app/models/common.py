"""
Common Pydantic models for validation and error handling
"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ValidationError(BaseModel):
    """Validation error model"""
    field: str = Field(..., description="Field that failed validation")
    message: str = Field(..., description="Error message")
    value: Optional[Any] = Field(None, description="Invalid value that was provided")

    model_config = {
        "json_schema_extra": {
            "example": {
                "field": "email",
                "message": "Invalid email format",
                "value": "invalid-email"
            }
        }
    }


class ErrorResponse(BaseModel):
    """Standard error response model"""
    error: str = Field(..., description="Error type or code")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[List[ValidationError]] = Field(
        None, 
        description="Detailed validation errors"
    )
    timestamp: Optional[str] = Field(None, description="Error timestamp")

    model_config = {
        "json_schema_extra": {
            "example": {
                "error": "VALIDATION_ERROR",
                "message": "The provided data is invalid",
                "details": [
                    {
                        "field": "email",
                        "message": "Invalid email format",
                        "value": "invalid-email"
                    }
                ],
                "timestamp": "2024-01-01T00:00:00Z"
            }
        }
    }


class SuccessResponse(BaseModel):
    """Standard success response model"""
    message: str = Field(..., description="Success message")
    data: Optional[Dict[str, Any]] = Field(None, description="Response data")

    model_config = {
        "json_schema_extra": {
            "example": {
                "message": "Operation completed successfully",
                "data": {"id": "123456"}
            }
        }
    }


class PaginationParams(BaseModel):
    """Pagination parameters model"""
    page: int = Field(
        default=1, 
        ge=1, 
        description="Page number (starts from 1)"
    )
    limit: int = Field(
        default=20, 
        ge=1, 
        le=100, 
        description="Number of items per page (1-100)"
    )
    sort_by: Optional[str] = Field(
        None, 
        description="Field to sort by"
    )
    sort_order: str = Field(
        default="asc", 
        pattern=r"^(asc|desc)$",
        description="Sort order: asc or desc"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "page": 1,
                "limit": 20,
                "sort_by": "created_at",
                "sort_order": "desc"
            }
        }
    }


class PaginatedResponse(BaseModel):
    """Paginated response model"""
    items: List[Any] = Field(..., description="List of items")
    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there is a next page")
    has_prev: bool = Field(..., description="Whether there is a previous page")

    model_config = {
        "json_schema_extra": {
            "example": {
                "items": [],
                "total": 100,
                "page": 1,
                "limit": 20,
                "total_pages": 5,
                "has_next": True,
                "has_prev": False
            }
        }
    }