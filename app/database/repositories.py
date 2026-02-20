"""
Repository pattern for database operations
"""
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.database.connection import get_database
from app.models import (
    UserDocument, UserCreate, UserUpdate,
    DashboardDocument, DashboardCreate, DashboardUpdate,
    TaskDocument, TaskCreate, TaskUpdate,
    CategoryDocument, CategoryCreate, CategoryUpdate,
    APIKeyDocument
)

logger = logging.getLogger(__name__)


class BaseRepository:
    """Base repository with common database operations"""
    
    def __init__(self, collection_name: str):
        self.collection_name = collection_name
    
    @property
    def collection(self):
        """Get the MongoDB collection"""
        database = get_database()
        if database is None:
            raise RuntimeError("Database not initialized")
        return database[self.collection_name]


class ApiKeyRepository(BaseRepository):
    """Repository for API Key operations"""
    
    def __init__(self):
        super().__init__("api_keys")
    
    async def create_api_key(self, api_key_data: APIKeyDocument) -> Optional[APIKeyDocument]:
        """Create a new API key for a user"""
        try:
            result = await self.collection.insert_one(api_key_data.dict(by_alias=True))
            api_key_data.id = result.inserted_id
            return api_key_data
        except Exception as e:
            logger.error(f"Error creating API key: {e}")
            return None
    
    async def get_api_keys_by_user(self, user_uid: str) -> List[APIKeyDocument]:
        """Get all API keys for a user"""
        try:
            cursor = self.collection.find({
                "user_uid": user_uid,
                "is_active": True
            }).sort("created_at", -1)
            
            api_keys = []
            async for key_data in cursor:
                api_keys.append(APIKeyDocument(**key_data))
            return api_keys
        except Exception as e:
            logger.error(f"Error getting API keys for user {user_uid}: {e}")
            return []
    
    async def get_api_key_by_id(self, api_key_id: str, user_uid: str) -> Optional[APIKeyDocument]:
        """Get a specific API key by ID for a user"""
        try:
            key_data = await self.collection.find_one({
                "_id": ObjectId(api_key_id),
                "user_uid": user_uid
            })
            if key_data:
                return APIKeyDocument(**key_data)
            return None
        except Exception as e:
            logger.error(f"Error getting API key {api_key_id}: {e}")
            return None
    
    async def get_all_active_api_keys(self) -> List[APIKeyDocument]:
        """Get all active API keys (for authentication lookup)"""
        try:
            cursor = self.collection.find({"is_active": True})
            api_keys = []
            async for key_data in cursor:
                api_keys.append(APIKeyDocument(**key_data))
            return api_keys
        except Exception as e:
            logger.error(f"Error getting all active API keys: {e}")
            return []
    
    async def get_api_key_by_prefix(self, prefix: str) -> Optional[APIKeyDocument]:
        """Get an active API key by its prefix (for fast authentication lookup)"""
        try:
            key_data = await self.collection.find_one({
                "prefix": prefix,
                "is_active": True
            })
            if key_data:
                return APIKeyDocument(**key_data)
            return None
        except Exception as e:
            logger.error(f"Error getting API key by prefix {prefix}: {e}")
            return None
    
    async def update_api_key_last_used(self, api_key_id: str) -> bool:
        """Update the last_used_at timestamp for an API key"""
        try:
            result = await self.collection.update_one(
                {"_id": ObjectId(api_key_id)},
                {"$set": {"last_used_at": datetime.now(timezone.utc)}}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error updating API key last_used: {e}")
            return False
    
    async def deactivate_api_key(self, api_key_id: str, user_uid: str) -> bool:
        """Deactivate (revoke) an API key"""
        try:
            result = await self.collection.update_one(
                {"_id": ObjectId(api_key_id), "user_uid": user_uid},
                {"$set": {"is_active": False}}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error deactivating API key {api_key_id}: {e}")
            return False
    
    async def delete_api_keys_by_user(self, user_uid: str) -> bool:
        """Delete all API keys for a user (used when deleting user)"""
        try:
            result = await self.collection.delete_many({"user_uid": user_uid})
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Error deleting API keys for user {user_uid}: {e}")
            return False


class UserRepository(BaseRepository):
    """Repository for User operations"""
    
    def __init__(self):
        super().__init__("users")
    
    async def create_user(self, user_data: UserCreate, hashed_password: str, uid: str) -> Optional[UserDocument]:
        """Create a new user"""
        try:
            user_doc = UserDocument(
                uid=uid,
                email=user_data.email,
                name=user_data.name,
                hashed_password=hashed_password,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            
            result = await self.collection.insert_one(user_doc.dict(by_alias=True))
            user_doc.id = result.inserted_id
            return user_doc
            
        except DuplicateKeyError:
            logger.error(f"User with email {user_data.email} or uid {uid} already exists")
            return None
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            return None
    
    async def get_user_by_uid(self, uid: str) -> Optional[UserDocument]:
        """Get user by UID"""
        try:
            user_data = await self.collection.find_one({"uid": uid})
            if user_data:
                return UserDocument(**user_data)
            return None
        except Exception as e:
            logger.error(f"Error getting user by UID {uid}: {e}")
            return None
    
    async def get_user_by_email(self, email: str) -> Optional[UserDocument]:
        """Get user by email"""
        try:
            user_data = await self.collection.find_one({"email": email})
            if user_data:
                return UserDocument(**user_data)
            return None
        except Exception as e:
            logger.error(f"Error getting user by email {email}: {e}")
            return None
    
    async def update_user(self, uid: str, user_update: UserUpdate) -> Optional[UserDocument]:
        """Update user information"""
        try:
            update_data = user_update.dict(exclude_unset=True)
            if not update_data:
                return await self.get_user_by_uid(uid)
            
            update_data["updated_at"] = datetime.now(timezone.utc)
            
            result = await self.collection.update_one(
                {"uid": uid},
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                return await self.get_user_by_uid(uid)
            return None
            
        except Exception as e:
            logger.error(f"Error updating user {uid}: {e}")
            return None
    
    async def delete_user(self, uid: str) -> bool:
        """Delete user"""
        try:
            result = await self.collection.delete_one({"uid": uid})
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Error deleting user {uid}: {e}")
            return False


class DashboardRepository(BaseRepository):
    """Repository for Dashboard operations"""
    
    def __init__(self):
        super().__init__("dashboards")
    
    async def create_dashboard(self, dashboard_data: DashboardCreate, created_by: str, is_default: bool = False) -> Optional[DashboardDocument]:
        """Create a new dashboard"""
        try:
            dashboard_doc = DashboardDocument(
                name=dashboard_data.name,
                owners=[created_by],  # Add creator to owners list
                shared_users=[],  # Start with empty shared users list
                created_by=created_by,
                is_default=is_default,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            
            result = await self.collection.insert_one(dashboard_doc.dict(by_alias=True))
            dashboard_doc.id = result.inserted_id
            
            return dashboard_doc
            
        except Exception as e:
            logger.error(f"Error creating dashboard: {e}")
            return None
    
    async def get_dashboard_by_id(self, dashboard_id: str) -> Optional[DashboardDocument]:
        """Get dashboard by ID"""
        try:
            dashboard_data = await self.collection.find_one({"_id": ObjectId(dashboard_id)})
            if dashboard_data:
                return DashboardDocument(**dashboard_data)
            return None
        except Exception as e:
            logger.error(f"Error getting dashboard {dashboard_id}: {e}")
            return None
    
    async def get_user_dashboards(self, user_uid: str, user_email: str) -> List[DashboardDocument]:
        """Get all dashboards for a user (created by them or shared with them)"""
        try:
            # Find dashboards where user is creator OR their email is in shared_users
            cursor = self.collection.find({
                "$or": [
                    {"created_by": user_uid},
                    {"shared_users": user_email}
                ]
            })
            dashboards = []
            async for dashboard_data in cursor:
                dashboards.append(DashboardDocument(**dashboard_data))
            return dashboards
        except Exception as e:
            logger.error(f"Error getting dashboards for user {user_uid}: {e}")
            return []
    
    async def update_dashboard(self, dashboard_id: str, dashboard_update: DashboardUpdate) -> Optional[DashboardDocument]:
        """Update dashboard"""
        try:
            update_data = dashboard_update.dict(exclude_unset=True)
            if not update_data:
                return await self.get_dashboard_by_id(dashboard_id)
            
            update_data["updated_at"] = datetime.now(timezone.utc)
            
            result = await self.collection.update_one(
                {"_id": ObjectId(dashboard_id)},
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                return await self.get_dashboard_by_id(dashboard_id)
            return None
            
        except Exception as e:
            logger.error(f"Error updating dashboard {dashboard_id}: {e}")
            return None
    
    async def delete_dashboard(self, dashboard_id: str) -> bool:
        """Delete dashboard"""
        try:
            result = await self.collection.delete_one({"_id": ObjectId(dashboard_id)})
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Error deleting dashboard {dashboard_id}: {e}")
            return False
    
    async def can_user_access_dashboard(self, dashboard_id: str, user_uid: str, user_email: str) -> bool:
        """Check if user can access dashboard (creator or shared user)"""
        try:
            dashboard = await self.collection.find_one({
                "_id": ObjectId(dashboard_id),
                "$or": [
                    {"created_by": user_uid},
                    {"shared_users": user_email}
                ]
            })
            return dashboard is not None
        except Exception as e:
            logger.error(f"Error checking dashboard access for user {user_uid}: {e}")
            return False
    
    async def is_user_creator(self, dashboard_id: str, user_uid: str) -> bool:
        """Check if user is creator of dashboard"""
        try:
            dashboard = await self.collection.find_one({
                "_id": ObjectId(dashboard_id),
                "created_by": user_uid
            })
            return dashboard is not None
        except Exception as e:
            logger.error(f"Error checking dashboard creator for user {user_uid}: {e}")
            return False


class TaskRepository(BaseRepository):
    """Repository for Task operations"""
    
    def __init__(self):
        super().__init__("tasks")
    
    async def create_task(self, task_data: TaskCreate, user_id: str, dashboard_id: str) -> Optional[TaskDocument]:
        """Create a new task"""
        try:
            task_doc = TaskDocument(
                title=task_data.title,
                description=task_data.description,
                priority=task_data.priority,
                category=task_data.category,
                due_date=task_data.due_date,
                has_checklist=task_data.has_checklist,
                checklist_items=task_data.checklist_items,
                user_id=user_id,
                dashboard_id=dashboard_id,
                completed=False,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            
            result = await self.collection.insert_one(task_doc.dict(by_alias=True))
            task_doc.id = result.inserted_id
            return task_doc
            
        except Exception as e:
            logger.error(f"Error creating task: {e}")
            return None
    
    async def get_task_by_id(self, task_id: str) -> Optional[TaskDocument]:
        """Get task by ID"""
        try:
            task_data = await self.collection.find_one({"_id": ObjectId(task_id)})
            if task_data:
                return TaskDocument(**task_data)
            return None
        except Exception as e:
            logger.error(f"Error getting task {task_id}: {e}")
            return None
    
    async def get_dashboard_tasks(self, dashboard_id: str, user_id: str, 
                                 completed: Optional[bool] = None,
                                 category: Optional[str] = None,
                                 priority: Optional[str] = None,
                                 sort_by: str = "created_at",
                                 sort_order: str = "desc",
                                 skip: int = 0, limit: int = 100) -> List[TaskDocument]:
        """Get tasks for a dashboard filtered by user_id with optional filters and sorting"""
        try:
            query = {"dashboard_id": dashboard_id, "user_id": user_id}
            
            if completed is not None:
                query["completed"] = completed
            if category:
                query["category"] = category
            if priority:
                query["priority"] = priority
            
            # Determine sort direction
            sort_direction = -1 if sort_order == "desc" else 1
            
            # Handle different sort fields
            if sort_by in ["created_at", "updated_at", "due_date", "title"]:
                cursor = self.collection.find(query).skip(skip).limit(limit).sort(sort_by, sort_direction)
            else:
                # Default to created_at for unsupported sort fields
                cursor = self.collection.find(query).skip(skip).limit(limit).sort("created_at", -1)
            
            tasks = []
            async for task_data in cursor:
                tasks.append(TaskDocument(**task_data))
            return tasks
        except Exception as e:
            logger.error(f"Error getting tasks for dashboard {dashboard_id}: {e}")
            return []
    
    async def get_all_dashboard_tasks(self, dashboard_id: str,
                                     completed: Optional[bool] = None,
                                     category: Optional[str] = None,
                                     priority: Optional[str] = None,
                                     sort_by: str = "created_at",
                                     sort_order: str = "desc",
                                     skip: int = 0, limit: int = 100) -> List[TaskDocument]:
        """Get ALL tasks for a dashboard (regardless of user_id) with optional filters and sorting"""
        try:
            query = {"dashboard_id": dashboard_id}
            
            if completed is not None:
                query["completed"] = completed
            if category:
                query["category"] = category
            if priority:
                query["priority"] = priority
            
            # Determine sort direction
            sort_direction = -1 if sort_order == "desc" else 1
            
            # Handle different sort fields
            if sort_by in ["created_at", "updated_at", "due_date", "title"]:
                cursor = self.collection.find(query).skip(skip).limit(limit).sort(sort_by, sort_direction)
            else:
                # Default to created_at for unsupported sort fields
                cursor = self.collection.find(query).skip(skip).limit(limit).sort("created_at", -1)
            
            tasks = []
            async for task_data in cursor:
                tasks.append(TaskDocument(**task_data))
            return tasks
        except Exception as e:
            logger.error(f"Error getting all tasks for dashboard {dashboard_id}: {e}")
            return []
    
    async def update_task(self, task_id: str, task_update: TaskUpdate) -> Optional[TaskDocument]:
        """Update task"""
        try:
            update_data = task_update.dict(exclude_unset=True)
            if not update_data:
                return await self.get_task_by_id(task_id)
            
            update_data["updated_at"] = datetime.now(timezone.utc)
            
            result = await self.collection.update_one(
                {"_id": ObjectId(task_id)},
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                return await self.get_task_by_id(task_id)
            return None
            
        except Exception as e:
            logger.error(f"Error updating task {task_id}: {e}")
            return None
    
    async def delete_task(self, task_id: str) -> bool:
        """Delete task"""
        try:
            result = await self.collection.delete_one({"_id": ObjectId(task_id)})
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Error deleting task {task_id}: {e}")
            return False
    
    async def search_tasks(self, user_id: str, search_query: str, skip: int = 0, limit: int = 50) -> List[TaskDocument]:
        """Search tasks by title and description"""
        try:
            cursor = self.collection.find({
                "user_id": user_id,
                "$text": {"$search": search_query}
            }).skip(skip).limit(limit).sort("created_at", -1)
            
            tasks = []
            async for task_data in cursor:
                tasks.append(TaskDocument(**task_data))
            return tasks
        except Exception as e:
            logger.error(f"Error searching tasks for user {user_id}: {e}")
            return []


class CategoryRepository(BaseRepository):
    """Repository for Category operations"""
    
    def __init__(self):
        super().__init__("categories")
    
    async def create_category(self, category_data: CategoryCreate, user_id: str, dashboard_id: str) -> Optional[CategoryDocument]:
        """Create a new custom category"""
        try:
            category_doc = CategoryDocument(
                name=category_data.name,
                color=category_data.color,
                user_id=user_id,
                dashboard_id=dashboard_id,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            
            result = await self.collection.insert_one(category_doc.dict(by_alias=True))
            category_doc.id = result.inserted_id
            return category_doc
            
        except DuplicateKeyError:
            logger.error(f"Category with name {category_data.name} already exists in dashboard {dashboard_id}")
            return None
        except Exception as e:
            logger.error(f"Error creating category: {e}")
            return None
    
    async def get_category_by_id(self, category_id: str) -> Optional[CategoryDocument]:
        """Get category by ID"""
        try:
            category_data = await self.collection.find_one({"_id": ObjectId(category_id)})
            if category_data:
                return CategoryDocument(**category_data)
            return None
        except Exception as e:
            logger.error(f"Error getting category {category_id}: {e}")
            return None
    
    async def get_dashboard_categories(self, dashboard_id: str) -> List[CategoryDocument]:
        """Get all categories for a dashboard"""
        try:
            cursor = self.collection.find({"dashboard_id": dashboard_id}).sort("name", 1)
            categories = []
            async for category_data in cursor:
                categories.append(CategoryDocument(**category_data))
            return categories
        except Exception as e:
            logger.error(f"Error getting categories for dashboard {dashboard_id}: {e}")
            return []
    
    async def update_category(self, category_id: str, category_update: CategoryUpdate) -> Optional[CategoryDocument]:
        """Update category (all categories in DB are custom)"""
        try:
            category = await self.get_category_by_id(category_id)
            if not category:
                return None
            
            update_data = category_update.dict(exclude_unset=True)
            if not update_data:
                return category
            
            update_data["updated_at"] = datetime.now(timezone.utc)
            
            result = await self.collection.update_one(
                {"_id": ObjectId(category_id)},
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                return await self.get_category_by_id(category_id)
            return None
            
        except Exception as e:
            logger.error(f"Error updating category {category_id}: {e}")
            return None
    
    async def delete_category(self, category_id: str) -> bool:
        """Delete category (all categories in DB are custom)"""
        try:
            result = await self.collection.delete_one({
                "_id": ObjectId(category_id)
            })
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Error deleting category {category_id}: {e}")
            return False