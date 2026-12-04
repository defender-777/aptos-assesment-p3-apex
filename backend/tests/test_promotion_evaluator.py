"""
Comprehensive tests for promotion rule evaluation engine.

Tests cover all promotion types with valid configs, invalid configs, edge cases,
and verification that integer arithmetic is used throughout.
"""
import pytest
from datetime import datetime, timedelta

from app.schemas.promotions import (
    PromotionRuleSchema,
    CartSchema,
    CartItemSchema,
    PercentageDiscountConfig,
    FixedDiscountConfig,
    BuyXGetYConfig,
    BundleItemConfig,
    BundlePricingConfig,
    ThresholdConfig,
    NthVisitConfig,
)
from app.schemas.evaluation import EvaluationResult, EligibilityCheckResult
from app.services.promotion_evaluator import (
    PromotionEvaluator,
    check_30day_eligibility,
)


# ============================================================================
# Fixtures: Cart Items and Carts
# ============================================================================

@pytest.fixture
def item_apple():
    """Apple: $1.50 (150 minor units)."""
    return CartItemSchema(
        id=1,
        product_id="APPLE",
        product_name="Apple",
        category="fruit",
        quantity=1,
        unit_price_minor=150,
    )


@pytest.fixture
def item_banana():
    """Banana: $0.75 (75 minor units)."""
    return CartItemSchema(
        id=2,
        product_id="BANANA",
        product_name="Banana",
        category="fruit",
        quantity=1,
        unit_price_minor=75,
    )


@pytest.fixture
def item_orange():
    """Orange: $1.00 (100 minor units)."""
    return CartItemSchema(
        id=3,
        product_id="ORANGE",
        product_name="Orange",
        category="fruit",
        quantity=1,
        unit_price_minor=100,
    )


@pytest.fixture
def item_bread():
    """Bread: $3.00 (300 minor units)."""
    return CartItemSchema(
        id=4,
        product_id="BREAD",
        product_name="Bread",
        category="bakery",
        quantity=1,
        unit_price_minor=300,
    )


@pytest.fixture
def item_milk():
    """Milk: $4.00 (400 minor units)."""
    return CartItemSchema(
        id=5,
        product_id="MILK",
        product_name="Milk",
        category="dairy",
        quantity=1,
        unit_price_minor=400,
    )


@pytest.fixture
def cart_empty():
    """Empty cart."""
    return CartSchema(id=1, customer_id="CUST001", items=[])


@pytest.fixture
def cart_single_apple(item_apple):
    """Cart with single apple."""
    return CartSchema(id=1, customer_id="CUST001", items=[item_apple])


@pytest.fixture
def cart_mixed(item_apple, item_banana, item_bread):
    """Cart with mixed items."""
    return CartSchema(id=1, customer_id="CUST001", items=[item_apple, item_banana, item_bread])


@pytest.fixture
def cart_multiple_quantities():
    """Cart with items of quantity > 1."""
    return CartSchema(
        id=1,
        customer_id="CUST001",
        items=[
            CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                          quantity=3, unit_price_minor=150),  # 3 * 150 = 450
            CartItemSchema(id=2, product_id="BANANA", product_name="Banana", category="fruit",
                          quantity=2, unit_price_minor=75),   # 2 * 75 = 150
        ]
    )


@pytest.fixture
def cart_expensive_items():
    """Cart with expensive items for threshold testing."""
    return CartSchema(
        id=1,
        customer_id="CUST001",
        items=[
            CartItemSchema(id=1, product_id="ITEM_A", product_name="Item A", category="premium",
                          quantity=1, unit_price_minor=10000),  # $100
            CartItemSchema(id=2, product_id="ITEM_B", product_name="Item B", category="premium",
                          quantity=1, unit_price_minor=5000),   # $50
        ]
    )


# ============================================================================
# Fixtures: Promotion Rules
# ============================================================================

@pytest.fixture
def rule_percentage_on_fruit():
    """10% discount on fruit category."""
    return PromotionRuleSchema(
        id=1,
        name="10% off fruit",
        rule_type="percentage",
        config={
            "percentage": 10,
            "applicable_to": "category",
            "category_ids": ["fruit"],
        },
        is_active=True,
    )


@pytest.fixture
def rule_percentage_on_apple():
    """15% discount on apple item."""
    return PromotionRuleSchema(
        id=2,
        name="15% off apples",
        rule_type="percentage",
        config={
            "percentage": 15,
            "applicable_to": "item",
            "item_ids": ["APPLE"],
        },
        is_active=True,
    )


