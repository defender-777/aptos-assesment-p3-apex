"""
Customer redemption tracking models.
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


class CustomerRedemption(Base):
    """
    Record of a customer redeeming a promotion via a quote.
    
    Basic data model for tracking redemptions. Enforcement of 30-day
    restrictions and concurrent access control are future concerns.
    """
    
    __tablename__ = "customer_redemptions"
    
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(String(255), nullable=False, index=True)
    promotion_rule_id = Column(Integer, ForeignKey("promotion_rules.id"), nullable=False)
    quote_id = Column(Integer, ForeignKey("quotes.id"), nullable=True)  # Quote where the rule was applied
    
    redeemed_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    promotion_rule = relationship(
        "PromotionRule",
        back_populates="redemptions",
    )
    quote = relationship(
        "Quote",
    )
    
    __table_args__ = (
        Index("ix_customer_redemption_customer", "customer_id"),
        Index("ix_customer_redemption_promotion", "promotion_rule_id"),
        Index("ix_customer_redemption_quote", "quote_id"),
        Index("ix_customer_redemption_redeemed_at", "redeemed_at"),
    )
    
    def __repr__(self):
        return f"<CustomerRedemption(id={self.id}, customer_id={self.customer_id}, promotion_rule_id={self.promotion_rule_id})>"
