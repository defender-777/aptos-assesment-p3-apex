"""Tests for database models."""
import pytest
from datetime import datetime
from sqlalchemy import inspect

from app.core.database import Base, SessionLocal, engine
from app.models import (
    PromotionRuleSetVersion,
    PromotionRule,
    Cart,
    CartItem,
    Quote,
    QuoteLine,
    QuoteAudit,
    CustomerRedemption,
)


class TestModelRegistration:
    """Test that all models are properly registered."""

    def test_all_models_in_base_metadata(self):
        """Verify all models are registered with Base.metadata."""
        expected_tables = {
            'promotion_rule_set_versions',
            'promotion_rules',
            'carts',
            'cart_items',
            'quotes',
            'quote_lines',
            'quote_audits',
            'customer_redemptions',
        }
        actual_tables = set(Base.metadata.tables.keys())
        assert actual_tables == expected_tables

    def test_model_imports(self):
        """Verify all models can be imported."""
        assert PromotionRuleSetVersion is not None
        assert PromotionRule is not None
        assert Cart is not None
        assert CartItem is not None
        assert Quote is not None
        assert QuoteLine is not None
        assert QuoteAudit is not None
        assert CustomerRedemption is not None


class TestPromotionRuleSetVersion:
    """Test PromotionRuleSetVersion model."""

    def test_create_rule_set_version(self):
        """Test creating a promotion rule set version."""
        version = PromotionRuleSetVersion(
            version_number=1,
            status="draft",
        )
        assert version.version_number == 1
        assert version.status == "draft"
        assert version.published_at is None

    def test_rule_set_version_fields(self):
        """Test rule set version has required fields."""
        version = PromotionRuleSetVersion(
            version_number=2,
            status="published",
            published_at=datetime.utcnow(),
        )
        assert version.version_number == 2
        assert version.status == "published"
        assert version.published_at is not None


class TestPromotionRule:
    """Test PromotionRule model."""

    def test_create_promotion_rule(self):
        """Test creating a promotion rule."""
        version = PromotionRuleSetVersion(version_number=1, status="draft")
        rule = PromotionRule(
            rule_set_version=version,
            name="10% Off",
            description="10% discount on all items",
            rule_type="percentage",
            priority=1,
            stackable=True,
            is_active=True,
            config={"percentage": 10},
        )
        assert rule.name == "10% Off"
        assert rule.rule_type == "percentage"
        assert rule.priority == 1
        assert rule.config == {"percentage": 10}

    def test_promotion_rule_exclusivity(self):
        """Test promotion rule exclusivity group."""
        version = PromotionRuleSetVersion(version_number=1, status="draft")
        rule1 = PromotionRule(
            rule_set_version=version,
            name="Coupon A",
            rule_type="fixed",
            priority=1,
            stackable=False,
            exclusivity_group="coupon",
            is_active=True,
            config={"amount": 500},
        )
        rule2 = PromotionRule(
            rule_set_version=version,
            name="Coupon B",
            rule_type="fixed",
            priority=2,
            stackable=False,
            exclusivity_group="coupon",
            is_active=True,
            config={"amount": 1000},
        )
        assert rule1.exclusivity_group == "coupon"
        assert rule2.exclusivity_group == "coupon"
        assert rule1.exclusivity_group == rule2.exclusivity_group


class TestCart:
    """Test Cart model."""

    def test_create_cart(self):
        """Test creating a cart."""
        cart = Cart(customer_id="cust_123")
        assert cart.customer_id == "cust_123"

    def test_cart_items_relationship(self):
        """Test cart items relationship."""
        cart = Cart(customer_id="cust_123")
        item1 = CartItem(
            cart=cart,
            product_id="prod_1",
            product_name="Widget",
            category="widgets",
            quantity=2,
            unit_price_minor=1999,
        )
        item2 = CartItem(
            cart=cart,
            product_id="prod_2",
            product_name="Gadget",
            category="gadgets",
            quantity=1,
            unit_price_minor=4999,
        )
        cart.items = [item1, item2]
        assert len(cart.items) == 2
        assert cart.items[0].product_name == "Widget"
        assert cart.items[1].product_name == "Gadget"