@pytest.fixture
def rule_fixed_amount():
    """$0.50 (50 minor) fixed discount on bakery."""
    return PromotionRuleSchema(
        id=3,
        name="50 cents off bakery",
        rule_type="fixed",
        config={
            "amount_minor": 50,
            "applicable_to": "category",
            "category_ids": ["bakery"],
        },
        is_active=True,
    )


@pytest.fixture
def rule_bogo_fruit():
    """Buy 2 Get 1 Free on fruit items."""
    return PromotionRuleSchema(
        id=4,
        name="Buy 2 Get 1 Free Fruit",
        rule_type="bogo",
        config={
            "buy_qty": 2,
            "get_qty": 1,
            "free_item": True,
            "eligible_items": ["APPLE", "BANANA", "ORANGE"],
        },
        is_active=True,
    )


@pytest.fixture
def rule_bundle_fruit_bread():
    """Bundle: 2 Apples + 1 Bread for $5.00."""
    return PromotionRuleSchema(
        id=5,
        name="Fruit + Bread Bundle",
        rule_type="bundle",
        config={
            "items": [
                {"item_id": "APPLE", "quantity": 2},
                {"item_id": "BREAD", "quantity": 1},
            ],
            "bundle_price_minor": 500,  # $5.00
        },
        is_active=True,
    )


@pytest.fixture
def rule_threshold():
    """$1.50 discount when cart subtotal >= $20.00."""
    return PromotionRuleSchema(
        id=6,
        name="Threshold discount",
        rule_type="threshold",
        config={
            "threshold_minor": 2000,  # $20.00
            "discount_minor": 150,    # $1.50
        },
        is_active=True,
    )


@pytest.fixture
def rule_nth_visit():
    """10th visit discount: $2.00 off in January."""
    return PromotionRuleSchema(
        id=7,
        name="10th visit January",
        rule_type="nth_visit",
        config={
            "month": 1,
            "visit_number": 10,
            "discount_minor": 200,
        },
        is_active=True,
    )


# ============================================================================
# Tests: Percentage Discount
# ============================================================================

