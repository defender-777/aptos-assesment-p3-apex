"""
Promotion rule models for versioned rule sets and individual rules.
"""
from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Boolean,
    ForeignKey,
    JSON,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class PromotionRuleSetVersion(Base):
    """
    A versioned promotion rule set.
    
    Each version represents a complete, immutable snapshot of active promotions
    at a point in time. Versions enable historical quote replay.
    """
    
    __tablename__ = "promotion_rule_set_versions"
    
    id = Column(Integer, primary_key=True, index=True)
    version_number = Column(Integer, nullable=False, index=True)
    status = Column(String(50), nullable=False, default="draft")  # draft, published, retired
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    published_at = Column(DateTime, nullable=True)
    
    # Relationships
    rules = relationship(
        "PromotionRule",
        back_populates="rule_set_version",
        cascade="all, delete-orphan",
    )
    quotes = relationship(
        "Quote",
        back_populates="rule_set_version",
    )
    
    __table_args__ = (
        UniqueConstraint("version_number", name="uq_promotion_ruleset_version"),
        Index("ix_promotion_ruleset_status", "status"),
    )
    
    def __repr__(self):
        return f"<PromotionRuleSetVersion(id={self.id}, version={self.version_number}, status={self.status})>"


class PromotionRule(Base):
    """
    An individual promotion rule within a rule set version.
    
    Rules define the conditions and benefits of a promotion. The configuration
    is stored as JSON to support flexible rule types (percentage, fixed, buy-x-get-y, etc).
    """
    
    __tablename__ = "promotion_rules"
    
    id = Column(Integer, primary_key=True, index=True)
    rule_set_version_id = Column(Integer, ForeignKey("promotion_rule_set_versions.id"), nullable=False)
    
    # Rule metadata
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    rule_type = Column(String(50), nullable=False)  # percentage, fixed, bogo, bundle, threshold, nth_visit
    priority = Column(Integer, nullable=False, default=0)
    
    # Stackability and exclusivity
    stackable = Column(Boolean, nullable=False, default=True)
    exclusivity_group = Column(String(255), nullable=True)  # Rules in same group are mutually exclusive
    is_active = Column(Boolean, nullable=False, default=True)
    
    # Configuration: flexible JSON to support all promotion types
    config = Column(JSON, nullable=False)  # Stores type-specific rule parameters
    
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    rule_set_version = relationship(
        "PromotionRuleSetVersion",
        back_populates="rules",
    )
    quote_audits = relationship(
        "QuoteAudit",
        back_populates="promotion_rule",
    )
    redemptions = relationship(
        "CustomerRedemption",
        back_populates="promotion_rule",
    )
    
    __table_args__ = (
        Index("ix_promotion_rule_ruleset", "rule_set_version_id"),
        Index("ix_promotion_rule_type", "rule_type"),
        Index("ix_promotion_rule_priority", "priority"),
        Index("ix_promotion_rule_active", "is_active"),
        Index("ix_promotion_rule_exclusivity", "exclusivity_group"),
    )
    
    def __repr__(self):
        return f"<PromotionRule(id={self.id}, name={self.name}, type={self.rule_type})>"
