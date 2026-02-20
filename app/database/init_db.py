"""
Database initialization utilities
"""
import logging
from typing import Optional
from datetime import datetime

from app.database.connection import get_database
from app.models import UserDocument, DashboardDocument

logger = logging.getLogger(__name__)


async def create_default_dashboard_for_user(user_uid: str, user_name: str) -> Optional[str]:
    """
    Create a default dashboard for a new user
    
    Args:
        user_uid: User's unique identifier
        user_name: User's display name
        
    Returns:
        Dashboard ID if created successfully, None otherwise
    """
    database = get_database()
    if database is None:
        logger.error("Database not available")
        return None
    
    try:
        # Create default dashboard
        dashboard_doc = DashboardDocument(
            name=f"{user_name}'s Dashboard",
            owners=[user_uid],  # Add user to owners list
            created_by=user_uid,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        # Insert dashboard
        result = await database.dashboards.insert_one(dashboard_doc.dict(by_alias=True))
        dashboard_id = str(result.inserted_id)
        
        # Note: Default categories are created lazily when tasks are created
        
        logger.info(f"Default dashboard created for user {user_uid}: {dashboard_id}")
        return dashboard_id
        
    except Exception as e:
        logger.error(f"Error creating default dashboard for user {user_uid}: {e}")
        return None


async def ensure_user_has_dashboard(user_uid: str, user_name: str) -> bool:
    """
    Ensure user has at least one dashboard, create default if none exists
    
    Args:
        user_uid: User's unique identifier
        user_name: User's display name
        
    Returns:
        True if user has dashboard(s), False otherwise
    """
    database = get_database()
    if database is None:
        logger.error("Database not available")
        return False
    
    try:
        # Check if user has any dashboards
        dashboard_count = await database.dashboards.count_documents({"owners": user_uid})
        
        if dashboard_count == 0:
            # Create default dashboard
            dashboard_id = await create_default_dashboard_for_user(user_uid, user_name)
            return dashboard_id is not None
        
        return True
        
    except Exception as e:
        logger.error(f"Error checking user dashboards for {user_uid}: {e}")
        return False


async def cleanup_user_data(user_uid: str) -> bool:
    """
    Clean up all user data when a user is deleted
    
    Args:
        user_uid: User's unique identifier
        
    Returns:
        True if cleanup successful, False otherwise
    """
    database = get_database()
    if database is None:
        logger.error("Database not available")
        return False
    
    try:
        # Get user's dashboards
        user_dashboards = await database.dashboards.find({"owners": user_uid}).to_list(None)
        dashboard_ids = [str(dashboard["_id"]) for dashboard in user_dashboards]
        
        # Delete user's tasks
        await database.tasks.delete_many({"user_id": user_uid})
        
        # Delete user's custom categories
        await database.categories.delete_many({"user_id": user_uid})
        
        # Delete user's API keys
        await database.api_keys.delete_many({"user_uid": user_uid})
        
        # Handle dashboards
        for dashboard in user_dashboards:
            if len(dashboard["owners"]) == 1:
                # User is the only owner, delete the dashboard and all its categories
                await database.dashboards.delete_one({"_id": dashboard["_id"]})
                await database.categories.delete_many({
                    "dashboard_id": str(dashboard["_id"])
                })
            else:
                # Remove user from owners list
                await database.dashboards.update_one(
                    {"_id": dashboard["_id"]},
                    {"$pull": {"owners": user_uid}}
                )
        
        # Delete user document
        await database.users.delete_one({"uid": user_uid})
        
        logger.info(f"User data cleanup completed for {user_uid}")
        return True
        
    except Exception as e:
        logger.error(f"Error cleaning up user data for {user_uid}: {e}")
        return False


async def get_database_stats() -> dict:
    """
    Get database statistics
    
    Returns:
        Dictionary with collection counts and other stats
    """
    database = get_database()
    if database is None:
        return {"error": "Database not available"}
    
    try:
        stats = {
            "users": await database.users.count_documents({}),
            "dashboards": await database.dashboards.count_documents({}),
            "tasks": await database.tasks.count_documents({}),
            "categories": await database.categories.count_documents({}),
            "completed_tasks": await database.tasks.count_documents({"completed": True}),
            "pending_tasks": await database.tasks.count_documents({"completed": False}),
        }
        
        return stats
        
    except Exception as e:
        logger.error(f"Error getting database stats: {e}")
        return {"error": str(e)}