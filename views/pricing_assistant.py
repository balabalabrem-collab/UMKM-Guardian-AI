"""Halaman AI Pricing Assistant — rekomendasi harga jual optimal.

Menampilkan HPP, harga jual saat ini, margin, simulasi perubahan harga,
dan prediksi dampak terhadap volume penjualan menggunakan model forecasting.
"""
from __future__ import annotations

from datetime import date

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from lib import config, db, icons, ml, ui
from utils.helpers import format_percentage, safe_divide


def render() -> None:
    umkm = ui.current_umkm()
    umkm_id = int(umkm["umkm_id"])

    ui.page_header(
        title="AI Pricing Assistant",
        description="Rekomendasi harga jual optimal berdasarkan analisis HPP, margin, dan tren penjualan AI.",
        badge_text="AI Ready",
        badge_type="sehat",
    )

    products = db.get_products()
    if products.empty:
        st.info("Belum ada produk. Tambahkan di menu **Input Penjualan**.")
        return

    product_map = {r.product_name: r for r in products.itertuples()}
    selected = st.selectbox(
        "Pilih Produk",
        list(product_map.keys()),
        format_func=lambda x: x.replace('_', ' ').title(),
    )
    prod = product_map[selected]
    product_id = int(prod.product_id)
    base_cost = float(prod.base_cost or 0)
    current_price = float(prod.selling_price or 0)
    current_margin = safe_divide(current_price - base_cost, current_price) * 100

    # ── KPI Produk ───────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        ui.kpi_card(icons.icon_package(28), "HPP per Unit", ui.rupiah(base_cost))
    with c2:
        ui.kpi_card(icons.icon_dollar_sign(28), "Harga Jual", ui.rupiah(current_price))
    with c3:
        variant = "danger" if current_margin < 15 else "warning" if current_margin < 30 else "default"
        ui.kpi_card(
            icons.icon_trending_up(28), "Margin",
            f"{current_margin:.1f}%", variant=variant,
        )
    with c4:
        history = db.get_product_sales_history(umkm_id, product_id)
        avg_qty = float(history["qty"].mean()) if not history.empty else 0
        ui.kpi_card(
            icons.icon_bar_chart(28), "Rata² Qty/Hari",
            f"{avg_qty:.1f}",
        )

    ui.gradient_divider()

    # ── Simulasi Harga ───────────────────────────────────────────
    ui.section_header(icons.icon_brain(24), "Simulasi Harga Jual")

    col_sim, col_result = st.columns([1, 1])
    with col_sim:
        target_margin = st.slider(
            "Target Margin (%)", min_value=5, max_value=80,
            value=min(int(current_margin) + 5, 60) if current_margin > 0 else 30,
        )
        # Hitung harga berdasarkan target margin
        recommended_price = base_cost / (1 - target_margin / 100) if target_margin < 100 else base_cost * 2
        recommended_price = round(recommended_price / 500) * 500  # pembulatan ke 500 terdekat

        st.markdown(
            f"""
        <div class="warm-card" style="margin-top: 0.5rem; border-color: rgba(123, 174, 127, 0.3);">
            <div style="color:#6D8B74;font-size:0.8rem;text-transform:uppercase;font-weight:600;
                        letter-spacing:0.05em">Rekomendasi Harga Jual</div>
            <div style="font-size:1.8rem;font-weight:800;color:#7BAE7F;font-family:'Plus Jakarta Sans', sans-serif;">
                {ui.rupiah(recommended_price)}
            </div>
            <div style="color:#8C887F;font-size:0.82rem;margin-top:0.3rem">
                Margin target: {target_margin}% · HPP: {ui.rupiah(base_cost)}
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        # Perbandingan
        diff = recommended_price - current_price
        if diff > 0:
            st.info(f"📈 Harga disarankan **naik** {ui.rupiah(abs(diff))} dari harga saat ini.")
        elif diff < 0:
            st.info(f"📉 Harga disarankan **turun** {ui.rupiah(abs(diff))} dari harga saat ini.")
        else:
            st.success("✅ Harga saat ini sudah optimal untuk target margin ini.")

    with col_result:
        # Break-even & profitability chart
        prices = list(range(
            max(int(base_cost), 1000),
            int(base_cost * 3) + 1,
            max(int(base_cost * 0.1), 500),
        ))
        if not prices:
            prices = [int(base_cost), int(base_cost * 1.5), int(base_cost * 2)]

        margins_chart = [(p - base_cost) / p * 100 if p > 0 else 0 for p in prices]
        profits = [p - base_cost for p in prices]

        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=[f"Rp{p:,.0f}".replace(",", ".") for p in prices],
            y=profits,
            name="Laba per Unit",
            marker_color=["#E26D5C" if p < 0 else "#7BAE7F" for p in profits],
        ))
        fig.add_trace(go.Scatter(
            x=[f"Rp{p:,.0f}".replace(",", ".") for p in prices],
            y=margins_chart,
            name="Margin (%)",
            yaxis="y2",
            mode="lines+markers",
            marker_color="#C97B63",
            line=dict(width=2),
        ))
        fig.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", color="#3D3D3D"),
            margin=dict(l=0, r=40, t=30, b=0),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            xaxis=dict(showgrid=False, title="Harga Jual"),
            yaxis=dict(showgrid=True, gridcolor="rgba(109, 139, 116, 0.15)", title="Laba (Rp)"),
            yaxis2=dict(
                title="Margin (%)", overlaying="y", side="right",
                showgrid=False, range=[0, 100],
            ),
        )
        st.plotly_chart(fig, use_container_width=True)

    ui.gradient_divider()

    # ── Prediksi AI ──────────────────────────────────────────────
    ui.section_header(icons.icon_zap(24), "Prediksi Dampak Perubahan Harga")

    if ml.models_ready() and not history.empty:
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            # Forecast dengan harga saat ini
            fc_current = ml.forecast_revenue(
                category=prod.category,
                business_type=umkm["business_type"],
                unit_price=current_price,
                base_cost=base_cost,
                start_date=date.today(),
                days=7,
                avg_daily_qty=avg_qty,
            )
            df_fc = pd.DataFrame(fc_current)
            total_rev_current = df_fc["prediksi_revenue"].sum()
            st.metric("Revenue 7 Hari (Harga Saat Ini)", ui.rupiah(total_rev_current))

        with col_f2:
            # Forecast dengan harga rekomendasi
            fc_recommended = ml.forecast_revenue(
                category=prod.category,
                business_type=umkm["business_type"],
                unit_price=recommended_price,
                base_cost=base_cost,
                start_date=date.today(),
                days=7,
                avg_daily_qty=avg_qty,
            )
            df_fc_rec = pd.DataFrame(fc_recommended)
            total_rev_rec = df_fc_rec["prediksi_revenue"].sum()
            delta = total_rev_rec - total_rev_current
            st.metric(
                "Revenue 7 Hari (Harga Rekomendasi)",
                ui.rupiah(total_rev_rec),
                delta=f"{ui.rupiah(abs(delta))} {'↑' if delta >= 0 else '↓'}",
            )
    else:
        st.info(
            "🤖 Model AI belum tersedia. Lakukan **Retraining Model** terlebih dahulu "
            "setelah data penjualan terkumpul untuk mendapatkan prediksi AI."
        )

    # ── Riwayat harga jual ───────────────────────────────────────
    if not history.empty:
        ui.gradient_divider()
        ui.section_header(icons.icon_trending_up(24), "Riwayat Penjualan Produk")
        hist_disp = history.copy()
        hist_disp["sale_date"] = pd.to_datetime(hist_disp["sale_date"])

        fig_hist = px.line(
            hist_disp, x="sale_date", y="revenue",
            labels={"sale_date": "Tanggal", "revenue": "Revenue (Rp)"},
            color_discrete_sequence=["#7BAE7F"],
        )
        fig_hist.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", color="#3D3D3D"),
            margin=dict(l=0, r=0, t=10, b=0),
            showlegend=False,
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="rgba(109, 139, 116, 0.15)"),
        )
        st.plotly_chart(fig_hist, use_container_width=True)
