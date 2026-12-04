# Milestone 2B Correctness Audit Report

**Date:** 2024  
**Status:** ⚠️ **ISSUES FOUND - DO NOT MERGE**

---

## Executive Summary

The Milestone 2B implementation has **two critical semantic bugs** and several test coverage gaps:

1. **BOGO Formula Error** - Over-discounts on non-exact quantities (5/7 test cases wrong)
2. **Bundle Multiple Units** - Only applies single bundle, doesn't handle multiple complete bundles

Additionally, the test suite **validates against incorrect semantics** rather than catching the bugs.

---

## Issue #1: BOGO Calculation – Critical Semantic Bug

### Problem

The Buy X Get Y formula is mathematically incorrect for standard retail semantics.

**Current Formula (Wrong):**
```python
free_units_available = (total_qty // buy_qty) * get_qty
```

**Standard Retail Formula (Correct):**
```python
free_units_available = (total_qty // (buy_qty + get_qty)) * get_qty
```

### Why It's Wrong

In "Buy 2 Get 1 Free":
- **Current interpretation:** For every 2 items, give 1 free (no payment requirement)
- **Standard interpretation:** Pay for 2, get 1 free (3 items per complete promotion)

Each promotion set requires **X + Y total items** (X paid + Y free), not just X items.

### Evidence

**Audit Test Results (Buy 2 Get 1):**

