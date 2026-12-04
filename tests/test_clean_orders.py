"""Automated tests and independent reconciliation checks for Task 1 (clean_orders)."""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

from src.clean_orders import (
    clean_order_rows,
    clean_orders_file,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _write_csv(path: Path, rows: list[list[str]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["order_id", "customer_id", "status", "amount", "currency"])
        writer.writerows(rows)
    return path


def test_valid_vnd_usd_and_zero_amount_preserved(tmp_path: Path) -> None:
    """Valid VND, USD (exact integer conversion), and 0-amount orders are retained."""
    csv_path = _write_csv(
        tmp_path / "orders.csv",
        [
            ["O1", "C1", "COMPLETED", "150000", "VND"],
            ["O2", "C2", "COMPLETED", "26", "USD"],
            ["O3", "C3", "COMPLETED", "0", "VND"],
            ["O4", "C4", "REFUNDED", "50000", "VND"],
        ],
    )
    clean_path = tmp_path / "clean.csv"
    excluded_path = tmp_path / "excluded.csv"
    summary_path = tmp_path / "summary.json"

    clean_orders_file(csv_path, clean_path, excluded_path, summary_path)

    with clean_path.open("r", encoding="utf-8", newline="") as handle:
        clean_rows = list(csv.DictReader(handle))
    assert clean_rows == [
        {"order_id": "O1", "customer_id": "C1", "revenue_vnd": "150000"},
        {"order_id": "O2", "customer_id": "C2", "revenue_vnd": str(26 * 24600)},
        {"order_id": "O3", "customer_id": "C3", "revenue_vnd": "0"},
    ]

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary == {
        "valid_orders": 3,
        "revenue_vnd": 150000 + 26 * 24600,
        "revenue_by_customer": {
            "C1": 150000,
            "C2": 26 * 24600,
            "C3": 0,  # Zero-revenue valid customer must be present; C4 excluded.
        },
    }


def test_exclusion_reasons_and_csv_line_numbers(tmp_path: Path) -> None:
    """Each invalid condition maps to the exact reason and 1-based physical line."""
    csv_path = _write_csv(
        tmp_path / "orders.csv",
        [
            ["O1", "C1", "PENDING", "100000", "VND"],      # row 2 -> STATUS
            ["O2", "C1", "COMPLETED", "", "VND"],          # row 3 -> MISSING_AMOUNT
            ["O3", "C1", "COMPLETED", "-50", "VND"],       # row 4 -> NEGATIVE_AMOUNT
            ["O4", "C1", "COMPLETED", "100", "EUR"],       # row 5 -> CURRENCY
            ["O5", "C1", "COMPLETED", "5000", "VND"],      # row 6 -> valid
            ["O5", "C1", "COMPLETED", "5000", "VND"],      # row 7 -> DUPLICATE
        ],
    )
    clean_path = tmp_path / "clean.csv"
    excluded_path = tmp_path / "excluded.csv"
    summary_path = tmp_path / "summary.json"

    clean_orders_file(csv_path, clean_path, excluded_path, summary_path)

    with excluded_path.open("r", encoding="utf-8", newline="") as handle:
        excluded_rows = list(csv.DictReader(handle))
    assert excluded_rows == [
        {"row": "2", "order_id": "O1", "reason": "STATUS"},
        {"row": "3", "order_id": "O2", "reason": "MISSING_AMOUNT"},
        {"row": "4", "order_id": "O3", "reason": "NEGATIVE_AMOUNT"},
        {"row": "5", "order_id": "O4", "reason": "CURRENCY"},
        {"row": "7", "order_id": "O5", "reason": "DUPLICATE"},
    ]


def test_duplicate_marks_seen_even_when_first_row_excluded() -> None:
    """First occurrence marks order_id seen even if excluded; second is DUPLICATE."""
    rows = [
        (2, {"order_id": "O10", "customer_id": "C1", "status": "CANCELLED", "amount": "100", "currency": "VND"}),
        (3, {"order_id": "O10", "customer_id": "C1", "status": "COMPLETED", "amount": "100", "currency": "VND"}),
        (4, {"order_id": "O11", "customer_id": "C2", "status": "COMPLETED", "amount": "", "currency": "VND"}),
        (5, {"order_id": "O11", "customer_id": "C2", "status": "COMPLETED", "amount": "500", "currency": "VND"}),
    ]
    result = clean_order_rows(rows)
    assert result.clean_orders == []
    assert result.valid_orders == 0
    assert result.total_revenue_vnd == 0
    assert result.revenue_by_customer == {}
    assert [(e.row, e.order_id, e.reason) for e in result.excluded_orders] == [
        (2, "O10", "STATUS"),
        (3, "O10", "DUPLICATE"),
        (4, "O11", "MISSING_AMOUNT"),
        (5, "O11", "DUPLICATE"),
    ]


def test_priority_order_strict() -> None:
    """Verify exact priority: DUPLICATE > STATUS > MISSING_AMOUNT > NEGATIVE_AMOUNT > CURRENCY."""
    rows = [
        # Seed O_DUP as excluded for STATUS first.
        (2, {"order_id": "O_DUP", "customer_id": "C1", "status": "PENDING", "amount": "", "currency": "EUR"}),
        # Duplicate + all other failures -> DUPLICATE wins.
        (3, {"order_id": "O_DUP", "customer_id": "C1", "status": "PENDING", "amount": "", "currency": "EUR"}),
        # STATUS beats MISSING_AMOUNT, NEGATIVE_AMOUNT, CURRENCY.
        (4, {"order_id": "O_STAT1", "customer_id": "C1", "status": "REFUNDED", "amount": "", "currency": "EUR"}),
        (5, {"order_id": "O_STAT2", "customer_id": "C1", "status": "CANCELLED", "amount": "-1", "currency": "EUR"}),
        # MISSING_AMOUNT beats CURRENCY (whitespace-only also treated as missing).
        (6, {"order_id": "O_MISS", "customer_id": "C1", "status": "COMPLETED", "amount": "   ", "currency": "EUR"}),
        # NEGATIVE_AMOUNT beats CURRENCY.
        (7, {"order_id": "O_NEG", "customer_id": "C1", "status": "COMPLETED", "amount": "-1", "currency": "EUR"}),
        # Only currency invalid -> CURRENCY.
        (8, {"order_id": "O_CUR", "customer_id": "C1", "status": "COMPLETED", "amount": "10", "currency": "JPY"}),
    ]
    result = clean_order_rows(rows)
    assert [(e.row, e.order_id, e.reason) for e in result.excluded_orders] == [
        (2, "O_DUP", "STATUS"),
        (3, "O_DUP", "DUPLICATE"),
        (4, "O_STAT1", "STATUS"),
        (5, "O_STAT2", "STATUS"),
        (6, "O_MISS", "MISSING_AMOUNT"),
        (7, "O_NEG", "NEGATIVE_AMOUNT"),
        (8, "O_CUR", "CURRENCY"),
    ]


@pytest.mark.parametrize(
    "bad_amount",
    ["12.5", "abc", "1,000", "NaN"],
)
def test_unspecified_malformed_amount_raises_explicitly(bad_amount: str) -> None:
    """Non-empty non-integer amounts raise ValueError instead of silent coercion."""
    rows = [
        (2, {"order_id": "O_BAD", "customer_id": "C1", "status": "COMPLETED", "amount": bad_amount, "currency": "VND"})
    ]
    with pytest.raises(ValueError, match="Row 2"):
        clean_order_rows(rows)


def test_independent_reconciliation_on_actual_dataset() -> None:
    """Independently reconcile inputs/orders.csv against outputs without production code."""
    input_csv = PROJECT_ROOT / "inputs" / "orders.csv"
    clean_csv = PROJECT_ROOT / "outputs" / "clean.csv"
    excluded_csv = PROJECT_ROOT / "outputs" / "excluded.csv"
    summary_json = PROJECT_ROOT / "outputs" / "summary.json"

    # Independent reference pass directly from raw CSV text.
    with input_csv.open("r", encoding="utf-8", newline="") as handle:
        raw_rows = list(csv.DictReader(handle))

    expected_clean_ids: list[str] = []
    expected_excluded: list[tuple[int, str, str]] = []
    expected_by_customer: dict[str, int] = {}
    seen: set[str] = set()

    for line_no, rec in enumerate(raw_rows, start=2):
        oid = rec["order_id"]
        if oid in seen:
            expected_excluded.append((line_no, oid, "DUPLICATE"))
            continue
        seen.add(oid)
        if rec["status"] != "COMPLETED":
            expected_excluded.append((line_no, oid, "STATUS"))
            continue
        if rec["amount"] == "":
            expected_excluded.append((line_no, oid, "MISSING_AMOUNT"))
            continue
        amt = int(rec["amount"])
        if amt < 0:
            expected_excluded.append((line_no, oid, "NEGATIVE_AMOUNT"))
            continue
        if rec["currency"] not in ("VND", "USD"):
            expected_excluded.append((line_no, oid, "CURRENCY"))
            continue
        rev = amt * 24600 if rec["currency"] == "USD" else amt
        expected_clean_ids.append(oid)
        expected_by_customer[rec["customer_id"]] = (
            expected_by_customer.get(rec["customer_id"], 0) + rev
        )

    with clean_csv.open("r", encoding="utf-8", newline="") as handle:
        clean_reader = csv.DictReader(handle)
        assert clean_reader.fieldnames == ["order_id", "customer_id", "revenue_vnd"]
        actual_clean = list(clean_reader)
    with excluded_csv.open("r", encoding="utf-8", newline="") as handle:
        excl_reader = csv.DictReader(handle)
        assert excl_reader.fieldnames == ["row", "order_id", "reason"]
        actual_excluded = list(excl_reader)
    actual_summary = json.loads(summary_json.read_text(encoding="utf-8"))

    # Every source row accounted for exactly once.
    assert len(raw_rows) == 50
    assert len(actual_clean) + len(actual_excluded) == len(raw_rows)
    assert len(actual_clean) == 20
    assert len(actual_excluded) == 30

    # No duplicate order_id in clean.csv, and excluded CSV row numbers are unique in 2..51.
    clean_ids = [r["order_id"] for r in actual_clean]
    assert len(clean_ids) == len(set(clean_ids))
    assert clean_ids == expected_clean_ids
    excl_row_nums = [int(r["row"]) for r in actual_excluded]
    assert len(excl_row_nums) == len(set(excl_row_nums))
    assert all(2 <= row_no <= 51 for row_no in excl_row_nums)

    # Excluded rows match exact line numbers and priority reasons.
    assert [(int(r["row"]), r["order_id"], r["reason"]) for r in actual_excluded] == expected_excluded

    # Recompute revenue from clean.csv and compare to summary.json.
    recomputed_total = sum(int(r["revenue_vnd"]) for r in actual_clean)
    recomputed_by_cust: dict[str, int] = {}
    for r in actual_clean:
        cid = r["customer_id"]
        recomputed_by_cust[cid] = recomputed_by_cust.get(cid, 0) + int(r["revenue_vnd"])

    assert actual_summary == {
        "valid_orders": 20,
        "revenue_vnd": 9849600,
        "revenue_by_customer": {
            "C01": 530000,
            "C02": 2160000,
            "C03": 1790000,
            "C04": 1180000,
            "C05": 1030000,
            "C06": 630000,
            "C07": 2529600,
        },
    }
    assert actual_summary["revenue_vnd"] == recomputed_total
    assert sum(actual_summary["revenue_by_customer"].values()) == actual_summary["revenue_vnd"]
    assert actual_summary["revenue_by_customer"] == dict(sorted(recomputed_by_cust.items()))
    assert actual_summary["revenue_by_customer"] == dict(sorted(expected_by_customer.items()))


def test_clean_orders_cli_execution(tmp_path: Path) -> None:
    """Verify CLI execution works end-to-end with exact output contents and error handling."""
    proc = subprocess.run(
        [
            sys.executable,
            "src/clean_orders.py",
            "--input",
            "inputs/orders.csv",
            "--output-dir",
            str(tmp_path),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert (tmp_path / "clean.csv").read_text(encoding="utf-8") == (
        PROJECT_ROOT / "outputs" / "clean.csv"
    ).read_text(encoding="utf-8")
    assert (tmp_path / "excluded.csv").read_text(encoding="utf-8") == (
        PROJECT_ROOT / "outputs" / "excluded.csv"
    ).read_text(encoding="utf-8")
    assert json.loads((tmp_path / "summary.json").read_text(encoding="utf-8")) == json.loads(
        (PROJECT_ROOT / "outputs" / "summary.json").read_text(encoding="utf-8")
    )

    bad_proc = subprocess.run(
        [
            sys.executable,
            "src/clean_orders.py",
            "--input",
            str(tmp_path / "missing.csv"),
            "--output-dir",
            str(tmp_path),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert bad_proc.returncode == 1
    assert "Error cleaning orders" in bad_proc.stderr


def test_csv_header_and_empty_identifier_validation(tmp_path: Path) -> None:
    """Reject empty CSV, wrong headers, ragged rows, and empty required IDs."""
    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="empty"):
        clean_orders_file(
            empty_csv, tmp_path / "c.csv", tmp_path / "e.csv", tmp_path / "s.json"
        )

    bad_header = tmp_path / "bad_header.csv"
    bad_header.write_text("id,cust,status,amount,currency\n", encoding="utf-8")
    with pytest.raises(ValueError, match="header"):
        clean_orders_file(
            bad_header, tmp_path / "c.csv", tmp_path / "e.csv", tmp_path / "s.json"
        )

    ragged = tmp_path / "ragged.csv"
    ragged.write_text(
        "order_id,customer_id,status,amount,currency\nO1,C1,COMPLETED,100\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Row 2"):
        clean_orders_file(
            ragged, tmp_path / "c.csv", tmp_path / "e.csv", tmp_path / "s.json"
        )

    with pytest.raises(ValueError, match="empty order_id"):
        clean_order_rows(
            [(2, {"order_id": "", "customer_id": "C1", "status": "COMPLETED", "amount": "10", "currency": "VND"})]
        )

    with pytest.raises(ValueError, match="empty customer_id"):
        clean_order_rows(
            [(2, {"order_id": "O1", "customer_id": " ", "status": "COMPLETED", "amount": "10", "currency": "VND"})]
        )