class TestPercentageDiscount:
    """Tests for percentage discount evaluator."""
    
    def test_percentage_discount_category_valid(self, cart_mixed, rule_percentage_on_fruit):
        """Percentage discount on matching category items."""
        result = PromotionEvaluator.evaluate(rule_percentage_on_fruit, cart_mixed)
        
        assert result.eligible is True
        assert result.rule_type == "percentage"
        assert result.discount_amount_minor == 22  # (150+75) * 10 / 100 = 225 / 10 = 22 (integer)
        assert 1 in result.eligible_item_ids  # apple
        assert 2 in result.eligible_item_ids  # banana
        assert 4 not in result.eligible_item_ids  # bread (not fruit)
    
    def test_percentage_discount_item_valid(self, cart_mixed, rule_percentage_on_apple):
        """Percentage discount on specific item."""
        result = PromotionEvaluator.evaluate(rule_percentage_on_apple, cart_mixed)
        
        assert result.eligible is True
        assert result.discount_amount_minor == 22  # 150 * 15 / 100 = 22 (integer)
        assert result.eligible_item_ids == [1]  # only apple
    
    def test_percentage_discount_multiple_quantities(self, cart_multiple_quantities, rule_percentage_on_fruit):
        """Percentage discount with quantities > 1."""
        result = PromotionEvaluator.evaluate(rule_percentage_on_fruit, cart_multiple_quantities)
        
        # Subtotal: (3 * 150) + (2 * 75) = 450 + 150 = 600
        # Discount: 600 * 10 / 100 = 60
        assert result.eligible is True
        assert result.discount_amount_minor == 60
        assert len(result.eligible_item_ids) == 2
    
    def test_percentage_discount_no_matching_items(self, cart_mixed):
        """Percentage discount when no items match."""
        rule = PromotionRuleSchema(
            id=1,
            name="10% off dairy",
            rule_type="percentage",
            config={
                "percentage": 10,
                "applicable_to": "category",
                "category_ids": ["dairy"],
            },
            is_active=True,
        )
        result = PromotionEvaluator.evaluate(rule, cart_mixed)
        
        assert result.eligible is False
        assert "No eligible items" in result.reason
    
    def test_percentage_discount_empty_cart(self, cart_empty, rule_percentage_on_fruit):
        """Percentage discount on empty cart."""
        result = PromotionEvaluator.evaluate(rule_percentage_on_fruit, cart_empty)
        
        assert result.eligible is False
        assert "No eligible items" in result.reason
    
    def test_percentage_discount_inactive_rule(self, cart_mixed):
        """Percentage discount with inactive rule."""
        rule = PromotionRuleSchema(
            id=1,
            name="10% off fruit",
            rule_type="percentage",
            config={
                "percentage": 10,
                "applicable_to": "category",
                "category_ids": ["fruit"],
            },
            is_active=False,
        )
        result = PromotionEvaluator.evaluate(rule, cart_mixed)
        
        assert result.eligible is False
        assert "not active" in result.reason
    
    def test_percentage_discount_invalid_percentage_zero(self, cart_mixed):
        """Invalid percentage (0)."""
        rule = PromotionRuleSchema(
            id=1,
            name="0% off",
            rule_type="percentage",
            config={
                "percentage": 0,
                "applicable_to": "category",
                "category_ids": ["fruit"],
            },
            is_active=True,
        )
        result = PromotionEvaluator.evaluate(rule, cart_mixed)
        
        assert result.eligible is False
        assert "Invalid" in result.reason
    
    def test_percentage_discount_invalid_percentage_over_100(self, cart_mixed):
        """Invalid percentage (>100)."""
        rule = PromotionRuleSchema(
            id=1,
            name="150% off",
            rule_type="percentage",
            config={
                "percentage": 150,
                "applicable_to": "category",
                "category_ids": ["fruit"],
            },
            is_active=True,
        )
        result = PromotionEvaluator.evaluate(rule, cart_mixed)
        
        assert result.eligible is False
        assert "Invalid" in result.reason
    
    def test_percentage_discount_invalid_applicable_to(self, cart_mixed):
        """Invalid applicable_to field."""
        rule = PromotionRuleSchema(
            id=1,
            name="10% off",
            rule_type="percentage",
            config={
                "percentage": 10,
                "applicable_to": "invalid",
                "category_ids": ["fruit"],
            },
            is_active=True,
        )
        result = PromotionEvaluator.evaluate(rule, cart_mixed)
        
        assert result.eligible is False
        assert "Invalid applicable_to" in result.reason


# ============================================================================
# Tests: Fixed Discount
# ============================================================================

class TestFixedDiscount:
    """Tests for fixed discount evaluator."""
    
    def test_fixed_discount_category_valid(self, cart_mixed, rule_fixed_amount):
        """Fixed discount on matching category."""
        result = PromotionEvaluator.evaluate(rule_fixed_amount, cart_mixed)
        
        assert result.eligible is True
        assert result.discount_amount_minor == 50
        assert result.eligible_item_ids == [4]  # bread
    
    def test_fixed_discount_capped_at_subtotal(self, cart_single_apple):
        """Fixed discount capped at eligible subtotal."""
        rule = PromotionRuleSchema(
            id=1,
            name="$2.00 off",
            rule_type="fixed",
            config={
                "amount_minor": 500,  # $5.00, but apple only costs $1.50
                "applicable_to": "item",
                "item_ids": ["APPLE"],
            },
            is_active=True,
        )
        result = PromotionEvaluator.evaluate(rule, cart_single_apple)
        
        assert result.eligible is True
        assert result.discount_amount_minor == 150  # capped at item price
        assert result.details["applied_discount"] == 150
        assert result.details["configured_discount"] == 500
    
    def test_fixed_discount_multiple_items(self, cart_multiple_quantities):
        """Fixed discount on multiple eligible items."""
        rule = PromotionRuleSchema(
            id=1,
            name="$0.50 off fruit",
            rule_type="fixed",
            config={
                "amount_minor": 50,
                "applicable_to": "category",
                "category_ids": ["fruit"],
            },
            is_active=True,
        )
        result = PromotionEvaluator.evaluate(rule, cart_multiple_quantities)
        
        assert result.eligible is True
        assert result.discount_amount_minor == 50
    
    def test_fixed_discount_no_matching_items(self, cart_mixed):
        """Fixed discount with no matching items."""
        rule = PromotionRuleSchema(
            id=1,
            name="$0.50 off dairy",
            rule_type="fixed",
            config={
                "amount_minor": 50,
                "applicable_to": "category",
                "category_ids": ["dairy"],
            },
            is_active=True,
        )
        result = PromotionEvaluator.evaluate(rule, cart_mixed)
        
        assert result.eligible is False
        assert "No eligible items" in result.reason
    
    def test_fixed_discount_invalid_amount_zero(self, cart_mixed):
        """Invalid fixed amount (0)."""
        rule = PromotionRuleSchema(
            id=1,
            name="$0 off",
            rule_type="fixed",
            config={
                "amount_minor": 0,
                "applicable_to": "category",
                "category_ids": ["fruit"],
            },
            is_active=True,
        )
        result = PromotionEvaluator.evaluate(rule, cart_mixed)
        
        assert result.eligible is False
        assert "Invalid" in result.reason


