"""UMKM Guardian AI — Aplikasi Streamlit multi-page (Reloaded).

Menjalankan: streamlit run app.py

Halaman:
- Dashboard UMKM      : ringkasan penjualan, margin, cash flow, produk berisiko.
- Input Penjualan      : catat transaksi penjualan harian.
- Input Pengeluaran    : catat biaya operasional & pembelian bahan baku.
- AI Pricing Assistant : rekomendasi harga jual optimal berbasis AI.
- Market Insight       : analisis tren penjualan, top produk, channel.
- Early Warning        : peringatan dini cash flow, stok, penjualan, margin.
- Retraining Model     : latih ulang model AI dari data terbaru.
"""
import streamlit as st

from lib import config, db
from lib.styles import inject_global_css
from views import (
    dashboard,
    input_penjualan,
    input_pengeluaran,
    pricing_assistant,
    market_insight,
    early_warning,
    retraining,
)

st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon=config.APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inject CSS global (font Inter, glassmorphism cards, badges, dll.)
inject_global_css()


def _sidebar_umkm_selector() -> None:
    """Pemilih UMKM aktif (dipakai semua halaman lewat session_state)."""
    with st.sidebar:
        # ── Branding ─────────────────────────────────────────────
        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="sidebar-brand-icon">🛡️</div>
                <div class="sidebar-brand-title">UMKM Guardian AI</div>
                <div class="sidebar-brand-sub">Sistem Pendukung Keputusan UMKM</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()

        # ── Pemilih UMKM ────────────────────────────────────────
        try:
            umkm_list = db.get_umkm_list()
        except Exception as exc:  # noqa: BLE001
            st.error(f"Gagal memuat data UMKM: {exc}")
            st.stop()

        if umkm_list.empty:
            st.warning("Belum ada UMKM pada database. Jalankan schema.sql terlebih dahulu.")
            st.stop()

        options = umkm_list["umkm_id"].tolist()
        labels = {
            r.umkm_id: f"{r.business_name} · {r.city}"
            for r in umkm_list.itertuples()
        }
        default_idx = options.index(st.session_state["umkm_id"]) if \
            st.session_state.get("umkm_id") in options else 0

        selected = st.selectbox(
            "Pilih UMKM",
            options=options,
            index=default_idx,
            format_func=lambda uid: labels.get(uid, str(uid)),
        )
        st.session_state["umkm_id"] = selected

        umkm = db.get_umkm(selected)
        if umkm is not None:
            target_fmt = f"Rp{float(umkm['monthly_target']):,.0f}".replace(",", ".")
            st.markdown(
                f"""
                <div class="sidebar-profile-card">
                    <div style="display: flex; color: #3D3D3D; font-size: 0.88rem; line-height: 1.5;">
                        <span style="font-weight: 600; width: 100px;">Jenis Usaha</span>
                        <span>: {umkm['business_type']}</span>
                    </div>
                    <div style="display: flex; color: #3D3D3D; font-size: 0.88rem; line-height: 1.5; margin-top: 0.25rem;">
                        <span style="font-weight: 600; width: 100px;">Pemilik</span>
                        <span>: {umkm['owner_name']}</span>
                    </div>
                    <div style="display: flex; color: #3D3D3D; font-size: 0.88rem; line-height: 1.5; margin-top: 0.25rem;">
                        <span style="font-weight: 600; width: 100px;">Target/bln</span>
                        <span>: <span style="font-weight: 700; color: #7BAE7F;">{target_fmt}</span></span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.divider()

        # ── Status koneksi DB ────────────────────────────────────
        if db.ping():
            st.markdown(
                '<span class="status-dot online"></span> Database terhubung',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<span class="status-dot offline"></span> Database terputus '
                "— periksa file .env",
                unsafe_allow_html=True,
            )
            st.stop()


def main() -> None:
    _sidebar_umkm_selector()

    pages = [
        st.Page(dashboard.render, title="Dashboard", icon=":material/dashboard:",
                url_path="dashboard", default=True),
        st.Page(input_penjualan.render, title="Input Penjualan", icon=":material/point_of_sale:",
                url_path="input-penjualan"),
        st.Page(input_pengeluaran.render, title="Pengeluaran & Bahan", icon=":material/account_balance_wallet:",
                url_path="input-pengeluaran"),
        st.Page(pricing_assistant.render, title="AI Pricing", icon=":material/price_change:",
                url_path="ai-pricing"),
        st.Page(market_insight.render, title="Market Insight", icon=":material/insights:",
                url_path="market-insight"),
        st.Page(early_warning.render, title="Early Warning", icon=":material/warning:",
                url_path="early-warning"),
        st.Page(retraining.render, title="Retraining Model", icon=":material/model_training:",
                url_path="retraining"),
    ]
    nav = st.navigation(pages, position="sidebar")

    with st.sidebar:
        st.caption("UMKM Guardian AI · Sistem Pendukung Keputusan")

    nav.run()


if __name__ == "__main__":
    main()
