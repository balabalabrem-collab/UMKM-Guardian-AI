"""Lapisan Machine Learning UMKM Guardian AI.

Berisi:
- Pemuatan model XGBoost Regressor (forecasting penjualan) dan CatBoost
  Classifier (klasifikasi risiko produk) dari folder models/.
- Feature engineering berbasis KARAKTERISTIK produk (kategori, harga, margin,
  tren penjualan), sehingga produk baru tetap bisa diprediksi.
- Fungsi retraining yang menyimpan metrik ke ml_training_log.

Model Klasifikasi:
  CatBoost Classifier — mengklasifikasikan risiko produk menjadi:
  - "kritis"  : margin rendah DAN penjualan menurun
  - "waspada" : salah satu kondisi buruk (margin atau tren)
  - "sehat"   : margin baik DAN penjualan stabil/naik
"""
from __future__ import annotations

import warnings
from datetime import date, timedelta
from typing import Optional

import joblib
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.metrics import accuracy_score, mean_absolute_error, mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

from . import config, db

warnings.filterwarnings("ignore", category=UserWarning)

# Fitur forecasting — prediksi volume penjualan
FORECAST_FEATURES = [
    "category_enc",
    "business_type_enc",
    "unit_price",
    "base_cost",
    "margin_persen",
    "bulan",
    "hari_dalam_seminggu",
    "hari_dalam_bulan",
    "avg_daily_qty",
]

# Fitur klasifikasi risiko — CatBoost Classifier
CLASSIFY_FEATURES = [
    "category_enc",
    "avg_daily_qty",
    "margin_persen",
    "trend_7d",
    "revenue_share",
    "avg_unit_price",
    "total_revenue_30d",
    "days_since_last_sale",
]


# ---------------------------------------------------------------------------
# Pemuatan model & encoder
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def load_models() -> dict:
    """Memuat semua artefak model dari folder models/."""
    result = {}
    for key, path in config.MODEL_FILES.items():
        if path.exists():
            result[key] = joblib.load(path)
        else:
            result[key] = None
    # Unpack feature lists
    if result.get("feat_forecast") is not None:
        result["feat_forecast"] = list(result["feat_forecast"])
    else:
        result["feat_forecast"] = FORECAST_FEATURES
    if result.get("feat_classify") is not None:
        result["feat_classify"] = list(result["feat_classify"])
    else:
        result["feat_classify"] = CLASSIFY_FEATURES
    return result


def models_ready() -> bool:
    """Cek apakah model sudah tersedia (pernah di-train)."""
    m = load_models()
    return m.get("forecast") is not None and m.get("classify") is not None


@st.cache_resource(show_spinner=False)
def get_encoders() -> dict:
    """Merekonstruksi LabelEncoder dari master data (urut alfabetis)."""
    products = db.get_products()
    umkm_list = db.get_umkm_list()

    le_cat = LabelEncoder()
    cats = sorted(products["category"].dropna().unique()) if not products.empty else ["lainnya"]
    le_cat.fit(cats)

    le_btype = LabelEncoder()
    btypes = sorted(umkm_list["business_type"].dropna().unique()) if not umkm_list.empty else ["lainnya"]
    le_btype.fit(btypes)

    return {"category": le_cat, "business_type": le_btype}


def _safe_transform(encoder: LabelEncoder, values) -> np.ndarray:
    """Transform aman: nilai tak dikenal -> 0 agar app tidak crash."""
    classes = {c: i for i, c in enumerate(encoder.classes_)}
    return np.array([classes.get(v, 0) for v in values], dtype=float)