# ============================================================================
# Tests: BOGO (Buy X Get Y)
# ============================================================================

class TestBOGO:
    """Tests for Buy X Get Y promotions."""
    
    def test_bogo_basic(self, rule_bogo_fruit):
        """Basic BOGO: buy 2 get 1 free, all from one item type."""
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=3, unit_price_minor=100),
            ]
        )
        result = PromotionEvaluator.evaluate(rule_bogo_fruit, cart)
        
        assert result.eligible is True
        # 3 items / (2 buy + 1 free) = 1 complete set, 1 set * 1 free = 1 free
        assert result.discount_amount_minor == 100  # 1 free apple at $1.00
        assert result.details["free_units_given"] == 1
    
    def test_bogo_multiple_free_units(self, rule_bogo_fruit):
        """BOGO with multiple free units."""
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=10, unit_price_minor=100),
            ]
        )
        result = PromotionEvaluator.evaluate(rule_bogo_fruit, cart)
        
        assert result.eligible is True
        # 10 items / (2 buy + 1 free = 3 per set) = 3 complete sets, 3 sets * 1 free = 3 free
        assert result.discount_amount_minor == 300
        assert result.details["free_units_given"] == 3
    
    def test_bogo_insufficient_quantity(self, rule_bogo_fruit):
        """BOGO with insufficient quantity (need X + Y items for complete set)."""
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=1, unit_price_minor=100),
            ]
        )
        result = PromotionEvaluator.evaluate(rule_bogo_fruit, cart)
        
        assert result.eligible is False
        assert "Insufficient quantity" in result.reason
    
    def test_bogo_cheapest_first(self, rule_bogo_fruit):
        """BOGO allocates free units starting from cheapest items."""
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=4, unit_price_minor=200),  # more expensive
                CartItemSchema(id=2, product_id="BANANA", product_name="Banana", category="fruit",
                              quantity=2, unit_price_minor=50),   # cheaper
            ]
        )
        result = PromotionEvaluator.evaluate(rule_bogo_fruit, cart)
        
        assert result.eligible is True
        # 6 total items / (2 buy + 1 free = 3 per set) = 2 complete sets
        # 2 sets * 1 free = 2 free units
        # Free items allocated from cheapest first: 2 from banana (2 * 50 = 100)
        assert result.discount_amount_minor == 100
        assert 2 in result.eligible_item_ids  # banana should be eligible
    
    def test_bogo_mixed_items_exact_buy_qty(self, rule_bogo_fruit):
        """BOGO with mixed items equaling complete set size."""
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=2, unit_price_minor=100),
                CartItemSchema(id=2, product_id="BANANA", product_name="Banana", category="fruit",
                              quantity=1, unit_price_minor=50),
            ]
        )
        result = PromotionEvaluator.evaluate(rule_bogo_fruit, cart)
        
        # 3 total items / (2 buy + 1 free) = 1 complete set, 1 set * 1 free = 1 free
        # Free item is cheapest (banana at 50)
        assert result.eligible is True
        assert result.discount_amount_minor == 50
    
    def test_bogo_no_matching_items(self, cart_mixed, rule_bogo_fruit):
        """BOGO with no matching items in cart."""
        # cart_mixed contains fruit but let's create one without
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="MILK", product_name="Milk", category="dairy",
                              quantity=2, unit_price_minor=400),
            ]
        )
        result = PromotionEvaluator.evaluate(rule_bogo_fruit, cart)
        
        assert result.eligible is False
        assert "No matching" in result.reason
    
    def test_bogo_multiple_quantities(self):
        """BOGO regression tests for quantities 2-10 with Buy 2 Get 1."""
        rule = PromotionRuleSchema(
            id=4, name="Buy 2 Get 1", rule_type="bogo",
            config={"buy_qty": 2, "get_qty": 1, "eligible_items": ["ITEM"]},
            is_active=True,
        )
        
        # Test cases: (quantity, expected_free_units, expected_discount)
        # Formula: free = (qty // (buy + get)) * get = (qty // 3) * 1
        test_cases = [
            (2, 0, 0),      # (2 // 3) * 1 = 0
            (3, 1, 100),    # (3 // 3) * 1 = 1
            (4, 1, 100),    # (4 // 3) * 1 = 1
            (5, 1, 100),    # (5 // 3) * 1 = 1
            (6, 2, 200),    # (6 // 3) * 1 = 2
            (9, 3, 300),    # (9 // 3) * 1 = 3
            (10, 3, 300),   # (10 // 3) * 1 = 3
        ]
        
        for qty, expected_free, expected_discount in test_cases:
            cart = CartSchema(
                id=1, customer_id="CUST001",
                items=[CartItemSchema(id=1, product_id="ITEM", product_name="Item", category="cat",
                                     quantity=qty, unit_price_minor=100)]
            )
            result = PromotionEvaluator.evaluate(rule, cart)
            
            if expected_free == 0:
                assert result.eligible is False, f"Qty {qty}: should not be eligible"
            else:
                assert result.eligible is True, f"Qty {qty}: should be eligible"
                assert result.details["free_units_given"] == expected_free, \
                    f"Qty {qty}: expected {expected_free} free, got {result.details['free_units_given']}"
                assert result.discount_amount_minor == expected_discount, \
                    f"Qty {qty}: expected discount {expected_discount}, got {result.discount_amount_minor}"


