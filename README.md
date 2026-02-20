# TodoSta Backend API

A production-ready FastAPI backend with MongoDB Atlas for the ToDoSta PWA application. Features include task management, dashboard organization, real-time WebSocket updates, and flexible authentication options.

## Features

### Core Functionality
- **Task Management** - Create, read, update, and delete tasks with priorities, due dates, and checklist items
- **Dashboard Organization** - Organize tasks into multiple dashboards with sharing capabilities
- **Categories** - Color-coded categories for visual task organization
- **Real-time Updates** - WebSocket support for live task and dashboard updates

### Authentication & Security
- **JWT Authentication** - Access and refresh token-based authentication
- **API Key Authentication** - Programmatic access with granular scope control
- **Password Security** - Bcrypt hashing with strength validation
- **Rate Limiting** - Configurable request rate limiting (60 req/min default)
- **Token Blacklisting** - Logout support with token invalidation
- **Scope-based Access** - Fine-grained permissions (READ, WRITE, DELETE, TASKS_ONLY, DASHBOARDS_ONLY)

## Project Structure

```
ToDoSta-backend/
├── app/
│   ├── core/               # Configuration, security, logging
│   ├── database/           # MongoDB connection and repositories
│   ├── middleware/         # Auth and rate limiting middleware
│   ├── models/             # Pydantic schemas and MongoDB documents
│   ├── routers/            # API endpoints
│   ├── services/           # Business logic
│   ├── utils/              # Utilities and scope validators
│   └── websocket/          # WebSocket connection management
├── main.py                 # FastAPI application entry point
├── run.py                  # Development server runner
├── pyproject.toml          # Project configuration
├── uv.lock                 # Locked dependencies
└── .env.example            # Environment template
```

## Prerequisites

