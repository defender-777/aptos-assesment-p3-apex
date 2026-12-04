"""
Schemas for promotion evaluation results.
"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class EvaluationResult(BaseModel):
    """
    Result of evaluating a single promotion rule against a cart.
    
    This is the common interface for all promotion type evaluators.
    """
    
    rule_id: int
    rule_type: str
    eligible: bool
    discount_amount_minor: int = 0
    reason: str
    eligible_item_ids: List[int] = []
    details: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True


class EligibilityCheckResult(BaseModel):
    """Result of an eligibility check (e.g., 30-day restriction)."""
    
    eligible: bool
    reason: str