# ============================================================================
# Tests: Bundle Pricing
# ============================================================================

class TestBundle:
    """Tests for bundle pricing promotions."""
    
    def test_bundle_valid_exact_items(self, rule_bundle_fruit_bread):
        """Bundle with exact items and quantities."""
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=2, unit_price_minor=200),  # 2 * 200 = 400
                CartItemSchema(id=2, product_id="BREAD", product_name="Bread", category="bakery",
                              quantity=1, unit_price_minor=300),  # 1 * 300 = 300
            ]
        )
        result = PromotionEvaluator.evaluate(rule_bundle_fruit_bread, cart)
        
        # Original: 400 + 300 = 700, Bundle: 500, Discount: 200
        assert result.eligible is True
        assert result.discount_amount_minor == 200
        assert 1 in result.eligible_item_ids
        assert 2 in result.eligible_item_ids
    
    def test_bundle_missing_item(self, rule_bundle_fruit_bread):
        """Bundle missing a required item."""
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=2, unit_price_minor=200),
            ]
        )
        result = PromotionEvaluator.evaluate(rule_bundle_fruit_bread, cart)
        
        assert result.eligible is False
        assert "not found" in result.reason
    
    def test_bundle_insufficient_quantity(self, rule_bundle_fruit_bread):
        """Bundle item with insufficient quantity."""
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=1, unit_price_minor=200),  # need 2
                CartItemSchema(id=2, product_id="BREAD", product_name="Bread", category="bakery",
                              quantity=1, unit_price_minor=300),
            ]
        )
        result = PromotionEvaluator.evaluate(rule_bundle_fruit_bread, cart)
        
        assert result.eligible is False
        assert "Insufficient" in result.reason
    
    def test_bundle_price_equals_original(self):
        """Bundle price equals original subtotal (no discount)."""
        rule = PromotionRuleSchema(
            id=5,
            name="Bundle at Cost",
            rule_type="bundle",
            config={
                "items": [
                    {"item_id": "APPLE", "quantity": 1},
                    {"item_id": "BREAD", "quantity": 1},
                ],
                "bundle_price_minor": 500,  # Same as original
            },
            is_active=True,
        )
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=1, unit_price_minor=200),
                CartItemSchema(id=2, product_id="BREAD", product_name="Bread", category="bakery",
                              quantity=1, unit_price_minor=300),
            ]
        )
        result = PromotionEvaluator.evaluate(rule, cart)
        
        # Original: 200 + 300 = 500, Bundle: 500, Discount: 0, eligible: False (no discount)
        assert result.eligible is False
        assert result.discount_amount_minor == 0
    
    def test_bundle_price_higher_than_original(self):
        """Bundle price higher than original subtotal."""
        rule = PromotionRuleSchema(
            id=5,
            name="Bundle Markup",
            rule_type="bundle",
            config={
                "items": [
                    {"item_id": "APPLE", "quantity": 1},
                ],
                "bundle_price_minor": 500,  # higher than apple cost
            },
            is_active=True,
        )
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=1, unit_price_minor=200),
            ]
        )
        result = PromotionEvaluator.evaluate(rule, cart)
        
        assert result.eligible is False
        assert result.discount_amount_minor == 0
    
    def test_bundle_with_extra_items_in_cart(self, rule_bundle_fruit_bread):
        """Bundle satisfied but cart has extra items (should still work)."""
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=2, unit_price_minor=200),
                CartItemSchema(id=2, product_id="BREAD", product_name="Bread", category="bakery",
                              quantity=1, unit_price_minor=300),
                CartItemSchema(id=3, product_id="MILK", product_name="Milk", category="dairy",
                              quantity=1, unit_price_minor=400),
            ]
        )
        result = PromotionEvaluator.evaluate(rule_bundle_fruit_bread, cart)
        
        # Bundle applies to apples and bread only (1 complete bundle)
        assert result.eligible is True
        assert result.discount_amount_minor == 200
        assert 3 not in result.eligible_item_ids  # milk not part of bundle

    def test_bundle_multiple_complete_sets(self, rule_bundle_fruit_bread):
        """Bundle with 2 complete sets available."""
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=4, unit_price_minor=200),  # 4 * 200 = 800
                CartItemSchema(id=2, product_id="BREAD", product_name="Bread", category="bakery",
                              quantity=2, unit_price_minor=300),  # 2 * 300 = 600
            ]
        )
        result = PromotionEvaluator.evaluate(rule_bundle_fruit_bread, cart)
        
        # Can form 2 complete bundles (min(4//2, 2//1) = 2)
        # Original: 2 * (2*200 + 1*300) = 2 * 700 = 1400
        # Bundle: 2 * 500 = 1000
        # Discount: 1400 - 1000 = 400
        assert result.eligible is True
        assert result.discount_amount_minor == 400
        assert result.details["complete_bundles"] == 2

    def test_bundle_partial_second_set(self):
        """Bundle with 1.5 sets (incomplete second set)."""
        rule = PromotionRuleSchema(
            id=5,
            name="Fruit + Bread Bundle",
            rule_type="bundle",
            config={
                "items": [
                    {"item_id": "APPLE", "quantity": 2},
                    {"item_id": "BREAD", "quantity": 1},
                ],
                "bundle_price_minor": 500,
            },
            is_active=True,
        )
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=3, unit_price_minor=200),  # 3 apples
                CartItemSchema(id=2, product_id="BREAD", product_name="Bread", category="bakery",
                              quantity=2, unit_price_minor=300),  # 2 breads
            ]
        )
        result = PromotionEvaluator.evaluate(rule, cart)
        
        # Can form 1 complete bundle only: min(3//2, 2//1) = min(1, 2) = 1
        # Original: 1 * (2*200 + 1*300) = 700
        # Bundle: 1 * 500 = 500
        # Discount: 700 - 500 = 200
        assert result.eligible is True
        assert result.discount_amount_minor == 200
        assert result.details["complete_bundles"] == 1


