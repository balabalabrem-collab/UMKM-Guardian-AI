"""Halaman Dashboard UMKM — ringkasan penjualan, margin, cash flow, dan risiko produk.

Redesign: hero greeting, KPI card glassmorphism, notification card,
Plotly charts, dan tabel risiko produk. Menampilkan overview bisnis UMKM.
"""
from __future__ import annotations

from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

from lib import config, db, icons, ml, ui
from utils.helpers import growth_rate_text


def _greeting() -> str:
    h = datetime.now().hour
    if h < 12:
        return "Selamat Pagi"
    if h < 17:
        return "Selamat Siang"
    return "Selamat Malam"


def render() -> None:
    umkm = ui.current_umkm()
    umkm_id = int(umkm["umkm_id"])

    # ── Hitung risiko produk terlebih dahulu untuk header status ──
    with st.spinner("AI sedang menganalisis risiko produk..."):
        try:
            risk_table = ml.build_risk_table(umkm_id)
        except Exception as exc:  # noqa: BLE001
            st.error(f"Gagal menghitung risiko produk: {exc}")
            risk_table = pd.DataFrame()

    n_kritis = int((risk_table["risk_label"] == "kritis").sum()) if not risk_table.empty else 0
    n_waspada = int((risk_table["risk_label"] == "waspada").sum()) if not risk_table.empty else 0

    # Tentukan badge status untuk header halaman
    if n_kritis > 0:
        status_txt = f"{n_kritis} Produk Kritis"
        status_type = "kritis"
    elif n_waspada > 0:
        status_txt = f"{n_waspada} Produk Waspada"
        status_type = "waspada"
    else:
        status_txt = "Semua Produk Aman"
        status_type = "sehat"

    # ── Header Halaman ───────────────────────────────────────────
    now = datetime.now()
    ui.page_header(
        title="Dashboard",
        description=f"{_greeting()}, {umkm['owner_name']} · Ringkasan bisnis untuk {umkm['business_name']} ({umkm['city']}) · {now:%d %b %Y}",
        badge_text=status_txt,
        badge_type=status_type,
    )

    # ── Data keuangan ────────────────────────────────────────────
    finance = db.get_monthly_finance_summary(umkm_id)

    if not finance.empty:
        last = finance.iloc[-1]
        revenue_now = float(last["total_revenue"])
        expense_now = float(last["total_expense"])
        if len(finance) > 1:
            prev = finance.iloc[-2]
            rev_prev = float(prev["total_revenue"])
        else:
            rev_prev = revenue_now
    else:
        revenue_now = 0.0
        expense_now = 0.0
        rev_prev = 0.0

    margin = revenue_now - expense_now
    target = float(umkm["monthly_target"]) if umkm["monthly_target"] else 0

    # ── KPI ──────────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        ui.kpi_card(
            icons.icon_shopping_bag(28), "Pendapatan Bulan Ini",
            ui.rupiah(revenue_now),
            delta=growth_rate_text(revenue_now, rev_prev),
        )
    with c2:
        ui.kpi_card(
            icons.icon_arrow_down_circle(28), "Pengeluaran",
            ui.rupiah(expense_now), variant="danger",
        )
    with c3:
        variant = "default" if margin >= 0 else "danger"
        ui.kpi_card(
            icons.icon_wallet(28), "Margin Laba",
            ui.rupiah(margin), variant=variant,
        )
    with c4:
        ui.kpi_card(
            icons.icon_alert_triangle(28), "Produk Kritis",
            n_kritis, variant="danger" if n_kritis > 0 else "default",
            delta=f"{n_waspada} waspada",
        )

    ui.gradient_divider()

    # ── Tabel Risiko Produk ──────────────────────────────────────
    ui.section_header(icons.icon_shield(24), "Analisis Risiko Produk")
    if risk_table.empty:
        st.info(
            "Belum ada data penjualan. Tambahkan di menu **Input Penjualan**."
        )
    else:
        disp = pd.DataFrame({
            "Produk": risk_table["product_name"].str.replace('_', ' ').str.title().values,
            "Kategori": risk_table["category"].str.replace('_', ' ').str.title().values,
            "Margin (%)": risk_table["margin_persen"].round(1).values,
            "Qty 30 Hari": risk_table["total_qty_30d"].astype(int).values,
            "Revenue 30d": risk_table["total_revenue_30d"].values,
            "Tren 7d": (risk_table["trend_7d"] * 100).round(1).values,
            "Risiko": risk_table["risk_label"].map(config.RISK_LABEL_ID).values,
        })

        color_by_text = {
            config.RISK_LABEL_ID[k]: v
            for k, v in config.RISK_COLOR.items()
            if k in config.RISK_LABEL_ID
        }

        def _color_row(row):
            c = color_by_text.get(row["Risiko"], "")
            return [f"background-color: {c}18" if c else ""] * len(row)

        st.dataframe(
            disp.style.apply(_color_row, axis=1).format({
                "Margin (%)": "{:.1f}%",
                "Revenue 30d": "Rp{:,.0f}",
                "Tren 7d": "{:+.1f}%",
            }),
            width="stretch",
            hide_index=True,
            column_config={
                "Margin (%)": st.column_config.ProgressColumn(
                    "Margin (%)", min_value=0, max_value=100, format="%.1f%%",
                ),
            },
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Keuangan & Kategori ──────────────────────────────────────
    left_chart, right_chart = st.columns(2)
    with left_chart:
        ui.section_header(icons.icon_trending_up(24), "Tren Pendapatan vs Pengeluaran")
        if finance.empty:
            st.info("Belum ada data keuangan.")
        else:
            fig = px.bar(
                finance,
                x="bulan",
                y=["total_revenue", "total_expense"],
                barmode="group",
                color_discrete_map={
                    "total_revenue": "#7BAE7F",
                    "total_expense": "#E26D5C",
                },
                labels={
                    "value": "Rupiah",
                    "bulan": "Bulan",
                    "variable": "Tipe",
                },
            )
            fig.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Inter", color="#3D3D3D"),
                legend_title_text="",
                legend=dict(
                    orientation="h", yanchor="bottom", y=1.02,
                    xanchor="right", x=1,
                ),
                margin=dict(l=0, r=0, t=30, b=0),
                xaxis=dict(showgrid=False),
                yaxis=dict(showgrid=True, gridcolor="rgba(109, 139, 116, 0.15)"),
            )
            for trace in fig.data:
                if trace.name == "total_revenue":
                    trace.name = "Pendapatan"
                elif trace.name == "total_expense":
                    trace.name = "Pengeluaran"
            st.plotly_chart(fig, use_container_width=True)

    with right_chart:
        ui.section_header(icons.icon_pie_chart(24), "Penjualan per Kategori")
        if finance.empty:
            st.info("Belum ada data penjualan.")
        else:
            ym = finance.iloc[-1]["bulan"]
            sales_cat = db.get_sales_by_product(umkm_id, ym)
            if not sales_cat.empty:
                fig2 = px.bar(
                    sales_cat.head(10),
                    x="revenue",
                    y="product_name",
                    orientation="h",
                    color_discrete_sequence=["#6D8B74"],
                    labels={"revenue": "Rupiah", "product_name": ""},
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

    ui.gradient_divider()

    # ── Notifikasi cepat ─────────────────────────────────────────
    ui.section_header(icons.icon_bell(24), "Perlu Perhatian")
    if not risk_table.empty:
        urgent = risk_table[risk_table["risk_label"].isin(["kritis", "waspada"])]
        if urgent.empty:
            st.success("Semua produk dalam kondisi sehat. Bisnis berjalan baik! 🎉")
        else:
            for r in urgent.itertuples():
                margin_txt = f"Margin {r.margin_persen:.1f}%"
                trend_txt = f"Tren {r.trend_7d * 100:+.1f}%"
                ui.warning_card(
                    title=r.product_name.replace('_', ' ').title(),
                    severity=r.risk_label,
                    message=f"{margin_txt} · {trend_txt}",
                )
    else:
        st.info("Tidak ada notifikasi.")

    # ── Target bulanan ───────────────────────────────────────────
    if target > 0:
        ui.gradient_divider()
        ui.section_header(icons.icon_target(24), "Progress Target Bulanan")
        pct = min(revenue_now / target * 100, 100) if target > 0 else 0
        st.progress(pct / 100, text=f"{ui.rupiah(revenue_now)} / {ui.rupiah(target)} ({pct:.1f}%)")
