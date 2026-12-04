# APEX Design Document

## 1. Problem Statement

APEX addresses the Aptos P3 promotion and pricing optimization challenge: given a customer's cart and a set of competing promotional rules, determine the lowest valid price and explain which promotions were applied or rejected.

The system must handle complex promotion types (percentage discounts, fixed discounts, buy-x-get-y, bundles), customer restrictions (nth monthly visit, once-per-30-days redemption limits), promotion exclusivity rules, and multi-tier priority resolution.

## 2. System Architecture

APEX follows a modular, layered architecture:

```
┌─ API Layer ─────────────────┐
│  REST endpoints for pricing │
│  and promotion queries       │
└─────────────┬────────────────┘
              │
┌─────────────┴────────────────┐
│  Service Layer               │
│  Promotion engine            │
│  Price optimization          │
└─────────────┬────────────────┘
              │
┌─────────────┴────────────────┐
│  Data Layer                  │
│  Promotion rules             │
│  Customer history            │
│  Redemption tracking         │
└──────────────────────────────┘
```

**Components:**
- **API Layer:** FastAPI endpoints for pricing requests and health checks.
- **Service Layer:** Stateless promotion evaluation and best-price selection logic.
- **Data Layer:** PostgreSQL storage for promotion versioning, customer state, and redemption history.
- **Database:** PostgreSQL with Alembic migrations for schema evolution.

## 3. Core Components

### 3.1 Promotion Engine (Future)
Deterministic rule evaluator that:
- Parses promotion definitions from versioned configurations.
- Evaluates applicability (exclusivity, priorities, customer restrictions).
- Computes discount amounts and applies them to carts.
- Returns audit trails explaining accept/reject decisions.

### 3.2 Optimization Engine (Future)
Best-price selector that:
- Evaluates competing promotion combinations.
- Identifies the lowest valid total.
- Avoids conflicting or excluded promotions.
- Provides reproducible explanations for price outcomes.

### 3.3 Customer State Manager (Future)
Tracks redemption history:
- Monthly visit counts (for nth-visit promotions).
- 30-day redemption windows (for use-once-per-month promotions).
- Concurrent redemption protection (mutex-like semantics).

## 4. Data Model

**Milestone 2A – Implemented entities:**

- **PromotionRuleSetVersion:** Versioned promotion configuration with version number, status (draft/published/retired), and timestamps.
- **PromotionRule:** Individual promotion rules with:
  - Name, description, type (percentage, fixed, buy-x-get-y, bundle, threshold, nth-visit)
  - Priority and stackability
  - Exclusivity group for mutually exclusive rules
  - JSON configuration for flexible rule parameters
  - Active/inactive status

- **Cart:** Customer shopping cart with customer ID and creation timestamp.
- **CartItem:** Line items in cart with product ID, name, category, quantity, and unit price in integer minor units (no floating-point).

- **Quote:** Pricing result with:
  - References to cart and rule set version
  - Subtotal, total discount, final total (all in integer minor units)
  - Currency (default USD)
  - Creation timestamp

- **QuoteLine:** Line-item breakdown with:
  - Original line subtotal
  - Allocated discount
  - Final line total

- **QuoteAudit:** Audit trail for each promotion rule evaluation:
  - Applied or rejected decision
  - Reason for decision
  - Discount amount if applied

- **CustomerRedemption:** Basic redemption tracking (enforcement of restrictions is future work):
  - Customer ID
  - Promotion rule reference
  - Quote reference
  - Redemption timestamp

## 5. Consistency Model

**Guarantees:**
- Deterministic: Given identical cart and promotion state, outputs are identical.
- Versioned: Promotion rule versions enable historical quote replay.
- Idempotent: Repeated queries produce the same result (no state side-effects).
- Atomic: Quotes are point-in-time snapshots; no partial updates.

**Concurrency:**
- Read-heavy workload (queries > writes).
- Customer-level locks for redemption tracking to prevent double-redemption.
- PostgreSQL MVCC provides snapshot isolation.

## 6. Major Technical Challenges

1. **Promotion Interaction Complexity:** Managing exclusive, priority-based, and dependent promotion combinations.
2. **Best-Price Search:** Efficiently exploring the solution space (exponential in promotion count).
3. **Historical Consistency:** Ensuring quotes remain reproducible across rule version changes.
4. **Concurrent Redemption:** Preventing race conditions in redemption limit tracking.
5. **Explanation Clarity:** Generating audit trails that justify pricing decisions for end users.

## 7. Deliberately Excluded from Scope

### Milestone 1 (Foundation) – Not Implemented:
- Promotion rule engine
- Price optimization algorithm
- Customer state tracking
- API endpoints for pricing
- Authentication and authorization

### Milestone 2A (Database Models) – Implemented:
- Database schema and models
- Alembic migrations
- Versioned promotion rule sets
- Redemption tracking data model

### Future Milestones – Not Yet Implemented:
- Promotion rule evaluation engine
- Best-price optimization algorithm
- 30-day redemption enforcement
- Concurrent redemption protection
- Customer visit counting
- Pricing API endpoints
- Quote explanation generation
- Multi-tenancy or organization scoping
- Real-time promotional analytics
- Front-end interface
- Message queues or async workers
- Caching layers (Redis, etc.)

## 8. Milestone 1 Deliverables

- Project structure and module organization.
- FastAPI application with root and health endpoints.
- PostgreSQL connectivity via SQLAlchemy.
- Alembic migration framework (configured, not yet used).
- Docker Compose for local development and CI.
- Basic test suite for endpoints and database connectivity.
- Initial documentation and README.

## 9. Milestone 2A Deliverables

- Complete database schema with 8 tables
- SQLAlchemy ORM models for all entities
- Alembic migration with upgrade and downgrade operations
- Comprehensive test suite (33 tests passing)
- Support for versioned promotion rules
- Integer-based monetary fields (no floating-point)
- Flexible JSON configuration for promotion rules
- Audit trail infrastructure for promotion decisions
- Redemption tracking data model (enforcement future work)

## 10. Database Migration

The initial migration (`001_initial_schema.py`) creates all required tables with:
- Primary key constraints
- Foreign key relationships
- Unique constraints (e.g., unique rule set version numbers)
- Appropriate indexes for query performance
- Support for reversal (downgrade function)

Migrate the database with:
```bash
alembic upgrade head
```

---

*Note: This document describes implemented and planned features. The design has been updated to reflect Milestone 2A completion. Features in "Future Milestones" are planned for future development but are not yet implemented.*
