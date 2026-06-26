"""Helper tampilan bersama untuk halaman-halaman Streamlit UMKM Guardian AI.

Menyediakan komponen visual premium: KPI card (glassmorphism),
warning card, badge risiko modern, format Rupiah, dan akses UMKM
aktif dari session_state.
"""
from __future__ import annotations

from typing import Optional

import pandas as pd
import streamlit as st

from . import config, db


# ---------------------------------------------------------------------------
# Format & akses UMKM
# ---------------------------------------------------------------------------
def rupiah(value) -> str:
    """Format angka menjadi string Rupiah (Rp1.234.567)."""
    try:
        return "Rp" + f"{float(value):,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return "Rp0"


def current_umkm_id() -> int:
    """Mengambil UMKM aktif dari session_state; hentikan halaman bila kosong."""
    uid = st.session_state.get("umkm_id")
    if uid is None:
        st.warning("Silakan pilih UMKM pada sidebar terlebih dahulu.")
        st.stop()
    return int(uid)


def current_umkm():
    umkm = db.get_umkm(current_umkm_id())
    if umkm is None:
        st.warning("Data UMKM tidak ditemukan.")
        st.stop()
    return umkm


# ---------------------------------------------------------------------------
# Badge risiko (modern pill)
# ---------------------------------------------------------------------------
_BADGE_CLASS = {
    "kritis": "badge-kritis",
    "waspada": "badge-waspada",
    "sehat": "badge-sehat",
}


def risk_badge(label: str) -> str:
    """HTML badge berwarna untuk label risiko (pill style)."""
    css = _BADGE_CLASS.get(label, "badge-sehat")
    text = config.RISK_LABEL_ID.get(label, label)
    return f'<span class="badge-urgent {css}">{text}</span>'


# ---------------------------------------------------------------------------
# Pewarnaan baris DataFrame
# ---------------------------------------------------------------------------
def style_risk(df, col: str = "risk_label"):
    """Pewarnaan baris DataFrame berdasarkan label risiko."""
    def _row_style(row):
        color = config.RISK_COLOR.get(row[col], "")
        if not color:
            return [""] * len(row)
        return [f"background-color: {color}18"] * len(row)

    return df.style.apply(_row_style, axis=1)


# ---------------------------------------------------------------------------
# KPI Card (glassmorphism)
# ---------------------------------------------------------------------------
def kpi_card(
    icon: str,
    label: str,
    value,
    variant: str = "default",
    delta: str = "",
) -> None:
    """Render KPI card bergaya glassmorphism.

    Parameters
    ----------
    icon : emoji atau ikon teks
    label : teks label kecil di bawah angka
    value : angka atau teks utama
    variant : "default" | "danger" | "warning" — menentukan warna gradien
    delta : teks opsional kecil di bawah label
    """
    val_class = "kpi-value"
    if variant == "danger":
        val_class += " danger"
    elif variant == "warning":
        val_class += " warning"
    delta_html = (
        f'<div class="kpi-delta">{delta}</div>' if delta else ""
    )
    st.markdown(
        f"""
    <div class="kpi-card">
        <div class="kpi-icon">{icon}</div>
        <div class="{val_class}">{value}</div>
        <div class="kpi-label">{label}</div>
        {delta_html}
    </div>
    """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Warning / Notification card
# ---------------------------------------------------------------------------
_NOTIF_CLASS = {
    "kritis": "notif-kritis",
    "waspada": "notif-waspada",
    "sehat": "notif-sehat",
}


def warning_card(
    title: str,
    severity: str,
    message: str,
    tanggal: str = "",
) -> None:
    """Render warning/notification card dengan border-left berwarna."""
    css_class = _NOTIF_CLASS.get(severity, "notif-sehat")
    badge = risk_badge(severity)
    date_html = (
        f'<div style="color:#8C887F;font-size:0.75rem;margin-top:0.3rem">{tanggal}</div>'
        if tanggal else ""
    )
    st.markdown(
        f"""
    <div class="notif-card {css_class}">
        <div style="display:flex;justify-content:space-between;align-items:center">
            <div>
                <strong style="color:#3D3D3D">{title}</strong>
                <span style="color:#6D8B74;font-size:0.82rem"> · {message}</span>
            </div>
            {badge}
        </div>
        {date_html}
    </div>
    """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Progress bar
# ---------------------------------------------------------------------------
def metric_progress(value: float, max_value: float = 100) -> None:
    """Render mini progress bar berwarna berdasarkan persentase."""
    pct = max(0, min(100, (value / max_value) * 100)) if max_value > 0 else 0
    color = (
        "#E26D5C" if pct < 25
        else "#C97B63" if pct < 50
        else "#7BAE7F"
    )
    st.markdown(
        f"""
    <div class="stock-progress">
        <div class="stock-progress-fill"
             style="width:{pct:.0f}%;background:{color}"></div>
    </div>
    """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Section header & gradient divider
# ---------------------------------------------------------------------------
def section_header(icon: str, text: str) -> None:
    """Render section header bergradien."""
    st.markdown(
        f"""
    <div class="section-header">
        <span style="display:inline-flex;align-items:center">{icon}</span>
        <span class="section-header-text">{text}</span>
    </div>
    """,
        unsafe_allow_html=True,
    )


def gradient_divider() -> None:
    """Render gradient divider horizontal."""
    st.markdown('<hr class="gradient-divider">', unsafe_allow_html=True)


def page_header(
    title: str,
    description: str,
    badge_text: str = "",
    badge_type: str = "sehat",
) -> None:
    """Render header halaman konsisten dengan status badge."""
    badge_html = ""
    if badge_text:
        css = "badge-sehat"
        if badge_type == "kritis":
            css = "badge-kritis"
        elif badge_type == "waspada":
            css = "badge-waspada"
        badge_html = f'<span class="badge-urgent {css}" style="margin-left: 0.6rem; vertical-align: middle;">{badge_text}</span>'

    st.markdown(
        f"""
        <div class="page-header-container">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem;">
                <div>
                    <h1 class="page-title">{title} {badge_html}</h1>
                    <p class="page-subtitle">{description}</p>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