# ---------------------------------------------------------------------------
# Forecasting (regresi: prediksi volume penjualan)
# ---------------------------------------------------------------------------
def predict_sales_volume(
    category: str,
    business_type: str,
    unit_price: float,
    base_cost: float,
    sale_date: date,
    avg_daily_qty: float = 1.0,
) -> float:
    """Memprediksi volume penjualan harian untuk produk tertentu."""
    models = load_models()
    if models.get("forecast") is None:
        return avg_daily_qty  # fallback jika model belum ada

    enc = get_encoders()
    margin = ((unit_price - base_cost) / unit_price * 100) if unit_price > 0 else 0
    pdt = pd.Timestamp(sale_date)
    feats = {
        "category_enc": _safe_transform(enc["category"], [category])[0],
        "business_type_enc": _safe_transform(enc["business_type"], [business_type])[0],
        "unit_price": float(unit_price),
        "base_cost": float(base_cost),
        "margin_persen": margin,
        "bulan": pdt.month,
        "hari_dalam_seminggu": pdt.dayofweek,
        "hari_dalam_bulan": pdt.day,
        "avg_daily_qty": float(avg_daily_qty),
    }
    X = pd.DataFrame([feats])[models["feat_forecast"]].astype(float)
    pred = float(models["forecast"].predict(X)[0])
    return max(0.0, pred)


def forecast_revenue(
    category: str,
    business_type: str,
    unit_price: float,
    base_cost: float,
    start_date: date,
    days: int = 7,
    avg_daily_qty: float = 1.0,
) -> list[dict]:
    """Prediksi pendapatan harian untuk N hari ke depan."""
    results = []
    for d in range(days):
        target_date = start_date + timedelta(days=d)
        qty = predict_sales_volume(
            category, business_type, unit_price, base_cost,
            target_date, avg_daily_qty,
        )
        results.append({
            "tanggal": target_date,
            "prediksi_qty": round(qty, 1),
            "prediksi_revenue": round(qty * unit_price, 0),
        })
    return results


# ---------------------------------------------------------------------------
# Klasifikasi risiko produk (CatBoost Classifier)
# ---------------------------------------------------------------------------
def predict_product_risk(features_df: pd.DataFrame) -> np.ndarray:
    """Prediksi risiko untuk DataFrame berisi fitur klasifikasi.

    Returns array of string labels: "kritis", "waspada", "sehat".
    """
    models = load_models()
    if models.get("classify") is None or models.get("label_encoder") is None:
        # Fallback: rule-based jika model belum ada
        return _rule_based_risk(features_df)

    X = features_df[models["feat_classify"]].astype(float)
    pred_enc = models["classify"].predict(X)
    # CatBoost predict may return 2D array
    if hasattr(pred_enc, "ndim") and pred_enc.ndim > 1:
        pred_enc = pred_enc.ravel()
    pred_enc = pred_enc.astype(int)
    return models["label_encoder"].inverse_transform(pred_enc)


def _rule_based_risk(df: pd.DataFrame) -> np.ndarray:
    """Fallback rule-based risk classification saat model belum ada."""
    results = []
    for _, row in df.iterrows():
        margin = row.get("margin_persen", 0)
        trend = row.get("trend_7d", 0)
        if margin < 10 and trend < -0.2:
            results.append("kritis")
        elif margin < 15 or trend < -0.1:
            results.append("waspada")
        else:
            results.append("sehat")
    return np.array(results)


