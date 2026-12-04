"""Initial schema: promotions, carts, quotes, redemptions

Revision ID: 001
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create promotion_rule_set_versions table
    op.create_table(
        'promotion_rule_set_versions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('version_number', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('published_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('version_number', name='uq_promotion_ruleset_version'),
    )
    op.create_index('ix_promotion_ruleset_status', 'promotion_rule_set_versions', ['status'])
    
    # Create promotion_rules table
    op.create_table(
        'promotion_rules',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('rule_set_version_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('rule_type', sa.String(length=50), nullable=False),
        sa.Column('priority', sa.Integer(), nullable=False),
        sa.Column('stackable', sa.Boolean(), nullable=False),
        sa.Column('exclusivity_group', sa.String(length=255), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('config', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['rule_set_version_id'], ['promotion_rule_set_versions.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_promotion_rule_ruleset', 'promotion_rules', ['rule_set_version_id'])
    op.create_index('ix_promotion_rule_type', 'promotion_rules', ['rule_type'])
    op.create_index('ix_promotion_rule_priority', 'promotion_rules', ['priority'])
    op.create_index('ix_promotion_rule_active', 'promotion_rules', ['is_active'])
    op.create_index('ix_promotion_rule_exclusivity', 'promotion_rules', ['exclusivity_group'])
    
    # Create carts table
    op.create_table(
        'carts',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('customer_id', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_cart_customer', 'carts', ['customer_id'])
    op.create_index('ix_cart_created', 'carts', ['created_at'])
    
    # Create cart_items table
    op.create_table(
        'cart_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('cart_id', sa.Integer(), nullable=False),
        sa.Column('product_id', sa.String(length=255), nullable=False),
        sa.Column('product_name', sa.String(length=255), nullable=False),
        sa.Column('category', sa.String(length=255), nullable=True),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('unit_price_minor', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['cart_id'], ['carts.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_cart_item_cart', 'cart_items', ['cart_id'])
    op.create_index('ix_cart_item_product', 'cart_items', ['product_id'])
    op.create_index('ix_cart_item_category', 'cart_items', ['category'])
    
    # Create quotes table
    op.create_table(
        'quotes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('cart_id', sa.Integer(), nullable=False),
        sa.Column('rule_set_version_id', sa.Integer(), nullable=False),
        sa.Column('subtotal_minor', sa.Integer(), nullable=False),
        sa.Column('total_discount_minor', sa.Integer(), nullable=False),
        sa.Column('total_minor', sa.Integer(), nullable=False),
        sa.Column('currency', sa.String(length=3), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['cart_id'], ['carts.id'], ),
        sa.ForeignKeyConstraint(['rule_set_version_id'], ['promotion_rule_set_versions.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_quote_cart', 'quotes', ['cart_id'])
    op.create_index('ix_quote_ruleset', 'quotes', ['rule_set_version_id'])
    op.create_index('ix_quote_created', 'quotes', ['created_at'])
    
    # Create quote_lines table
    op.create_table(
        'quote_lines',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('quote_id', sa.Integer(), nullable=False),
        sa.Column('cart_item_id', sa.Integer(), nullable=False),
        sa.Column('line_subtotal_minor', sa.Integer(), nullable=False),
        sa.Column('allocated_discount_minor', sa.Integer(), nullable=False),
        sa.Column('line_total_minor', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['cart_item_id'], ['cart_items.id'], ),
        sa.ForeignKeyConstraint(['quote_id'], ['quotes.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_quote_line_quote', 'quote_lines', ['quote_id'])
    op.create_index('ix_quote_line_cartitem', 'quote_lines', ['cart_item_id'])
    
    # Create quote_audits table
    op.create_table(
        'quote_audits',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('quote_id', sa.Integer(), nullable=False),
        sa.Column('promotion_rule_id', sa.Integer(), nullable=False),
        sa.Column('applied', sa.Integer(), nullable=False),
        sa.Column('reason', sa.String(length=500), nullable=True),
        sa.Column('discount_amount_minor', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['promotion_rule_id'], ['promotion_rules.id'], ),
        sa.ForeignKeyConstraint(['quote_id'], ['quotes.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_quote_audit_quote', 'quote_audits', ['quote_id'])
    op.create_index('ix_quote_audit_promotion_rule', 'quote_audits', ['promotion_rule_id'])
    op.create_index('ix_quote_audit_applied', 'quote_audits', ['applied'])
    
    # Create customer_redemptions table
    op.create_table(
        'customer_redemptions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('customer_id', sa.String(length=255), nullable=False),
        sa.Column('promotion_rule_id', sa.Integer(), nullable=False),
        sa.Column('quote_id', sa.Integer(), nullable=True),
        sa.Column('redeemed_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['promotion_rule_id'], ['promotion_rules.id'], ),
        sa.ForeignKeyConstraint(['quote_id'], ['quotes.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_customer_redemption_customer', 'customer_redemptions', ['customer_id'])
    op.create_index('ix_customer_redemption_promotion', 'customer_redemptions', ['promotion_rule_id'])
    op.create_index('ix_customer_redemption_quote', 'customer_redemptions', ['quote_id'])
    op.create_index('ix_customer_redemption_redeemed_at', 'customer_redemptions', ['redeemed_at'])


def downgrade() -> None:
    # Drop all tables in reverse order of creation
    op.drop_index('ix_customer_redemption_redeemed_at', 'customer_redemptions')
    op.drop_index('ix_customer_redemption_quote', 'customer_redemptions')
    op.drop_index('ix_customer_redemption_promotion', 'customer_redemptions')
    op.drop_index('ix_customer_redemption_customer', 'customer_redemptions')
    op.drop_table('customer_redemptions')
    
    op.drop_index('ix_quote_audit_applied', 'quote_audits')
    op.drop_index('ix_quote_audit_promotion_rule', 'quote_audits')
    op.drop_index('ix_quote_audit_quote', 'quote_audits')
    op.drop_table('quote_audits')
    
    op.drop_index('ix_quote_line_cartitem', 'quote_lines')
    op.drop_index('ix_quote_line_quote', 'quote_lines')
    op.drop_table('quote_lines')
    
    op.drop_index('ix_quote_created', 'quotes')
    op.drop_index('ix_quote_ruleset', 'quotes')
    op.drop_index('ix_quote_cart', 'quotes')
    op.drop_table('quotes')
    
    op.drop_index('ix_cart_item_category', 'cart_items')
    op.drop_index('ix_cart_item_product', 'cart_items')
    op.drop_index('ix_cart_item_cart', 'cart_items')
    op.drop_table('cart_items')
    
    op.drop_index('ix_cart_created', 'carts')
    op.drop_index('ix_cart_customer', 'carts')
    op.drop_table('carts')
    
    op.drop_index('ix_promotion_rule_exclusivity', 'promotion_rules')
    op.drop_index('ix_promotion_rule_active', 'promotion_rules')
    op.drop_index('ix_promotion_rule_priority', 'promotion_rules')
    op.drop_index('ix_promotion_rule_type', 'promotion_rules')
    op.drop_index('ix_promotion_rule_ruleset', 'promotion_rules')
    op.drop_table('promotion_rules')
    
    op.drop_index('ix_promotion_ruleset_status', 'promotion_rule_set_versions')
    op.drop_table('promotion_rule_set_versions')