# ============================================================================
# Tests: Threshold Discount
# ============================================================================

class TestThreshold:
    """Tests for threshold-based discounts."""
    
    def test_threshold_above_limit(self, cart_expensive_items, rule_threshold):
        """Cart above threshold receives discount."""
        # Cart: 10000 + 5000 = 15000, Threshold: 2000, eligible but < threshold
        # Let's use threshold that cart will exceed
        rule = PromotionRuleSchema(
            id=6,
            name="$10 off $50+",
            rule_type="threshold",
            config={
                "threshold_minor": 1000,  # $10
                "discount_minor": 150,    # $1.50
            },
            is_active=True,
        )
        result = PromotionEvaluator.evaluate(rule, cart_expensive_items)
        
        # Cart: 15000, Threshold: 1000, qualifies
        assert result.eligible is True
        assert result.discount_amount_minor == 150
        assert len(result.eligible_item_ids) == 2  # all items eligible
    
    def test_threshold_below_limit(self, cart_mixed, rule_threshold):
        """Cart below threshold does not qualify."""
        result = PromotionEvaluator.evaluate(rule_threshold, cart_mixed)
        
        # Cart: 150 + 75 + 300 = 525, Threshold: 2000
        assert result.eligible is False
        assert "below threshold" in result.reason
    
    def test_threshold_at_limit(self, rule_threshold):
        """Cart exactly at threshold."""
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="ITEM", product_name="Item", category="cat",
                              quantity=20, unit_price_minor=100),  # exactly 2000
            ]
        )
        result = PromotionEvaluator.evaluate(rule_threshold, cart)
        
        assert result.eligible is True
        assert result.discount_amount_minor == 150
    
    def test_threshold_discount_capped_at_subtotal(self):
        """Threshold discount capped at cart subtotal."""
        rule = PromotionRuleSchema(
            id=6,
            name="$50 off $100+",
            rule_type="threshold",
            config={
                "threshold_minor": 300,    # $3.00, cart is $5.00
                "discount_minor": 100000,  # $1000, but cart only has $500
            },
            is_active=True,
        )
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="ITEM", product_name="Item", category="cat",
                              quantity=5, unit_price_minor=100),  # 500 total
            ]
        )
        result = PromotionEvaluator.evaluate(rule, cart)
        
        assert result.eligible is True
        assert result.discount_amount_minor == 500  # capped at subtotal
    
    def test_threshold_empty_cart(self, cart_empty, rule_threshold):
        """Threshold on empty cart."""
        result = PromotionEvaluator.evaluate(rule_threshold, cart_empty)
        
        assert result.eligible is False
        assert "below threshold" in result.reason


