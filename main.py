"""
FastAPI Backend Application Entry Point
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.logging import setup_logging
from app.database.connection import connect_to_mongo, close_mongo_connection
from app.middleware.rate_limit import RateLimitMiddleware

# Setup logging
setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown events
    """
    # Startup
    await connect_to_mongo()
    yield
    # Shutdown
    await close_mongo_connection()


# Create FastAPI application instance
if settings.ENVIRONMENT == "production":
    app = FastAPI(
        title="Todo App API",
        description="FastAPI backend for Todo PWA application",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
        openapi_url="/openapi.json",  # Keep OpenAPI spec available for OpenClaw/agents
        lifespan=lifespan
    )
else:
    app = FastAPI(
        title="Todo App API",
        description="FastAPI backend for Todo PWA application",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan
    )

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Add rate limiting middleware
app.add_middleware(RateLimitMiddleware)


@app.get("/")
async def root():
    """
    Root endpoint for health check
    """
    return {"message": "Todo App API is running", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    """
    Health check endpoint
    """
    return {"status": "healthy", "service": "todo-api"}


# Include API routers
from app.routers import auth, users, dashboards, tasks, categories, websocket
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(dashboards.router)
app.include_router(tasks.router)
app.include_router(categories.router)
app.include_router(websocket.router)


