"""Lapisan akses database PostgreSQL/Supabase untuk UMKM Guardian AI.

Koneksi memakai kredensial dari .env (lihat lib/config.py). Koneksi di-cache
sebagai resource Streamlit dan otomatis dibangun ulang bila terputus.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Optional, Sequence

import pandas as pd
import psycopg2
import streamlit as st

from . import config


@st.cache_resource(show_spinner=False)
def _connect():
    """Membuat koneksi baru ke database (di-cache antar rerun Streamlit)."""
    return psycopg2.connect(**config.db_config())


def _live_connection():
    """Mengembalikan koneksi yang dipastikan hidup; reconnect bila perlu."""
    conn = _connect()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1;")
    except psycopg2.Error:
        _connect.clear()
        conn = _connect()
    return conn


def query_df(sql: str, params: Optional[Sequence[Any]] = None) -> pd.DataFrame:
    """Menjalankan SELECT dan mengembalikan hasil sebagai DataFrame."""
    conn = _live_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
        return pd.DataFrame(rows, columns=cols)
    except psycopg2.Error:
        conn.rollback()
        raise


def execute(sql: str, params: Optional[Sequence[Any]] = None, returning: bool = False):
    """Menjalankan INSERT/UPDATE/DELETE. Bila returning=True, kembalikan 1 baris."""
    conn = _live_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            result = cur.fetchone() if returning else None
        conn.commit()
        return result
    except psycopg2.Error:
        conn.rollback()
        raise


def ping() -> bool:
    """Cek cepat apakah database dapat dijangkau."""
    try:
        _live_connection()
        return True
    except psycopg2.Error:
        return False


# ---------------------------------------------------------------------------
# Master data: UMKM
# ---------------------------------------------------------------------------
@st.cache_data(ttl=600, show_spinner=False)
def get_umkm_list() -> pd.DataFrame:
    return query_df(
        """
        SELECT umkm_id, business_name, owner_name, business_type,
               city, monthly_target::float
        FROM umkm
        ORDER BY umkm_id;
        """
    )


def get_umkm(umkm_id: int) -> Optional[pd.Series]:
    umkm_list = get_umkm_list()
    row = umkm_list[umkm_list["umkm_id"] == umkm_id]
    return None if row.empty else row.iloc[0]


# ---------------------------------------------------------------------------
# Master data: Produk
# ---------------------------------------------------------------------------
@st.cache_data(ttl=600, show_spinner=False)
def get_products() -> pd.DataFrame:
    return query_df(
        """
        SELECT product_id, product_name, category, unit,
               base_cost::float, selling_price::float
        FROM products
        ORDER BY product_name;
        """
    )


def get_product_categories() -> list[str]:
    """Daftar kategori produk yang sudah ada (urut alfabetis)."""
    products = get_products()
    return sorted(products["category"].dropna().unique().tolist())


def insert_product(
    product_name: str,
    category: str,
    unit: str,
    base_cost: float,
    selling_price: float,
) -> int:
    """Mendaftarkan produk baru dan mengembalikan product_id."""
    row = execute(
        """
        INSERT INTO products (product_name, category, unit, base_cost, selling_price)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING product_id;
        """,
        (product_name, category, unit, base_cost, selling_price),
        returning=True,
    )
    get_products.clear()
    return int(row[0])


# ---------------------------------------------------------------------------
# Sales log (Penjualan)
# ---------------------------------------------------------------------------
def insert_sale(
    umkm_id: int,
    product_id: int,
    sale_date: date,
    quantity_sold: int,
    unit_price: float,
    channel: str = "offline",
    notes: Optional[str] = None,
) -> int:
    """Menyimpan transaksi penjualan baru."""
    row = execute(
        """
        INSERT INTO sales_log
            (umkm_id, product_id, sale_date, quantity_sold, unit_price,
             channel, notes, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
        RETURNING sale_id;
        """,
        (umkm_id, product_id, sale_date, quantity_sold, unit_price,
         channel, notes),
        returning=True,
    )
    return int(row[0])


def get_recent_sales(umkm_id: int, limit: int = 15) -> pd.DataFrame:
    return query_df(
        """
        SELECT s.sale_date, p.product_name, s.quantity_sold, s.unit_price::float,
               s.total_revenue::float, s.channel, s.notes
        FROM sales_log s
        JOIN products p ON s.product_id = p.product_id
        WHERE s.umkm_id = %s
        ORDER BY s.sale_date DESC, s.sale_id DESC
        LIMIT %s;
        """,
        (umkm_id, limit),
    )


def get_daily_sales(umkm_id: int, days: int = 30) -> pd.DataFrame:
    return query_df(
        """
        SELECT sale_date,
               SUM(total_revenue)::float AS revenue,
               SUM(quantity_sold)::int   AS qty
        FROM sales_log
        WHERE umkm_id = %s
          AND sale_date >= CURRENT_DATE - %s
        GROUP BY sale_date
        ORDER BY sale_date;
        """,
        (umkm_id, days),
    )


def get_monthly_sales(umkm_id: int) -> pd.DataFrame:
    return query_df(
        """
        SELECT to_char(date_trunc('month', sale_date), 'YYYY-MM') AS bulan,
               SUM(total_revenue)::float AS total_revenue,
               SUM(quantity_sold)::int   AS total_qty
        FROM sales_log
        WHERE umkm_id = %s
        GROUP BY 1
        ORDER BY 1;
        """,
        (umkm_id,),
    )


def get_sales_by_product(umkm_id: int, ym: Optional[str] = None) -> pd.DataFrame:
    if ym:
        return query_df(
            """
            SELECT p.product_name, p.category,
                   SUM(s.quantity_sold)::int AS qty,
                   SUM(s.total_revenue)::float AS revenue
            FROM sales_log s
            JOIN products p ON s.product_id = p.product_id
            WHERE s.umkm_id = %s
              AND to_char(date_trunc('month', s.sale_date), 'YYYY-MM') = %s
            GROUP BY p.product_name, p.category
            ORDER BY revenue DESC;
            """,
            (umkm_id, ym),
        )
    return query_df(
        """
        SELECT p.product_name, p.category,
               SUM(s.quantity_sold)::int AS qty,
               SUM(s.total_revenue)::float AS revenue
        FROM sales_log s
        JOIN products p ON s.product_id = p.product_id
        WHERE s.umkm_id = %s
        GROUP BY p.product_name, p.category
        ORDER BY revenue DESC;
        """,
        (umkm_id,),
    )


def get_sales_by_channel(umkm_id: int, ym: Optional[str] = None) -> pd.DataFrame:
    if ym:
        return query_df(
            """
            SELECT channel, SUM(total_revenue)::float AS revenue,
                   SUM(quantity_sold)::int AS qty
            FROM sales_log
            WHERE umkm_id = %s
              AND to_char(date_trunc('month', sale_date), 'YYYY-MM') = %s
            GROUP BY channel ORDER BY revenue DESC;
            """,
            (umkm_id, ym),
        )
    return query_df(
        """
        SELECT channel, SUM(total_revenue)::float AS revenue,
               SUM(quantity_sold)::int AS qty
        FROM sales_log
        WHERE umkm_id = %s
        GROUP BY channel ORDER BY revenue DESC;
        """,
        (umkm_id,),
    )


def get_product_sales_history(umkm_id: int, product_id: int) -> pd.DataFrame:
    """Riwayat penjualan harian per produk (untuk forecasting & pricing)."""
    return query_df(
        """
        SELECT sale_date,
               SUM(quantity_sold)::int AS qty,
               AVG(unit_price)::float AS avg_price,
               SUM(total_revenue)::float AS revenue
        FROM sales_log
        WHERE umkm_id = %s AND product_id = %s
        GROUP BY sale_date
        ORDER BY sale_date;
        """,
        (umkm_id, product_id),
    )


# ---------------------------------------------------------------------------
# Expense log (Pengeluaran)
# ---------------------------------------------------------------------------
def insert_expense(
    umkm_id: int,
    expense_date: date,
    expense_type: str,
    amount: float,
    category: str,
    description: Optional[str] = None,
) -> int:
    row = execute(
        """
        INSERT INTO expense_log
            (umkm_id, expense_date, expense_type, amount, category,
             description, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, NOW())
        RETURNING expense_id;
        """,
        (umkm_id, expense_date, expense_type, amount, category, description),
        returning=True,
    )
    return int(row[0])


def get_recent_expenses(umkm_id: int, limit: int = 15) -> pd.DataFrame:
    return query_df(
        """
        SELECT expense_date, expense_type, amount::float, category, description
        FROM expense_log
        WHERE umkm_id = %s
        ORDER BY expense_date DESC, expense_id DESC
        LIMIT %s;
        """,
        (umkm_id, limit),
    )


def get_monthly_expenses(umkm_id: int) -> pd.DataFrame:
    return query_df(
        """
        SELECT to_char(date_trunc('month', expense_date), 'YYYY-MM') AS bulan,
               SUM(amount)::float AS total_expense
        FROM expense_log
        WHERE umkm_id = %s
        GROUP BY 1
        ORDER BY 1;
        """,
        (umkm_id,),
    )


def get_expense_by_category(umkm_id: int, ym: Optional[str] = None) -> pd.DataFrame:
    if ym:
        return query_df(
            """
            SELECT expense_type, SUM(amount)::float AS total
            FROM expense_log
            WHERE umkm_id = %s
              AND to_char(date_trunc('month', expense_date), 'YYYY-MM') = %s
            GROUP BY expense_type ORDER BY total DESC;
            """,
            (umkm_id, ym),
        )
    return query_df(
        """
        SELECT expense_type, SUM(amount)::float AS total
        FROM expense_log
        WHERE umkm_id = %s
        GROUP BY expense_type ORDER BY total DESC;
        """,
        (umkm_id,),
    )


def get_monthly_finance_summary(umkm_id: int) -> pd.DataFrame:
    """Ringkasan pendapatan vs pengeluaran per bulan."""
    return query_df(
        """
        WITH rev AS (
            SELECT to_char(date_trunc('month', sale_date), 'YYYY-MM') AS bulan,
                   SUM(total_revenue)::float AS total_revenue
            FROM sales_log WHERE umkm_id = %s GROUP BY 1
        ),
        exp AS (
            SELECT to_char(date_trunc('month', expense_date), 'YYYY-MM') AS bulan,
                   SUM(amount)::float AS total_expense
            FROM expense_log WHERE umkm_id = %s GROUP BY 1
        )
        SELECT COALESCE(r.bulan, e.bulan) AS bulan,
               COALESCE(r.total_revenue, 0) AS total_revenue,
               COALESCE(e.total_expense, 0) AS total_expense
        FROM rev r
        FULL OUTER JOIN exp e ON r.bulan = e.bulan
        ORDER BY 1;
        """,
        (umkm_id, umkm_id),
    )


# ---------------------------------------------------------------------------
# Raw materials (Bahan baku)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=300, show_spinner=False)
def get_materials() -> pd.DataFrame:
    return query_df(
        """
        SELECT material_id, material_name, unit, current_stock::float,
               min_stock::float, unit_cost::float, last_restock
        FROM raw_materials
        ORDER BY material_name;
        """
    )


def insert_material(
    material_name: str,
    unit: str,
    current_stock: float,
    min_stock: float,
    unit_cost: float,
) -> int:
    row = execute(
        """
        INSERT INTO raw_materials
            (material_name, unit, current_stock, min_stock, unit_cost, last_restock)
        VALUES (%s, %s, %s, %s, %s, CURRENT_DATE)
        RETURNING material_id;
        """,
        (material_name, unit, current_stock, min_stock, unit_cost),
        returning=True,
    )
    get_materials.clear()
    return int(row[0])


def insert_material_purchase(
    umkm_id: int,
    material_id: int,
    purchase_date: date,
    quantity: float,
    unit_cost: float,
    supplier: Optional[str] = None,
    notes: Optional[str] = None,
) -> int:
    """Catat pembelian bahan baku & update stok."""
    row = execute(
        """
        INSERT INTO material_purchase_log
            (umkm_id, material_id, purchase_date, quantity, unit_cost,
             supplier, notes, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
        RETURNING purchase_id;
        """,
        (umkm_id, material_id, purchase_date, quantity, unit_cost,
         supplier, notes),
        returning=True,
    )
    # Update stok bahan baku
    execute(
        """
        UPDATE raw_materials
        SET current_stock = current_stock + %s,
            last_restock = %s,
            unit_cost = %s
        WHERE material_id = %s;
        """,
        (quantity, purchase_date, unit_cost, material_id),
    )
    get_materials.clear()
    return int(row[0])


def get_recent_material_purchases(umkm_id: int, limit: int = 15) -> pd.DataFrame:
    return query_df(
        """
        SELECT mp.purchase_date, rm.material_name, mp.quantity::float,
               rm.unit, mp.unit_cost::float, mp.total_cost::float, mp.supplier, mp.notes
        FROM material_purchase_log mp
        JOIN raw_materials rm ON mp.material_id = rm.material_id
        WHERE mp.umkm_id = %s
        ORDER BY mp.purchase_date DESC, mp.purchase_id DESC
        LIMIT %s;
        """,
        (umkm_id, limit),
    )


def get_low_stock_materials() -> pd.DataFrame:
    """Bahan baku yang stoknya di bawah ambang minimum."""
    return query_df(
        """
        SELECT material_id, material_name, unit, current_stock::float,
               min_stock::float, unit_cost::float, last_restock
        FROM raw_materials
        WHERE current_stock <= min_stock
        ORDER BY (current_stock - min_stock);
        """
    )


# ---------------------------------------------------------------------------
# Business Alerts (Early Warning)
# ---------------------------------------------------------------------------
def insert_alert(
    umkm_id: int,
    alert_date: date,
    alert_type: str,
    severity: str,
    message: str,
) -> None:
    execute(
        """
        INSERT INTO business_alerts
            (umkm_id, alert_date, alert_type, severity, message,
             is_resolved, created_at)
        VALUES (%s, %s, %s, %s, %s, FALSE, NOW());
        """,
        (umkm_id, alert_date, alert_type, severity, message),
    )


def get_alerts(umkm_id: int, only_unresolved: bool = False) -> pd.DataFrame:
    cond = "AND a.is_resolved = FALSE" if only_unresolved else ""
    return query_df(
        f"""
        SELECT a.alert_id, a.alert_date, a.alert_type, a.severity,
               a.message, a.is_resolved
        FROM business_alerts a
        WHERE a.umkm_id = %s {cond}
        ORDER BY a.alert_date DESC, a.alert_id DESC;
        """,
        (umkm_id,),
    )


def resolve_alert(alert_id: int) -> None:
    execute("UPDATE business_alerts SET is_resolved = TRUE WHERE alert_id = %s;", (alert_id,))


def resolve_all_alerts(umkm_id: int) -> None:
    execute(
        "UPDATE business_alerts SET is_resolved = TRUE WHERE umkm_id = %s AND is_resolved = FALSE;",
        (umkm_id,),
    )


# ---------------------------------------------------------------------------
# ML training log
# ---------------------------------------------------------------------------
def insert_training_log(
    umkm_id: Optional[int],
    model_type: str,
    model_name: str,
    training_data_rows: int,
    mae_score: Optional[float],
    rmse_score: Optional[float],
    accuracy_score: Optional[float],
    retrain_schedule: str,
    notes: Optional[str] = None,
) -> None:
    # Nonaktifkan model lama bertipe sama supaya hanya 1 yang aktif.
    execute(
        "UPDATE umkm_ml_training_log SET is_active = FALSE WHERE model_type = %s;",
        (model_type,),
    )
    execute(
        """
        INSERT INTO umkm_ml_training_log
            (umkm_id, model_type, model_name, trained_at, training_data_rows,
             mae_score, rmse_score, accuracy_score, is_active, retrain_schedule, notes)
        VALUES (%s, %s, %s, NOW(), %s, %s, %s, %s, TRUE, %s, %s);
        """,
        (umkm_id, model_type, model_name, training_data_rows,
         mae_score, rmse_score, accuracy_score, retrain_schedule, notes),
     )


def get_training_log() -> pd.DataFrame:
    return query_df(
        """
        SELECT training_id, model_type, model_name, trained_at, training_data_rows,
               mae_score, rmse_score, accuracy_score, is_active, retrain_schedule, notes
        FROM umkm_ml_training_log
        ORDER BY trained_at DESC, training_id DESC;
        """
    )