| Qty | Current | Expected | Actual | Status |
|--:|--:|--:|--:|--:|
| 2 | (2//2)*1=1 | (2//3)*1=0 | 1 | ✗ WRONG |
| 3 | (3//2)*1=1 | (3//3)*1=1 | 1 | ✓ Accidental |
| 4 | (4//2)*1=2 | (4//3)*1=1 | 2 | ✗ WRONG |
| 5 | (5//2)*1=2 | (5//3)*1=1 | 2 | ✗ WRONG |
| 6 | (6//2)*1=3 | (6//3)*1=2 | 3 | ✗ WRONG |
| 9 | (9//2)*1=4 | (9//3)*1=3 | 4 | ✗ WRONG |
| 10 | (10//2)*1=5 | (10//3)*1=3 | 5 | ✗ WRONG |

**Result:** 5 out of 7 test quantities are over-discounted.

### Root Cause

The existing tests encode the incorrect formula:
```python
# test_bogo_multiple_free_units (10 items)
# 10 items / 2 buy = 5 sets, 5 sets * 1 free = 5 free  ← WRONG MATH
assert result.discount_amount_minor == 500
```

The comment "10 items / 2 buy = 5 sets" reflects the incorrect semantic. It should be:
- 10 items / (2 + 1 per set) = 3 complete sets = 3 free units

### Impact

**Financial Impact:** Over-discounts promotions, reducing revenue.
- 10 items at $1 each with Buy 2 Get 1:
  - Current: $5 discount (wrong)
  - Correct: $3 discount (right)
  - **Loss: $2 per transaction**

### Fix Required

Change the formula:
```python
# In _evaluate_bogo():
free_units_available = (total_qty // (buy_qty + get_qty)) * get_qty
```

Add regression tests for all quantities in audit table.

---

## Issue #2: Bundle – No Multiple Complete Bundle Support

### Problem

The bundle implementation only calculates discount for a single bundle set, even when the cart contains sufficient items for multiple complete bundles.

**Current Behavior:**
- Cart: 4 Apples ($2) + 2 Breads ($3) = $1400
- Bundle: 2 Apples + 1 Bread for $500
- Expected: 2 complete bundles available
  - Bundle 1: 2 apples + 1 bread = $700 original → $500 bundle → $200 discount
  - Bundle 2: 2 apples + 1 bread = $700 original → $500 bundle → $200 discount
  - **Total: $400 discount**
- **Actual: $200 discount** (only 1 bundle applied)

### Why It Happens

The bundle code checks if sufficient quantity exists, but only calculates the bundle price for the **required** quantities, not for all complete sets:

```python
for bundle_item in bundle_items:
    item_id = bundle_item.get("item_id")
    required_qty = bundle_item.get("quantity")  # e.g., 2 for apples
    
    cart_item = next(...)
    
    if not cart_item or cart_item.quantity < required_qty:
        return EvaluationResult(...)  # Ineligible
    
    # Only use required_qty, not all items
    bundle_original_price += required_qty * cart_item.unit_price_minor
```

For 4 apples + 2 breads:
- Checks: 4 >= 2 ✓ and 2 >= 1 ✓
- Uses: 2 apples * $2 + 1 bread * $3 = $700 (ignores the extra apple and bread)
- Calculates: $700 - $500 = $200 discount (not $400 for 2 complete sets)

### Expected Behavior

**Specification:** A bundle should calculate the maximum number of complete sets that can be formed and discount all of them.

For the 4 apples + 2 breads example:
```
Complete sets = min(4//2, 2//1) = min(2, 2) = 2 sets
Original for 2 sets = (2*2 + 1*3) * 2 = $700 * 2 = $1400
Bundle price for 2 sets = $500 * 2 = $1000
Discount = $1400 - $1000 = $400
```

### Evidence

**Audit Test (Bundle Multiple Units):**
- Test 1 (1 bundle): 2 apples + 1 bread → $200 discount ✓
- Test 2 (2 bundles): 4 apples + 2 breads → $200 discount ✗ (should be $400)
- Test 3 (1.5 bundles): 3 apples + 2 breads → $200 discount ✓ (but this is special case)

### Secondary Issue: Partial Bundle Handling

The current implementation is **all-or-nothing**:
- If you have 3 apples + 2 breads when bundle requires 2 apples + 1 bread:
  - Checks: 3 >= 2 ✓ and 2 >= 1 ✓
  - Applies 1 bundle to: 2 apples + 1 bread = $700 → $500 bundle → $200 discount
  - **Leaves unhandled:** 1 apple + 1 bread (not eligible for bundle)

The specification states: "Extra cart items must not prevent the bundle from applying," which this implementation satisfies, but it doesn't clarify whether:
- **Option A (Current):** Only the required quantities get the bundle discount; extra items are ignored
- **Option B (Alternative):** Each complete set formation gets the bundle discount; partial items are excluded

**Chosen Interpretation:** Option A (requires explicit clarification in P3 spec)

### Fix Required

Calculate multiple complete bundles:
```python
# Calculate how many complete bundles can be formed
bundle_count = min(
    cart_item.quantity // required_qty
    for bundle_item in bundle_items
)

if bundle_count == 0:
    return EvaluationResult(...)  # Ineligible

# Calculate total original price for all complete bundles
bundle_original_price = sum(
    (bundle_item["quantity"] * cart_item.unit_price_minor)
    for bundle_item in bundle_items
) * bundle_count

# Calculate discount for all complete bundles
bundle_total_price = bundle_price * bundle_count
discount = bundle_original_price - bundle_total_price
```

Add tests for:
- 2 complete bundles
- 1.5 bundles (incomplete second set)
- 0.5 bundles (insufficient quantity)

---

## Issue #3: Test Suite Encodes Incorrect Semantics

The existing tests **validate against the incorrect implementations** rather than catching the bugs.

### BOGO Tests

The test comment says:
```python
# 10 items / 2 buy = 5 sets, 5 sets * 1 free = 5 free
assert result.discount_amount_minor == 500
```

This encodes the wrong formula. The comment should be:
```python
# 10 items / (2 buy + 1 free = 3 per set) = 3 complete sets
# 3 sets * 1 free each = 3 free units at $100 = $300 discount
assert result.discount_amount_minor == 300
```

### Bundle Tests

No test covers multiple complete bundles. The only bundle tests are:
- Exactly 1 bundle ✓
- Missing items ✓
- Insufficient quantity (but only checks initial requirement, not multiple sets)
- Price boundaries ✓
- Extra items in cart (but doesn't test if extra ELIGIBLE items are applied)

### Impact

The passing tests **hide** the bugs. This is worse than failing tests because:
- Reviewers trust passing tests
- Bugs silently propagate to production
- Financial loss compounds over time

---

## Issue #4: 30-Day Eligibility Placeholder is Clear ✓

The placeholder is well-designed:
```python
def check_30day_eligibility(...) -> EligibilityCheckResult:
    return EligibilityCheckResult(
        eligible=True,
        reason="Eligible for redemption (30-day check not yet implemented)"
    )
```

**Status:** ✓ No action needed. The reason clearly indicates incompleteness.

---

## Issue #5: Nth Visit Placeholder is Clear ✓

```python
def _evaluate_nth_visit(...) -> EvaluationResult:
    ...
    return EvaluationResult(
        eligible=False,
        reason="Nth visit evaluation requires customer visit context (not yet implemented)",
        ...
    )
```

**Status:** ✓ No action needed.

---

## Issue #6: Fixed Discount Semantics ✓

Fixed discounts apply **once per rule** (not per item or per quantity):
```python
# Calculate eligible subtotal
eligible_subtotal = sum(item.quantity * item.unit_price_minor for item in eligible_items)

# Apply fixed discount (single amount, capped at subtotal)
discount = min(amount_minor, eligible_subtotal)
```

**Status:** ✓ Correct. The discount applies to all eligible items in the cart for that rule.

---

## Revised Test Results

### Current Test Status
```
backend/tests/test_promotion_evaluator.py: 44 passed
backend/tests/ (full): 80 passed, 2 skipped
```

### After Fixes
Expected to remain passing for:
- Percentage, Fixed, Threshold ✓
- Nth Visit, 30-Day placeholders ✓

Expected to fail until corrected:
- TestBOGO (5/7 tests will need updates)
- TestBundle (need new tests for multiple bundles)

---

## Recommended Actions

### Priority 1: Fix BOGO Formula

1. **Change formula in `_evaluate_bogo()`:**
   ```python
   free_units_available = (total_qty // (buy_qty + get_qty)) * get_qty
   ```

2. **Update tests in `test_promotion_evaluator.py`:**
   - Rewrite test comments to reflect correct semantics
   - Update expected values for all 7 BOGO tests
   - Specifically fix `test_bogo_multiple_free_units`: expect 300 not 500

3. **Add regression tests:**
   - Test quantities 2-10 with Buy 2 Get 1
   - Test Buy X Get Y with varying X, Y values
   - Test mixed quantities (multiple items in cart)

### Priority 2: Fix Bundle Multiple Sets

1. **Calculate complete bundle count:**
   ```python
   bundle_count = min(
       cart_item.quantity // bundle_item["quantity"]
       for bundle_item in bundle_items
       for cart_item in [next(...)]
   )
   ```

2. **Apply discount to all complete bundles:**
   ```python
   bundle_original_price *= bundle_count
   bundle_total_price = bundle_price * bundle_count
   ```

3. **Add new tests:**
   - Test 2 complete bundles
   - Test 1.5 bundles (incomplete second set)
   - Test 0.5 bundles (insufficient for even 1 bundle)

### Priority 3: Review and Clarify P3 Specification

The P3 specification should explicitly define:
- BOGO semantics (current interpretation vs. retail-standard)
- Bundle behavior for multiple complete sets
- Bundle partial-set handling
- Promotion stacking rules (defer to 2C)

---

## Files That Need Changes

1. **`backend/app/services/promotion_evaluator.py`**
   - Line ~315: Fix BOGO formula
   - Line ~355-430: Fix bundle multiple sets logic

2. **`backend/tests/test_promotion_evaluator.py`**
   - Lines ~495-530: Rewrite BOGO test comments and expectations
   - Add new BOGO regression tests (quantities 2-10)
   - Add new bundle multiple-set tests

3. **Documentation (optional but recommended)**
   - Update `docs/architecture.md` to clarify BOGO and bundle semantics
   - Add note about intentional design decisions vs. bugs

---

## Verification After Fixes

```bash
# Run corrected tests
pytest backend/tests/test_promotion_evaluator.py -v

# Expected: All tests pass with corrected semantics
# BOGO: 7 tests pass with formulas matching (qty // (X + Y)) * Y
# Bundle: 6 + 3 new tests pass with multiple bundle support
```

---

## Conclusion

**Milestone 2B Implementation Status:**

- ✓ Architecture and interface clean
- ✓ Type safety with Pydantic
- ✓ Error handling works
- ✗ BOGO semantics wrong (5/7 cases)
- ✗ Bundle incomplete (no multiple sets)
- ✗ Tests encode bugs instead of catching them

**Recommendation:** **DO NOT MERGE** until BOGO and bundle fixes are implemented and tests are corrected.

**Effort to Fix:** ~2-3 hours
- 30 min: Understand and fix BOGO formula
- 30 min: Understand and fix bundle multiple logic
- 1 hour: Rewrite tests with correct expectations
- 30 min: Run full suite and verify

**Revised Ready-to-Merge Status:** After fixes above, file new audit report.

---

**Signed:** Correctness Audit  
**Date:** 2024
