# APEX Architecture

## Component Responsibilities

### API Layer (`app/api/`)
Handles HTTP requests and responses. Routers define endpoints for pricing queries, health checks, and future promotion management.

**Current endpoints:**
- `GET /`: Returns API metadata.
- `GET /health`: Database connectivity check.

### Service Layer (`app/services/`)
Contains business logic for promotion evaluation and price optimization. Services are stateless and depend only on data layer queries.

**Implemented (Milestone 2B):**
- `PromotionEvaluator`: Dispatcher and evaluators for 6 promotion types

**Future services:**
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

**Implemented (Milestone 2B):**
- `promotions.py`: Configuration schemas for all 6 promotion types
  - `PercentageDiscountConfig`: Percentage-based discount
  - `FixedDiscountConfig`: Fixed amount discount
  - `BuyXGetYConfig`: Buy X Get Y (BOGO) promotion
  - `BundlePricingConfig`: Bundle pricing with item requirements
  - `ThresholdConfig`: Order-level threshold discount
  - `NthVisitConfig`: Nth monthly visit promotion
  - `PromotionRuleSchema`: Wrapper with ORM fields + config
  - `CartItemSchema`: Cart line item
  - `CartSchema`: Shopping cart
  
- `evaluation.py`: Evaluation result schemas
  - `EvaluationResult`: Uniform result interface for all evaluators
  - `EligibilityCheckResult`: Eligibility check results (e.g., 30-day window)

### Schemas (`app/schemas/`)
Pydantic models for request/response validation.

### Utils (`app/utils/`)
Helper functions (validation, calculation, formatting).

## Promotion Evaluator (Milestone 2B)

The promotion evaluator provides a clean, independently testable layer for single-rule evaluation. It does **not** perform stacking, optimization, or redemption creation—those are handled by higher layers.

### Supported Promotion Types

1. **Percentage Discount** (`percentage`)
   - Applies a percentage discount to eligible items
   - Applicable to specific items or categories
   - Integer arithmetic: `(subtotal * percentage) // 100`
   - Example: 10% off fruit category

2. **Fixed Amount Discount** (`fixed`)
   - Applies a fixed amount discount to eligible items
   - Applicable to specific items or categories
   - Discount capped at eligible subtotal
   - Example: $0.50 off bakery items

3. **Buy X Get Y** (`bogo`)
   - Buy X units, get Y units free
   - Allocates free units starting from cheapest items
   - Example: Buy 2 apples, get 1 free

4. **Bundle Pricing** (`bundle`)
   - Requires exact set of items in specific quantities
   - Discount = original subtotal - bundle price
   - Only eligible if all items present in sufficient quantity
   - Example: 2 apples + 1 bread for $5.00 (orig: $6.50)

5. **Threshold Discount** (`threshold`)
   - Order-level discount when cart subtotal exceeds threshold
   - Applies to entire cart (all items eligible)
   - Example: $1.50 off orders $20+

6. **Nth Visit** (`nth_visit`)
   - Discount on nth visit in a specific month
   - Placeholder: Requires customer visit context (not in Milestone 2B)
   - Example: $2.00 off on 10th visit in January

### Evaluation Interface

**Main function:** `PromotionEvaluator.evaluate(rule, cart, customer_id=None, reference_date=None)`

**Returns:** `EvaluationResult` with:
- `rule_id`: Promotion rule ID
- `rule_type`: Type of promotion
- `eligible`: Boolean (whether discount applies)
- `discount_amount_minor`: Integer minor units (cents) or 0
- `reason`: Human-readable explanation
- `eligible_item_ids`: List of cart item IDs that received discount
- `details`: Optional dict with computation details (e.g., percentage, free units, etc.)

**Error Handling:**
- All errors are caught and returned as ineligible results
- No exceptions raised to caller
- Invalid config → specific reason in result

### 30-Day Eligibility Check

**Function:** `check_30day_eligibility(customer_id, rule_id, reference_date=None)`

**Purpose:** Check if customer can redeem a promotion within 30 days of previous redemption

**Returns:** `EligibilityCheckResult` with:
- `eligible`: Boolean
- `reason`: Explanation

**Note:** Placeholder implementation in Milestone 2B; requires DB session context for full implementation.

### Integer Arithmetic

All discount calculations use integer division to avoid floating-point rounding errors:

```python
# Percentage: (subtotal * percentage) // 100
discount = (600 * 10) // 100  # 60 (not 60.0)

# Discounts capped at subtotal to prevent overcounting
discount = min(configured_discount, eligible_subtotal)
```

### Design Decisions

**Why no stacking?**
- Each evaluator is independent and stateless
- Stacking logic belongs in a higher optimization layer
- Keeps evaluators testable and predictable

**Why always return results (never raise)?**
- Uniform error handling
- Caller doesn't need try/catch blocks
- Explicit eligibility reason aids debugging

**Why sort BOGO by unit price (not total)?**
- Deterministic: cheapest **item** is cheapest **unit**
- Avoids premature optimization (e.g., large quantity + cheap item)
- Aligns with common retail practice

**Why exact quantity match for bundles?**
- Clear intent: either bundle applies or it doesn't
- Avoids ambiguity (what about 2.5 items?)
- Cart may contain extra items; bundle still applies

### Testing

Comprehensive test suite with 44 tests covering:

**Config Validation:**
- Valid and invalid percentages (0, >100)
- Missing/invalid fields
- Type mismatches

**Evaluator Tests (per type):**
- Valid case (discount applies)
- Ineligible case (no eligible items)
- Edge cases (empty cart, boundary amounts, quantities > 1)

**BOGO Specific:**
- Cheapest-item allocation
- Multiple free units
- Partial sets (not enough to qualify)
- Mixed items equaling exact buy qty

**Bundle Specific:**
- Exact items/quantities present
- Missing items or insufficient quantity
- Price boundaries (equal, higher, lower)
- Extra items in cart (should still apply)

**Threshold Specific:**
- Above, at, and below threshold
- Discount capped at subtotal
- Empty cart

**Integration:**
- Realistic shopping scenarios
- Multiple promotion rules on same cart
- Error handling and metadata completeness

**Run tests:** `pytest backend/tests/test_promotion_evaluator.py -v`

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
