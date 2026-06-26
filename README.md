# UMKM Guardian AI

Sistem Pendukung Keputusan berbasis AI untuk UMKM (Usaha Mikro Kecil Menengah).

## Fitur Utama

| Halaman | Deskripsi |
|---|---|
| **Dashboard UMKM** | Ringkasan penjualan, margin, cash flow, produk berisiko |
| **Input Penjualan** | Catat transaksi penjualan harian |
| **Input Pengeluaran & Bahan Baku** | Catat biaya operasional & pembelian bahan baku |
| **AI Pricing Assistant** | Rekomendasi harga jual optimal berbasis AI |
| **Market Insight** | Analisis tren penjualan, top produk, perbandingan channel |
| **Early Warning** | Peringatan dini cash flow, stok bahan, penurunan penjualan |
| **Retraining Model** | Latih ulang model AI dari data terbaru |

## Model Machine Learning

- **Forecasting**: XGBoost Regressor — prediksi volume penjualan
- **Klasifikasi**: CatBoost Classifier — klasifikasi risiko produk (sehat/waspada/kritis)

## Tech Stack

- **Frontend**: Streamlit (dark theme, glassmorphism UI)
- **Database**: PostgreSQL (Supabase)
- **ML**: XGBoost, CatBoost, scikit-learn
- **Charting**: Plotly

## Cara Menjalankan

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Salin dan isi .env
cp .env.example .env

# 3. Jalankan skema database di Supabase SQL Editor
# (lihat database/schema.sql)

# 4. Jalankan aplikasi
streamlit run app.py
```
