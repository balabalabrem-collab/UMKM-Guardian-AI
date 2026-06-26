"""Halaman Early Warning — peringatan dini bisnis UMKM.

Menganalisis dan menampilkan peringatan dini untuk:
- Cash Flow: pengeluaran melebihi pendapatan
- Stok Bahan: bahan baku di bawah ambang minimum
- Penjualan Turun: tren penjualan menurun >20%
- Margin Rendah: produk dengan margin < 10%
"""
from __future__ import annotations

from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from lib import config, db, icons, ml, ui


def _generate_warnings(umkm_id: int) -> list[dict]:
    """Menganalisis data bisnis dan menghasilkan daftar peringatan."""
    warnings: list[dict] = []

    # 1. Cash Flow Warning
    finance = db.get_monthly_finance_summary(umkm_id)
    if not finance.empty:
        last = finance.iloc[-1]
        rev = float(last["total_revenue"])
        exp = float(last["total_expense"])
        if exp > rev and rev > 0:
            ratio = exp / rev
            if ratio > 1.5:
                warnings.append({
                    "type": "cash_flow",
                    "severity": "kritis",
                    "message": f"Pengeluaran {ui.rupiah(exp)} melebihi pendapatan {ui.rupiah(rev)} "
                               f"(rasio {ratio:.1f}x) pada bulan {last['bulan']}.",
                })
            else:
                warnings.append({
                    "type": "cash_flow",
                    "severity": "waspada",
                    "message": f"Pengeluaran {ui.rupiah(exp)} sedikit melebihi pendapatan "
                               f"{ui.rupiah(rev)} pada bulan {last['bulan']}.",
                })

    # 2. Stok Bahan Rendah
    low_stock = db.get_low_stock_materials()
    for _, mat in low_stock.iterrows():
        sev = "kritis" if mat["current_stock"] <= 0 else "waspada"
        warnings.append({
            "type": "stock_bahan",
            "severity": sev,
            "message": f"Stok **{mat['material_name']}** tinggal "
                       f"{mat['current_stock']:.1f} {mat['unit']} "
                       f"(minimum: {mat['min_stock']:.1f}).",
        })

    # 3. Penjualan Turun
    try:
        risk_table = ml.build_risk_table(umkm_id)
        if not risk_table.empty:
            declining = risk_table[risk_table["trend_7d"] < -0.2]
            for _, prod in declining.iterrows():
                trend_pct = prod["trend_7d"] * 100
                warnings.append({
                    "type": "penjualan_turun",
                    "severity": "kritis" if trend_pct < -50 else "waspada",
                    "message": f"Penjualan **{prod['product_name'].replace('_', ' ').title()}** "
                               f"turun {abs(trend_pct):.0f}% dalam 7 hari terakhir.",
                })

            # 4. Margin Rendah
            low_margin = risk_table[risk_table["margin_persen"] < 10]
            for _, prod in low_margin.iterrows():
                warnings.append({
                    "type": "margin_rendah",
                    "severity": "kritis" if prod["margin_persen"] < 5 else "waspada",
                    "message": f"Margin **{prod['product_name'].replace('_', ' ').title()}** "
                               f"hanya {prod['margin_persen']:.1f}% — risiko kerugian.",
                })
    except Exception:  # noqa: BLE001
        pass

    return warnings


