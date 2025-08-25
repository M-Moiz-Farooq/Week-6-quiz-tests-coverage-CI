# mymodule.py
# Two core functions with multiple branches + one function designed for mocking.

from typing import Optional, Dict, Any


def safe_divide(a: float, b: float) -> float:
    """
    Divide a by b. If b == 0, return +inf.
    Handles ints/floats; raises TypeError for non-numeric inputs.
    """
    if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        raise TypeError("safe_divide expects numeric inputs")
    try:
        return a / b
    except ZeroDivisionError:
        return float("inf")


def price_after_discounts(
    subtotal: float,
    *,
    coupon: Optional[Dict[str, Any]] = None,
    loyalty_level: Optional[str] = None,
    shipping_region: str = "local",
) -> float:
    """
    Compute a final price with several logical branches:
    - Validates subtotal
    - Optional coupon: {'type': 'percent'|'fixed', 'value': number, 'min_spend': number|None, 'cap': number|None}
    - Loyalty modifiers: 'silver' (-2%), 'gold' (-5%), 'platinum' (-8%)
    - Shipping by region: 'local' (free >= $50 else $5), 'intl' (flat $20), 'rural' ($10)
    - Floors at 0 and rounds to 2 decimals

    Returns the final amount due.
    """
    if not isinstance(subtotal, (int, float)):
        raise TypeError("subtotal must be numeric")
    if subtotal < 0:
        raise ValueError("subtotal cannot be negative")

    total = float(subtotal)

    # Apply coupon if present
    if coupon:
        ctype = coupon.get("type")
        value = coupon.get("value", 0)
        min_spend = coupon.get("min_spend")
        cap = coupon.get("cap")

        if ctype not in {"percent", "fixed"}:
            raise ValueError("coupon.type must be 'percent' or 'fixed'")
        if not isinstance(value, (int, float)) or value < 0:
            raise ValueError("coupon.value must be a non-negative number")

        if min_spend is not None and total < float(min_spend):
            # coupon does not apply
            pass
        else:
            if ctype == "percent":
                discount = total * (float(value) / 100.0)
            else:  # fixed
                discount = float(value)

            if cap is not None:
                discount = min(discount, float(cap))

            total -= discount

    # Loyalty discounts (stack after coupon)
    loyalty_map = {"silver": 0.02, "gold": 0.05, "platinum": 0.08}
    if loyalty_level:
        if loyalty_level not in loyalty_map:
            raise ValueError("unknown loyalty_level")
        total *= (1.0 - loyalty_map[loyalty_level])

    # Floor to zero BEFORE shipping decisions
    if total < 0:
        total = 0.0

    # Shipping rules
    region = shipping_region.lower()
    if region == "local":
        shipping = 0.0 if total >= 50 else 5.0
    elif region == "intl":
        shipping = 20.0
    elif region == "rural":
        shipping = 10.0
    else:
        raise ValueError("unknown shipping_region")

    total += shipping

    # Round like a checkout would
    return round(total, 2)


def convert_currency(amount: float, base: str, quote: str, api_client) -> float:
    """
    Convert amount from base -> quote using an injected api_client that provides:
      api_client.get_rate(base: str, quote: str) -> float
    Designed for mocking/stubbing in tests.
    """
    if amount < 0:
        raise ValueError("amount cannot be negative")
    if not base or not quote:
        raise ValueError("base and quote are required")

    rate = api_client.get_rate(base.upper(), quote.upper())
    if not isinstance(rate, (int, float)) or rate <= 0:
        raise RuntimeError("invalid rate returned from api")

    return round(amount * float(rate), 4)