# ============================================================================
# Tests: Nth Visit
# ============================================================================

class TestNthVisit:
    """Tests for nth monthly visit promotions."""
    
    def test_nth_visit_placeholder(self, cart_mixed, rule_nth_visit):
        """Nth visit returns placeholder (not yet implemented)."""
        result = PromotionEvaluator.evaluate(rule_nth_visit, cart_mixed, customer_id="CUST001")
        
        assert result.eligible is False
        assert "not yet implemented" in result.reason
    
    def test_nth_visit_no_customer_id(self, cart_mixed, rule_nth_visit):
        """Nth visit without customer ID."""
        result = PromotionEvaluator.evaluate(rule_nth_visit, cart_mixed, customer_id=None)
        
        assert result.eligible is False
        assert "Customer ID required" in result.reason
    
    def test_nth_visit_invalid_month(self, cart_mixed):
        """Nth visit with invalid month."""
        rule = PromotionRuleSchema(
            id=7,
            name="Invalid Month",
            rule_type="nth_visit",
            config={
                "month": 13,  # invalid
                "visit_number": 1,
                "discount_minor": 100,
            },
            is_active=True,
        )
        result = PromotionEvaluator.evaluate(rule, cart_mixed, customer_id="CUST001")
        
        assert result.eligible is False
        assert "Invalid" in result.reason
    
    def test_nth_visit_invalid_visit_number(self, cart_mixed):
        """Nth visit with invalid visit number."""
        rule = PromotionRuleSchema(
            id=7,
            name="Invalid Visit",
            rule_type="nth_visit",
            config={
                "month": 1,
                "visit_number": 0,  # invalid
                "discount_minor": 100,
            },
            is_active=True,
        )
        result = PromotionEvaluator.evaluate(rule, cart_mixed, customer_id="CUST001")
        
        assert result.eligible is False
        assert "Invalid" in result.reason


# ============================================================================
# Tests: 30-Day Eligibility Check
# ============================================================================

class TestThirtyDayEligibility:
    """Tests for 30-day redemption window checks."""
    
    def test_30day_check_placeholder(self):
        """30-day check returns placeholder (requires DB in full impl)."""
        result = check_30day_eligibility(
            customer_id="CUST001",
            rule_id=1,
            reference_date=datetime.utcnow(),
        )
        
        assert result.eligible is True
        assert "not yet implemented" in result.reason
    
    def test_30day_check_no_reference_date(self):
        """30-day check without reference date uses now."""
        result = check_30day_eligibility(
            customer_id="CUST001",
            rule_id=1,
        )
        
        assert result.eligible is True


# ============================================================================
# Tests: Error Handling & Edge Cases
# ============================================================================

