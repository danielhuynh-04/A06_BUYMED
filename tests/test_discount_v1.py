"""Automated tests for V1 payment calculation (Task 2)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from src.discount_v1 import solve_batch_v1, solve_item_v1

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize(
    ("item", "expected"),
    [
        # Boundary values below discount threshold.
        (
            {"id": "S1", "subtotal": 0, "shipping": 30000},
            {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
        ),
        (
            {"id": "S2", "subtotal": 1, "shipping": 30000},
            {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001},
        ),
        (
            {"id": "S3", "subtotal": 519999, "shipping": 30000},
            {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 549999},
        ),
        # Exact threshold 520,000 must NOT get discount (strictly > 520,000).
        (
            {"id": "T_EXACT_520K", "subtotal": 520000, "shipping": 30000},
            {"id": "T_EXACT_520K", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 550000},
        ),
        # Shipping must NOT push subtotal over threshold or be discounted.
        (
            {"id": "T_SHIP_NODISC", "subtotal": 510000, "shipping": 50000},
            {"id": "T_SHIP_NODISC", "automatic_discount": 0, "voucher_discount": 0, "shipping": 50000, "total": 560000},
        ),
        # First integer above discount threshold: floor(520001 * 0.09) = 46800.
        (
            {"id": "T_520001", "subtotal": 520001, "shipping": 30000},
            {"id": "T_520001", "automatic_discount": 46800, "voucher_discount": 0, "shipping": 30000, "total": 503201},
        ),
        # Floor rounding precision: 520010 * 9 // 100 = 46800; 999999 * 9 // 100 = 89999.
        (
            {"id": "T_FLOOR_1", "subtotal": 520010, "shipping": 0},
            {"id": "T_FLOOR_1", "automatic_discount": 46800, "voucher_discount": 0, "shipping": 0, "total": 473210},
        ),
        (
            {"id": "T_FLOOR_2", "subtotal": 999999, "shipping": 15000},
            {"id": "T_FLOOR_2", "automatic_discount": 89999, "voucher_discount": 0, "shipping": 15000, "total": 925000},
        ),
        # Discount cap boundaries around 95,000 VND.
        (
            {"id": "T_PRE_CAP", "subtotal": 1055555, "shipping": 25000},
            {"id": "T_PRE_CAP", "automatic_discount": 94999, "voucher_discount": 0, "shipping": 25000, "total": 985556},
        ),
        (
            {"id": "T_AT_CAP", "subtotal": 1055556, "shipping": 25000},
            {"id": "T_AT_CAP", "automatic_discount": 95000, "voucher_discount": 0, "shipping": 25000, "total": 985556},
        ),
        (
            {"id": "T_OVER_CAP", "subtotal": 1055567, "shipping": 25000},
            {"id": "T_OVER_CAP", "automatic_discount": 95000, "voucher_discount": 0, "shipping": 25000, "total": 985567},
        ),
        # Free shipping threshold: 1,079,999 keeps shipping; 1,080,000 sets shipping=0.
        (
            {"id": "T_BELOW_FREESHIP", "subtotal": 1079999, "shipping": 35000},
            {"id": "T_BELOW_FREESHIP", "automatic_discount": 95000, "voucher_discount": 0, "shipping": 35000, "total": 1019999},
        ),
        (
            {"id": "T_AT_FREESHIP", "subtotal": 1080000, "shipping": 35000},
            {"id": "T_AT_FREESHIP", "automatic_discount": 95000, "voucher_discount": 0, "shipping": 0, "total": 985000},
        ),
        # Maximum valid boundary 1,000,000,000 and extra fields ignored.
        (
            {
                "id": "T_MAX",
                "subtotal": 1000000000,
                "shipping": 1000000000,
                "voucher": "IGNORED",
                "eligible": 0,
            },
            {
                "id": "T_MAX",
                "automatic_discount": 95000,
                "voucher_discount": 0,
                "shipping": 0,
                "total": 999905000,
            },
        ),
    ],
)
def test_v1_exact_calculations(item: dict[str, Any], expected: dict[str, Any]) -> None:
    """Verify exact discount, shipping, voucher, and total calculations in V1."""
    assert solve_item_v1(item) == expected


@pytest.mark.parametrize(
    ("bad_item", "expected_id"),
    [
        # Booleans must be strictly rejected despite bool subclassing int.
        ({"id": "B1", "subtotal": True, "shipping": 0}, "B1"),
        ({"id": "B2", "subtotal": False, "shipping": 0}, "B2"),
        ({"id": "B3", "subtotal": 100, "shipping": True}, "B3"),
        ({"id": "B4", "subtotal": 100, "shipping": False}, "B4"),
        # Floats, strings, null, containers rejected.
        ({"id": "F1", "subtotal": 520001.0, "shipping": 0}, "F1"),
        ({"id": "F2", "subtotal": 100, "shipping": 30000.5}, "F2"),
        ({"id": "F3", "subtotal": float("nan"), "shipping": 0}, "F3"),
        ({"id": "F4", "subtotal": float("inf"), "shipping": 0}, "F4"),
        ({"id": "F5", "subtotal": 100, "shipping": float("-inf")}, "F5"),
        ({"id": "LIST1", "subtotal": [100], "shipping": 0}, "LIST1"),
        ({"id": "DICT1", "subtotal": 100, "shipping": {"v": 0}}, "DICT1"),
        ({"id": "STR1", "subtotal": "520001", "shipping": 0}, "STR1"),
        ({"id": "STR2", "subtotal": 100, "shipping": "30000"}, "STR2"),
        ({"id": "NULL1", "subtotal": None, "shipping": 0}, "NULL1"),
        ({"id": "NULL2", "subtotal": 100, "shipping": None}, "NULL2"),
        # Negative and above-max values rejected.
        ({"id": "NEG1", "subtotal": -1, "shipping": 0}, "NEG1"),
        ({"id": "NEG2", "subtotal": 0, "shipping": -1}, "NEG2"),
        ({"id": "MAX1", "subtotal": 1000000001, "shipping": 0}, "MAX1"),
        ({"id": "MAX2", "subtotal": 0, "shipping": 1000000001}, "MAX2"),
        # Missing required fields.
        ({"id": "MISS1", "shipping": 0}, "MISS1"),
        ({"id": "MISS2", "subtotal": 0}, "MISS2"),
        ({"subtotal": 0, "shipping": 0}, None),
        # Invalid id types or non-object item.
        ({"id": "", "subtotal": 100, "shipping": 0}, ""),
        ({"id": "   ", "subtotal": 100, "shipping": 0}, "   "),
        ({"id": 123, "subtotal": 100, "shipping": 0}, 123),
        ({"id": True, "subtotal": 100, "shipping": 0}, True),
        ("not-an-object", None),
        (None, None),
    ],
)
def test_v1_rejects_invalid_inputs(bad_item: Any, expected_id: Any) -> None:
    """Verify strict type, range, and structural validation returns INVALID_INPUT."""
    assert solve_item_v1(bad_item) == {"id": expected_id, "error": "INVALID_INPUT"}


def test_v1_batch_isolation_preserves_valid_items() -> None:
    """Invalid elements in a mixed batch must not abort valid elements."""
    batch = [
        {"id": "OK1", "subtotal": 600000, "shipping": 30000},
        {"id": "BAD1", "subtotal": True, "shipping": 30000},
        "raw-string-item",
        {"id": "OK2", "subtotal": 1080000, "shipping": 40000},
    ]
    assert solve_batch_v1(batch) == [
        {"id": "OK1", "automatic_discount": 54000, "voucher_discount": 0, "shipping": 30000, "total": 576000},
        {"id": "BAD1", "error": "INVALID_INPUT"},
        {"id": None, "error": "INVALID_INPUT"},
        {"id": "OK2", "automatic_discount": 95000, "voucher_discount": 0, "shipping": 0, "total": 985000},
    ]


def test_v1_cli_file_and_stdin_and_errors(tmp_path: Path) -> None:
    """Test standalone V1 CLI reading file, stdin (including BOM), and invalid JSON."""
    expected_sample = [
        {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
        {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001},
        {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 549999},
    ]

    # File input mode.
    proc_file = subprocess.run(
        [sys.executable, "src/discount_v1.py", "inputs/sample_v1.json"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc_file.returncode == 0
    assert proc_file.stderr == ""
    assert json.loads(proc_file.stdout) == expected_sample

    # Stdin mode with UTF-8 BOM prefix to verify Windows pipe safety.
    sample_bytes = (PROJECT_ROOT / "inputs" / "sample_v1.json").read_bytes()
    proc_stdin = subprocess.run(
        [sys.executable, "src/discount_v1.py"],
        cwd=PROJECT_ROOT,
        input=b"\xef\xbb\xbf" + sample_bytes,
        capture_output=True,
        check=False,
    )
    assert proc_stdin.returncode == 0
    assert proc_stdin.stderr == b""
    assert json.loads(proc_stdin.stdout.decode("utf-8")) == expected_sample

    # Top-level non-array JSON fails cleanly to stderr with empty stdout.
    bad_file = tmp_path / "bad.json"
    bad_file.write_text('{"id": "S1"}', encoding="utf-8")
    proc_bad = subprocess.run(
        [sys.executable, "src/discount_v1.py", str(bad_file)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_bad.returncode == 1
    assert proc_bad.stdout == ""
    assert "JSON array" in proc_bad.stderr

    # Empty JSON array returns [] cleanly; malformed JSON returns exit 1.
    empty_file = tmp_path / "empty.json"
    empty_file.write_text("[]", encoding="utf-8")
    proc_empty = subprocess.run(
        [sys.executable, "src/discount_v1.py", str(empty_file)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_empty.returncode == 0
    assert json.loads(proc_empty.stdout) == []

    malformed_file = tmp_path / "malformed.json"
    malformed_file.write_text("{not-json", encoding="utf-8")
    proc_malformed = subprocess.run(
        [sys.executable, "src/discount_v1.py", str(malformed_file)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_malformed.returncode == 1
    assert proc_malformed.stdout == ""
    assert "Invalid JSON input" in proc_malformed.stderr


def _strict_json_loads(text: str) -> Any:
    """Reject non-RFC-8259 constants like NaN/Infinity when parsing CLI stdout."""

    def _reject_constant(token: str) -> Any:
        raise ValueError(f"Non-standard JSON constant emitted: {token}")

    return json.loads(text, parse_constant=_reject_constant)


def test_v1_cli_regression_oversized_int_and_non_finite_id_and_output_flag(
    tmp_path: Path,
) -> None:
    """Regression: >4300-digit ints & NaN/Inf IDs must not crash or emit invalid JSON."""
    payload_text = (
        '[{"id":"HUGE","subtotal":'
        + ("9" * 5000)
        + ',"shipping":0},'
        '{"id":NaN,"subtotal":100,"shipping":0},'
        '{"id":Infinity,"subtotal":100,"shipping":0},'
        '{"id":"OK","subtotal":600000,"shipping":30000}]'
    )
    proc = subprocess.run(
        [sys.executable, "src/discount_v1.py"],
        cwd=PROJECT_ROOT,
        input=payload_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0
    assert proc.stderr == ""
    parsed = _strict_json_loads(proc.stdout)
    assert parsed == [
        {"id": "HUGE", "error": "INVALID_INPUT"},
        {"id": None, "error": "INVALID_INPUT"},
        {"id": None, "error": "INVALID_INPUT"},
        {
            "id": "OK",
            "automatic_discount": 54000,
            "voucher_discount": 0,
            "shipping": 30000,
            "total": 576000,
        },
    ]

    # Verify -o / --output writes valid UTF-8 JSON file with quiet stdout.
    out_file = tmp_path / "nested" / "v1_out.json"
    proc_out = subprocess.run(
        [sys.executable, "src/discount_v1.py", "inputs/sample_v1.json", "-o", str(out_file)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc_out.returncode == 0
    assert proc_out.stdout == ""
    assert proc_out.stderr == ""
    assert _strict_json_loads(out_file.read_text(encoding="utf-8")) == [
        {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
        {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001},
        {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 549999},
    ]


