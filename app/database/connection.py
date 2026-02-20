"""
MongoDB database connection management with connection pooling and initialization
"""
import logging
from typing import Optional, Any

try:
    from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
    from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
    from pymongo import IndexModel, ASCENDING, TEXT
    MOTOR_AVAILABLE = True
except ImportError as e:
    MOTOR_AVAILABLE = False
    AsyncIOMotorClient = None
    AsyncIOMotorDatabase = None
    ConnectionFailure = Exception
    ServerSelectionTimeoutError = Exception
    IndexModel = None
    ASCENDING = None
    TEXT = None

from app.core.config import settings

logger = logging.getLogger(__name__)

# Global database client and database instances
client: Optional[AsyncIOMotorClient] = None
database: Optional[AsyncIOMotorDatabase] = None


async def connect_to_mongo():
    """
    Create database connection with connection pooling
    """
    global client, database
    
    if not MOTOR_AVAILABLE:
        logger.warning("Motor/PyMongo not available, skipping database connection")
        return
    
    try:
        # Create client with connection pooling configuration
        client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            maxPoolSize=50,  # Maximum number of connections in the pool
            minPoolSize=10,  # Minimum number of connections in the pool
            maxIdleTimeMS=30000,  # Close connections after 30 seconds of inactivity
            serverSelectionTimeoutMS=5000,  # 5 second timeout for server selection
            connectTimeoutMS=10000,  # 10 second connection timeout
            socketTimeoutMS=20000,  # 20 second socket timeout
        )
        
        database = client[settings.DATABASE_NAME]
        
        # Test the connection
        await client.admin.command('ping')
        logger.info(f"Connected to MongoDB at {settings.MONGODB_URL}")
        
        # Initialize database indexes
        await create_indexes()
        logger.info("Database indexes created successfully")
        
    except (ConnectionFailure, ServerSelectionTimeoutError) as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error connecting to MongoDB: {e}")
        raise


async def close_mongo_connection():
    """
    Close database connection
    """
    global client
    if client:
        client.close()
        logger.info("Disconnected from MongoDB")


def get_database() -> Optional[AsyncIOMotorDatabase]:
    """
    Get database instance
    """
    return database


async def create_indexes():
    """
    Create database indexes for optimal query performance
    """
    if database is None:
        logger.warning("Database not initialized, skipping index creation")
        return
    
    try:
        # Users collection indexes
        users_indexes = [
            IndexModel([("uid", ASCENDING)], unique=True),
            IndexModel([("email", ASCENDING)], unique=True),
            IndexModel([("created_at", ASCENDING)]),
        ]
        await database.users.create_indexes(users_indexes)
        
        # API Keys collection indexes
        api_keys_indexes = [
            IndexModel([("user_uid", ASCENDING)]),
            IndexModel([("is_active", ASCENDING)]),
            IndexModel([("prefix", ASCENDING)], unique=True),  # Fast lookup by key prefix
            IndexModel([("expires_at", ASCENDING)]),  # For cleaning up expired keys
        ]
        await database.api_keys.create_indexes(api_keys_indexes)
        
        # Dashboards collection indexes
        dashboards_indexes = [
            IndexModel([("owners", ASCENDING)]),
            IndexModel([("created_by", ASCENDING)]),
            IndexModel([("shared_users", ASCENDING)]),  # For querying dashboards shared with a user
            IndexModel([("created_at", ASCENDING)]),
        ]
        await database.dashboards.create_indexes(dashboards_indexes)
        
        # Tasks collection indexes
        tasks_indexes = [
            IndexModel([("user_id", ASCENDING)]),
            IndexModel([("dashboard_id", ASCENDING)]),
            IndexModel([("user_id", ASCENDING), ("dashboard_id", ASCENDING)]),
            IndexModel([("dashboard_id", ASCENDING), ("completed", ASCENDING)]),  # For filtering by dashboard and completion status
            IndexModel([("dashboard_id", ASCENDING), ("user_id", ASCENDING), ("completed", ASCENDING)]),  # For complex queries
            IndexModel([("completed", ASCENDING)]),
            IndexModel([("priority", ASCENDING)]),
            IndexModel([("category", ASCENDING)]),
            IndexModel([("due_date", ASCENDING)]),
            IndexModel([("created_at", ASCENDING)]),
            IndexModel([("updated_at", ASCENDING)]),
            # Text index for searching task titles and descriptions
            IndexModel([("title", TEXT), ("description", TEXT)]),
        ]
        await database.tasks.create_indexes(tasks_indexes)
        
        # Categories collection indexes
        categories_indexes = [
            IndexModel([("dashboard_id", ASCENDING)]),
            IndexModel([("user_id", ASCENDING)]),
            IndexModel([("dashboard_id", ASCENDING), ("name", ASCENDING)], unique=True),
        ]
        await database.categories.create_indexes(categories_indexes)
        
        logger.info("All database indexes created successfully")
        
    except Exception as e:
        logger.error(f"Error creating database indexes: {e}")
        raise


def get_default_categories():
    """
    Get the list of default categories that should be available in the frontend.
    These are not automatically created in the database but are available for selection.
    """
    return [
        {"name": "Work", "color": "#10B981"},
        {"name": "Personal", "color": "#3B82F6"},
        {"name": "Health", "color": "#EF4444"},
        {"name": "Shopping", "color": "#F59E0B"},
        {"name": "Grocery", "color": "#22C55E"},
        {"name": "Ideas", "color": "#8B5CF6"},
        {"name": "Travel", "color": "#06B6D4"},
        {"name": "Goals", "color": "#F97316"},
    ]


# Note: Default categories are no longer created in the database.
# They are only provided via the /api/categories/defaults endpoint for frontend use.