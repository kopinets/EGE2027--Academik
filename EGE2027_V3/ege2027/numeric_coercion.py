"""Safe conversion of numeric spreadsheet values to finite floats."""
import math


def to_finite_float(value):
    if isinstance(value, bool):
        raise ValueError("Boolean is not a numeric measurement")
    raw = value.strip().replace(",", ".") if isinstance(value, str) else value
    try:
        result = float(raw)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Invalid numeric measurement") from exc
    if not math.isfinite(result):
        raise ValueError("Numeric measurement must be finite")
    return result
