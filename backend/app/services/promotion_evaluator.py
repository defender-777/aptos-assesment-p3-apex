"""
Promotion rule evaluation engine.

Evaluates individual promotion rules against carts.
Does not perform stacking or optimization.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta

from app.schemas.promotions import PromotionRuleSchema, CartSchema, CartItemSchema
from app.schemas.evaluation import EvaluationResult, EligibilityCheckResult
from app.models.redemption import CustomerRedemption


class PromotionEvaluator:
    """Base class and dispatcher for promotion rule evaluation."""
    
    @staticmethod
    def evaluate(
        rule: PromotionRuleSchema,
        cart: CartSchema,
        customer_id: Optional[str] = None,
        reference_date: Optional[datetime] = None,
    ) -> EvaluationResult:
        """
        Evaluate a single promotion rule against a cart.
        
        Args:
            rule: Promotion rule to evaluate
            cart: Shopping cart with items
            customer_id: Customer identifier (required for some rule types)
            reference_date: Reference date for time-based eligibility (defaults to now)
        
        Returns:
            EvaluationResult with eligibility and discount information
        """
        if not rule.is_active:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Promotion is not active",
                eligible_item_ids=[],
            )
        
        try:
            if rule.rule_type == "percentage":
                return _evaluate_percentage(rule, cart)
            elif rule.rule_type == "fixed":
                return _evaluate_fixed(rule, cart)
            elif rule.rule_type == "bogo":
                return _evaluate_bogo(rule, cart)
            elif rule.rule_type == "bundle":
                return _evaluate_bundle(rule, cart)
            elif rule.rule_type == "threshold":
                return _evaluate_threshold(rule, cart)
            elif rule.rule_type == "nth_visit":
                return _evaluate_nth_visit(rule, cart, customer_id)
            else:
                return EvaluationResult(
                    rule_id=rule.id,
                    rule_type=rule.rule_type,
                    eligible=False,
                    discount_amount_minor=0,
                    reason=f"Unknown rule type: {rule.rule_type}",
                    eligible_item_ids=[],
                )
        except Exception as e:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason=f"Evaluation error: {str(e)}",
                eligible_item_ids=[],
            )


def _evaluate_percentage(rule: PromotionRuleSchema, cart: CartSchema) -> EvaluationResult:
    """Evaluate a percentage discount promotion."""
    
    try:
        config = rule.config
        percentage = config.get("percentage")
        applicable_to = config.get("applicable_to")
        
        if percentage is None or percentage <= 0 or percentage > 100:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Invalid percentage configuration",
                eligible_item_ids=[],
            )
        
        if applicable_to not in ("item", "category"):
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Invalid applicable_to configuration",
                eligible_item_ids=[],
            )
        
        # Find eligible items
        eligible_items = []
        eligible_item_ids = []
        
        if applicable_to == "item":
            item_ids = config.get("item_ids", [])
            eligible_items = [item for item in cart.items if item.product_id in item_ids]
            eligible_item_ids = [item.id for item in eligible_items]
        else:  # category
            category_ids = config.get("category_ids", [])
            eligible_items = [item for item in cart.items if item.category in category_ids]
            eligible_item_ids = [item.id for item in eligible_items]
        
        if not eligible_items:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="No eligible items in cart",
                eligible_item_ids=[],
            )
        
        # Calculate eligible subtotal
        eligible_subtotal = sum(
            item.quantity * item.unit_price_minor
            for item in eligible_items
        )
        
        # Calculate discount (integer minor units)
        discount = (eligible_subtotal * percentage) // 100
        
        return EvaluationResult(
            rule_id=rule.id,
            rule_type=rule.rule_type,
            eligible=True,
            discount_amount_minor=discount,
            reason=f"Applied {percentage}% discount to {len(eligible_items)} eligible item(s)",
            eligible_item_ids=eligible_item_ids,
            details={
                "percentage": percentage,
                "eligible_subtotal": eligible_subtotal,
                "discount": discount,
            }
        )
    except Exception as e:
        return EvaluationResult(
            rule_id=rule.id,
            rule_type=rule.rule_type,
            eligible=False,
            discount_amount_minor=0,
            reason=f"Percentage discount evaluation error: {str(e)}",
            eligible_item_ids=[],
        )


def _evaluate_fixed(rule: PromotionRuleSchema, cart: CartSchema) -> EvaluationResult:
    """Evaluate a fixed amount discount promotion."""
    
    try:
        config = rule.config
        amount_minor = config.get("amount_minor")
        applicable_to = config.get("applicable_to")
        
        if amount_minor is None or amount_minor <= 0:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Invalid fixed amount configuration",
                eligible_item_ids=[],
            )
        
        if applicable_to not in ("item", "category"):
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Invalid applicable_to configuration",
                eligible_item_ids=[],
            )
        
        # Find eligible items
        eligible_items = []
        eligible_item_ids = []
        
        if applicable_to == "item":
            item_ids = config.get("item_ids", [])
            eligible_items = [item for item in cart.items if item.product_id in item_ids]
            eligible_item_ids = [item.id for item in eligible_items]
        else:  # category
            category_ids = config.get("category_ids", [])
            eligible_items = [item for item in cart.items if item.category in category_ids]
            eligible_item_ids = [item.id for item in eligible_items]
        
        if not eligible_items:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="No eligible items in cart",
                eligible_item_ids=[],
            )
        
        # Calculate eligible subtotal and cap discount
        eligible_subtotal = sum(
            item.quantity * item.unit_price_minor
            for item in eligible_items
        )
        
        discount = min(amount_minor, eligible_subtotal)
        
        return EvaluationResult(
            rule_id=rule.id,
            rule_type=rule.rule_type,
            eligible=True,
            discount_amount_minor=discount,
            reason=f"Applied fixed discount to {len(eligible_items)} eligible item(s)",
            eligible_item_ids=eligible_item_ids,
            details={
                "configured_discount": amount_minor,
                "eligible_subtotal": eligible_subtotal,
                "applied_discount": discount,
            }
        )
    except Exception as e:
        return EvaluationResult(
            rule_id=rule.id,
            rule_type=rule.rule_type,
            eligible=False,
            discount_amount_minor=0,
            reason=f"Fixed discount evaluation error: {str(e)}",
            eligible_item_ids=[],
        )


def _evaluate_bogo(rule: PromotionRuleSchema, cart: CartSchema) -> EvaluationResult:
    """Evaluate a Buy X Get Y (BOGO) promotion."""
    
    try:
        config = rule.config
        buy_qty = config.get("buy_qty")
        get_qty = config.get("get_qty")
        eligible_items = config.get("eligible_items", [])
        
        if not buy_qty or buy_qty <= 0:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Invalid buy quantity",
                eligible_item_ids=[],
            )
        
        if not get_qty or get_qty <= 0:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Invalid get quantity",
                eligible_item_ids=[],
            )
        
        if not eligible_items:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="No eligible items configured",
                eligible_item_ids=[],
            )
        
        # Find items matching eligible_items
        matching_items = [
            item for item in cart.items
            if item.product_id in eligible_items
        ]
        
        if not matching_items:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="No matching eligible items in cart",
                eligible_item_ids=[],
            )
        
        # Count total quantity of eligible items
        total_eligible_qty = sum(item.quantity for item in matching_items)
        
        # Need at least (buy_qty + get_qty) items to form a complete set
        min_required = buy_qty + get_qty
        if total_eligible_qty < min_required:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason=f"Insufficient quantity: need {min_required} items for complete set, have {total_eligible_qty}",
                eligible_item_ids=[],
            )
        
        # Sort items by unit price (ascending) to identify cheapest
        sorted_items = sorted(matching_items, key=lambda x: x.unit_price_minor)
        
        # Calculate how many free units we can give
        # Each complete promotion set requires (buy_qty + get_qty) total items
        # Complete sets = total_qty // (buy_qty + get_qty)
        # Free units = complete_sets * get_qty
        free_units_available = (total_eligible_qty // (buy_qty + get_qty)) * get_qty
        
        # Allocate free units starting from cheapest items
        discount_total = 0
        free_units_to_allocate = free_units_available
        eligible_item_ids = []
        
        for item in sorted_items:
            if free_units_to_allocate <= 0:
                break
            
            free_from_this_item = min(free_units_to_allocate, item.quantity)
            discount_total += free_from_this_item * item.unit_price_minor
            free_units_to_allocate -= free_from_this_item
            
            if free_from_this_item > 0:
                eligible_item_ids.append(item.id)
        
        return EvaluationResult(
            rule_id=rule.id,
            rule_type=rule.rule_type,
            eligible=True,
            discount_amount_minor=discount_total,
            reason=f"Buy {buy_qty} Get {get_qty} applied: {free_units_available} free units",
            eligible_item_ids=eligible_item_ids,
            details={
                "buy_qty": buy_qty,
                "get_qty": get_qty,
                "total_eligible_qty": total_eligible_qty,
                "free_units_given": free_units_available,
                "discount": discount_total,
            }
        )
    except Exception as e:
        return EvaluationResult(
            rule_id=rule.id,
            rule_type=rule.rule_type,
            eligible=False,
            discount_amount_minor=0,
            reason=f"BOGO evaluation error: {str(e)}",
            eligible_item_ids=[],
        )


def _evaluate_bundle(rule: PromotionRuleSchema, cart: CartSchema) -> EvaluationResult:
    """Evaluate a bundle pricing promotion."""
    
    try:
        config = rule.config
        bundle_items = config.get("items", [])
        bundle_price = config.get("bundle_price_minor")
        
        if not bundle_items:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="No bundle items configured",
                eligible_item_ids=[],
            )
        
        if bundle_price is None or bundle_price < 0:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Invalid bundle price",
                eligible_item_ids=[],
            )
        
        # Check if all bundle items are present with sufficient quantities
        eligible_item_ids = []
        bundle_original_price = 0
        
        # First pass: verify all required items exist
        for bundle_item in bundle_items:
            item_id = bundle_item.get("item_id")
            required_qty = bundle_item.get("quantity")
            
            cart_item = next(
                (item for item in cart.items if item.product_id == item_id),
                None
            )
            
            if not cart_item:
                return EvaluationResult(
                    rule_id=rule.id,
                    rule_type=rule.rule_type,
                    eligible=False,
                    discount_amount_minor=0,
                    reason=f"Bundle item {item_id} not found in cart",
                    eligible_item_ids=[],
                )
        
        # Second pass: calculate how many complete bundles can be formed
        complete_bundles = None
        for bundle_item in bundle_items:
            item_id = bundle_item.get("item_id")
            required_qty = bundle_item.get("quantity")
            
            cart_item = next(
                (item for item in cart.items if item.product_id == item_id)
            )
            
            bundles_from_this_item = cart_item.quantity // required_qty
            if complete_bundles is None:
                complete_bundles = bundles_from_this_item
            else:
                complete_bundles = min(complete_bundles, bundles_from_this_item)
        
        if complete_bundles == 0:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Insufficient quantities to form even one complete bundle",
                eligible_item_ids=[],
            )
        
        # Third pass: calculate original price for all complete bundles
        for bundle_item in bundle_items:
            item_id = bundle_item.get("item_id")
            required_qty = bundle_item.get("quantity")
            
            cart_item = next(
                (item for item in cart.items if item.product_id == item_id)
            )
            
            bundle_original_price += required_qty * cart_item.unit_price_minor * complete_bundles
            if cart_item.id not in eligible_item_ids:
                eligible_item_ids.append(cart_item.id)
        
        # Calculate total bundle price for all complete bundles
        bundle_total_price = bundle_price * complete_bundles
        
        # Calculate discount
        if bundle_total_price >= bundle_original_price:
            discount = 0
            reason = "Bundle price not lower than original subtotal"
        else:
            discount = bundle_original_price - bundle_total_price
            reason = f"Bundle pricing applied ({complete_bundles} complete set{'s' if complete_bundles > 1 else ''})"
        
        return EvaluationResult(
            rule_id=rule.id,
            rule_type=rule.rule_type,
            eligible=discount > 0,
            discount_amount_minor=discount,
            reason=reason,
            eligible_item_ids=eligible_item_ids,
            details={
                "complete_bundles": complete_bundles,
                "bundle_original_price": bundle_original_price,
                "bundle_price": bundle_total_price,
                "discount": discount,
            }
        )
    except Exception as e:
        return EvaluationResult(
            rule_id=rule.id,
            rule_type=rule.rule_type,
            eligible=False,
            discount_amount_minor=0,
            reason=f"Bundle evaluation error: {str(e)}",
            eligible_item_ids=[],
        )


def _evaluate_threshold(rule: PromotionRuleSchema, cart: CartSchema) -> EvaluationResult:
    """Evaluate an order-level threshold discount."""
    
    try:
        config = rule.config
        threshold_minor = config.get("threshold_minor")
        discount_minor = config.get("discount_minor")
        
        if threshold_minor is None or threshold_minor <= 0:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Invalid threshold configuration",
                eligible_item_ids=[],
            )
        
        if discount_minor is None or discount_minor <= 0:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Invalid discount configuration",
                eligible_item_ids=[],
            )
        
        # Calculate cart subtotal
        cart_subtotal = sum(
            item.quantity * item.unit_price_minor
            for item in cart.items
        )
        
        if cart_subtotal < threshold_minor:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason=f"Cart subtotal {cart_subtotal} below threshold {threshold_minor}",
                eligible_item_ids=[],
            )
        
        # Cap discount at cart subtotal
        discount = min(discount_minor, cart_subtotal)
        
        # All items are eligible for this order-level discount
        eligible_item_ids = [item.id for item in cart.items]
        
        return EvaluationResult(
            rule_id=rule.id,
            rule_type=rule.rule_type,
            eligible=True,
            discount_amount_minor=discount,
            reason=f"Order total {cart_subtotal} meets threshold {threshold_minor}",
            eligible_item_ids=eligible_item_ids,
            details={
                "cart_subtotal": cart_subtotal,
                "threshold": threshold_minor,
                "configured_discount": discount_minor,
                "applied_discount": discount,
            }
        )
    except Exception as e:
        return EvaluationResult(
            rule_id=rule.id,
            rule_type=rule.rule_type,
            eligible=False,
            discount_amount_minor=0,
            reason=f"Threshold evaluation error: {str(e)}",
            eligible_item_ids=[],
        )


def _evaluate_nth_visit(
    rule: PromotionRuleSchema,
    cart: CartSchema,
    customer_id: Optional[str] = None,
) -> EvaluationResult:
    """Evaluate an Nth monthly visit promotion."""
    
    try:
        if not customer_id:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Customer ID required for nth visit promotion",
                eligible_item_ids=[],
            )
        
        config = rule.config
        month = config.get("month")
        visit_number = config.get("visit_number")
        discount_minor = config.get("discount_minor")
        
        if not month or month < 1 or month > 12:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Invalid month configuration",
                eligible_item_ids=[],
            )
        
        if not visit_number or visit_number <= 0:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Invalid visit number configuration",
                eligible_item_ids=[],
            )
        
        if discount_minor is None or discount_minor <= 0:
            return EvaluationResult(
                rule_id=rule.id,
                rule_type=rule.rule_type,
                eligible=False,
                discount_amount_minor=0,
                reason="Invalid discount configuration",
                eligible_item_ids=[],
            )
        
        # Note: Actual visit counting is not implemented in this milestone.
        # This is a placeholder that would be implemented when customer visit context is available.
        
        return EvaluationResult(
            rule_id=rule.id,
            rule_type=rule.rule_type,
            eligible=False,
            discount_amount_minor=0,
            reason="Nth visit evaluation requires customer visit context (not yet implemented)",
            eligible_item_ids=[],
        )
    except Exception as e:
        return EvaluationResult(
            rule_id=rule.id,
            rule_type=rule.rule_type,
            eligible=False,
            discount_amount_minor=0,
            reason=f"Nth visit evaluation error: {str(e)}",
            eligible_item_ids=[],
        )


def check_30day_eligibility(
    customer_id: str,
    rule_id: int,
    reference_date: Optional[datetime] = None,
) -> EligibilityCheckResult:
    """
    Check if a customer can redeem a promotion within the 30-day window.
    
    Args:
        customer_id: Customer identifier
        rule_id: Promotion rule ID
        reference_date: Reference date for 30-day calculation (defaults to now)
    
    Returns:
        EligibilityCheckResult indicating eligibility and reason
    
    Note: This is a placeholder implementation. It does not actually query the database.
    Full implementation requires database access in a service context.
    """
    
    if reference_date is None:
        reference_date = datetime.utcnow()
    
    # In a full implementation, this would query CustomerRedemption table:
    # cutoff_date = reference_date - timedelta(days=30)
    # recent_redemption = CustomerRedemption.query.filter(
    #     CustomerRedemption.customer_id == customer_id,
    #     CustomerRedemption.promotion_rule_id == rule_id,
    #     CustomerRedemption.redeemed_at >= cutoff_date,
    # ).first()
    #
    # if recent_redemption:
    #     return EligibilityCheckResult(
    #         eligible=False,
    #         reason=f"Already redeemed on {recent_redemption.redeemed_at}"
    #     )
    
    return EligibilityCheckResult(
        eligible=True,
        reason="Eligible for redemption (30-day check not yet implemented)"
    )
