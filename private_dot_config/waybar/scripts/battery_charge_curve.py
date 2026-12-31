#!/usr/bin/env python3
"""Per-battery charging curve estimator for Waybar (pure Python stdlib)."""

from __future__ import annotations

import json
from pathlib import Path

CURVES_PATH = Path(__file__).resolve().parent / "battery_curves.json"


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def load_matching_curve(bat: Path) -> dict | None:
    """Return the calibrated curve dict only if this exact battery matches."""
    if not CURVES_PATH.exists():
        return None
    try:
        data = json.loads(CURVES_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None

    actual = {
        "manufacturer": _read_text(bat / "manufacturer"),
        "model_name": _read_text(bat / "model_name"),
        "serial_number": _read_text(bat / "serial_number"),
    }

    for entry in data.get("batteries", []):
        match = entry.get("match", {})
        if not match:
            continue
        if all(actual.get(k) and actual.get(k) == str(v) for k, v in match.items()):
            return entry
    return None


def model_power_w(curve: dict, soc_pct: float) -> float:
    """Evaluate the piecewise charge power model P(SoC) in watts."""
    cv = curve["cv_taper"]
    if soc_pct >= cv["soc_start"]:
        p = cv["intercept_w"] + cv["slope_w_per_pct"] * soc_pct
        return max(p, float(cv.get("min_power_w", 1.5)))

    for st in curve["stages"]:
        s0, s1 = float(st["soc_start"]), float(st["soc_end"])
        if s0 <= soc_pct < s1:
            span = max(s1 - s0, 1e-6)
            frac = (soc_pct - s0) / span
            return float(st["p_start_w"]) + (float(st["p_end_w"]) - float(st["p_start_w"])) * frac

    return float(curve["stages"][-1]["p_end_w"])


def estimate_charge_minutes(
    bat: Path,
    energy_now_uwh: int,
    energy_full_uwh: int,
    power_now_uw: int,
    target_soc_pct: float = 100.0,
    steps: int = 500,
) -> tuple[float, str] | None:
    """
    Estimate remaining charging minutes using the calibrated piecewise CC-CV curve.
    Returns (minutes, curve_name) when the battery matches and live power is consistent
    with the calibrated fast charger; otherwise returns None so callers fall back cleanly.
    """
    if energy_full_uwh <= 0 or energy_now_uwh >= energy_full_uwh:
        return None

    curve = load_matching_curve(bat)
    if curve is None:
        return None

    soc_cur = 100.0 * energy_now_uwh / energy_full_uwh
    if soc_cur >= target_soc_pct:
        return 0.0, str(curve.get("name", "calibrated"))

    # If live charger is much weaker than expected (e.g., slow USB-C phone charger),
    # fall back to linear ETA instead of assuming the fast charger curve.
    live_w = power_now_uw / 1e6
    expected_w = model_power_w(curve, soc_cur)
    if live_w > 0.5 and live_w < 0.70 * expected_w:
        return None

    e_full_wh = energy_full_uwh / 1e6
    eff = float(curve.get("efficiency", 1.0))
    eff = eff if 0.5 < eff <= 1.0 else 1.0

    ds = (target_soc_pct - soc_cur) / steps
    total_hours = 0.0
    p_prev = model_power_w(curve, soc_cur)
    for i in range(1, steps + 1):
        p_cur = model_power_w(curve, soc_cur + i * ds)
        total_hours += 0.5 * (1.0 / p_prev + 1.0 / p_cur) * (e_full_wh * ds / 100.0)
        p_prev = p_cur

    minutes = (total_hours / eff) * 60.0
    return minutes, str(curve.get("name", "calibrated"))
