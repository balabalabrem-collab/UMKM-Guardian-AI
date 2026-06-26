"""Halaman Input Pengeluaran & Bahan Baku.

Dua tab:
- Tab 1: Catat pengeluaran umum (operasional, gaji, sewa, marketing, dll.)
- Tab 2: Catat pembelian bahan baku (update stok otomatis)

Redesign: KPI card glassmorphism, Plotly charts, gradient dividers.
"""
from __future__ import annotations

from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from lib import config, db, icons, ui


def render() -> None:
    umkm = ui.current_umkm()
    umkm_id = int(umkm["umkm_id"])

    ui.page_header(
        title="Input Pengeluaran & Bahan Baku",
        description="Catat biaya operasional & pembelian bahan baku untuk analisis AI.",
        badge_text="Form Ready",
        badge_type="sehat",
    )

    tab_expense, tab_material = st.tabs(["💰 Pengeluaran", "📦 Pembelian Bahan Baku"])

    # ────────────────────────────────────────── Tab 1: Pengeluaran
    with tab_expense:
        with st.form("form_pengeluaran", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                expense_date = st.date_input("Tanggal", value=date.today())
                amount = st.number_input(
                    "Jumlah (Rp)", min_value=0.0, value=0.0, step=1000.0,
                )
            with col2:
                expense_type = st.selectbox(
                    "Jenis Pengeluaran",
                    config.EXPENSE_CATEGORIES,
                    format_func=lambda x: x.replace('_', ' ').title(),
                )
                description = st.text_area(
                    "Deskripsi (opsional)",
                    placeholder="mis. bayar listrik bulan Juni",
                )
            submitted_exp = st.form_submit_button("Simpan Pengeluaran", type="primary")

        if submitted_exp:
            if amount <= 0:
                st.warning("Jumlah harus lebih besar dari 0.")
            else:
                try:
                    db.insert_expense(
                        umkm_id=umkm_id,
                        expense_date=expense_date,
                        expense_type=expense_type,
                        amount=amount,
                        category=expense_type,
                        description=description or None,
                    )
                    st.success(
                        f"Pengeluaran {ui.rupiah(amount)} ({expense_type.replace('_', ' ').title()}) tersimpan."
                    )
                except Exception as exc:  # noqa: BLE001
                    st.error(f"Gagal menyimpan: {exc}")

    # ────────────────────────────────────────── Tab 2: Bahan Baku
    with tab_material:
        materials = db.get_materials()
        material_map = {r.material_name: r for r in materials.itertuples()}

        NEW_MATERIAL = "+ Bahan baru…"
        pilihan = st.selectbox(
            "Nama Bahan",
            [NEW_MATERIAL, *material_map.keys()],
            format_func=lambda x: x if x == NEW_MATERIAL else x.replace('_', ' ').title(),
        )
        is_new = pilihan == NEW_MATERIAL

        if is_new:
            st.info("Mode bahan baru: isi detail bahan mentah baru.")

        with st.form("form_bahan_baku", clear_on_submit=True):
            col1, col2 = st.columns(2)

            if is_new:
                with col1:
                    new_name = st.text_input("Nama Bahan Baru", placeholder="mis. Santan Kelapa")
                    unit_mat = st.text_input("Satuan", value="kg")
                    min_stock = st.number_input(
                        "Stok Minimum (threshold)", min_value=0.0, value=5.0, step=1.0,
                    )
                with col2:
                    purchase_date = st.date_input("Tanggal Beli", value=date.today())
                    quantity = st.number_input(
                        "Jumlah Dibeli", min_value=0.1, value=1.0, step=0.5,
                    )
                    unit_cost = st.number_input(
                        "Harga per Satuan (Rp)", min_value=0.0, value=10000.0, step=500.0,
                    )
            else:
                sel = material_map[pilihan]
                with col1:
                    purchase_date = st.date_input("Tanggal Beli", value=date.today())
                    quantity = st.number_input(
                        "Jumlah Dibeli", min_value=0.1, value=1.0, step=0.5,
                    )
                with col2:
                    st.text_input("Satuan", value=sel.unit, disabled=True)
                    st.text_input(
                        "Stok Saat Ini",
                        value=f"{float(sel.current_stock):,.1f} {sel.unit}".replace(",", "."),
                        disabled=True,
                    )
                    unit_cost = st.number_input(
                        "Harga per Satuan (Rp)",
                        min_value=0.0, value=float(sel.unit_cost or 0), step=500.0,
                    )

            supplier = st.text_input("Supplier (opsional)", placeholder="mis. Pasar Caringin")
            notes = st.text_area("Catatan (opsional)")
            submitted_mat = st.form_submit_button("Simpan Pembelian Bahan", type="primary")

        if submitted_mat:
            try:
                if is_new:
                    nama = (new_name or "").strip()
                    if not nama:
                        st.error("Nama bahan baru wajib diisi.")
                        return
                    material_id = db.insert_material(
                        material_name=nama,
                        unit=unit_mat or "kg",
                        current_stock=0.0,
                        min_stock=float(min_stock),
                        unit_cost=float(unit_cost),
                    )
                    material_name_disp = nama.replace('_', ' ').title()
                else:
                    sel = material_map[pilihan]
                    material_id = int(sel.material_id)
                    material_name_disp = sel.material_name.replace('_', ' ').title()

                total = quantity * unit_cost
                db.insert_material_purchase(
                    umkm_id=umkm_id,
                    material_id=material_id,
                    purchase_date=purchase_date,
                    quantity=quantity,
                    unit_cost=unit_cost,
                    supplier=supplier or None,
                    notes=notes or None,
                )
                prefix = "Bahan baru terdaftar & tersimpan!" if is_new else "Tersimpan!"
                st.success(
                    f"{prefix} **{material_name_disp}** × {quantity} = **{ui.rupiah(total)}**"
                )
            except Exception as exc:  # noqa: BLE001
                st.error(f"Gagal menyimpan: {exc}")

    ui.gradient_divider()

    # ── Ringkasan bulanan ────────────────────────────────────────
    me = db.get_monthly_expenses(umkm_id)
    if not me.empty:
        last = me.iloc[-1]
        expense_val = float(last["total_expense"])
        if len(me) > 1:
            prev_val = float(me.iloc[-2]["total_expense"])
        else:
            prev_val = expense_val

        c1, c2, c3 = st.columns(3)
        with c1:
            ui.kpi_card(
                icons.icon_arrow_down_circle(28),
                f"Total Pengeluaran ({last['bulan']})",
                ui.rupiah(expense_val),
                variant="danger",
            )
        with c2:
            # Pengeluaran bahan baku bulan ini
            exp_cat = db.get_expense_by_category(umkm_id, last["bulan"])
            bahan_total = 0.0
            if not exp_cat.empty:
                bahan = exp_cat[exp_cat["expense_type"] == "bahan_baku"]
                bahan_total = float(bahan["total"].sum()) if not bahan.empty else 0.0
            ui.kpi_card(
                icons.icon_package(28), "Biaya Bahan Baku",
                ui.rupiah(bahan_total),
            )
        with c3:
            # Stok bahan rendah
            low = db.get_low_stock_materials()
            ui.kpi_card(
                icons.icon_alert_triangle(28), "Bahan Stok Rendah",
                len(low), variant="warning" if len(low) > 0 else "default",
            )

        st.markdown("<br>", unsafe_allow_html=True)

        fig = px.bar(
            me,
            x="bulan",
            y="total_expense",
            color_discrete_sequence=["#E26D5C"],
            labels={"total_expense": "Rupiah", "bulan": "Bulan"},
        )
        fig.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", color="#3D3D3D"),
            margin=dict(l=0, r=0, t=30, b=0),
            showlegend=False,
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="rgba(109, 139, 116, 0.15)"),
        )
        st.plotly_chart(fig, use_container_width=True)

    # ── Transaksi terbaru ────────────────────────────────────────
    ui.section_header(icons.icon_receipt(24), "Transaksi Pengeluaran Terbaru")
    recent = db.get_recent_expenses(umkm_id, limit=15)
    if recent.empty:
        st.info("Belum ada transaksi pengeluaran.")
    else:
        disp = recent.copy()
        disp["expense_date"] = pd.to_datetime(disp["expense_date"]).dt.strftime("%d %b %Y")
        disp["expense_type"] = disp["expense_type"].str.replace('_', ' ').str.title()
        disp["category"] = disp["category"].str.replace('_', ' ').str.title()
        disp = disp.rename(columns={
            "expense_date": "Tanggal",
            "expense_type": "Jenis",
            "amount": "Jumlah",
            "category": "Kategori",
            "description": "Deskripsi",
        })
        st.dataframe(
            disp,
            width="stretch",
            hide_index=True,
            column_config={
                "Jumlah": st.column_config.NumberColumn(format="Rp%d"),
            },
        )

    # ── Pembelian bahan terbaru ──────────────────────────────────
    ui.section_header(icons.icon_truck(24), "Pembelian Bahan Baku Terbaru")
    recent_mat = db.get_recent_material_purchases(umkm_id, limit=10)
    if recent_mat.empty:
        st.info("Belum ada pembelian bahan baku tercatat.")
    else:
        disp_m = recent_mat.copy()
        disp_m["purchase_date"] = pd.to_datetime(disp_m["purchase_date"]).dt.strftime("%d %b %Y")
        disp_m["material_name"] = disp_m["material_name"].str.replace('_', ' ').str.title()
        disp_m = disp_m.rename(columns={
            "purchase_date": "Tanggal",
            "material_name": "Bahan",
            "quantity": "Qty",
            "unit": "Satuan",
            "unit_cost": "Harga/Unit",
            "total_cost": "Total",
            "supplier": "Supplier",
            "notes": "Catatan",
        })
        st.dataframe(
            disp_m,
            width="stretch",
            hide_index=True,
            column_config={
                "Harga/Unit": st.column_config.NumberColumn(format="Rp%d"),
                "Total": st.column_config.NumberColumn(format="Rp%d"),
            },
        )
