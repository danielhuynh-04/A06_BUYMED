"""Automated tests and V1/V2 regression suite for Task 3 (discount_v2)."""

from __future__ import annotations

import json
import random
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from src.discount_v1 import solve_batch_v1
from src.discount_v2 import solve_batch_v2, solve_item_v2

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _independent_v1_reference(subtotal: int, shipping: int) -> dict[str, int]:
    """Independent reference arithmetic without importing pricing_core."""
    discount = min((subtotal * 9) // 100, 95000) if subtotal > 520000 else 0
    final_ship = 0 if subtotal >= 1080000 else shipping
    total = subtotal - discount + final_ship
    return {
        "automatic_discount": discount,
        "voucher_discount": 0,
        "shipping": final_ship,
        "total": total,
    }


@pytest.mark.parametrize(
    ("item", "expected"),
    [
        # eligible = 0 with subtotal = 0.
        (
            {"id": "V2_ZERO", "subtotal": 0, "shipping": 30000, "eligible": 0},
            {"id": "V2_ZERO", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
        ),
        # eligible = 1 with large subtotal (below free shipping).
        (
            {"id": "V2_ONE", "subtotal": 1000000, "shipping": 25000, "eligible": 1},
            {"id": "V2_ONE", "automatic_discount": 0, "voucher_discount": 0, "shipping": 25000, "total": 1025000},
        ),
        # eligible = 0, subtotal >= 1,080,000 -> free shipping still applies!
        (
            {"id": "V2_ZERO_ELIG_FREESHIP", "subtotal": 1080000, "shipping": 35000, "eligible": 0},
            {"id": "V2_ZERO_ELIG_FREESHIP", "automatic_discount": 0, "voucher_discount": 0, "shipping": 0, "total": 1080000},
        ),
        # Exact free-shipping boundary (subtotal=1,080,000) while eligible crosses 520,000 -> 520,001.
        (
            {"id": "V2_FREESHIP_NO_DISC", "subtotal": 1080000, "shipping": 35000, "eligible": 520000},
            {"id": "V2_FREESHIP_NO_DISC", "automatic_discount": 0, "voucher_discount": 0, "shipping": 0, "total": 1080000},
        ),
        (
            {"id": "V2_FREESHIP_WITH_DISC", "subtotal": 1080000, "shipping": 35000, "eligible": 520001},
            {"id": "V2_FREESHIP_WITH_DISC", "automatic_discount": 46800, "voucher_discount": 0, "shipping": 0, "total": 1033200},
        ),
        # Just below free shipping with eligible=subtotal.
        (
            {"id": "V2_1079999", "subtotal": 1079999, "shipping": 35000, "eligible": 1079999},
            {"id": "V2_1079999", "automatic_discount": 95000, "voucher_discount": 0, "shipping": 35000, "total": 1019999},
        ),
        # eligible = 520,000 -> no discount even though subtotal > 520,000.
        (
            {"id": "V2_520K", "subtotal": 900000, "shipping": 30000, "eligible": 520000},
            {"id": "V2_520K", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 930000},
        ),
        # eligible = 520,001 -> discount based on eligible, total based on full subtotal.
        (
            {"id": "V2_520001", "subtotal": 900000, "shipping": 30000, "eligible": 520001},
            {"id": "V2_520001", "automatic_discount": 46800, "voucher_discount": 0, "shipping": 30000, "total": 883200},
        ),
        # eligible = subtotal - 1.
        (
            {"id": "V2_SUB_MINUS_1", "subtotal": 600000, "shipping": 20000, "eligible": 599999},
            {"id": "V2_SUB_MINUS_1", "automatic_discount": 53999, "voucher_discount": 0, "shipping": 20000, "total": 566001},
        ),
        # Discount cap checked against eligible (not subtotal).
        (
            {"id": "V2_BELOW_CAP", "subtotal": 2000000, "shipping": 40000, "eligible": 1055555},
            {"id": "V2_BELOW_CAP", "automatic_discount": 94999, "voucher_discount": 0, "shipping": 0, "total": 1905001},
        ),
        (
            {"id": "V2_AT_CAP", "subtotal": 2000000, "shipping": 40000, "eligible": 1055556},
            {"id": "V2_AT_CAP", "automatic_discount": 95000, "voucher_discount": 0, "shipping": 0, "total": 1905000},
        ),
        (
            {"id": "V2_OVER_CAP", "subtotal": 2000000, "shipping": 40000, "eligible": 1500000},
            {"id": "V2_OVER_CAP", "automatic_discount": 95000, "voucher_discount": 0, "shipping": 0, "total": 1905000},
        ),
        # eligible = subtotal == 1,080,000 -> both cap discount and free shipping.
        (
            {"id": "V2_EQ_SUB", "subtotal": 1080000, "shipping": 30000, "eligible": 1080000, "extra": 999},
            {"id": "V2_EQ_SUB", "automatic_discount": 95000, "voucher_discount": 0, "shipping": 0, "total": 985000},
        ),
    ],
)
def test_v2_exact_calculations(item: dict[str, Any], expected: dict[str, Any]) -> None:
    """Verify V2 applies discount rules on eligible and shipping/total on subtotal."""
    result = solve_item_v2(item)
    assert result == expected
    assert "eligible" not in result


@pytest.mark.parametrize(
    ("bad_item", "expected_id"),
    [
        # eligible > subtotal.
        ({"id": "E_GT1", "subtotal": 500000, "shipping": 30000, "eligible": 500001}, "E_GT1"),
        ({"id": "E_GT2", "subtotal": 0, "shipping": 30000, "eligible": 1}, "E_GT2"),
        # Negative eligible.
        ({"id": "E_NEG", "subtotal": 500000, "shipping": 30000, "eligible": -1}, "E_NEG"),
        # Float, boolean, string, null eligible.
        ({"id": "E_FLT", "subtotal": 500000, "shipping": 30000, "eligible": 100.0}, "E_FLT"),
        ({"id": "E_BOOL_T", "subtotal": 500000, "shipping": 30000, "eligible": True}, "E_BOOL_T"),
        ({"id": "E_BOOL_F", "subtotal": 500000, "shipping": 30000, "eligible": False}, "E_BOOL_F"),
        ({"id": "E_STR", "subtotal": 500000, "shipping": 30000, "eligible": "100"}, "E_STR"),
        ({"id": "E_NULL", "subtotal": 500000, "shipping": 30000, "eligible": None}, "E_NULL"),
        # Missing eligible.
        ({"id": "E_MISS", "subtotal": 500000, "shipping": 30000}, "E_MISS"),
        # Invalid subtotal still rejected even if eligible looks int (no TypeError).
        ({"id": "SUB_BAD", "subtotal": 1000000001, "shipping": 0, "eligible": 100}, "SUB_BAD"),
        ({"id": "SUB_NEG", "subtotal": -5, "shipping": 0, "eligible": 0}, "SUB_NEG"),
        ({"id": "SUB_STR", "subtotal": "500000", "shipping": 0, "eligible": 100}, "SUB_STR"),
        ({"id": "SUB_BOOL", "subtotal": True, "shipping": 0, "eligible": 1}, "SUB_BOOL"),
        ({"id": "SUB_FLT", "subtotal": 500000.0, "shipping": 0, "eligible": 100}, "SUB_FLT"),
        ({"id": "SUB_NULL", "subtotal": None, "shipping": 0, "eligible": 0}, "SUB_NULL"),
    ],
)
def test_v2_rejects_invalid_eligible_and_inputs(bad_item: Any, expected_id: Any) -> None:
    """Verify V2 rejects invalid eligible types, bounds, and missing fields."""
    assert solve_item_v2(bad_item) == {"id": expected_id, "error": "INVALID_INPUT"}


def test_v2_batch_isolation_and_oversized_int_and_nan_id() -> None:
    """Verify V2 isolates bad elements and keeps output valid RFC 8259 JSON."""
    batch = [
        {"id": "OK1", "subtotal": 1080000, "shipping": 35000, "eligible": 0},
        {"id": "BAD_ELIG", "subtotal": 600000, "shipping": 30000, "eligible": 600001},
        {"id": float("nan"), "subtotal": 100, "shipping": 0, "eligible": 100},
        {"id": "OK2", "subtotal": 700000, "shipping": 20000, "eligible": 600000},
    ]
    res = solve_batch_v2(batch)
    assert res == [
        {"id": "OK1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 0, "total": 1080000},
        {"id": "BAD_ELIG", "error": "INVALID_INPUT"},
        {"id": None, "error": "INVALID_INPUT"},
        {"id": "OK2", "automatic_discount": 54000, "voucher_discount": 0, "shipping": 20000, "total": 666000},
    ]
    # Must serialize strictly without NaN/Infinity.
    json.dumps(res, allow_nan=False)

    # CLI test with >4300-digit integer in V2.
    huge_payload = (
        '[{"id":"HUGE_V2","subtotal":500000,"shipping":0,"eligible":'
        + ("9" * 5000)
        + '},{"id":"OK_V2","subtotal":1080000,"shipping":35000,"eligible":520000}]'
    )
    proc = subprocess.run(
        [sys.executable, "src/discount_v2.py"],
        cwd=PROJECT_ROOT,
        input=huge_payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0
    assert proc.stderr == ""
    assert json.loads(proc.stdout) == [
        {"id": "HUGE_V2", "error": "INVALID_INPUT"},
        {"id": "OK_V2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 0, "total": 1080000},
    ]


def test_regression_v2_matches_v1_when_eligible_equals_subtotal() -> None:
    """Prove V2 preserves exact V1 behavior when eligible == subtotal."""
    boundary_subtotals = [
        0,
        1,
        519999,
        520000,
        520001,
        600000,
        999999,
        1055555,
        1055556,
        1055567,
        1079999,
        1080000,
        1080001,
        1000000000,
    ]
    shippings = [0, 1, 30000, 1000000000]

    v1_inputs: list[dict[str, Any]] = []
    v2_inputs: list[dict[str, Any]] = []
    expected_outputs: list[dict[str, Any]] = []

    idx = 0
    for subtotal in boundary_subtotals:
        for shipping in shippings:
            idx += 1
            oid = f"REG_{idx}"
            v1_inputs.append({"id": oid, "subtotal": subtotal, "shipping": shipping})
            v2_inputs.append(
                {"id": oid, "subtotal": subtotal, "shipping": shipping, "eligible": subtotal}
            )
            expected_outputs.append({"id": oid, **_independent_v1_reference(subtotal, shipping)})

    # Add 200 fixed-seed randomized valid orders across the full domain.
    rng = random.Random(202606)
    for r_idx in range(200):
        oid = f"RAND_{r_idx}"
        subtotal = rng.randint(0, 2_500_000) if r_idx < 150 else rng.randint(0, 1_000_000_000)
        shipping = rng.randint(0, 100_000)
        v1_inputs.append({"id": oid, "subtotal": subtotal, "shipping": shipping})
        v2_inputs.append(
            {"id": oid, "subtotal": subtotal, "shipping": shipping, "eligible": subtotal}
        )
        expected_outputs.append({"id": oid, **_independent_v1_reference(subtotal, shipping)})

    v1_results = solve_batch_v1(v1_inputs)
    v2_results = solve_batch_v2(v2_inputs)

    assert v2_results == v1_results
    assert v2_results == expected_outputs


def test_v2_cli_file_and_stdin_and_sample_equivalence() -> None:
    """Verify V2 CLI file/stdin modes and sample_v2 equivalence with sample_v1."""
    proc_v1 = subprocess.run(
        [sys.executable, "src/discount_v1.py", "inputs/sample_v1.json"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    proc_v2_file = subprocess.run(
        [sys.executable, "src/discount_v2.py", "inputs/sample_v2.json"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    sample_v2_bytes = (PROJECT_ROOT / "inputs" / "sample_v2.json").read_bytes()
    proc_v2_stdin = subprocess.run(
        [sys.executable, "src/discount_v2.py", "-"],
        cwd=PROJECT_ROOT,
        input=sample_v2_bytes,
        capture_output=True,
        check=False,
    )

    assert proc_v1.returncode == 0
    assert proc_v2_file.returncode == 0
    assert proc_v2_stdin.returncode == 0
    assert proc_v2_file.stderr == ""
    assert proc_v2_stdin.stderr == b""

    v1_json = json.loads(proc_v1.stdout)
    v2_file_json = json.loads(proc_v2_file.stdout)
    v2_stdin_json = json.loads(proc_v2_stdin.stdout.decode("utf-8"))
    assert v2_file_json == v1_json
    assert v2_stdin_json == v1_json

    # Missing file returns exit 1 to stderr with clean stdout.
    proc_missing = subprocess.run(
        [sys.executable, "src/discount_v2.py", "inputs/does_not_exist.json"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_missing.returncode == 1
    assert proc_missing.stdout == ""
    assert "Error reading input" in proc_missing.stderr

