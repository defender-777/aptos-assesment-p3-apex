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

## 4. Initial Data Model

**Planned entities (not yet implemented):**

- **Promotion:** Name, type, parameters, versioning info, effective dates.
- **PromotionRule:** Detailed rule definitions (threshold, discount %, amount, etc.).
- **Cart:** Items, quantities, base prices.
- **CartItem:** Line-item detail linked to cart.
- **Quote:** Pricing result with applied promotions and explanation.
- **QuoteAudit:** Per-promotion decision log (applied, rejected, reason).
- **CustomerRedemption:** Monthly visit counts and 30-day windows.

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

## 7. Deliberately Excluded from Scope (Milestone 1)

- Promotion rule engine implementation.
- Price optimization algorithm.
- Customer state tracking.
- Multi-tenancy or organization scoping.
- Authentication and authorization.
- Real-time promotional analytics.
- Front-end interface.
- Message queues or async workers.
- Caching layers (Redis, etc.).

## 8. Milestone 1 Deliverables

- Project structure and module organization.
- FastAPI application with root and health endpoints.
- PostgreSQL connectivity via SQLAlchemy.
- Alembic migration framework (configured, not yet used).
- Docker Compose for local development and CI.
- Basic test suite for endpoints and database connectivity.
- Initial documentation and README.

---

*Note: This document describes the intended design and architecture. Features not listed under "Milestone 1 Deliverables" are planned for future development but are not yet implemented.*
