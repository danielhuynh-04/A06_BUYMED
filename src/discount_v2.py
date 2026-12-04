"""Standalone V2 payment calculator with eligible amount for Buymed A06 Task 3."""

from __future__ import annotations

from typing import Any

try:
    from src.pricing_core import (
        calculate_payment,
        is_valid_money_int,
        is_valid_order_id,
        make_error_result,
        process_batch,
        run_cli,
    )
except ImportError:  # Allows direct execution: `python src/discount_v2.py`
    from pricing_core import (
        calculate_payment,
        is_valid_money_int,
        is_valid_order_id,
        make_error_result,
        process_batch,
        run_cli,
    )


def solve_item_v2(item: Any) -> dict[str, Any]:
    """Validate and compute V2 payment output using `eligible` for discounts."""
    if not isinstance(item, dict):
        return make_error_result(None)

    item_id = item.get("id")
    if not is_valid_order_id(item_id):
        return make_error_result(item_id)

    if "subtotal" not in item or "shipping" not in item or "eligible" not in item:
        return make_error_result(item_id)

    subtotal = item["subtotal"]
    shipping = item["shipping"]
    eligible = item["eligible"]

    if not is_valid_money_int(subtotal) or not is_valid_money_int(shipping):
        return make_error_result(item_id)

    if not is_valid_money_int(eligible, min_value=0, max_value=subtotal):
        return make_error_result(item_id)

    return calculate_payment(
        order_id=item_id,
        subtotal_vnd=subtotal,
        shipping_vnd=shipping,
        discount_base_vnd=eligible,
    )


def solve_batch_v2(items: list[Any]) -> list[dict[str, Any]]:
    """Process a list of V2 order objects independently."""
    return process_batch(items, solve_item_v2)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for V2 payment calculation."""
    return run_cli(
        argv=argv,
        batch_solver=solve_batch_v2,
        description="Compute V2 order discounts (using eligible), shipping, and totals.",
    )


if __name__ == "__main__":
    raise SystemExit(main())

