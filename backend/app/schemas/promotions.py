"""
Pydantic schemas for promotion rules and configurations.
"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class PercentageDiscountConfig(BaseModel):
    """Configuration for percentage discount promotion."""
    
    percentage: int = Field(..., gt=0, le=100, description="Discount percentage (1-100)")
    applicable_to: str = Field(..., description="'item' or 'category'")
    item_ids: Optional[List[str]] = Field(default=None, description="Specific item IDs if applicable_to='item'")
    category_ids: Optional[List[str]] = Field(default=None, description="Specific categories if applicable_to='category'")
    
    @field_validator('applicable_to')
    @classmethod
    def validate_applicable_to(cls, v):
        if v not in ('item', 'category'):
            raise ValueError("applicable_to must be 'item' or 'category'")
        return v


class FixedDiscountConfig(BaseModel):
    """Configuration for fixed amount discount promotion."""
    
    amount_minor: int = Field(..., gt=0, description="Discount amount in minor units (cents)")
    applicable_to: str = Field(..., description="'item' or 'category'")
    item_ids: Optional[List[str]] = Field(default=None, description="Specific item IDs if applicable_to='item'")
    category_ids: Optional[List[str]] = Field(default=None, description="Specific categories if applicable_to='category'")
    
    @field_validator('applicable_to')
    @classmethod
    def validate_applicable_to(cls, v):
        if v not in ('item', 'category'):
            raise ValueError("applicable_to must be 'item' or 'category'")
        return v


class BuyXGetYConfig(BaseModel):
    """Configuration for Buy X Get Y (BOGO) promotion."""
    
    buy_qty: int = Field(..., gt=0, description="Quantity required to purchase")
    get_qty: int = Field(..., gt=0, description="Quantity given free")
    free_item: bool = Field(default=True, description="Whether free items are cheapest eligible")
    eligible_items: List[str] = Field(..., description="Item IDs eligible for this promotion")


class BundleItemConfig(BaseModel):
    """Configuration for a single item in a bundle."""
    
    item_id: str = Field(..., description="Product ID")
    quantity: int = Field(..., gt=0, description="Required quantity in bundle")
    unit_price_minor: Optional[int] = Field(default=None, description="Expected unit price (for validation)")


class BundlePricingConfig(BaseModel):
    """Configuration for bundle pricing promotion."""
    
    items: List[BundleItemConfig] = Field(..., description="Items required for bundle")
    bundle_price_minor: int = Field(..., ge=0, description="Bundle price in minor units")


class ThresholdConfig(BaseModel):
    """Configuration for order-level threshold discount."""
    
    threshold_minor: int = Field(..., gt=0, description="Minimum cart subtotal in minor units")
    discount_minor: int = Field(..., gt=0, description="Discount amount in minor units")


class NthVisitConfig(BaseModel):
    """Configuration for Nth monthly visit promotion."""
    
    month: int = Field(..., gt=0, description="Month number (1=January, etc.)")
    visit_number: int = Field(..., gt=0, description="Which visit in the month (1st, 2nd, etc.)")
    discount_minor: int = Field(..., gt=0, description="Discount amount in minor units")


class PromotionRuleSchema(BaseModel):
    """Schema for a promotion rule."""
    
    id: int
    name: str
    rule_type: str = Field(..., description="Type: percentage, fixed, bogo, bundle, threshold, nth_visit")
    priority: int = Field(default=0, description="Priority for evaluation order")
    stackable: bool = Field(default=True, description="Whether rule can stack with others")
    exclusivity_group: Optional[str] = Field(default=None, description="Group for mutual exclusivity")
    is_active: bool = Field(default=True, description="Whether rule is active")
    config: Dict[str, Any] = Field(..., description="Type-specific configuration")
    
    @field_validator('rule_type')
    @classmethod
    def validate_rule_type(cls, v):
        valid_types = ('percentage', 'fixed', 'bogo', 'bundle', 'threshold', 'nth_visit')
        if v not in valid_types:
            raise ValueError(f"rule_type must be one of {valid_types}")
        return v
    
    class Config:
        from_attributes = True  # Allow ORM model conversion


class CartItemSchema(BaseModel):
    """Schema for a cart item."""
    
    id: int
    product_id: str
    product_name: str
    category: Optional[str] = None
    quantity: int
    unit_price_minor: int
    
    class Config:
        from_attributes = True


class CartSchema(BaseModel):
    """Schema for a shopping cart."""
    
    id: int
    customer_id: str
    items: List[CartItemSchema]
    
    class Config:
        from_attributes = True