class TestCartItem:
    """Test CartItem model."""

    def test_create_cart_item(self):
        """Test creating a cart item."""
        cart = Cart(customer_id="cust_123")
        item = CartItem(
            cart=cart,
            product_id="prod_1",
            product_name="Widget",
            category="widgets",
            quantity=5,
            unit_price_minor=1999,  # $19.99
        )
        assert item.product_id == "prod_1"
        assert item.product_name == "Widget"
        assert item.quantity == 5
        assert item.unit_price_minor == 1999  # Integer minor units

    def test_cart_item_integer_pricing(self):
        """Test that cart item uses integer pricing (no floats)."""
        cart = Cart(customer_id="cust_123")
        item = CartItem(
            cart=cart,
            product_id="prod_1",
            product_name="Item",
            quantity=1,
            unit_price_minor=12345,  # $123.45
        )
        assert isinstance(item.unit_price_minor, int)
        assert item.unit_price_minor == 12345


class TestQuote:
    """Test Quote model."""

    def test_create_quote(self):
        """Test creating a quote."""
        cart = Cart(customer_id="cust_123")
        version = PromotionRuleSetVersion(version_number=1, status="published")
        quote = Quote(
            cart=cart,
            rule_set_version=version,
            subtotal_minor=5000,  # $50.00
            total_discount_minor=500,  # $5.00
            total_minor=4500,  # $45.00
            currency="USD",
        )
        assert quote.subtotal_minor == 5000
        assert quote.total_discount_minor == 500
        assert quote.total_minor == 4500
        assert quote.currency == "USD"

    def test_quote_integer_pricing(self):
        """Test that quote uses integer pricing (no floats)."""
        cart = Cart(customer_id="cust_123")
        version = PromotionRuleSetVersion(version_number=1, status="published")
        quote = Quote(
            cart=cart,
            rule_set_version=version,
            subtotal_minor=12345,
            total_discount_minor=1234,
            total_minor=11111,
            currency="USD",
        )
        assert isinstance(quote.subtotal_minor, int)
        assert isinstance(quote.total_discount_minor, int)
        assert isinstance(quote.total_minor, int)


class TestQuoteLine:
    """Test QuoteLine model."""

    def test_create_quote_line(self):
        """Test creating a quote line."""
        cart = Cart(customer_id="cust_123")
        item = CartItem(
            cart=cart,
            product_id="prod_1",
            product_name="Widget",
            quantity=2,
            unit_price_minor=1999,
        )
        version = PromotionRuleSetVersion(version_number=1, status="published")
        quote = Quote(
            cart=cart,
            rule_set_version=version,
            subtotal_minor=3998,
            total_discount_minor=400,
            total_minor=3598,
        )
        line = QuoteLine(
            quote=quote,
            cart_item=item,
            line_subtotal_minor=3998,
            allocated_discount_minor=400,
            line_total_minor=3598,
        )
        assert line.line_subtotal_minor == 3998
        assert line.allocated_discount_minor == 400
        assert line.line_total_minor == 3598


