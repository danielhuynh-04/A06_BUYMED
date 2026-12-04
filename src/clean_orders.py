"""Transaction data cleaning and revenue aggregation for Buymed A06 Task 1."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

REQUIRED_COLUMNS: tuple[str, ...] = (
    "order_id",
    "customer_id",
    "status",
    "amount",
    "currency",
)
COMPLETED_STATUS = "COMPLETED"
SUPPORTED_CURRENCIES: frozenset[str] = frozenset({"VND", "USD"})
USD_TO_VND_RATE = 24_600

REASON_DUPLICATE = "DUPLICATE"
REASON_STATUS = "STATUS"
REASON_MISSING_AMOUNT = "MISSING_AMOUNT"
REASON_NEGATIVE_AMOUNT = "NEGATIVE_AMOUNT"
REASON_CURRENCY = "CURRENCY"

_STRICT_ASCII_INT_RE = re.compile(r"^[+-]?[0-9]+$")


@dataclass(frozen=True)
class CleanOrder:
    """Validated and currency-normalized order record."""

    order_id: str
    customer_id: str
    revenue_vnd: int


@dataclass(frozen=True)
class ExcludedOrder:
    """Excluded CSV record with 1-based physical line number and priority reason."""

    row: int
    order_id: str
    reason: str


@dataclass(frozen=True)
class CleaningResult:
    """Aggregated outputs of the order-cleaning pipeline."""

    clean_orders: list[CleanOrder]
    excluded_orders: list[ExcludedOrder]
    valid_orders: int
    total_revenue_vnd: int
    revenue_by_customer: dict[str, int]


def parse_strict_integer(raw_amount: str, row_number: int) -> int:
    """Parse an ASCII integer string, rejecting decimals or non-numeric strings."""
    stripped = raw_amount.strip()
    if not _STRICT_ASCII_INT_RE.fullmatch(stripped):
        raise ValueError(
            f"Row {row_number}: non-integer non-empty amount {raw_amount!r} "
            "cannot be classified under the specified exclusion reasons."
        )
    return int(stripped)


def convert_to_vnd(amount: int, currency: str) -> int:
    """Convert a supported integer amount to VND using exact integer math."""
    if currency == "VND":
        return amount
    if currency == "USD":
        return amount * USD_TO_VND_RATE
    raise ValueError(f"Unsupported currency: {currency!r}")


def clean_order_rows(rows: Iterable[tuple[int, dict[str, str]]]) -> CleaningResult:
    """Clean CSV rows following strict priority rules without mutating input order."""
    seen_order_ids: set[str] = set()
    clean_orders: list[CleanOrder] = []
    excluded_orders: list[ExcludedOrder] = []
    revenue_by_customer: dict[str, int] = {}

    for row_number, row in rows:
        order_id = row["order_id"]
        if order_id.strip() == "":
            raise ValueError(f"Row {row_number}: empty order_id is unspecified.")

        # Priority 1: DUPLICATE (mark seen on first occurrence even if excluded later).
        if order_id in seen_order_ids:
            excluded_orders.append(
                ExcludedOrder(row=row_number, order_id=order_id, reason=REASON_DUPLICATE)
            )
            continue
        seen_order_ids.add(order_id)

        # Priority 2: STATUS.
        if row["status"] != COMPLETED_STATUS:
            excluded_orders.append(
                ExcludedOrder(row=row_number, order_id=order_id, reason=REASON_STATUS)
            )
            continue

        # Priority 3: MISSING_AMOUNT (never coerce empty values to 0).
        raw_amount = row["amount"]
        if raw_amount.strip() == "":
            excluded_orders.append(
                ExcludedOrder(
                    row=row_number, order_id=order_id, reason=REASON_MISSING_AMOUNT
                )
            )
            continue

        # Priority 4: NEGATIVE_AMOUNT (0 is valid).
        amount = parse_strict_integer(raw_amount, row_number)
        if amount < 0:
            excluded_orders.append(
                ExcludedOrder(
                    row=row_number, order_id=order_id, reason=REASON_NEGATIVE_AMOUNT
                )
            )
            continue

        # Priority 5: CURRENCY.
        currency = row["currency"]
        if currency not in SUPPORTED_CURRENCIES:
            excluded_orders.append(
                ExcludedOrder(row=row_number, order_id=order_id, reason=REASON_CURRENCY)
            )
            continue

        customer_id = row["customer_id"]
        if customer_id.strip() == "":
            raise ValueError(
                f"Row {row_number}: empty customer_id on valid order {order_id!r}."
            )

        revenue_vnd = convert_to_vnd(amount, currency)
        clean_orders.append(
            CleanOrder(
                order_id=order_id,
                customer_id=customer_id,
                revenue_vnd=revenue_vnd,
            )
        )
        revenue_by_customer[customer_id] = (
            revenue_by_customer.get(customer_id, 0) + revenue_vnd
        )

    sorted_revenue_by_customer = dict(sorted(revenue_by_customer.items()))
    total_revenue_vnd = sum(order.revenue_vnd for order in clean_orders)

    return CleaningResult(
        clean_orders=clean_orders,
        excluded_orders=excluded_orders,
        valid_orders=len(clean_orders),
        total_revenue_vnd=total_revenue_vnd,
        revenue_by_customer=sorted_revenue_by_customer,
    )


def read_orders_csv(input_path: Path) -> list[tuple[int, dict[str, str]]]:
    """Read CSV rows while preserving 1-based physical CSV line numbers."""
    with input_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if header is None:
            raise ValueError(f"Input CSV is empty: {input_path}")
        if tuple(header) != REQUIRED_COLUMNS:
            raise ValueError(
                f"Unexpected CSV header {tuple(header)!r}; expected {REQUIRED_COLUMNS!r}"
            )

        rows: list[tuple[int, dict[str, str]]] = []
        prev_end_line = reader.line_num
        for raw_row in reader:
            row_start_line = prev_end_line + 1
            prev_end_line = reader.line_num
            if len(raw_row) != len(header):
                raise ValueError(
                    f"Row {row_start_line}: expected {len(header)} columns, "
                    f"got {len(raw_row)}."
                )
            rows.append((row_start_line, dict(zip(header, raw_row))))
        return rows


def write_cleaning_outputs(
    result: CleaningResult,
    clean_path: Path,
    excluded_path: Path,
    summary_path: Path,
) -> None:
    """Persist clean.csv, excluded.csv, and summary.json in deterministic UTF-8."""
    for target in (clean_path, excluded_path, summary_path):
        target.parent.mkdir(parents=True, exist_ok=True)

    with clean_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["order_id", "customer_id", "revenue_vnd"])
        for order in result.clean_orders:
            writer.writerow([order.order_id, order.customer_id, order.revenue_vnd])

    with excluded_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["row", "order_id", "reason"])
        for excluded in result.excluded_orders:
            writer.writerow([excluded.row, excluded.order_id, excluded.reason])

    summary_payload = {
        "valid_orders": result.valid_orders,
        "revenue_vnd": result.total_revenue_vnd,
        "revenue_by_customer": result.revenue_by_customer,
    }
    summary_path.write_text(
        json.dumps(summary_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def clean_orders_file(
    input_path: Path,
    clean_path: Path,
    excluded_path: Path,
    summary_path: Path,
) -> CleaningResult:
    """Run the full CSV cleaning pipeline from input file to output files."""
    rows = read_orders_csv(input_path)
    result = clean_order_rows(rows)
    write_cleaning_outputs(result, clean_path, excluded_path, summary_path)
    return result


def build_arg_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser for order cleaning."""
    parser = argparse.ArgumentParser(
        description="Clean transaction orders CSV and generate reconciled outputs."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("inputs/orders.csv"),
        help="Path to input orders CSV (default: inputs/orders.csv).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs"),
        help="Directory for output files (default: outputs).",
    )
    parser.add_argument(
        "--clean",
        type=Path,
        default=None,
        help="Optional explicit path for clean.csv.",
    )
    parser.add_argument(
        "--excluded",
        type=Path,
        default=None,
        help="Optional explicit path for excluded.csv.",
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=None,
        help="Optional explicit path for summary.json.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for Task 1 data cleaning."""
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    clean_path = args.clean or (args.output_dir / "clean.csv")
    excluded_path = args.excluded or (args.output_dir / "excluded.csv")
    summary_path = args.summary or (args.output_dir / "summary.json")

    try:
        clean_orders_file(
            input_path=args.input,
            clean_path=clean_path,
            excluded_path=excluded_path,
            summary_path=summary_path,
        )
    except (OSError, ValueError, csv.Error) as exc:
        print(f"Error cleaning orders: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

