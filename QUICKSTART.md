# APEX Quick Start Guide

## Running APEX with Docker Compose (Recommended)

The fastest way to get APEX running is with Docker Compose, which orchestrates both the FastAPI backend and PostgreSQL database.

### Prerequisites

- Docker Desktop (or Docker + Docker Compose)
- 2GB free disk space

### Start the application

```bash
docker compose up --build
```

This command will:
1. Build the FastAPI backend image
2. Start PostgreSQL with persistent storage
3. Start the FastAPI application
4. Wait for database readiness before starting the backend

### Verify it's working

```bash
# In another terminal, test the API
curl http://localhost:8000/
curl http://localhost:8000/health
```

Expected responses:
- `GET /` returns: `{"name": "APEX", "description": "...", "version": "0.1.0", "status": "under development"}`
- `GET /health` returns: `{"status": "healthy", "database": "connected"}`

### Access documentation

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

### Stop the application

```bash
docker compose down
```

This stops and removes the containers but preserves the PostgreSQL data volume.

---

## Running Locally (Without Docker)

### Prerequisites

- Python 3.11+
- PostgreSQL 16+
- pip

### 1. Install dependencies

```bash
cd backend
pip install -r requirements.txt
cd ..
```

### 2. Start PostgreSQL

**macOS (Homebrew):**
```bash
brew services start postgresql
createdb apex_db
```

**Linux (Ubuntu/Debian):**
```bash
sudo systemctl start postgresql
sudo -u postgres createdb apex_db
```

**Windows (Service):**
Ensure PostgreSQL service is running. Create database using pgAdmin or:
```bash
createdb apex_db -U postgres
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env if using non-default credentials
export $(cat .env | xargs)
```

### 4. Run the application

```bash
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API is available at http://localhost:8000.

### 5. Run tests

```bash
cd backend
pytest tests/ -v
```

---

## Running Tests

### With Docker

```bash
docker compose exec backend pytest tests/ -v
```

### Locally

```bash
cd backend
pytest tests/ -v
```

Expected output: 2-3 passed tests (some may be skipped if dependencies are unavailable).

---

## Project Documentation

- **[README.md](README.md)** - Comprehensive project overview
- **[Design Document](docs/design.md)** - Architecture and design decisions
- **[Architecture Overview](docs/architecture.md)** - Component responsibilities and flow
- **[Verification Checklist](MILESTONE_1_VERIFICATION.md)** - Milestone 1 completion status

---

## Common Issues

### Docker daemon not running

**Error:** `cannot connect to Docker daemon`

**Solution:** Start Docker Desktop or the Docker daemon service.

### Port 8000 already in use

**Error:** `Address already in use`

**Solution:** 
```bash
# Change port in docker-compose.yml or:
docker compose up --build -p <new_port>:8000
```

### Database connection refused

**Error:** `database connection failed`

**Solution:**
- Ensure PostgreSQL is running
- Check `DATABASE_URL` in `.env`
- Verify credentials are correct

### Python module not found

**Error:** `ModuleNotFoundError: No module named 'fastapi'`

**Solution:**
```bash
cd backend
pip install -r requirements.txt
```

---

## Next Steps

After verifying APEX is running:

1. Review the [Design Document](docs/design.md) to understand the planned features
2. Check [Architecture Overview](docs/architecture.md) for component organization
3. Explore the API documentation at http://localhost:8000/docs
4. Read the codebase to understand the current foundation

The promotion engine will be implemented in Milestone 2.
