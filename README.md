# APEX – Advanced Promotion Evaluation and eXplainable Pricing Optimization Engine

**Status:** Under active development (Milestone 2B: Promotion Evaluation Engine)

## Overview

APEX is a deterministic, rule-based promotion and pricing optimization engine built for the Aptos P3 coding assessment. It evaluates competing promotional offers against a customer's cart and identifies the lowest valid price while explaining which promotions were applied or rejected.

### Objective

Design and implement a system that:
- Evaluates competing promotional offers deterministically.
- Identifies the lowest valid cart price.
- Provides transparent explanations for pricing decisions.
- Supports complex promotion types and customer restrictions.
- Maintains versioned promotion rules for historical accuracy.

## Technology Stack

- **Language:** Python 3.11+
- **Web Framework:** FastAPI
- **Database:** PostgreSQL 16+
- **ORM:** SQLAlchemy
- **Migrations:** Alembic
- **Testing:** Pytest
- **Containerization:** Docker & Docker Compose

## Prerequisites

### For local development:
- Python 3.11+
- PostgreSQL 16+ (or use Docker)
- pip (Python package manager)

### For Docker deployment:
- Docker 20.10+
- Docker Compose 2.0+

## Environment Setup

### 1. Clone the repository

```bash
git clone <repository-url>
cd aptos-assesment-p3-apex
```

### 2. Create environment configuration

```bash
cp .env.example .env
```

Edit `.env` with your preferred settings (or use defaults for Docker Compose).

### 3. Install dependencies (local development only)

```bash
cd backend
pip install -r requirements.txt
cd ..
```

## Local Execution (Without Docker)

### Start PostgreSQL

Ensure PostgreSQL is running locally:

```bash
# macOS (via Homebrew)
brew services start postgresql

# Linux (Ubuntu/Debian)
sudo systemctl start postgresql

# Windows (if installed as service)
# PostgreSQL service should be running
```

Create the database:

```bash
createdb apex_db
```

### Run the application

```bash
cd backend
export DATABASE_URL="postgresql://apex_user:apex_password@localhost:5432/apex_db"
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`.

## Docker Execution (Recommended)

### Start services

```bash
docker compose up --build
```

The application and PostgreSQL will start automatically:
- Backend API: `http://localhost:8000`
- PostgreSQL: `localhost:5432`

### Stop services

```bash
docker compose down
```

### View logs

```bash
docker compose logs -f backend
docker compose logs -f postgres
```

## API Documentation

Once running, access the interactive API documentation:

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

### Example endpoints

- `GET /`: Returns API information
- `GET /health`: Database health check

## Running Tests

### Local execution

```bash
cd backend
pytest tests/ -v
```

### With Docker

```bash
docker compose exec backend pytest tests/ -v
```

## Database Migrations

APEX uses Alembic for schema management:

### Apply migrations

```bash
cd backend
alembic upgrade head
```

### Create new migration

```bash
alembic revision --autogenerate -m "Description of changes"
```

### Rollback migrations

```bash
alembic downgrade -1  # Rollback one migration
alembic downgrade base  # Rollback all migrations
```

## Project Structure

```
APEX/
├── backend/
│   ├── app/
│   │   ├── core/           # Configuration and database setup
│   │   ├── api/            # API endpoints and routers
│   │   ├── models/         # SQLAlchemy ORM models
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   ├── services/       # Business logic (future)
│   │   ├── utils/          # Helper functions (future)
│   │   └── main.py         # Application entry point
│   ├── tests/              # Test suite
│   ├── Dockerfile          # Backend container definition
│   ├── requirements.txt    # Python dependencies
│   └── pytest.ini          # Pytest configuration
├── docs/
│   ├── design.md           # Design document
│   └── architecture.md     # Architecture overview
├── harness/                # Test harness (future)
├── docker-compose.yml      # Multi-container orchestration
├── .env.example            # Environment template
├── .gitignore              # Git ignore rules
└── README.md               # This file
```

## Documentation

- **[Design Document](docs/design.md):** Problem statement, architecture, data model, and planned features.
- **[Architecture Overview](docs/architecture.md):** Component responsibilities, request flow, and database schema.

## Development Workflow

### Add a new dependency

Edit `backend/requirements.txt`, then rebuild:

```bash
docker compose up --build
```

### Run tests

```bash
docker compose exec backend pytest tests/ -v
```

### View database

```bash
docker compose exec postgres psql -U apex_user -d apex_db
```

### Database migrations

```bash
docker compose exec backend alembic upgrade head
```

## Configuration

Environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `DEBUG` | false | Enable debug mode |
| `LOG_LEVEL` | INFO | Logging level |
| `DB_USER` | apex_user | PostgreSQL username |
| `DB_PASSWORD` | apex_password | PostgreSQL password |
| `DB_NAME` | apex_db | Database name |
| `DATABASE_URL` | (auto) | Full PostgreSQL connection string |
| `DB_ECHO` | false | Log SQL statements |

## Current Limitations

This is under active development. The following are **implemented** in Milestone 2B:

- ✅ Database schema with 8 tables
- ✅ SQLAlchemy ORM models
- ✅ Alembic migrations
- ✅ Versioned promotion rule sets
- ✅ Integer-based monetary fields
- ✅ Audit trail infrastructure
- ✅ **Promotion rule evaluation engine** (6 types: percentage, fixed, BOGO, bundle, threshold, nth visit)
- ✅ **Pydantic schemas for all promotion types**
- ✅ **EvaluationResult interface for uniform results**
- ✅ **30-day eligibility check interface** (placeholder for DB context)
- ✅ **Comprehensive test suite** (80 tests: 44 evaluator tests + existing tests)

The following are **not yet implemented**:

- ❌ Price optimization algorithm (stacking/selection across multiple rules)
- ❌ Pricing API endpoints
- ❌ 30-day redemption enforcement (database integration)
- ❌ Concurrent redemption protection
- ❌ Full customer visit counting (Nth visit evaluation)
- ❌ Quote explanation generation
- ❌ Authentication and authorization
- ❌ Real-time analytics

See [Design Document](docs/design.md) for planned features and scope.

## Contributing

For contribution guidelines, see [AGENTS.md](AGENTS.md) (if available).

## License

[License information to be added]

## Support

For issues and questions, please open an issue in the repository.

---

**Last Updated:** Milestone 2B (Promotion Evaluation Engine)  
**Next Milestone:** Price optimization and API endpoints
