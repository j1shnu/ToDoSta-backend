---
name: TodoSta API
description: FastAPI backend for TodoSta PWA application - task management, dashboards, and real-time collaboration
metadata:
  openclaw:
    requires:
      env:
        - TODOSTA_API_BASE_URL
    primaryEnv: TODOSTA_API_BASE_URL
---

# TodoSta API Skill

## Discovery

The TodoSta API exposes an OpenAPI specification at `${TODOSTA_API_BASE_URL}/openapi.json`. Use this specification to discover available endpoints, request/response schemas, and authentication requirements.

**Base URL**: Set the `TODOSTA_API_BASE_URL` environment variable (e.g., `http://localhost:8000` for local development, or your production URL).

## Authentication

The API supports two authentication methods:

### 1. API Key (Recommended for Automation)

**Header**: `X-API-Key: <tdsk_...>`

API keys are preferred for automated access because they:
- Don't expire unless explicitly set with an expiration date
- Support granular scope-based permissions
- Can be revoked independently without affecting other sessions

**Creating an API Key**:
1. First, authenticate with Bearer token (see below) or use an existing API key with appropriate permissions
2. POST to `/auth/api-keys` with:
   ```json
   {
     "name": "My Automation Key",
     "scope": ["read", "write"],
     "expires_in_days": null  // Optional: set expiration
   }
   ```
3. **Important**: The raw API key (`raw_key` field) is only shown once on creation. Store it securely.

**API Key Format**: All user API keys start with the prefix `tdsk_` followed by a secure random string.

### 2. Bearer Token (Alternative)

**Header**: `Authorization: Bearer <access_token>`

Bearer tokens are obtained via `/auth/login` and provide full access (no scope restrictions). They expire after 30 minutes by default and require refresh tokens for extended sessions.

**Obtaining a Bearer Token**:
1. POST to `/auth/login` with email and password
2. Use the `access_token` from the response
3. Refresh using `/auth/refresh` when the token expires

## API Key Scopes & Guardrails

API keys support granular scope-based access control. **Always use the least-privilege principle** - only request the minimum scopes needed for your use case.

### Available Scopes

| Scope | Permissions | Use Case |
|-------|------------|---------|
| `read` | Read-only access (GET requests) | Viewing dashboards, tasks, categories |
| `write` | Read + Create + Update | Creating and modifying tasks/dashboards |
| `delete` | Full access including delete | Complete management access |
| `tasks_only` | All operations on tasks only | Task automation without dashboard access |
| `dashboards_only` | All operations on dashboards only | Dashboard management without task access |

### Scope Hierarchy

- `delete` scope includes all permissions (read, write, delete)
- `write` scope includes read and write (but not delete)
- `read` scope is read-only
- `tasks_only` and `dashboards_only` provide full access within their domain

### Scope Enforcement

- Endpoints that require write operations (POST, PUT, PATCH) check for `write` or `delete` scope
- Delete operations require `delete` scope
- Read operations work with any scope that includes read access
- Scope violations return `403 Forbidden` with a descriptive error message

**Example**: An API key with `["read"]` scope can:
- ✅ GET `/dashboards` - List dashboards
- ✅ GET `/tasks/dashboards/{id}/tasks` - List tasks
- ❌ POST `/tasks/dashboards/{id}/tasks` - Returns 403 (requires `write` scope)
- ❌ DELETE `/tasks/{id}` - Returns 403 (requires `delete` scope)

## Operational Constraints

### Rate Limiting

The API enforces rate limiting (default: 60 requests per minute per IP/user). To avoid hitting limits:
- **Avoid tight loops**: Don't make rapid sequential requests
- **Use pagination**: List endpoints support `skip` and `limit` parameters
- **Batch operations**: When possible, use bulk endpoints or combine operations

### Pagination

All list endpoints support pagination:
- `skip`: Number of items to skip (default: 0)
- `limit`: Maximum items to return (default varies, max: 1000)

**Example**: `GET /tasks/dashboards/{dashboard_id}/tasks?skip=0&limit=50`

### Error Handling

- `401 Unauthorized`: Invalid or missing authentication
- `403 Forbidden`: Valid authentication but insufficient scope/permissions
- `404 Not Found`: Resource doesn't exist or user lacks access
- `429 Too Many Requests`: Rate limit exceeded
- `422 Validation Error`: Invalid request data (check error details)

## Common Workflows

### Workflow 1: Find Dashboard → List Tasks → Create Task → Mark Complete

```bash
# 1. List dashboards to find the target dashboard
GET /dashboards
# Response includes dashboard IDs

# 2. List tasks in the dashboard
GET /tasks/dashboards/{dashboard_id}/tasks

# 3. Create a new task
POST /tasks/dashboards/{dashboard_id}/tasks
{
  "title": "Complete project documentation",
  "description": "Write API documentation",
  "priority": "high",
  "due_date": "2024-12-31T23:59:59Z"
}

# 4. Mark task as complete
PATCH /tasks/{task_id}/complete
```

### Workflow 2: Search Tasks by Query

```bash
# Search across all user's tasks
GET /tasks/search?q=documentation&limit=20

# Filter by completion status
GET /tasks/dashboards/{dashboard_id}/tasks?completed=false&priority=high

# Sort results
GET /tasks/dashboards/{dashboard_id}/tasks?sort_by=due_date&sort_order=asc
```

### Workflow 3: Dashboard Management

```bash
# Create a new dashboard
POST /dashboards
{
  "name": "Project Alpha"
}

# Share dashboard with another user
POST /dashboards/{dashboard_id}/share
{
  "email": "collaborator@example.com"
}

# List shared users
GET /dashboards/{dashboard_id}
# Response includes shared_users array
```

## Best Practices

1. **Use API Keys for Automation**: Bearer tokens expire; API keys are better for long-running automation
2. **Least Privilege**: Request only the scopes you need (`read` for read-only operations, `write` for modifications)
3. **Handle Errors Gracefully**: Check status codes and error messages; 403 means scope issue, 401 means auth issue
4. **Respect Rate Limits**: Implement exponential backoff if you hit 429 errors
5. **Use Pagination**: Don't fetch all data at once; use `skip`/`limit` for large datasets
6. **Store API Keys Securely**: Never commit API keys to version control; use environment variables or secure secret management

## OpenAPI Specification

The complete API specification is available at:
```
${TODOSTA_API_BASE_URL}/openapi.json
```

This specification includes:
- All available endpoints
- Request/response schemas
- Authentication requirements (both Bearer and API Key)
- Error response formats
- Query parameters and filters

Use this specification to generate API clients or understand the full API surface.
