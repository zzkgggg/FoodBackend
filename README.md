# Goodmeal Monorepo (gRPC Only)

This repo hosts:
- `backend/`: gRPC backend (Python, SQLAlchemy, MySQL, Redis)
- `frontend/`: Ios App frontend 
- `docs/`: API docs (gRPC)

## Quick Start (Backend)

1) Prepare env vars
   - Copy `backend/.env.example` to `backend/.env` and edit fields (DB host, user, password, name, Redis, secret key).

2) Create uv virtual environment and install deps
   - Recommended commands:

```bash
cd /Users/zzk/workspace/FoodBackend/backend
uv venv .venv --prompt foodbackend
source .venv/bin/activate
uv pip install --python .venv/bin/python -r requirements.txt pytest
```

3) Init database (schema + seed)
   - `python backend/scripts/init_db.py`

4) Generate protobuf stubs
   - `python backend/scripts/gen_protos.py`

5) Run tests and start server
   - Recommended commands:

```bash
cd /Users/zzk/workspace/FoodBackend/backend
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m app.grpc_server
```

   - Default gRPC address: `0.0.0.0:50051`

### Health Check
- Service: `goodmeal.v1.HealthService`
- Method: `Check(HealthCheckRequest) -> HealthCheckResponse{ status: "SERVING" | "NOT_SERVING" }`

### Auth & Metadata
- Set `authorization: Bearer <JWT>` in gRPC metadata for methods that require auth.

## Services Overview

- `AuthService`: `GetCode`, `Register`, `Login`, `Logout`
- `UsersService`: `GetUser`, `UpdateMe`
- `FriendsService`: `ListFriends`, `AddFriend`, `AcceptFriend`, `DeleteFriend`
- `PostsService`: `CreatePost`, `Feed`, `GetPost`, `ReplyPost`
- `PointsService`: `GetMyPoints`
- `HealthService`: `Check`

## Dev Notes
- HTTP endpoints are disabled. FastAPI app is kept as a placeholder only.
- Run tests:
  - `python -m unittest backend/tests/test_grpc_basic.py`
  - `python -m unittest backend/tests/test_health.py`
