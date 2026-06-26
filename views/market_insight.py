"""Halaman Market Insight — analisis tren penjualan dan performa produk.

Menampilkan tren penjualan per produk (line chart), top produk terlaris,
perbandingan channel penjualan, dan forecasting penjualan ke depan.
"""
from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from lib import config, db, icons, ml, ui
from utils.helpers import format_percentage, growth_rate_text


def render() -> None:
    umkm = ui.current_umkm()
    umkm_id = int(umkm["umkm_id"])

    ui.page_header(
        title="Market Insight",
        description="Analisis tren penjualan, produk terlaris, dan pola musiman bisnis Anda.",
        badge_text="Insight Terkini",
        badge_type="sehat",
    )

    # ── Ringkasan KPI ────────────────────────────────────────────
    monthly_sales = db.get_monthly_sales(umkm_id)
    daily_sales = db.get_daily_sales(umkm_id, days=30)

    if monthly_sales.empty:
        st.info("Belum ada data penjualan. Tambahkan di menu **Input Penjualan**.")
        return

    last = monthly_sales.iloc[-1]
    rev_now = float(last["total_revenue"])
    qty_now = int(last["total_qty"])
    if len(monthly_sales) > 1:
        prev = monthly_sales.iloc[-2]
        rev_prev = float(prev["total_revenue"])
        qty_prev = int(prev["total_qty"])
    else:
        rev_prev = rev_now
        qty_prev = qty_now

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        ui.kpi_card(
            icons.icon_shopping_bag(28), f"Revenue ({last['bulan']})",
            ui.rupiah(rev_now),
            delta=growth_rate_text(rev_now, rev_prev),
        )
    with c2:
        ui.kpi_card(
            icons.icon_bar_chart(28), "Total Unit Terjual",
            f"{qty_now:,}".replace(",", "."),
            delta=growth_rate_text(qty_now, qty_prev),
        )
    with c3:
        avg_rev_daily = float(daily_sales["revenue"].mean()) if not daily_sales.empty else 0
        ui.kpi_card(
            icons.icon_trending_up(28), "Rata² Revenue/Hari",
            ui.rupiah(avg_rev_daily),
        )
    with c4:
        products_sold = db.get_sales_by_product(umkm_id, last["bulan"])
        ui.kpi_card(
            icons.icon_store(28), "Produk Aktif",
            len(products_sold) if not products_sold.empty else 0,
        )

    ui.gradient_divider()

    # ── Tren Penjualan Harian ────────────────────────────────────
    ui.section_header(icons.icon_trending_up(24), "Tren Penjualan Harian (30 Hari)")
    if not daily_sales.empty:
        daily_sales["sale_date"] = pd.to_datetime(daily_sales["sale_date"])
        fig = px.area(
            daily_sales, x="sale_date", y="revenue",
            labels={"sale_date": "Tanggal", "revenue": "Revenue (Rp)"},
            color_discrete_sequence=["#7BAE7F"],
        )
        fig.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", color="#3D3D3D"),
            margin=dict(l=0, r=0, t=10, b=0),
            showlegend=False,
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="rgba(109, 139, 116, 0.15)"),
        )
        fig.update_traces(fill="tozeroy", fillcolor="rgba(123, 174, 127, 0.1)")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Top Produk & Channel ─────────────────────────────────────
    left, right = st.columns(2)

    with left:
        ui.section_header(icons.icon_target(24), "Top 5 Produk Terlaris")
        if not products_sold.empty:
            top5 = products_sold.head(5)
            fig2 = px.bar(
                top5,
                x="revenue",
                y="product_name",
                orientation="h",
                color_discrete_sequence=["#6D8B74"],
                labels={"revenue": "Revenue (Rp)", "product_name": ""},
            )
            fig2.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Inter", color="#3D3D3D"),
                margin=dict(l=0, r=0, t=10, b=0),
                showlegend=False,
                xaxis=dict(showgrid=False),
                yaxis=dict(showgrid=False, categoryorder="total ascending"),
            )
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("Belum ada data.")

    with right:
        ui.section_header(icons.icon_pie_chart(24), "Penjualan per Channel")
        channel_data = db.get_sales_by_channel(umkm_id, last["bulan"])
        if not channel_data.empty:
            fig3 = px.pie(
                channel_data,
                values="revenue",
                names="channel",
                hole=0.5,
                color_discrete_sequence=["#7BAE7F", "#C97B63", "#E9DFC8"],
            )
            fig3.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Inter", color="#3D3D3D"),
                margin=dict(l=0, r=0, t=10, b=10),
                legend=dict(
                    orientation="h", yanchor="bottom", y=-0.15,
                    xanchor="center", x=0.5,
                ),
            )
            fig3.update_traces(
                textposition="inside",
                textinfo="value+percent",
                textfont_size=13,
            )
            st.plotly_chart(fig3, use_container_width=True)
        else:
            st.info("Belum ada data channel.")

    ui.gradient_divider()

    # ── Tren Revenue Bulanan ─────────────────────────────────────
    ui.section_header(icons.icon_bar_chart(24), "Tren Revenue Bulanan")
    fig4 = px.bar(
        monthly_sales,
        x="bulan",
        y="total_revenue",
        color_discrete_sequence=["#7BAE7F"],
        labels={"total_revenue": "Revenue (Rp)", "bulan": "Bulan"},
    )
    fig4.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", color="#3D3D3D"),
        margin=dict(l=0, r=0, t=10, b=0),
        showlegend=False,
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=True, gridcolor="rgba(109, 139, 116, 0.15)"),
    )
    st.plotly_chart(fig4, use_container_width=True)

    # ── Forecasting ──────────────────────────────────────────────
    ui.gradient_divider()
    ui.section_header(icons.icon_brain(24), "Forecasting Penjualan")

    if ml.models_ready():
        products_list = db.get_products()
        if not products_list.empty:
            days_ahead = st.selectbox("Periode Prediksi", [7, 14, 30], format_func=lambda d: f"{d} Hari")
            # Ambil produk terlaris sebagai default
            top_product = products_sold.iloc[0] if not products_sold.empty else products_list.iloc[0]
            prod_detail = products_list[products_list["product_name"] == top_product["product_name"]]
            if not prod_detail.empty:
                prod_detail = prod_detail.iloc[0]
                fc = ml.forecast_revenue(
                    category=prod_detail["category"],
                    business_type=umkm["business_type"],
                    unit_price=float(prod_detail["selling_price"]),
                    base_cost=float(prod_detail["base_cost"]),
                    start_date=date.today(),
                    days=days_ahead,
                    avg_daily_qty=avg_rev_daily / float(prod_detail["selling_price"]) if float(prod_detail["selling_price"]) > 0 else 1,
                )
                df_fc = pd.DataFrame(fc)
                df_fc["tanggal"] = pd.to_datetime(df_fc["tanggal"])

                fig5 = px.line(
                    df_fc, x="tanggal", y="prediksi_revenue",
                    labels={"tanggal": "Tanggal", "prediksi_revenue": "Prediksi Revenue (Rp)"},
                    color_discrete_sequence=["#C97B63"],
                    markers=True,
                )
                fig5.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font=dict(family="Inter", color="#3D3D3D"),
                    margin=dict(l=0, r=0, t=10, b=0),
                    showlegend=False,
                    xaxis=dict(showgrid=False),
                    yaxis=dict(showgrid=True, gridcolor="rgba(109, 139, 116, 0.15)"),
                )
                st.plotly_chart(fig5, use_container_width=True)
                st.caption(
                    f"Prediksi untuk **{top_product['product_name'].replace('_', ' ').title()}** "
                    f"— total estimasi revenue {days_ahead} hari: "
                    f"**{ui.rupiah(df_fc['prediksi_revenue'].sum())}**"
                )
    else:
        st.info(
            "🤖 Model forecasting belum tersedia. Lakukan **Retraining Model** "
            "terlebih dahulu setelah data penjualan terkumpul."
        )
