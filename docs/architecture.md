# APEX Architecture

## Component Responsibilities

### API Layer (`app/api/`)
Handles HTTP requests and responses. Routers define endpoints for pricing queries, health checks, and future promotion management.

**Current endpoints:**
- `GET /`: Returns API metadata.
- `GET /health`: Database connectivity check.

### Service Layer (`app/services/`)
Contains business logic for promotion evaluation and price optimization. Services are stateless and depend only on data layer queries.

**Future services:**
- `PromotionService`: Evaluate rule applicability and compute discounts.
- `PricingService`: Optimize cart price across promotion combinations.
- `RedemptionService`: Manage customer state and redemption limits.

### Data Layer (`app/core/`)
Database configuration, connection pooling, and ORM setup.

**Components:**
- `config.py`: Settings from environment variables.
- `database.py`: SQLAlchemy engine, session factory, and connection health checks.

### Models (`app/models/`)
SQLAlchemy ORM definitions for database entities (promotions, carts, quotes, redemptions).

### Schemas (`app/schemas/`)
Pydantic models for request/response validation.

### Utils (`app/utils/`)
Helper functions (validation, calculation, formatting).

## Pricing Request Flow

```
1. Client sends pricing request
   ↓
2. API endpoint validates request using Pydantic schema
   ↓
3. Service layer queries promotion rules from database
   ↓
4. Promotion engine evaluates each rule against cart
   ↓
5. Optimization engine selects lowest valid price
   ↓
6. Quote record and audit trail are persisted
   ↓
7. Response with final price and explanation returned to client
```

**Future implementation:** This flow currently does not execute; the foundation is in place to support it.

## Database Schema Overview

The database will evolve through Alembic migrations. Initial tables (future):

- `promotions`: Rule definitions with version tracking.
- `carts`: Customer shopping carts.
- `quotes`: Pricing results and explanations.
- `quote_audits`: Per-promotion decision logs.
- `customer_redemptions`: Redemption history and limits.

**Current state:** Schema is not yet defined. Alembic initialization and migration framework are configured.

## Deployment

**Local development (without Docker):**
```bash
pip install -r backend/requirements.txt
export DATABASE_URL="postgresql://user:pwd@localhost:5432/apex_db"
uvicorn app.main:app --reload
```

**Docker Compose (recommended for development and CI):**
```bash
docker compose up --build
```

The database service includes health checks; the backend waits for database readiness before starting.

## Configuration

Environment variables control application behavior:

- `DEBUG`: Enable debug mode.
- `LOG_LEVEL`: Logging verbosity (DEBUG, INFO, WARNING, ERROR, CRITICAL).
- `DATABASE_URL`: PostgreSQL connection string.
- `DB_ECHO`: Log SQL statements.

Configuration is read from `.env` file or environment. See `.env.example` for defaults.
