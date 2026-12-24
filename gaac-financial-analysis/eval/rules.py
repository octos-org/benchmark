"""Public rules shared by task preparation, scoring and the league table."""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDITION = "GAAC-FinancialAnalysis-v1"
TRACKS = ("lanchuan-acquisition", "chenggang-valuation")
LIMIT = 2400
ENGINE = "gridcraft-cli 0.20.0"
FIXED_MODEL_SETTINGS = ("model", "endpoint_class", "effort", "hardware", "context_tokens", "concurrency")
SETTINGS = (*FIXED_MODEL_SETTINGS, "tools")
UNITS = {
    "money": "CNY m",
    "ps": "CNY/share",
    "multiple": "x",
    "rate": "decimal",
    "code": "integer",
    "balance": "CNY m residual",
    "volume": "physical units",
}
RUBRIC = {"action": 6, "economics": 8, "uncertainty": 6, "auditability": 5}
TIERS = (("GAAC-Gold", 90, 88, 22), ("GAAC-Silver", 82, 80, 19), ("GAAC-Bronze", 72, 70, 16))


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def tolerance(unit, expected):
    if unit == "money":
        return max(0.10, 0.0005 * abs(expected))
    if unit == "volume":
        return max(0.001, 0.0005 * abs(expected))
    return {"ps": 0.01, "multiple": 0.005, "rate": 0.0005, "code": 0.0, "balance": 0.05}[unit]


def correct(actual, expected, unit):
    if not finite(actual):
        return False
    if unit == "code":
        return actual == expected
    return abs(actual - expected) <= tolerance(unit, expected) + 1e-10


def responsive(actual, base, expected, baseline, unit):
    if not (finite(base) and correct(actual, expected, unit)):
        return False
    if unit == "code":
        return base == baseline
    delta, change = expected - baseline, actual - base
    eps = max(tolerance(unit, baseline), tolerance(unit, expected))
    if abs(delta) > 4 * eps and not 0.90 <= change / delta <= 1.10:
        return False
    return abs(change - delta) <= max(1.5 * eps, 0.08 * abs(delta)) + 1e-10


def board_cost(input_tokens, cached_tokens, output_tokens):
    """input_tokens includes the cached subset, as in the repository root."""
    if (
        any(type(x) is not int or x < 0 for x in (input_tokens, cached_tokens, output_tokens))
        or cached_tokens > input_tokens
    ):
        raise ValueError("Invalid token counts")
    return (
        (input_tokens - cached_tokens) * 0.20 + cached_tokens * 0.006 + output_tokens * 0.60
    ) / 1_000_000


def read_json(path):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError(f"Duplicate JSON key {k}")
            result[k] = v
        return result

    def invalid(name):
        raise ValueError(f"Non-finite JSON value {name}")

    return json.loads(
        Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique, parse_constant=invalid
    )


def write_json(path, obj):
    Path(path).write_text(
        json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8"
    )
