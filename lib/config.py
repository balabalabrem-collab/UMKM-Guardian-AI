"""Konfigurasi global aplikasi UMKM Guardian AI.

Kredensial database dibaca dari file .env (lihat .env.example).
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# Root project = satu folder di atas lib/
BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"

# Muat variabel dari .env (tidak meng-override env var sistem yang sudah ada)
load_dotenv(BASE_DIR / ".env")


def db_config() -> dict:
    """Mengembalikan parameter koneksi PostgreSQL/Supabase dari environment."""
    return {
        "host": os.getenv("DB_HOST"),
        "port": os.getenv("DB_PORT", "6543"),
        "dbname": os.getenv("DB_NAME", "postgres"),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "sslmode": os.getenv("DB_SSLMODE", "require"),
    }


# Path file model (hasil training)
MODEL_FILES = {
    "forecast": MODELS_DIR / "model_forecasting.pkl",
    "classify": MODELS_DIR / "model_klasifikasi.pkl",
    "label_encoder": MODELS_DIR / "label_encoder_risiko.pkl",
    "feat_forecast": MODELS_DIR / "fitur_forecasting.pkl",
    "feat_classify": MODELS_DIR / "fitur_klasifikasi.pkl",
}

# Urutan risiko produk (paling kritis -> paling aman) untuk sorting & pewarnaan
RISK_ORDER = ["kritis", "waspada", "sehat"]

RISK_LABEL_ID = {
    "kritis": "Kritis",
    "waspada": "Waspada",
    "sehat": "Sehat",
    "unknown": "Belum Diketahui",
}

RISK_COLOR = {
    "kritis": "#E26D5C",     # Soft Coral Red
    "waspada": "#C97B63",    # Terracotta
    "sehat": "#7BAE7F",      # Sage Green
    "unknown": "#6D8B74",    # Muted Olive
}

# Kategori pengeluaran
EXPENSE_CATEGORIES = [
    "bahan_baku", "operasional", "gaji", "sewa", "marketing", "lainnya",
]

# Channel penjualan
SALES_CHANNELS = ["offline", "online", "marketplace"]

# Kategori produk default
PRODUCT_CATEGORIES = [
    "makanan", "minuman", "snack", "kerajinan", "fashion", "lainnya",
]

APP_TITLE = "UMKM Guardian AI"
APP_ICON = "🛡️"
