"""Shared deterministic pricing rules, strict validation, and CLI I/O helpers."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Callable

MIN_AMOUNT_VND = 0
MAX_AMOUNT_VND = 1_000_000_000
_MAX_JSON_INT_DIGITS = 100

AUTO_DISCOUNT_THRESHOLD_VND = 520_000
AUTO_DISCOUNT_RATE_NUM = 9
AUTO_DISCOUNT_RATE_DEN = 100
AUTO_DISCOUNT_CAP_VND = 95_000

FREE_SHIPPING_THRESHOLD_VND = 1_080_000
VOUCHER_DISCOUNT_VND = 0

INVALID_INPUT_ERROR = "INVALID_INPUT"


def is_strict_int(value: Any) -> bool:
    """Return True only for exact integers, explicitly rejecting booleans."""
    return isinstance(value, int) and not isinstance(value, bool)


def is_valid_money_int(
    value: Any,
    min_value: int = MIN_AMOUNT_VND,
    max_value: int = MAX_AMOUNT_VND,
) -> bool:
    """Validate that value is a strict integer within [min_value, max_value]."""
    return is_strict_int(value) and min_value <= value <= max_value


def is_valid_order_id(value: Any) -> bool:
    """Validate that order id is a non-empty string."""
    return isinstance(value, str) and value.strip() != ""


def _sanitize_json_value(value: Any) -> Any:
    """Replace non-finite floats so serialized error payloads stay valid RFC 8259 JSON."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, list):
        return [_sanitize_json_value(item) for item in value]
    if isinstance(value, dict):
        return {str(k): _sanitize_json_value(v) for k, v in value.items()}
    return value


def _safe_parse_json_int(token: str) -> int | None:
    """Parse JSON integer safely, turning oversized tokens (>100 digits) into None."""
    if len(token.lstrip("+-")) > _MAX_JSON_INT_DIGITS:
        return None
    return int(token)


def make_error_result(item_id: Any) -> dict[str, Any]:
    """Build the standard per-item error response object."""
    return {
        "id": _sanitize_json_value(item_id),
        "error": INVALID_INPUT_ERROR,
    }


def compute_automatic_discount(discount_base_vnd: int) -> int:
    """Calculate floor 9% discount capped at 95,000 VND when base > 520,000 VND."""
    if discount_base_vnd > AUTO_DISCOUNT_THRESHOLD_VND:
        raw_discount = (
            discount_base_vnd * AUTO_DISCOUNT_RATE_NUM
        ) // AUTO_DISCOUNT_RATE_DEN
        return min(raw_discount, AUTO_DISCOUNT_CAP_VND)
    return 0


def compute_shipping_fee(subtotal_vnd: int, shipping_vnd: int) -> int:
    """Apply free shipping when original full subtotal >= 1,080,000 VND."""
    if subtotal_vnd >= FREE_SHIPPING_THRESHOLD_VND:
        return 0
    return shipping_vnd


def calculate_payment(
    order_id: str,
    subtotal_vnd: int,
    shipping_vnd: int,
    discount_base_vnd: int,
) -> dict[str, Any]:
    """Compute final payment fields using exact integer arithmetic."""
    automatic_discount = compute_automatic_discount(discount_base_vnd)
    voucher_discount = VOUCHER_DISCOUNT_VND
    final_shipping = compute_shipping_fee(subtotal_vnd, shipping_vnd)
    total = subtotal_vnd - automatic_discount - voucher_discount + final_shipping

    return {
        "id": order_id,
        "automatic_discount": automatic_discount,
        "voucher_discount": voucher_discount,
        "shipping": final_shipping,
        "total": total,
    }


def process_batch(
    items: list[Any],
    item_solver: Callable[[Any], dict[str, Any]],
) -> list[dict[str, Any]]:
    """Process every item independently without letting one error stop the batch."""
    results: list[dict[str, Any]] = []
    for item in items:
        try:
            results.append(item_solver(item))
        except Exception as exc:  # Defensive fallback to preserve batch isolation.
            fallback_id = item.get("id") if isinstance(item, dict) else None
            print(
                f"Unexpected error processing item {fallback_id!r}: {exc}",
                file=sys.stderr,
            )
            results.append(make_error_result(fallback_id))
    return results


def _read_json_text(input_path: str | None) -> str:
    """Read UTF-8 JSON text from a file path or stdin."""
    if input_path is None or input_path == "-":
        return sys.stdin.buffer.read().decode("utf-8-sig")
    return Path(input_path).read_text(encoding="utf-8-sig")


def run_cli(
    argv: list[str] | None,
    batch_solver: Callable[[list[Any]], list[dict[str, Any]]],
    description: str,
) -> int:
    """Run JSON array CLI supporting file or stdin input and stdout-only JSON output."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "input_file",
        nargs="?",
        default=None,
        help="Path to JSON array file (omit or pass '-' to read from stdin).",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Optional UTF-8 output JSON file path (writes to stdout if omitted).",
    )
    args = parser.parse_args(argv)

    try:
        raw_text = _read_json_text(args.input_file)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading input: {exc}", file=sys.stderr)
        return 1

    try:
        payload = json.loads(raw_text, parse_int=_safe_parse_json_int)
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"Invalid JSON input: {exc}", file=sys.stderr)
        return 1

    if not isinstance(payload, list):
        print("Invalid JSON input: top-level value must be a JSON array.", file=sys.stderr)
        return 1

    results = batch_solver(payload)
    output_text = json.dumps(results, ensure_ascii=False, indent=2, allow_nan=False)

    if args.output is not None:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(output_text + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"Error writing output file: {exc}", file=sys.stderr)
            return 1
    else:
        if hasattr(sys.stdout, "reconfigure"):
            try:
                sys.stdout.reconfigure(encoding="utf-8")
            except (AttributeError, OSError, ValueError):
                pass
        print(output_text)

    return 0

