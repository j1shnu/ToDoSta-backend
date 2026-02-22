"""
FastAPI Backend Application Entry Point
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.openapi.utils import get_openapi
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
    allow_headers=["Content-Type", "Authorization", "X-API-Key"],
)

# Add GZip compression for responses
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Add rate limiting middleware
app.add_middleware(RateLimitMiddleware)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Add security headers to all responses."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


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


def custom_openapi():
    """
    Custom OpenAPI schema generator that adds API Key security scheme
    and marks all secured endpoints as accepting both Bearer and API Key auth.
    """
    if app.openapi_schema:
        return app.openapi_schema
    
    # Generate base OpenAPI schema
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    
    # Ensure components.securitySchemes exists
    if "components" not in openapi_schema:
        openapi_schema["components"] = {}
    if "securitySchemes" not in openapi_schema["components"]:
        openapi_schema["components"]["securitySchemes"] = {}
    
    # Add API Key security scheme
    openapi_schema["components"]["securitySchemes"]["APIKey"] = {
        "type": "apiKey",
        "in": "header",
        "name": "X-API-Key",
        "description": "API key authentication via X-API-Key header"
    }
    
    # For every operation that has HTTPBearer security, add APIKey as alternative
    paths = openapi_schema.get("paths", {})
    for path, path_item in paths.items():
        for method, operation in path_item.items():
            if not isinstance(operation, dict):
                continue
            
            # Check if operation has security requirements
            if "security" in operation:
                security_list = operation["security"]
                
                # Check if HTTPBearer is already in the security list
                has_http_bearer = any(
                    "HTTPBearer" in sec_req for sec_req in security_list
                )
                
                # If HTTPBearer is present, add APIKey as an alternative
                if has_http_bearer:
                    # Check if APIKey is already present
                    has_api_key = any(
                        "APIKey" in sec_req for sec_req in security_list
                    )
                    
                    if not has_api_key:
                        # Add APIKey as a new security requirement (OR semantics)
                        security_list.append({"APIKey": []})
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


# Override OpenAPI schema generation
app.openapi = custom_openapi