def build_risk_table(umkm_id: int) -> pd.DataFrame:
    """Membangun tabel risiko untuk semua produk milik UMKM.

    Menggabungkan data penjualan 30 hari terakhir dengan analisis
    margin dan tren untuk klasifikasi CatBoost.
    """
    products = db.get_products()
    if products.empty:
        return pd.DataFrame()

    enc = get_encoders()
    today = pd.Timestamp(date.today())

    # Ambil data penjualan 30 hari terakhir
    sales_30d = db.query_df(
        """
        SELECT s.product_id,
               SUM(s.quantity_sold)::int AS total_qty_30d,
               SUM(s.total_revenue)::float AS total_revenue_30d,
               AVG(s.unit_price)::float AS avg_unit_price,
               MAX(s.sale_date) AS last_sale_date,
               COUNT(DISTINCT s.sale_date)::int AS active_days
        FROM sales_log s
        WHERE s.umkm_id = %s
          AND s.sale_date >= CURRENT_DATE - 30
        GROUP BY s.product_id;
        """,
        (umkm_id,),
    )

    # Ambil data penjualan 7 hari terakhir vs 7 hari sebelumnya (untuk tren)
    sales_recent = db.query_df(
        """
        SELECT product_id,
               SUM(CASE WHEN sale_date >= CURRENT_DATE - 7
                   THEN quantity_sold ELSE 0 END)::float AS qty_7d,
               SUM(CASE WHEN sale_date >= CURRENT_DATE - 14
                        AND sale_date < CURRENT_DATE - 7
                   THEN quantity_sold ELSE 0 END)::float AS qty_prev_7d
        FROM sales_log
        WHERE umkm_id = %s AND sale_date >= CURRENT_DATE - 14
        GROUP BY product_id;
        """,
        (umkm_id,),
    )

    # Total pendapatan untuk menghitung revenue share
    total_rev = sales_30d["total_revenue_30d"].sum() if not sales_30d.empty else 1.0
    if total_rev == 0:
        total_rev = 1.0

    # Merge semua data
    df = products.copy()
    df = df.merge(sales_30d, on="product_id", how="left")
    df = df.merge(sales_recent, on="product_id", how="left")

    # Fill missing values
    df["total_qty_30d"] = df["total_qty_30d"].fillna(0).astype(float)
    df["total_revenue_30d"] = df["total_revenue_30d"].fillna(0).astype(float)
    df["avg_unit_price"] = df["avg_unit_price"].fillna(df["selling_price"]).astype(float)
    df["active_days"] = df["active_days"].fillna(0).astype(float)
    df["qty_7d"] = df["qty_7d"].fillna(0).astype(float)
    df["qty_prev_7d"] = df["qty_prev_7d"].fillna(0).astype(float)

    # Feature engineering
    df["category_enc"] = _safe_transform(enc["category"], df["category"])
    df["avg_daily_qty"] = df["total_qty_30d"] / 30.0
    df["margin_persen"] = np.where(
        df["avg_unit_price"] > 0,
        (df["avg_unit_price"] - df["base_cost"]) / df["avg_unit_price"] * 100,
        0.0,
    )
    df["trend_7d"] = np.where(
        df["qty_prev_7d"] > 0,
        (df["qty_7d"] - df["qty_prev_7d"]) / df["qty_prev_7d"],
        0.0,
    )
    df["revenue_share"] = df["total_revenue_30d"] / total_rev * 100

    # Days since last sale
    df["last_sale_date"] = pd.to_datetime(df["last_sale_date"])
    df["days_since_last_sale"] = (today - df["last_sale_date"]).dt.days.fillna(999).astype(float)

    # Predict risk
    df["risk_label"] = predict_product_risk(df)

    # Output columns
    cols = [
        "product_id", "product_name", "category", "base_cost", "selling_price",
        "avg_unit_price", "margin_persen", "total_qty_30d", "total_revenue_30d",
        "avg_daily_qty", "trend_7d", "revenue_share", "days_since_last_sale",
        "risk_label",
    ]
    out = df[[c for c in cols if c in df.columns]].copy()
    out["risk_rank"] = out["risk_label"].map(
        {r: i for i, r in enumerate(config.RISK_ORDER)}
    ).fillna(99)
    return out.sort_values(["risk_rank", "margin_persen"]).drop(columns="risk_rank")


# ---------------------------------------------------------------------------
# Retraining
# ---------------------------------------------------------------------------
def _risk_from_metrics(margin: float, trend: float) -> str:
    """Aturan label risiko dari margin dan tren penjualan."""
    if margin < 10 and trend < -0.2:
        return "kritis"
    if margin < 15 or trend < -0.1:
        return "waspada"
    return "sehat"


def _build_training_frame(umkm_id: Optional[int] = None) -> pd.DataFrame:
    """Mengambil data penjualan + fitur untuk training ulang."""
    where_clause = "WHERE u.business_type IS NOT NULL"
    params: list = []
    if umkm_id:
        where_clause += " AND s.umkm_id = %s"
        params.append(umkm_id)

    df = db.query_df(
        f"""
        SELECT s.umkm_id, s.product_id, s.sale_date, s.quantity_sold::float,
               s.unit_price::float, s.total_revenue::float,
               p.product_name, p.category, p.base_cost::float, p.selling_price::float,
               u.business_type
        FROM sales_log s
        JOIN products p ON s.product_id = p.product_id
        JOIN umkm u ON s.umkm_id = u.umkm_id
        {where_clause};
        """,
        params or None,
    )
    if not df.empty:
        df["sale_date"] = pd.to_datetime(df["sale_date"])
    return df


