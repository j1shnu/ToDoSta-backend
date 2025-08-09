"""
Database connection and utilities
"""
from .connection import (
    connect_to_mongo,
    close_mongo_connection,
    get_database,
    create_indexes,
    get_default_categories
)
from .init_db import (
    create_default_dashboard_for_user,
    ensure_user_has_dashboard,
    cleanup_user_data,
    get_database_stats
)
from .repositories import (
    UserRepository,
    DashboardRepository,
    TaskRepository,
    CategoryRepository
)

__all__ = [
    # Connection management
    "connect_to_mongo",
    "close_mongo_connection",
    "get_database",
    "create_indexes",
    "get_default_categories",
    # Database initialization
    "create_default_dashboard_for_user",
    "ensure_user_has_dashboard",
    "cleanup_user_data",
    "get_database_stats",
    # Repositories
    "UserRepository",
    "DashboardRepository",
    "TaskRepository",
    "CategoryRepository",
]