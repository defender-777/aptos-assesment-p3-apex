# APEX Milestone 2 – Next Steps

## Overview

Milestone 1 established the foundation for APEX. The system is now ready to implement the core promotion engine and pricing optimization logic.

## Milestone 2 Objectives

### 1. Data Model & Database Migrations

**What to build:**
- Alembic migration framework initialization
- Database schema for:
  - `promotions` - Promotion definitions with versioning
  - `promotion_rules` - Detailed rule parameters
  - `carts` - Shopping cart records
  - `cart_items` - Line items in carts
  - `quotes` - Pricing results
  - `quote_audits` - Per-promotion decision logs
  - `customer_redemptions` - Redemption tracking

**Files to create:**
- `backend/migrations/versions/001_initial_schema.py`
- `backend/alembic.ini` (configure)
- Database model definitions in `backend/app/models/`

**Testing:**
- Verify migrations run successfully
- Test database schema creation

### 2. Promotion Rule Engine

**What to build:**
- Core promotion evaluation logic
- Support for multiple promotion types:
  - Percentage discounts
  - Fixed amount discounts
  - Buy X Get Y promotions
  - Bundle pricing
  
**Files to create:**
- `backend/app/services/promotion_service.py` - Rule evaluation
- `backend/app/schemas/promotion_schemas.py` - Data validation
- Database seed data for test promotions

**Testing:**
- Unit tests for each promotion type
- Integration tests with real promotions

### 3. Price Optimization

**What to build:**
- Algorithm to find the lowest valid price
- Promotion exclusivity handling
- Priority-based selection
- Explanation generation for selected promotions

**Files to create:**
- `backend/app/services/pricing_service.py` - Optimization logic
- `backend/app/utils/price_calculator.py` - Price computation

**Testing:**
- Test cases for various promotion combinations
- Edge cases (conflicting promotions, priority rules)

### 4. API Endpoints

**New endpoints to add:**
- `POST /quotes` - Request pricing for a cart
  - Input: Cart details with items and quantities
  - Output: Final price, applied promotions, explanation
  
- `GET /quotes/{quote_id}` - Retrieve a quote (future replay)

- `POST /promotions` - Create/manage promotions (admin)

- Management endpoints for promotions and rules

**Files to create:**
- `backend/app/api/quotes.py` - Quote endpoints
- `backend/app/api/promotions.py` - Promotion endpoints

### 5. Customer State Management

**What to build:**
- Redemption history tracking
- Monthly visit counting
- 30-day restriction windows
- Concurrent redemption protection

**Files to create:**
- `backend/app/services/redemption_service.py`
- `backend/app/models/redemption_model.py`

## Implementation Order

Recommended sequence:

1. **Phase 1 - Database Foundation**
   - Initialize Alembic
   - Create database migrations
   - Define SQLAlchemy models
   - Seed test data

2. **Phase 2 - Core Engine**
   - Implement PromotionService
   - Build rule evaluation logic
   - Write comprehensive tests
   - Verify determinism

3. **Phase 3 - Optimization**
   - Implement PricingService
   - Build best-price algorithm
   - Generate explanations
   - Test complex scenarios

4. **Phase 4 - API Layer**
   - Create quote endpoint
   - Add validation schemas
   - Integrate with services
   - Test end-to-end flow

5. **Phase 5 - Polish & Integration**
   - Customer state management
   - Concurrency handling
   - Error scenarios
   - Full system testing

## Code Style & Organization

Continue following established patterns:

- **Clear naming**: Descriptive function and variable names
- **Type hints**: Use Python type annotations
- **Testing first**: Write tests before implementation
- **Modular design**: Single responsibility per function
- **Documentation**: Docstrings for all public functions
- **Error handling**: Explicit exception handling with logging

## Testing Strategy

Maintain and expand test coverage:

```
backend/tests/
├── unit/
│   ├── test_promotion_service.py
│   ├── test_pricing_service.py
│   └── test_price_calculator.py
├── integration/
│   ├── test_quote_endpoint.py
│   ├── test_database_migrations.py
│   └── test_end_to_end.py
└── fixtures/
    ├── test_promotions.py
    └── sample_carts.py
```

## Configuration & Deployment

Ensure all enhancements work with:

- **Local development**: `python -m uvicorn app.main:app --reload`
- **Docker deployment**: `docker compose up --build`
- **Testing**: `pytest tests/ -v`

## Documentation Updates

As features are added, update:

- **docs/design.md** - Add implemented components
- **docs/architecture.md** - Update component details and flow
- **README.md** - New endpoints and features
- **docs/api.md** - OpenAPI endpoint documentation (create)

## Common Challenges

Be prepared for:

1. **Promotion Interaction Complexity**: Many promotions can interact in complex ways
   - Solution: Start with simple rules, build complexity incrementally
   - Test thoroughly with combinations

2. **Best-Price Search**: Finding optimal promotion combination efficiently
   - Solution: Use dynamic programming or greedy algorithms
   - Profile performance with large promotion counts

3. **Determinism**: Ensuring identical results for identical inputs
   - Solution: Avoid randomness, use stable ordering
   - Add determinism tests

4. **Concurrent Redemption**: Preventing double-redemption
   - Solution: Use database-level locks (SELECT FOR UPDATE)
   - Test race conditions

## Quality Assurance Checklist

Before considering Milestone 2 complete:

- ✓ All database migrations run successfully
- ✓ Core promotion types evaluate correctly
- ✓ Price optimization produces lowest valid price
- ✓ Explanations clearly justify pricing decisions
- ✓ API endpoints accept and return correct data
- ✓ All tests pass (unit + integration)
- ✓ No hardcoded values in production code
- ✓ Documentation updated
- ✓ Code follows established style
- ✓ Docker deployment works end-to-end

## Resources & References

Helpful patterns for Milestone 2:

- **SQLAlchemy relationships**: Model associations and constraints
- **Alembic migrations**: Version control for schema changes
- **Pytest fixtures**: Reusable test data and mocks
- **FastAPI validation**: Request schema definition and validation
- **Database transactions**: Atomicity for complex operations

## Questions or Blockers?

If implementation challenges arise:

1. Review the Design Document for architectural guidance
2. Check the Architecture Document for component interaction patterns
3. Test hypotheses with small, isolated code
4. Incrementally add features rather than big-bang implementation
5. Keep tests green at each step

---

## Next: Start with Alembic Configuration

To begin Milestone 2:

```bash
cd backend
alembic init migrations
# Configure alembic.ini with your database URL
alembic revision --autogenerate -m "initial_schema"
alembic upgrade head
```

Then create your first models in `backend/app/models/`.

Good luck with Milestone 2! 🚀