def retrain_forecasting(schedule: str = "manual", umkm_id: Optional[int] = None) -> dict:
    """Melatih ulang model forecasting (XGBRegressor) dari data terkini."""
    from xgboost import XGBRegressor

    df = _build_training_frame(umkm_id)
    if len(df) < 50:
        raise ValueError(f"Data terlalu sedikit untuk retraining ({len(df)} baris, min 50).")

    enc = get_encoders()
    df["category_enc"] = _safe_transform(enc["category"], df["category"])
    df["business_type_enc"] = _safe_transform(enc["business_type"], df["business_type"])
    df["base_cost"] = pd.to_numeric(df["base_cost"], errors="coerce").fillna(0)
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0)
    df["margin_persen"] = np.where(
        df["unit_price"] > 0,
        (df["unit_price"] - df["base_cost"]) / df["unit_price"] * 100,
        0.0,
    )
    df["bulan"] = df["sale_date"].dt.month
    df["hari_dalam_seminggu"] = df["sale_date"].dt.dayofweek
    df["hari_dalam_bulan"] = df["sale_date"].dt.day

    # Target: quantity_sold per transaksi
    # Rata-rata harian per produk sebagai fitur
    avg_daily = df.groupby("product_id")["quantity_sold"].transform("mean")
    df["avg_daily_qty"] = avg_daily

    feats = FORECAST_FEATURES
    X = df[feats].astype(float)
    y = df["quantity_sold"].astype(float)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42)

    model = XGBRegressor(
        n_estimators=300, max_depth=6, learning_rate=0.1,
        subsample=0.9, colsample_bytree=0.9, random_state=42,
    )
    model.fit(X_tr, y_tr)
    pred = model.predict(X_te)
    mae = float(mean_absolute_error(y_te, pred))
    rmse = float(np.sqrt(mean_squared_error(y_te, pred)))

    joblib.dump(model, config.MODEL_FILES["forecast"])
    joblib.dump(feats, config.MODEL_FILES["feat_forecast"])
    load_models.clear()
    get_encoders.clear()

    db.insert_training_log(
        umkm_id=umkm_id, model_type="forecasting", model_name="XGBoost Regressor",
        training_data_rows=len(df), mae_score=round(mae, 4), rmse_score=round(rmse, 4),
        accuracy_score=None, retrain_schedule=schedule,
        notes="Retrain dari data sales_log terkini.",
    )
    return {"rows": len(df), "mae": mae, "rmse": rmse}


