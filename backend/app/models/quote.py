"""
Quote models for pricing results, line items, and audit trails.
"""
from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Index,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class Quote(Base):
    """
    A pricing result for a cart using a specific rule set version.
    
    Quotes are immutable records of pricing decisions. All monetary values
    are in integer minor units (e.g., cents for USD).
    """
    
    __tablename__ = "quotes"
    
    id = Column(Integer, primary_key=True, index=True)
    cart_id = Column(Integer, ForeignKey("carts.id"), nullable=False)
    rule_set_version_id = Column(Integer, ForeignKey("promotion_rule_set_versions.id"), nullable=False)
    
    # Pricing (all in minor units)
    subtotal_minor = Column(Integer, nullable=False)  # Total before discounts
    total_discount_minor = Column(Integer, nullable=False, default=0)  # Total discount applied
    total_minor = Column(Integer, nullable=False)  # Final total (subtotal - discount)
    
    currency = Column(String(3), nullable=False, default="USD")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    cart = relationship(
        "Cart",
        back_populates="quotes",
    )
    rule_set_version = relationship(
        "PromotionRuleSetVersion",
        back_populates="quotes",
    )
    lines = relationship(
        "QuoteLine",
        back_populates="quote",
        cascade="all, delete-orphan",
    )
    audits = relationship(
        "QuoteAudit",
        back_populates="quote",
        cascade="all, delete-orphan",
    )
    
    __table_args__ = (
        Index("ix_quote_cart", "cart_id"),
        Index("ix_quote_ruleset", "rule_set_version_id"),
        Index("ix_quote_created", "created_at"),
    )
    
    def __repr__(self):
        return f"<Quote(id={self.id}, cart_id={self.cart_id}, total={self.total_minor})>"


class QuoteLine(Base):
    """
    A line item in a quote, mapping to a cart item with its allocated discount.
    
    Preserves original line price and allocated discount for exact discount
    allocation and partial returns.
    All monetary values are in integer minor units.
    """
    
    __tablename__ = "quote_lines"
    
    id = Column(Integer, primary_key=True, index=True)
    quote_id = Column(Integer, ForeignKey("quotes.id"), nullable=False)
    cart_item_id = Column(Integer, ForeignKey("cart_items.id"), nullable=False)
    
    # Pricing (in minor units)
    line_subtotal_minor = Column(Integer, nullable=False)  # quantity * unit_price
    allocated_discount_minor = Column(Integer, nullable=False, default=0)
    line_total_minor = Column(Integer, nullable=False)  # line_subtotal - allocated_discount
    
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    quote = relationship(
        "Quote",
        back_populates="lines",
    )
    cart_item = relationship(
        "CartItem",
        back_populates="quote_lines",
    )
    
    __table_args__ = (
        Index("ix_quote_line_quote", "quote_id"),
        Index("ix_quote_line_cartitem", "cart_item_id"),
    )
    
    def __repr__(self):
        return f"<QuoteLine(id={self.id}, quote_id={self.quote_id}, line_total={self.line_total_minor})>"


class QuoteAudit(Base):
    """
    Audit record of a promotion rule's evaluation for a quote.
    
    Tracks whether a rule was applied or rejected and the reason,
    enabling explanation of pricing decisions to customers.
    """
    
    __tablename__ = "quote_audits"
    
    id = Column(Integer, primary_key=True, index=True)
    quote_id = Column(Integer, ForeignKey("quotes.id"), nullable=False)
    promotion_rule_id = Column(Integer, ForeignKey("promotion_rules.id"), nullable=False)
    
    # Decision and reason
    applied = Column(Integer, nullable=False)  # 1 = applied, 0 = rejected
    reason = Column(String(500), nullable=True)  # Explanation for the decision
    
    # Discount (in minor units), if applied
    discount_amount_minor = Column(Integer, nullable=False, default=0)
    
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    quote = relationship(
        "Quote",
        back_populates="audits",
    )
    promotion_rule = relationship(
        "PromotionRule",
        back_populates="quote_audits",
    )
    
    __table_args__ = (
        Index("ix_quote_audit_quote", "quote_id"),
        Index("ix_quote_audit_promotion_rule", "promotion_rule_id"),
        Index("ix_quote_audit_applied", "applied"),
    )
    
    def __repr__(self):
        return f"<QuoteAudit(id={self.id}, quote_id={self.quote_id}, applied={self.applied})>"
