"""Skrip untuk menjalankan database schema dan men-seed data transaksi harian.

Data transaksi diperlukan agar model XGBoost & CatBoost dapat dilatih (min 50 baris data).
"""
import os
import sys
from datetime import date, timedelta
import random
from pathlib import Path
import psycopg2
from dotenv import load_dotenv

# Tambahkan direktori root ke path agar bisa import dari lib
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

load_dotenv(BASE_DIR / ".env")

def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT", "6543"),
        dbname=os.getenv("DB_NAME", "postgres"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        sslmode=os.getenv("DB_SSLMODE", "require")
    )

def run_schema():
    print("Membaca file schema.sql...")
    schema_path = BASE_DIR / "database" / "schema.sql"
    with open(schema_path, "r", encoding="utf-8") as f:
        sql = f.read()

    print("Menghubungkan ke database...")
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Jalankan schema SQL (pembuatan tabel & seed awal)
            print("Mengeksekusi skema database...")
            cur.execute(sql)
            conn.commit()
            print("Skema database berhasil diterapkan!")
            
            # Cek jumlah data penjualan
            cur.execute("SELECT COUNT(*) FROM sales_log;")
            sales_count = cur.fetchone()[0]
            
            if sales_count < 50:
                print(f"Data penjualan saat ini: {sales_count}. Men-seed transaksi historis...")
                seed_historical_data(cur, conn)
            else:
                print(f"Data penjualan sudah cukup ({sales_count} baris). Tidak perlu seeding tambahan.")
                
    except Exception as e:
        conn.rollback()
        print(f"Terjadi kesalahan saat menerapkan skema: {e}")
        sys.exit(1)
    finally:
        conn.close()

def seed_historical_data(cur, conn):
    # Ambil list UMKM
    cur.execute("SELECT umkm_id, business_type FROM umkm;")
    umkms = cur.fetchall()
    
    # Ambil list produk
    cur.execute("SELECT product_id, base_cost, selling_price FROM products;")
    products = cur.fetchall()
    
    # Ambil list bahan baku
    cur.execute("SELECT material_id, unit_cost FROM raw_materials;")
    materials = cur.fetchall()
    
    if not umkms or not products or not materials:
        print("Gagal mengambil data master UMKM, Produk, atau Bahan Baku. Batalkan seeding transaksi.")
        return

    today = date.today()
    channels = ["offline", "online", "marketplace"]
    expense_types = ["operasional", "gaji", "sewa", "marketing", "lainnya"]
    
    # Buat transaksi dari 45 hari yang lalu sampai kemarin
    print("Menyusun log transaksi penjualan dan pengeluaran...")
    total_sales = 0
    total_expenses = 0
    total_purchases = 0
    
    for day_offset in range(45, 0, -1):
        target_date = today - timedelta(days=day_offset)
        
        for umkm_id, b_type in umkms:
            # 1. Seed Penjualan Harian
            # Tiap UMKM melakukan 2-5 penjualan barang per hari
            num_sales = random.randint(2, 5)
            for _ in range(num_sales):
                prod = random.choice(products)
                prod_id, base_cost, selling_price = prod
                
                # Biar bervariasi
                qty = random.randint(1, 10)
                # variasi harga sedikit dari standard selling_price
                price_multiplier = random.choice([0.95, 1.0, 1.0, 1.05])
                unit_price = round(float(selling_price) * price_multiplier, -2)
                channel = random.choice(channels)
                
                cur.execute(
                    """
                    INSERT INTO sales_log (umkm_id, product_id, sale_date, quantity_sold, unit_price, channel)
                    VALUES (%s, %s, %s, %s, %s, %s);
                    """,
                    (umkm_id, prod_id, target_date, qty, unit_price, channel)
                )
                total_sales += 1
            
            # 2. Seed Pengeluaran Operasional Harian (sekali-sekali)
            if random.random() < 0.15: # 15% kesempatan pengeluaran per hari
                exp_type = random.choice(expense_types)
                amount = round(random.uniform(50000, 500000), -3)
                cur.execute(
                    """
                    INSERT INTO expense_log (umkm_id, expense_date, expense_type, amount, category)
                    VALUES (%s, %s, %s, %s, %s);
                    """,
                    (umkm_id, target_date, exp_type, amount, exp_type)
                )
                total_expenses += 1
                
            # 3. Seed Pembelian Bahan Baku (setiap minggu sekali)
            if random.random() < 0.1: # 10% kesempatan restock bahan baku
                mat = random.choice(materials)
                mat_id, unit_cost = mat
                qty = random.randint(5, 20)
                cur.execute(
                    """
                    INSERT INTO material_purchase_log (umkm_id, material_id, purchase_date, quantity, unit_cost, supplier)
                    VALUES (%s, %s, %s, %s, %s, %s);
                    """,
                    (umkm_id, mat_id, target_date, qty, float(unit_cost), "Supplier Utama")
                )
                
                # Juga catat pembelian ini sebagai pengeluaran bertipe bahan_baku
                total_cost = qty * float(unit_cost)
                cur.execute(
                    """
                    INSERT INTO expense_log (umkm_id, expense_date, expense_type, amount, category, description)
                    VALUES (%s, %s, 'bahan_baku', %s, 'bahan_baku', %s);
                    """,
                    (umkm_id, target_date, total_cost, f"Beli bahan baku ID {mat_id}")
                )
                
                total_purchases += 1
                total_expenses += 1
                
    conn.commit()
    print(f"Berhasil men-seed:")
    print(f"  - {total_sales} log penjualan")
    print(f"  - {total_expenses} log pengeluaran")
    print(f"  - {total_purchases} log pembelian bahan baku")

if __name__ == "__main__":
    run_schema()