class TestErrorHandling:
    """Tests for error handling in evaluators."""
    
    def test_validation_catches_unknown_rule_type(self):
        """Schema validation rejects unknown rule types."""
        with pytest.raises(Exception):  # Pydantic ValidationError
            rule = PromotionRuleSchema(
                id=99,
                name="Unknown Type",
                rule_type="unknown_type",
                config={},
                is_active=True,
            )
    
    def test_malformed_config_raises_error_caught(self, cart_mixed):
        """Malformed config is caught and returns ineligible."""
        rule = PromotionRuleSchema(
            id=1,
            name="Bad Config",
            rule_type="percentage",
            config={
                "percentage": "not_a_number",  # should be int
                "applicable_to": "category",
                "category_ids": ["fruit"],
            },
            is_active=True,
        )
        result = PromotionEvaluator.evaluate(rule, cart_mixed)
        
        # Should catch the error and return ineligible
        assert result.eligible is False
        assert "error" in result.reason.lower()
    
    def test_evaluation_result_includes_metadata(self, cart_mixed, rule_percentage_on_fruit):
        """EvaluationResult includes all required metadata."""
        result = PromotionEvaluator.evaluate(rule_percentage_on_fruit, cart_mixed)
        
        assert result.rule_id is not None
        assert result.rule_type is not None
        assert isinstance(result.eligible, bool)
        assert isinstance(result.discount_amount_minor, int)
        assert isinstance(result.reason, str)
        assert isinstance(result.eligible_item_ids, list)
    
    def test_discount_amount_always_integer(self, cart_multiple_quantities):
        """All discount amounts are integers (no floats)."""
        rule = PromotionRuleSchema(
            id=1,
            name="33% off",
            rule_type="percentage",
            config={
                "percentage": 33,
                "applicable_to": "category",
                "category_ids": ["fruit"],
            },
            is_active=True,
        )
        result = PromotionEvaluator.evaluate(rule, cart_multiple_quantities)
        
        # 600 * 33 / 100 = 198 (integer division)
        assert isinstance(result.discount_amount_minor, int)
        assert result.discount_amount_minor == 198


# ============================================================================
# Tests: Integration - Multiple Scenarios
# ============================================================================

class TestIntegrationScenarios:
    """Integration tests with realistic shopping scenarios."""
    
    def test_scenario_grocery_shopping(self):
        """Realistic grocery shopping with mixed categories."""
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=4, unit_price_minor=100),    # 400
                CartItemSchema(id=2, product_id="BREAD", product_name="Bread", category="bakery",
                              quantity=2, unit_price_minor=250),    # 500
                CartItemSchema(id=3, product_id="MILK", product_name="Milk", category="dairy",
                              quantity=1, unit_price_minor=400),    # 400
            ]
        )
        # Total: 1300 (13.00)
        
        # Test percentage on fruit
        percentage_rule = PromotionRuleSchema(
            id=1, name="10% off fruit", rule_type="percentage",
            config={"percentage": 10, "applicable_to": "category", "category_ids": ["fruit"]},
            is_active=True,
        )
        result1 = PromotionEvaluator.evaluate(percentage_rule, cart)
        assert result1.eligible is True
        assert result1.discount_amount_minor == 40  # 400 * 10 / 100
        
        # Test threshold on entire cart
        threshold_rule = PromotionRuleSchema(
            id=2, name="$2 off $12+", rule_type="threshold",
            config={"threshold_minor": 1200, "discount_minor": 200},
            is_active=True,
        )
        result2 = PromotionEvaluator.evaluate(threshold_rule, cart)
        assert result2.eligible is True
        assert result2.discount_amount_minor == 200
    
    def test_scenario_bogo_multiple_items(self):
        """BOGO across different product types."""
        cart = CartSchema(
            id=1,
            customer_id="CUST001",
            items=[
                CartItemSchema(id=1, product_id="APPLE", product_name="Apple", category="fruit",
                              quantity=3, unit_price_minor=200),
                CartItemSchema(id=2, product_id="ORANGE", product_name="Orange", category="fruit",
                              quantity=4, unit_price_minor=100),
            ]
        )
        # Total: 3*200 + 4*100 = 1000, 7 items total
        
        bogo_rule = PromotionRuleSchema(
            id=1, name="Buy 2 Get 1", rule_type="bogo",
            config={"buy_qty": 2, "get_qty": 1, "eligible_items": ["APPLE", "ORANGE"]},
            is_active=True,
        )
        # 7 items / (2 buy + 1 free = 3 per set) = 2 complete sets
        # 2 sets * 1 free = 2 free units
        # Cheapest first: oranges (4 items at 100), then apples
        # Free: 2 * 100 = 200
        result = PromotionEvaluator.evaluate(bogo_rule, cart)
        assert result.eligible is True
        assert result.discount_amount_minor == 200
        assert result.details["free_units_given"] == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
