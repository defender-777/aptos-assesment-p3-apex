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
SQLAlchemy ORM definitions for database entities.

**Implemented (Milestone 2A):**
- `promotion.py`: PromotionRuleSetVersion and PromotionRule models
- `cart.py`: Cart and CartItem models
- `quote.py`: Quote, QuoteLine, and QuoteAudit models
- `redemption.py`: CustomerRedemption model

All models use SQLAlchemy relationships and include appropriate indexes.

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

## Database Schema

**Implemented (Milestone 2A):**

| Table | Purpose |
|-------|---------|
| `promotion_rule_set_versions` | Versioned promotion configurations (draft, published, retired) |
| `promotion_rules` | Individual promotion rules with type, priority, exclusivity, JSON config |
| `carts` | Customer shopping carts |
| `cart_items` | Line items in carts (quantity, unit price in integer minor units) |
| `quotes` | Pricing results with subtotal, discount, final total |
| `quote_lines` | Line-item breakdowns with allocated discounts |
| `quote_audits` | Audit trail for each promotion rule evaluation |
| `customer_redemptions` | Redemption tracking for customers and promotions |

**Key design features:**
- All monetary values in integer minor units (e.g., cents for USD) – no floating-point
- Versioned rule sets enable historical quote replay
- JSON configuration for flexible promotion rule parameters
- Audit trail for transparency and debugging
- Foreign keys and indexes for query performance
- Reversible migrations for schema evolution

**Alembic configuration:**
- Migrations stored in `alembic/versions/`
- Migration: `001_initial_schema.py` creates all tables with relationships
- Apply with: `alembic upgrade head`
- Rollback with: `alembic downgrade -1`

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
