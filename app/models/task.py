"""
Task MongoDB document model
"""
from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator
from bson import ObjectId
from .user import PyObjectId


class ChecklistItem(BaseModel):
    """Checklist item model"""
    id: str = Field(
        ..., 
        min_length=1,
        description="Unique identifier for checklist item"
    )
    text: str = Field(
        ..., 
        min_length=1, 
        max_length=200,
        description="Checklist item text (1-200 characters)"
    )
    completed: bool = Field(
        default=False, 
        description="Whether the item is completed"
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="When the checklist item was created"
    )

    @field_validator('text')
    @classmethod
    def validate_text(cls, v):
        """Validate checklist item text"""
        if not v.strip():
            raise ValueError('Checklist item text cannot be empty or only whitespace')
        return v.strip()

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "item_123456",
                "text": "Review documentation",
                "completed": False,
                "created_at": "2024-01-01T00:00:00Z"
            }
        }
    }


class TaskDocument(BaseModel):
    """MongoDB Task document model"""
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    title: str = Field(..., description="Task title")
    description: str = Field(default="", description="Task description")
    priority: str = Field(default="Medium", description="Task priority (Low, Medium, High)")
    category: str = Field(default="Personal", description="Task category")
    due_date: Optional[datetime] = Field(None, description="Task due date")
    has_checklist: bool = Field(default=False, description="Whether task has checklist items")
    checklist_items: List[ChecklistItem] = Field(default_factory=list, description="Checklist items")
    user_id: str = Field(..., description="User UID who owns this task")
    dashboard_id: str = Field(..., description="Dashboard ID this task belongs to")
    completed: bool = Field(default=False, description="Whether the task is completed")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "title": "Complete project documentation",
                "description": "Write comprehensive documentation for the new feature",
                "priority": "High",
                "category": "Work",
                "due_date": "2024-01-15T00:00:00Z",
                "has_checklist": True,
                "checklist_items": [
                    {
                        "id": "item_123456",
                        "text": "Review requirements",
                        "completed": True,
                        "created_at": "2024-01-01T00:00:00Z"
                    }
                ],
                "user_id": "user_123456",
                "dashboard_id": "dashboard_123456",
                "completed": False,
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }
    }


class TaskCreate(BaseModel):
    """Task creation model"""
    title: str = Field(
        ..., 
        min_length=1, 
        max_length=200,
        description="Task title (1-200 characters)"
    )
    description: Optional[str] = Field(
        "", 
        max_length=1000,
        description="Task description (max 1000 characters)"
    )
    priority: str = Field(
        default="Medium", 
        pattern=r"^(Low|Medium|High)$",
        description="Task priority: Low, Medium, or High"
    )
    category: str = Field(
        default="Personal", 
        min_length=1, 
        max_length=50,
        description="Task category (1-50 characters)"
    )
    due_date: Optional[datetime] = Field(
        None,
        description="Task due date (ISO format)"
    )
    has_checklist: bool = Field(
        default=False,
        description="Whether task has checklist items"
    )
    checklist_items: List[ChecklistItem] = Field(
        default_factory=list,
        description="List of checklist items"
    )

    @field_validator('title')
    @classmethod
    def validate_title(cls, v):
        """Validate task title"""
        if not v.strip():
            raise ValueError('Task title cannot be empty or only whitespace')
        return v.strip()

    @field_validator('category')
    @classmethod
    def validate_category(cls, v):
        """Validate task category"""
        if not v.strip():
            raise ValueError('Task category cannot be empty or only whitespace')
        return v.strip()

    @field_validator('due_date')
    @classmethod
    def validate_due_date(cls, v):
        """Validate due date is not in the past"""
        if v and v < datetime.now(timezone.utc):
            raise ValueError('Due date cannot be in the past')
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Complete project documentation",
                "description": "Write comprehensive documentation for the new feature",
                "priority": "High",
                "category": "Work",
                "due_date": "2024-01-15T00:00:00Z",
                "has_checklist": True,
                "checklist_items": [
                    {
                        "id": "item_123456",
                        "text": "Review requirements",
                        "completed": False,
                        "created_at": "2024-01-01T00:00:00Z"
                    }
                ]
            }
        }
    }


class TaskResponse(BaseModel):
    """Task response model"""
    id: str
    title: str
    description: str
    priority: str
    category: str
    due_date: Optional[datetime]
    has_checklist: bool
    checklist_items: List[ChecklistItem]
    user_id: str
    dashboard_id: str
    completed: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_document(cls, task: "TaskDocument") -> "TaskResponse":
        return cls(
            id=str(task.id),
            title=task.title,
            description=task.description,
            priority=task.priority,
            category=task.category,
            due_date=task.due_date,
            has_checklist=task.has_checklist,
            checklist_items=task.checklist_items,
            user_id=task.user_id,
            dashboard_id=task.dashboard_id,
            completed=task.completed,
            created_at=task.created_at,
            updated_at=task.updated_at,
        )

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "title": "Buy groceries",
                "description": "Get milk, bread, eggs from supermarket",
                "priority": "High",
                "category": "Shopping",
                "due_date": "2024-01-15T14:00:00Z",
                "has_checklist": True,
                "checklist_items": [
                    {
                        "id": "item_123456",
                        "text": "Milk",
                        "completed": False,
                        "created_at": "2024-01-01T00:00:00Z"
                    }
                ],
                "user_id": "user_abc123",
                "dashboard_id": "dash_xyz789",
                "completed": False,
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }
    }


class TaskUpdate(BaseModel):
    """Task update model"""
    title: Optional[str] = Field(
        None, 
        min_length=1, 
        max_length=200,
        description="Updated task title (1-200 characters)"
    )
    description: Optional[str] = Field(
        None, 
        max_length=1000,
        description="Updated task description (max 1000 characters)"
    )
    priority: Optional[str] = Field(
        None, 
        pattern=r"^(Low|Medium|High)$",
        description="Updated task priority: Low, Medium, or High"
    )
    category: Optional[str] = Field(
        None, 
        min_length=1, 
        max_length=50,
        description="Updated task category (1-50 characters)"
    )
    due_date: Optional[datetime] = Field(
        None,
        description="Updated task due date (ISO format)"
    )
    has_checklist: Optional[bool] = Field(
        None,
        description="Whether task has checklist items"
    )
    checklist_items: Optional[List[ChecklistItem]] = Field(
        None,
        description="Updated list of checklist items"
    )
    completed: Optional[bool] = Field(
        None,
        description="Whether the task is completed"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "Updated task title",
                "description": "Updated task description",
                "priority": "High",
                "category": "Work",
                "due_date": "2024-01-20T00:00:00Z",
                "completed": True
            }
        }
    }