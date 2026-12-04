"""Standalone V1 payment calculator for Buymed A06 Task 2."""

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
except ImportError:  # Allows direct execution: `python src/discount_v1.py`
    from pricing_core import (
        calculate_payment,
        is_valid_money_int,
        is_valid_order_id,
        make_error_result,
        process_batch,
        run_cli,
    )


def solve_item_v1(item: Any) -> dict[str, Any]:
    """Validate and compute V1 payment output for a single order object."""
    if not isinstance(item, dict):
        return make_error_result(None)

    item_id = item.get("id")
    if not is_valid_order_id(item_id):
        return make_error_result(item_id)

    if "subtotal" not in item or "shipping" not in item:
        return make_error_result(item_id)

    subtotal = item["subtotal"]
    shipping = item["shipping"]
    if not is_valid_money_int(subtotal) or not is_valid_money_int(shipping):
        return make_error_result(item_id)

    return calculate_payment(
        order_id=item_id,
        subtotal_vnd=subtotal,
        shipping_vnd=shipping,
        discount_base_vnd=subtotal,
    )


def solve_batch_v1(items: list[Any]) -> list[dict[str, Any]]:
    """Process a list of V1 order objects independently."""
    return process_batch(items, solve_item_v1)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for V1 payment calculation."""
    return run_cli(
        argv=argv,
        batch_solver=solve_batch_v1,
        description="Compute V1 order discounts, shipping, and totals from JSON array.",
    )


if __name__ == "__main__":
    raise SystemExit(main())