class TestQuoteAudit:
    """Test QuoteAudit model."""

    def test_create_audit_applied(self):
        """Test creating an audit record for applied rule."""
        cart = Cart(customer_id="cust_123")
        version = PromotionRuleSetVersion(version_number=1, status="published")
        rule = PromotionRule(
            rule_set_version=version,
            name="10% Off",
            rule_type="percentage",
            priority=1,
            stackable=True,
            is_active=True,
            config={"percentage": 10},
        )
        quote = Quote(
            cart=cart,
            rule_set_version=version,
            subtotal_minor=1000,
            total_discount_minor=100,
            total_minor=900,
        )
        audit = QuoteAudit(
            quote=quote,
            promotion_rule=rule,
            applied=1,
            reason="Customer eligible",
            discount_amount_minor=100,
        )
        assert audit.applied == 1
        assert audit.reason == "Customer eligible"
        assert audit.discount_amount_minor == 100

    def test_create_audit_rejected(self):
        """Test creating an audit record for rejected rule."""
        cart = Cart(customer_id="cust_123")
        version = PromotionRuleSetVersion(version_number=1, status="published")
        rule = PromotionRule(
            rule_set_version=version,
            name="VIP Discount",
            rule_type="fixed",
            priority=1,
            stackable=True,
            is_active=True,
            config={"amount": 2000},
        )
        quote = Quote(
            cart=cart,
            rule_set_version=version,
            subtotal_minor=5000,
            total_discount_minor=0,
            total_minor=5000,
        )
        audit = QuoteAudit(
            quote=quote,
            promotion_rule=rule,
            applied=0,
            reason="Customer not VIP",
            discount_amount_minor=0,
        )
        assert audit.applied == 0
        assert audit.reason == "Customer not VIP"
        assert audit.discount_amount_minor == 0


class TestCustomerRedemption:
    """Test CustomerRedemption model."""

    def test_create_redemption(self):
        """Test creating a customer redemption record."""
        version = PromotionRuleSetVersion(version_number=1, status="published")
        rule = PromotionRule(
            rule_set_version=version,
            name="Flash Sale",
            rule_type="percentage",
            priority=1,
            stackable=True,
            is_active=True,
            config={"percentage": 15},
        )
        redemption = CustomerRedemption(
            customer_id="cust_123",
            promotion_rule=rule,
            quote_id=None,
        )
        assert redemption.customer_id == "cust_123"

    def test_redemption_with_quote(self):
        """Test creating a redemption with associated quote."""
        cart = Cart(customer_id="cust_123")
        version = PromotionRuleSetVersion(version_number=1, status="published")
        rule = PromotionRule(
            rule_set_version=version,
            name="Promo",
            rule_type="fixed",
            priority=1,
            stackable=True,
            is_active=True,
            config={"amount": 1000},
        )
        quote = Quote(
            cart=cart,
            rule_set_version=version,
            subtotal_minor=5000,
            total_discount_minor=1000,
            total_minor=4000,
        )
        redemption = CustomerRedemption(
            customer_id="cust_123",
            promotion_rule=rule,
            quote_id=quote.id,
        )
        assert redemption.quote_id == quote.id


class TestTableStructure:
    """Test database table structure."""

    @pytest.mark.skipif(True, reason="Requires database connection and migration")
    def test_tables_exist_in_database(self):
        """Test that all tables exist in the database."""
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        expected_tables = {
            'promotion_rule_set_versions',
            'promotion_rules',
            'carts',
            'cart_items',
            'quotes',
            'quote_lines',
            'quote_audits',
            'customer_redemptions',
        }
        actual_tables = set(tables)
        assert expected_tables.issubset(actual_tables)

    def test_columns_exist_in_models(self):
        """Test that expected columns exist in table definitions."""
        # Check promotion_rule_set_versions
        table = Base.metadata.tables['promotion_rule_set_versions']
        assert 'id' in table.columns
        assert 'version_number' in table.columns
        assert 'status' in table.columns
        assert 'created_at' in table.columns
        assert 'published_at' in table.columns

        # Check promotion_rules
        table = Base.metadata.tables['promotion_rules']
        assert 'id' in table.columns
        assert 'rule_set_version_id' in table.columns
        assert 'name' in table.columns
        assert 'rule_type' in table.columns
        assert 'priority' in table.columns
        assert 'stackable' in table.columns
        assert 'exclusivity_group' in table.columns
        assert 'is_active' in table.columns
        assert 'config' in table.columns

        # Check quotes
        table = Base.metadata.tables['quotes']
        assert 'id' in table.columns
        assert 'cart_id' in table.columns
        assert 'rule_set_version_id' in table.columns
        assert 'subtotal_minor' in table.columns
        assert 'total_discount_minor' in table.columns
        assert 'total_minor' in table.columns
        assert 'currency' in table.columns
