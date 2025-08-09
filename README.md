# Todo App FastAPI Backend

This is the FastAPI backend with MongoDB Atlas built for the ToDoSta PWA application.

## Project Structure

```
backend/
├── app/
│   ├── core/           # Core configuration and utilities
│   ├── database/       # Database connection and utilities
│   ├── middleware/     # Custom middleware
│   ├── models/         # Database models
│   ├── routers/        # API route handlers
│   ├── services/       # Business logic services
│   └── utils/          # Utility functions
├── main.py             # FastAPI application entry point
├── run.py              # Development server runner
├── setup.py            # Setup script for development
├── pyproject.toml      # Project configuration and dependencies
├── uv.lock             # Locked dependency versions
└── .env.example        # Environment variables example
```

## Prerequisites

- Python 3.12 or higher
- [uv](https://docs.astral.sh/uv/) - Fast Python package manager

Install uv if you haven't already:
```bash
# On macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# On Windows
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Or with pip
pip install uv
```

## Setup

1. Clone the repository and navigate to the project directory

2. Install dependencies and create virtual environment:
   ```bash
   uv sync --dev
   ```

3. Update the `.env` file with your actual configuration values

4. Start the development server:
   ```bash
   uv run python run.py
   ```

The API will be available at `http://localhost:8000` with interactive documentation at `http://localhost:8000/docs`.

## Environment Variables

Copy `.env.example` to `.env` and update the following variables:

- `MONGODB_URL`: MongoDB connection string
- `JWT_SECRET_KEY`: Secret key for JWT token signing
- `ALLOWED_ORIGINS`: Comma-separated list of allowed CORS origins

## Development

### Common Commands

```bash
# Install new dependency
uv add package-name

# Install development dependency
uv add --dev package-name

# Remove dependency
uv remove package-name

# Run the development server (with auto-reload)
uv run python run.py

# Run the server directly with uvicorn
uv run uvicorn main:app --reload

# Run tests
uv run pytest

# Update dependencies
uv lock --upgrade
uv sync
```

### Development Features

- The server runs with auto-reload enabled in development mode
- API documentation is available at `/docs` (Swagger UI) and `/redoc`
- Health check endpoint is available at `/health`
- Virtual environment is automatically managed by uv

## Dependencies

Dependencies are managed in `pyproject.toml`:

### Main Dependencies
- **FastAPI**: Modern, fast web framework for building APIs
- **Motor**: Async MongoDB driver for MongoDB Atlas
- **Pydantic**: Data validation and settings management
- **python-jose**: JWT token handling with cryptography
- **passlib**: Password hashing with bcrypt
- **uvicorn**: ASGI server for running the application
- **websockets**: WebSocket support for real-time features

### Development Dependencies
- **pytest**: Testing framework
- **pytest-asyncio**: Async testing support

All dependencies are locked in `uv.lock` for reproducible builds.