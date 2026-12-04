"""
Cart models for shopping carts and line items.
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


class Cart(Base):
    """
    A shopping cart containing items for a customer.
    
    Carts are immutable after creation and are referenced by quotes.
    All monetary values are in integer minor units (e.g., cents for USD).
    """
    
    __tablename__ = "carts"
    
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(String(255), nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    items = relationship(
        "CartItem",
        back_populates="cart",
        cascade="all, delete-orphan",
    )
    quotes = relationship(
        "Quote",
        back_populates="cart",
    )
    
    __table_args__ = (
        Index("ix_cart_customer", "customer_id"),
        Index("ix_cart_created", "created_at"),
    )
    
    def __repr__(self):
        return f"<Cart(id={self.id}, customer_id={self.customer_id})>"


class CartItem(Base):
    """
    A line item in a cart.
    
    Represents a product with quantity and unit price.
    All prices are in integer minor units (no floating point).
    """
    
    __tablename__ = "cart_items"
    
    id = Column(Integer, primary_key=True, index=True)
    cart_id = Column(Integer, ForeignKey("carts.id"), nullable=False)
    
    # Product information
    product_id = Column(String(255), nullable=False)
    product_name = Column(String(255), nullable=False)
    category = Column(String(255), nullable=True)
    
    # Quantity and pricing (in minor units, e.g., cents)
    quantity = Column(Integer, nullable=False)
    unit_price_minor = Column(Integer, nullable=False)  # e.g., 1999 for $19.99
    
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    cart = relationship(
        "Cart",
        back_populates="items",
    )
    quote_lines = relationship(
        "QuoteLine",
        back_populates="cart_item",
    )
    
    __table_args__ = (
        Index("ix_cart_item_cart", "cart_id"),
        Index("ix_cart_item_product", "product_id"),
        Index("ix_cart_item_category", "category"),
    )
    
    def __repr__(self):
        return f"<CartItem(id={self.id}, product_id={self.product_id}, quantity={self.quantity})>"
