"""Skrip untuk memvalidasi pemuatan variabel lingkungan, import library ML, dan status koneksi database.
"""
import sys
from pathlib import Path

# Tambahkan root ke path
BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))

def test_imports():
    print("=== Memeriksa Dependensi Library ===")
    libraries = ["streamlit", "psycopg2", "pandas", "numpy", "sklearn", "xgboost", "catboost", "joblib"]
    for lib in libraries:
        try:
            __import__(lib)
            print(f"  [OK] {lib} berhasil dimuat.")
        except ImportError as e:
            print(f"  [ERROR] Gagal memuat {lib}: {e}")
            return False
    return True

def test_db():
    print("=== Memeriksa Koneksi Database ===")
    try:
        from lib import db
        if db.ping():
            print("  [OK] Koneksi ke Supabase berhasil.")
            # Cek isi data
            umkm_list = db.get_umkm_list()
            print(f"  [OK] Berhasil membaca tabel umkm. Ditemukan {len(umkm_list)} UMKM.")
            for row in umkm_list.itertuples():
                print(f"    - ID {row.umkm_id}: {row.business_name} ({row.city})")
            return True
        else:
            print("  [ERROR] Database ping gagal.")
            return False
    except Exception as e:
        print(f"  [ERROR] Exception saat koneksi database: {e}")
        return False

def test_ml():
    print("=== Memeriksa Model Machine Learning ===")
    try:
        from lib import ml
        print(f"  Apakah model siap (sudah dilatih)? {ml.models_ready()}")
        print("  Mencoba fallback rule-based risk classification...")
        import pandas as pd
        dummy_df = pd.DataFrame([{
            "margin_persen": 8.0,
            "trend_7d": -0.25,
            "category_enc": 0.0,
            "avg_daily_qty": 2.0,
            "revenue_share": 10.0,
            "avg_unit_price": 20000.0,
            "total_revenue_30d": 600000.0,
            "days_since_last_sale": 2.0
        }])
        risk = ml.predict_product_risk(dummy_df)
        print(f"  [OK] Prediksi risiko fallback berhasil: {risk[0]}")
        return True
    except Exception as e:
        print(f"  [ERROR] Exception saat memeriksa ML: {e}")
        return False

if __name__ == "__main__":
    success = test_imports() and test_db() and test_ml()
    if success:
        print("\n[SUCCESS] Semua pengetesan awal berhasil! Aplikasi siap dijalankan.")
        sys.exit(0)
    else:
        print("\n[FAILED] Terdapat kesalahan pada konfigurasi lingkungan atau database.")
        sys.exit(1)
