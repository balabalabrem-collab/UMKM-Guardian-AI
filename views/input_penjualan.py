"""Halaman Input Penjualan — mencatat transaksi penjualan harian.

Saat disimpan, sistem menghitung revenue dan menampilkan informasi
prediksi volume penjualan menggunakan model forecasting (XGBoost).
"""
from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from lib import config, db, icons, ml, ui


def render() -> None:
    umkm = ui.current_umkm()
    umkm_id = int(umkm["umkm_id"])

    ui.page_header(
        title="Input Penjualan",
        description="Catat transaksi penjualan harian. Revenue dihitung otomatis.",
        badge_text="Form Ready",
        badge_type="sehat",
    )

    products = db.get_products()
    product_map = {r.product_name: r for r in products.itertuples()}

    NEW_PRODUCT = "+ Produk baru…"
    NEW_CATEGORY = "+ Kategori baru…"

    pilihan = st.selectbox(
        "Nama Produk",
        [NEW_PRODUCT, *product_map.keys()],
        format_func=lambda x: x if x == NEW_PRODUCT else x.replace('_', ' ').title(),
    )
    is_new = pilihan == NEW_PRODUCT
    if is_new:
        st.info(
            "Mode produk baru: isi detail produk (nama, kategori, HPP, harga jual). "
            "AI akan menganalisis performa produk ini setelah data penjualan terkumpul."
        )

    with st.form("form_penjualan", clear_on_submit=True):
        col1, col2 = st.columns(2)

        if is_new:
            with col1:
                new_name = st.text_input("Nama Produk Baru", placeholder="mis. Nasi Goreng Spesial")
                kategori_pilih = st.selectbox(
                    "Kategori", [*db.get_product_categories(), NEW_CATEGORY],
                    format_func=lambda x: x if x == NEW_CATEGORY else x.replace('_', ' ').title(),
                )
                kategori_baru = st.text_input(
                    "Nama Kategori Baru",
                    placeholder="mis. dessert",
                    disabled=kategori_pilih != NEW_CATEGORY,
                )
                unit = st.text_input("Satuan", value="porsi")
            with col2:
                base_cost = st.number_input(
                    "HPP per Unit (Rp)", min_value=0.0, value=10000.0, step=500.0,
                    help="Harga Pokok Produksi per unit.",
                )
                selling_price = st.number_input(
                    "Harga Jual per Unit (Rp)", min_value=0.0, value=20000.0, step=500.0,
                )
                sale_date = st.date_input("Tanggal Penjualan", value=date.today())
                quantity = st.number_input(
                    "Jumlah Terjual", min_value=1, value=1, step=1,
                )
        else:
            sel = product_map[pilihan]
            with col1:
                sale_date = st.date_input("Tanggal Penjualan", value=date.today())
                quantity = st.number_input(
                    "Jumlah Terjual", min_value=1, value=1, step=1,
                )
                channel = st.selectbox(
                    "Channel Penjualan",
                    config.SALES_CHANNELS,
                    format_func=lambda x: x.replace('_', ' ').title(),
                )
            with col2:
                st.text_input("Kategori", value=sel.category, disabled=True)
                unit_price = st.number_input(
                    "Harga Jual per Unit (Rp)",
                    min_value=0.0, value=float(sel.selling_price or 0), step=500.0,
                )
                st.text_input("HPP per Unit", value=f"Rp{float(sel.base_cost or 0):,.0f}".replace(",", "."), disabled=True)

        if is_new:
            channel = st.selectbox(
                "Channel Penjualan",
                config.SALES_CHANNELS,
                format_func=lambda x: x.replace('_', ' ').title(),
            )
        notes = st.text_area("Catatan (opsional)", placeholder="mis. event promo weekend")
        submitted = st.form_submit_button("Simpan Penjualan", type="primary")

    if submitted:
        try:
            if is_new:
                nama = (new_name or "").strip()
                if not nama:
                    st.error("Nama produk baru wajib diisi.")
                    return
                kategori = (
                    (kategori_baru or "").strip()
                    if kategori_pilih == NEW_CATEGORY
                    else kategori_pilih
                )
                if not kategori:
                    st.error("Kategori wajib diisi.")
                    return
                product_id = db.insert_product(
                    product_name=nama,
                    category=kategori,
                    unit=unit or "porsi",
                    base_cost=float(base_cost),
                    selling_price=float(selling_price),
                )
                product_name_disp = nama.replace('_', ' ').title()
                unit_price = float(selling_price)
            else:
                sel = product_map[pilihan]
                product_id = int(sel.product_id)
                product_name_disp = sel.product_name.replace('_', ' ').title()

            total = quantity * unit_price
            db.insert_sale(
                umkm_id=umkm_id,
                product_id=product_id,
                sale_date=sale_date,
                quantity_sold=quantity,
                unit_price=unit_price,
                channel=channel,
                notes=notes or None,
            )
            prefix = "Produk baru terdaftar & tersimpan!" if is_new else "Tersimpan!"
            st.success(
                f"{prefix} **{product_name_disp}** × {quantity} = "
                f"**{ui.rupiah(total)}** ({channel})"
            )

            # Prediksi AI jika model tersedia
            if ml.models_ready():
                prod = db.get_products()
                p = prod[prod["product_id"] == product_id]
                if not p.empty:
                    p = p.iloc[0]
                    pred_qty = ml.predict_sales_volume(
                        category=p["category"],
                        business_type=umkm["business_type"],
                        unit_price=unit_price,
                        base_cost=float(p["base_cost"]),
                        sale_date=sale_date,
                    )
                    st.info(
                        f"🤖 AI Forecast: prediksi volume penjualan harian "
                        f"~**{pred_qty:.0f}** unit untuk produk ini."
                    )
        except Exception as exc:  # noqa: BLE001
            st.error(f"Gagal menyimpan: {exc}")

    ui.gradient_divider()
    ui.section_header(icons.icon_receipt(24), "Penjualan Terbaru")
    recent = db.get_recent_sales(umkm_id, limit=15)
    if recent.empty:
        st.info("Belum ada penjualan tercatat.")
    else:
        disp = recent.copy()
        disp["sale_date"] = pd.to_datetime(disp["sale_date"]).dt.strftime("%d %b %Y")
        disp["product_name"] = disp["product_name"].str.replace('_', ' ').str.title()
        disp["channel"] = disp["channel"].str.replace('_', ' ').str.title()
        disp = disp.rename(columns={
            "sale_date": "Tanggal",
            "product_name": "Produk",
            "quantity_sold": "Qty",
            "unit_price": "Harga/Unit",
            "total_revenue": "Total Revenue",
            "channel": "Channel",
            "notes": "Catatan",
        })
        st.dataframe(
            disp,
            width="stretch",
            hide_index=True,
            column_config={
                "Harga/Unit": st.column_config.NumberColumn(format="Rp%d"),
                "Total Revenue": st.column_config.NumberColumn(format="Rp%d"),
            },
        )
