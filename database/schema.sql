-- =========================================================================
-- UMKM Guardian AI — Database Schema (PostgreSQL / Supabase)
-- =========================================================================
-- Jalankan skrip ini di Supabase SQL Editor untuk membuat seluruh tabel.
-- =========================================================================

-- 1. Master UMKM ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS umkm (
    umkm_id        SERIAL PRIMARY KEY,
    business_name  VARCHAR(200) NOT NULL,
    owner_name     VARCHAR(100) NOT NULL,
    business_type  VARCHAR(50),
    city           VARCHAR(100),
    monthly_target NUMERIC(15,2) DEFAULT 0,
    created_at     TIMESTAMP DEFAULT NOW()
);

-- 2. Master Produk ───────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS products (
    product_id    SERIAL PRIMARY KEY,
    product_name  VARCHAR(200) NOT NULL,
    category      VARCHAR(100),
    unit          VARCHAR(30)  DEFAULT 'pcs',
    base_cost     NUMERIC(12,2) DEFAULT 0,
    selling_price NUMERIC(12,2) DEFAULT 0,
    created_at    TIMESTAMP DEFAULT NOW()
);

-- 3. Log Penjualan ───────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS sales_log (
    sale_id       SERIAL PRIMARY KEY,
    umkm_id       INT REFERENCES umkm(umkm_id),
    product_id    INT REFERENCES products(product_id),
    sale_date     DATE NOT NULL,
    quantity_sold INT  NOT NULL,
    unit_price    NUMERIC(12,2) NOT NULL,
    total_revenue NUMERIC(15,2) GENERATED ALWAYS AS (quantity_sold * unit_price) STORED,
    channel       VARCHAR(50) DEFAULT 'offline',
    notes         TEXT,
    created_at    TIMESTAMP DEFAULT NOW()
);

-- 4. Log Pengeluaran ─────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS expense_log (
    expense_id   SERIAL PRIMARY KEY,
    umkm_id      INT REFERENCES umkm(umkm_id),
    expense_date DATE NOT NULL,
    expense_type VARCHAR(50)  NOT NULL,
    amount       NUMERIC(15,2) NOT NULL,
    category     VARCHAR(100),
    description  TEXT,
    created_at   TIMESTAMP DEFAULT NOW()
);

-- 5. Master Bahan Baku ───────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS raw_materials (
    material_id   SERIAL PRIMARY KEY,
    material_name VARCHAR(200) NOT NULL,
    unit          VARCHAR(30)  DEFAULT 'kg',
    current_stock NUMERIC(12,2) DEFAULT 0,
    min_stock     NUMERIC(12,2) DEFAULT 0,
    unit_cost     NUMERIC(12,2) DEFAULT 0,
    last_restock  DATE,
    created_at    TIMESTAMP DEFAULT NOW()
);

-- 6. Log Pembelian Bahan Baku ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS material_purchase_log (
    purchase_id   SERIAL PRIMARY KEY,
    umkm_id       INT REFERENCES umkm(umkm_id),
    material_id   INT REFERENCES raw_materials(material_id),
    purchase_date DATE NOT NULL,
    quantity      NUMERIC(12,2) NOT NULL,
    unit_cost     NUMERIC(12,2) NOT NULL,
    total_cost    NUMERIC(15,2) GENERATED ALWAYS AS (quantity * unit_cost) STORED,
    supplier      VARCHAR(200),
    notes         TEXT,
    created_at    TIMESTAMP DEFAULT NOW()
);

-- 7. Business Alerts (Early Warning) ─────────────────────────────────────
CREATE TABLE IF NOT EXISTS business_alerts (
    alert_id    SERIAL PRIMARY KEY,
    umkm_id     INT REFERENCES umkm(umkm_id),
    alert_date  DATE NOT NULL,
    alert_type  VARCHAR(50) NOT NULL,
    severity    VARCHAR(20) NOT NULL,
    message     TEXT,
    is_resolved BOOLEAN DEFAULT FALSE,
    created_at  TIMESTAMP DEFAULT NOW()
);

-- 8. ML Training Log ─────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS umkm_ml_training_log (
    training_id        SERIAL PRIMARY KEY,
    umkm_id            INT REFERENCES umkm(umkm_id),
    model_type         VARCHAR(50)  NOT NULL,
    model_name         VARCHAR(100) NOT NULL,
    trained_at         TIMESTAMP DEFAULT NOW(),
    training_data_rows INT,
    mae_score          FLOAT,
    rmse_score         FLOAT,
    accuracy_score     FLOAT,
    is_active          BOOLEAN DEFAULT TRUE,
    retrain_schedule   VARCHAR(20),
    notes              TEXT
);


-- =========================================================================
-- SEED DATA (Opsional — untuk demo awal)
-- =========================================================================

-- UMKM contoh
INSERT INTO umkm (business_name, owner_name, business_type, city, monthly_target)
VALUES
    ('Warung Makan Bu Sari', 'Sari Wulandari', 'kuliner', 'Bandung', 15000000),
    ('Kue Nusantara', 'Budi Santoso', 'kuliner', 'Jakarta', 25000000),
    ('Batik Cirebon Indah', 'Dewi Rahayu', 'fashion', 'Cirebon', 20000000)
ON CONFLICT DO NOTHING;

-- Produk contoh
INSERT INTO products (product_name, category, unit, base_cost, selling_price)
VALUES
    ('Nasi Goreng Spesial', 'makanan', 'porsi', 12000, 25000),
    ('Mie Ayam Bakso', 'makanan', 'porsi', 10000, 20000),
    ('Es Teh Manis', 'minuman', 'gelas', 2000, 5000),
    ('Es Jeruk Segar', 'minuman', 'gelas', 3000, 7000),
    ('Ayam Geprek', 'makanan', 'porsi', 14000, 22000),
    ('Kopi Susu', 'minuman', 'gelas', 5000, 12000),
    ('Soto Ayam', 'makanan', 'porsi', 11000, 20000),
    ('Paket Nasi Ayam', 'makanan', 'porsi', 15000, 28000),
    ('Jus Alpukat', 'minuman', 'gelas', 6000, 15000),
    ('Gorengan Campur', 'snack', 'porsi', 3000, 8000)
ON CONFLICT DO NOTHING;

-- Bahan baku contoh
INSERT INTO raw_materials (material_name, unit, current_stock, min_stock, unit_cost, last_restock)
VALUES
    ('Beras', 'kg', 50, 10, 12000, CURRENT_DATE),
    ('Minyak Goreng', 'liter', 20, 5, 18000, CURRENT_DATE),
    ('Ayam Potong', 'kg', 15, 5, 35000, CURRENT_DATE),
    ('Telur', 'kg', 10, 3, 28000, CURRENT_DATE),
    ('Gula Pasir', 'kg', 8, 2, 15000, CURRENT_DATE),
    ('Tepung Terigu', 'kg', 12, 3, 11000, CURRENT_DATE),
    ('Kopi Bubuk', 'kg', 5, 1, 85000, CURRENT_DATE),
    ('Mie Kering', 'bungkus', 100, 20, 3500, CURRENT_DATE),
    ('Susu Kental Manis', 'kaleng', 24, 6, 9000, CURRENT_DATE),
    ('Jeruk', 'kg', 8, 2, 20000, CURRENT_DATE)
ON CONFLICT DO NOTHING;