def retrain_classification(schedule: str = "manual", umkm_id: Optional[int] = None) -> dict:
    """Melatih ulang model klasifikasi risiko (CatBoostClassifier) dari data terkini.

    Menggunakan CatBoost Classifier sebagai model utama untuk klasifikasi
    risiko produk: kritis / waspada / sehat.
    """
    from catboost import CatBoostClassifier

    df = _build_training_frame(umkm_id)
    if len(df) < 50:
        raise ValueError(f"Data terlalu sedikit untuk retraining ({len(df)} baris, min 50).")

    enc = get_encoders()

    # Hitung fitur per produk dari data historis
    product_stats = df.groupby("product_id").agg(
        total_qty_30d=("quantity_sold", "sum"),
        total_revenue_30d=("total_revenue", "sum"),
        avg_unit_price=("unit_price", "mean"),
        active_days=("sale_date", "nunique"),
        last_sale_date=("sale_date", "max"),
    ).reset_index()

    # Merge dengan master produk
    products = db.get_products()
    product_stats = product_stats.merge(
        products[["product_id", "category", "base_cost", "selling_price"]],
        on="product_id", how="left",
    )

    # Tren 7 hari (dari data terbaru)
    max_date = df["sale_date"].max()
    recent_7 = df[df["sale_date"] > max_date - pd.Timedelta(days=7)].groupby(
        "product_id"
    )["quantity_sold"].sum().rename("qty_7d")
    prev_7 = df[
        (df["sale_date"] > max_date - pd.Timedelta(days=14)) &
        (df["sale_date"] <= max_date - pd.Timedelta(days=7))
    ].groupby("product_id")["quantity_sold"].sum().rename("qty_prev_7d")

    product_stats = product_stats.merge(recent_7, on="product_id", how="left")
    product_stats = product_stats.merge(prev_7, on="product_id", how="left")
    product_stats["qty_7d"] = product_stats["qty_7d"].fillna(0).astype(float)
    product_stats["qty_prev_7d"] = product_stats["qty_prev_7d"].fillna(0).astype(float)

    total_rev = product_stats["total_revenue_30d"].sum()
    if total_rev == 0:
        total_rev = 1.0

    # Feature engineering
    product_stats["category_enc"] = _safe_transform(enc["category"], product_stats["category"])
    product_stats["avg_daily_qty"] = product_stats["total_qty_30d"] / max(product_stats["active_days"].max(), 1)
    product_stats["margin_persen"] = np.where(
        product_stats["avg_unit_price"] > 0,
        (product_stats["avg_unit_price"] - product_stats["base_cost"]) / product_stats["avg_unit_price"] * 100,
        0.0,
    )
    product_stats["trend_7d"] = np.where(
        product_stats["qty_prev_7d"] > 0,
        (product_stats["qty_7d"] - product_stats["qty_prev_7d"]) / product_stats["qty_prev_7d"],
        0.0,
    )
    product_stats["revenue_share"] = product_stats["total_revenue_30d"] / total_rev * 100
    product_stats["days_since_last_sale"] = (
        pd.Timestamp(max_date) - pd.to_datetime(product_stats["last_sale_date"])
    ).dt.days.fillna(999).astype(float)

    # Labeling (rule-based untuk training data)
    product_stats["risk_label"] = product_stats.apply(
        lambda r: _risk_from_metrics(r["margin_persen"], r["trend_7d"]), axis=1
    )

    if len(product_stats) < 3:
        raise ValueError("Minimal 3 produk dengan data penjualan untuk retraining klasifikasi.")

    # Encode labels
    le = LabelEncoder()
    le.fit(config.RISK_ORDER)

    feats = CLASSIFY_FEATURES
    # Pastikan semua fitur ada
    for f in feats:
        if f not in product_stats.columns:
            product_stats[f] = 0.0

    X = product_stats[feats].astype(float)
    y = le.transform(product_stats["risk_label"])

    # Stratified split (jika cukup data per kelas)
    unique_classes = np.unique(y)
    if len(unique_classes) < 2:
        # Semua label sama — tidak bisa stratify, train pada seluruh data
        X_tr, X_te, y_tr, y_te = X, X, y, y
    else:
        min_class_count = min(np.bincount(y)[c] for c in unique_classes)
        if min_class_count < 2:
            X_tr, X_te, y_tr, y_te = X, X, y, y
        else:
            X_tr, X_te, y_tr, y_te = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y,
            )

    model = CatBoostClassifier(
        iterations=300,
        depth=6,
        learning_rate=0.1,
        loss_function="MultiClass",
        classes_count=len(le.classes_),
        random_seed=42,
        verbose=0,
    )
    model.fit(X_tr, y_tr)
    pred = model.predict(X_te)
    if hasattr(pred, "ndim") and pred.ndim > 1:
        pred = pred.ravel()
    acc = float(accuracy_score(y_te, pred.astype(int)))

    joblib.dump(model, config.MODEL_FILES["classify"])
    joblib.dump(le, config.MODEL_FILES["label_encoder"])
    joblib.dump(feats, config.MODEL_FILES["feat_classify"])
    load_models.clear()
    get_encoders.clear()

    db.insert_training_log(
        umkm_id=umkm_id, model_type="klasifikasi", model_name="CatBoost Classifier",
        training_data_rows=len(product_stats), mae_score=None, rmse_score=None,
        accuracy_score=round(acc, 4), retrain_schedule=schedule,
        notes="CatBoost Classifier — risiko produk dari margin & tren penjualan.",
    )
    return {"rows": len(product_stats), "accuracy": acc}
