"""Fungsi utilitas bersama UMKM Guardian AI.

Berisi helper format tanggal, persentase, pembagian aman, dan growth rate
yang dipakai di berbagai halaman views.
"""
from __future__ import annotations

from datetime import date, datetime


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format angka menjadi string persen."""
    try:
        return f"{float(value):.{decimals}f}%"
    except (TypeError, ValueError):
        return "0.0%"


def format_date_id(d) -> str:
    """Format tanggal ke format Indonesia (dd Mmm YYYY)."""
    try:
        if isinstance(d, str):
            d = datetime.strptime(d, "%Y-%m-%d")
        if isinstance(d, (date, datetime)):
            return d.strftime("%d %b %Y")
        return str(d)
    except (ValueError, TypeError):
        return str(d)


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Pembagian aman — menghindari division by zero."""
    try:
        if denominator == 0:
            return default
        return float(numerator) / float(denominator)
    except (TypeError, ValueError):
        return default


def growth_rate(current: float, previous: float) -> float:
    """Hitung growth rate antar dua periode sebagai desimal (0.15 = +15%)."""
    if previous == 0:
        return 0.0 if current == 0 else 1.0
    return (current - previous) / abs(previous)


def growth_rate_text(current: float, previous: float) -> str:
    """Format growth rate sebagai string dengan panah."""
    rate = growth_rate(current, previous)
    pct = rate * 100
    if pct > 0:
        return f"↑ {pct:.1f}%"
    if pct < 0:
        return f"↓ {abs(pct):.1f}%"
    return "→ 0%"