- Python 3.12 or higher
- [uv](https://docs.astral.sh/uv/) - Fast Python package manager
- MongoDB (local or Atlas)

Install uv:
```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Or with pip
pip install uv
```

## Setup

1. Clone the repository and navigate to the project directory

2. Install dependencies:
   ```bash
   uv sync --dev
   ```

3. Copy `.env.example` to `.env` and configure:
   ```bash
   cp .env.example .env
   ```

4. Start the development server:
   ```bash
   uv run python run.py
   ```

The API will be available at `http://localhost:8000` with interactive documentation at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MONGODB_URL` | MongoDB connection string | `mongodb://localhost:27017` |
| `DATABASE_NAME` | MongoDB database name | `todoapp` |
| `JWT_SECRET_KEY` | Secret key for JWT signing | (required) |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Access token expiry | `30` |
| `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token expiry | `7` |
| `BCRYPT_ROUNDS` | Password hashing rounds | `12` |
| `RATE_LIMIT_PER_MINUTE` | API rate limit | `60` |
| `ALLOWED_ORIGINS` | CORS origins (comma-separated) | `http://localhost:3000` |
| `ENVIRONMENT` | Environment mode | `development` |

## API Endpoints

### Authentication (`/auth`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Register new user (auto-creates default dashboard) |
| POST | `/auth/login` | Login with email/password |
| POST | `/auth/refresh` | Refresh access token |
| POST | `/auth/logout` | Logout (blacklist token) |
| GET | `/auth/me` | Get current user info |
| POST | `/auth/api-keys` | Create API key |
| GET | `/auth/api-keys` | List user's API keys |
| DELETE | `/auth/api-keys/{id}` | Revoke API key |

### Users (`/users`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/users/profile` | Get user profile |
| PUT | `/users/profile` | Update user profile |

### Dashboards (`/dashboards`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/dashboards` | List user's dashboards |
| POST | `/dashboards` | Create dashboard |
| GET | `/dashboards/{id}` | Get dashboard details |
| PUT | `/dashboards/{id}` | Update dashboard |
| DELETE | `/dashboards/{id}` | Delete dashboard |
| POST | `/dashboards/{id}/share` | Share dashboard with user |
| DELETE | `/dashboards/{id}/share/{email}` | Remove shared user |

### Tasks (`/tasks`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/tasks` | List tasks (with filtering/pagination) |
| POST | `/tasks` | Create task |
| GET | `/tasks/{id}` | Get task details |
| PUT | `/tasks/{id}` | Update task |
| DELETE | `/tasks/{id}` | Delete task |
| PATCH | `/tasks/{id}/complete` | Toggle task completion |
| POST | `/tasks/{id}/checklist` | Add checklist item |
| PUT | `/tasks/{id}/checklist/{item_id}` | Update checklist item |
| DELETE | `/tasks/{id}/checklist/{item_id}` | Delete checklist item |

### Categories (`/categories`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/categories` | List categories |
| POST | `/categories` | Create category |
| GET | `/categories/{id}` | Get category |
| PUT | `/categories/{id}` | Update category |
| DELETE | `/categories/{id}` | Delete category |

### WebSocket (`/ws`)

Connect to `ws://localhost:8000/ws` for real-time updates. Requires JWT authentication via query parameter:
```
ws://localhost:8000/ws?token=<access_token>
```

## Authentication

### Using JWT Tokens

```bash
# Register
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "Password123", "name": "John Doe"}'

# Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "Password123"}'

# Use access token
curl -X GET http://localhost:8000/auth/me \
  -H "Authorization: Bearer <access_token>"
```

### Using API Keys

```bash
# Create API key (via authenticated request)
curl -X POST http://localhost:8000/auth/api-keys \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"name": "My API Key", "scope": ["read", "write"]}'

# Use API key
curl -X GET http://localhost:8000/tasks \
  -H "X-API-Key: <api_key>"
```

### API Key Scopes

| Scope | Description |
|-------|-------------|
| `read` | Read-only access |
| `write` | Read + Create + Update |
| `delete` | Full access including delete |
| `tasks_only` | All operations on tasks only |
| `dashboards_only` | All operations on dashboards only |

## Development Commands

```bash
# Install dependency
uv add package-name

# Install dev dependency
uv add --dev package-name

# Run development server
uv run python run.py

# Run with uvicorn directly
uv run uvicorn main:app --reload

# Run tests
uv run pytest

# Update dependencies
uv lock --upgrade && uv sync
```

## Data Models

### Task
- Title, Description, Priority (Low/Medium/High)
- Due date with validation
- Checklist items with completion tracking
- Category assignment
- Dashboard association

### Dashboard
- Name, creation timestamp
- Shared users (email-based)
- Default dashboard per user

### Category
- Name, Color (hex code)
- Per-dashboard organization

## Security Features

- **Rate Limiting**: 60 requests per minute (configurable)
- **Token Blacklisting**: Invalidate tokens on logout
- **Password Validation**: Minimum 8 chars, letter + number required
- **Input Validation**: Pydantic models with comprehensive validation
- **CORS**: Configurable allowed origins
- **Production Mode**: Disables interactive docs in production

## Production Deployment

For production, set:
```
ENVIRONMENT=production
JWT_SECRET_KEY=<strong-random-key>
```

In production mode:
- API docs disabled (`/docs`, `/redoc`)
- Only `/openapi.json` available
- Enhanced security headers

## OpenClaw Integration

This API is designed to work with [OpenClaw](https://github.com/openclaw-ai/openclaw) and other AI agents that consume OpenAPI specifications.

### OpenClaw Skill

An OpenClaw skill document is available at [`skills/todosta-api/SKILL.md`](skills/todosta-api/SKILL.md). This document provides:
- API discovery instructions
- Authentication guidance (API keys vs Bearer tokens)
- Scope-based access control details
- Common workflow examples
- Best practices for automation

### Setting Up for OpenClaw

1. **Set the base URL environment variable**:
   ```bash
   export TODOSTA_API_BASE_URL=http://localhost:8000  # or your production URL
   ```

2. **Create an API key** (recommended for automation):
   ```bash
   # First, authenticate with Bearer token
   curl -X POST $TODOSTA_API_BASE_URL/auth/login \
     -H "Content-Type: application/json" \
     -d '{"email": "your@email.com", "password": "yourpassword"}'
   
   # Then create an API key with appropriate scopes
   curl -X POST $TODOSTA_API_BASE_URL/auth/api-keys \
     -H "Authorization: Bearer <access_token>" \
     -H "Content-Type: application/json" \
     -d '{"name": "OpenClaw Key", "scope": ["read", "write"]}'
   ```

3. **Use the API key**:
   ```bash
   export TODOSTA_API_KEY=<tdsk_...>  # From the API key creation response
   ```

4. **OpenClaw will automatically discover**:
   - OpenAPI spec at `${TODOSTA_API_BASE_URL}/openapi.json`
   - Skill documentation at `skills/todosta-api/SKILL.md`
   - Both authentication methods (Bearer and API Key)

### API Key Scopes for Automation

When creating API keys for OpenClaw or other automation tools, use the least-privilege principle:
- **Read-only operations**: `["read"]`
- **Task management**: `["tasks_only"]` or `["read", "write"]`
- **Dashboard management**: `["dashboards_only"]` or `["read", "write"]`
- **Full access**: `["delete"]` (use sparingly)

See [`skills/todosta-api/SKILL.md`](skills/todosta-api/SKILL.md) for detailed scope explanations and workflow examples.

## License

MIT License