def render() -> None:
    umkm = ui.current_umkm()
    umkm_id = int(umkm["umkm_id"])

    # ── Generate warnings terlebih dahulu untuk header ───────────
    with st.spinner("AI sedang menganalisis kondisi bisnis..."):
        warnings = _generate_warnings(umkm_id)

    n_kritis = sum(1 for w in warnings if w["severity"] == "kritis")
    n_waspada = sum(1 for w in warnings if w["severity"] == "waspada")
    n_total = len(warnings)

    if n_kritis > 0:
        badge_text = f"{n_kritis} Peringatan Kritis"
        badge_type = "kritis"
    elif n_waspada > 0:
        badge_text = f"{n_waspada} Peringatan Waspada"
        badge_type = "waspada"
    else:
        badge_text = "Sistem Aman"
        badge_type = "sehat"

    # ── Header Halaman ───────────────────────────────────────────
    ui.page_header(
        title="Early Warning System",
        description="Peringatan dini untuk menjaga kesehatan bisnis UMKM Anda.",
        badge_text=badge_text,
        badge_type=badge_type,
    )

    # ── KPI ──────────────────────────────────────────────────────
    c1, c2, c3 = st.columns(3)
    with c1:
        ui.kpi_card(
            icons.icon_alert_triangle(28), "Peringatan Kritis",
            n_kritis, variant="danger" if n_kritis > 0 else "default",
        )
    with c2:
        ui.kpi_card(
            icons.icon_clock(28), "Peringatan Waspada",
            n_waspada, variant="warning" if n_waspada > 0 else "default",
        )
    with c3:
        ui.kpi_card(
            icons.icon_shield(28), "Total Peringatan",
            n_total,
        )

    ui.gradient_divider()

    # ── Daftar peringatan aktif ──────────────────────────────────
    tab_live, tab_history = st.tabs(["⚡ Peringatan Aktif", "📋 Riwayat"])

    with tab_live:
        if not warnings:
            st.success("✅ Tidak ada peringatan — bisnis Anda dalam kondisi sehat! 🎉")
        else:
            # Group by type
            type_labels = {
                "cash_flow": "💰 Cash Flow",
                "stock_bahan": "📦 Stok Bahan Baku",
                "penjualan_turun": "📉 Penjualan Menurun",
                "margin_rendah": "💸 Margin Rendah",
            }

            # Tampilkan kritis dulu, lalu waspada
            sorted_warnings = sorted(
                warnings,
                key=lambda w: (0 if w["severity"] == "kritis" else 1, w["type"]),
            )

            for w in sorted_warnings:
                type_label = type_labels.get(w["type"], w["type"])
                ui.warning_card(
                    title=type_label,
                    severity=w["severity"],
                    message=w["message"],
                )

        st.markdown("<br>", unsafe_allow_html=True)

        # Tombol simpan
        if st.button(
            "💾 Simpan Semua Peringatan ke Database",
            type="primary",
            disabled=not warnings,
        ):
            try:
                saved = 0
                for w in warnings:
                    db.insert_alert(
                        umkm_id=umkm_id,
                        alert_date=date.today(),
                        alert_type=w["type"],
                        severity=w["severity"],
                        message=w["message"],
                    )
                    saved += 1
                st.success(f"{saved} peringatan tersimpan ke database.")
            except Exception as exc:  # noqa: BLE001
                st.error(f"Gagal menyimpan: {exc}")

        # Donut chart distribusi
        if warnings:
            ui.gradient_divider()
            ui.section_header(icons.icon_pie_chart(24), "Distribusi Peringatan")

            left, right = st.columns([1, 1])
            with left:
                sev_counts = pd.DataFrame(warnings).groupby("severity").size().reset_index(name="count")
                fig = px.pie(
                    sev_counts,
                    values="count",
                    names="severity",
                    hole=0.5,
                    color="severity",
                    color_discrete_map={
                        "kritis": "#E26D5C",
                        "waspada": "#C97B63",
                        "sehat": "#7BAE7F",
                    },
                )
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font=dict(family="Inter", color="#3D3D3D"),
                    margin=dict(l=0, r=0, t=10, b=10),
                    legend=dict(
                        orientation="h", yanchor="bottom", y=-0.15,
                        xanchor="center", x=0.5,
                    ),
                )
                fig.update_traces(textposition="inside", textinfo="value+percent", textfont_size=13)
                st.plotly_chart(fig, use_container_width=True)

            with right:
                type_counts = pd.DataFrame(warnings).groupby("type").size().reset_index(name="count")
                type_counts["type"] = type_counts["type"].map(type_labels).fillna(type_counts["type"])
                fig2 = px.bar(
                    type_counts,
                    x="count", y="type",
                    orientation="h",
                    color_discrete_sequence=["#6D8B74"],
                    labels={"count": "Jumlah", "type": ""},
                )
                fig2.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font=dict(family="Inter", color="#3D3D3D"),
                    margin=dict(l=0, r=0, t=10, b=0),
                    showlegend=False,
                    xaxis=dict(showgrid=False),
                    yaxis=dict(showgrid=False),
                )
                st.plotly_chart(fig2, use_container_width=True)

    # ────────────────────────────────────────── Tab 2: Riwayat
    with tab_history:
        col_a, col_b = st.columns([3, 1])
        with col_b:
            show_resolved = st.toggle("Tampilkan terselesaikan", value=False)
            if st.button("Tandai semua selesai"):
                db.resolve_all_alerts(umkm_id)
                st.rerun()

        alerts = db.get_alerts(umkm_id, only_unresolved=not show_resolved)
        if alerts.empty:
            st.info("Belum ada riwayat peringatan tersimpan.")
        else:
            for r in alerts.itertuples():
                c1, c2 = st.columns([5, 1])
                with c1:
                    status_icon = icons.icon_check_circle(16) if r.is_resolved else icons.icon_hourglass(16)
                    tanggal = pd.to_datetime(r.alert_date).strftime("%d %b %Y")
                    type_label = {
                        "cash_flow": "💰 Cash Flow",
                        "stock_bahan": "📦 Stok Bahan",
                        "penjualan_turun": "📉 Penjualan",
                        "margin_rendah": "💸 Margin",
                    }.get(r.alert_type, r.alert_type)
                    ui.warning_card(
                        title=f"{status_icon} {type_label}",
                        severity=r.severity,
                        message=r.message or "",
                        tanggal=tanggal,
                    )
                with c2:
                    if not r.is_resolved:
                        if st.button("Selesai", key=f"res_{r.alert_id}"):
                            db.resolve_alert(int(r.alert_id))
                            st.rerun()
