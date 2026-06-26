"""Custom CSS untuk tampilan premium UMKM Guardian AI.

Menyuntikkan stylesheet global: Google Fonts (Plus Jakarta Sans, Inter, Manrope),
Material Symbols, elegant warm light cards, badges, buttons, inputs, dan sidebar menu custom.
"""
import streamlit as st


def inject_global_css() -> None:
    """Inject CSS global ke halaman Streamlit aktif."""
    st.markdown(
        """
    <style>
    /* ── Google Fonts & Icons ─────────────────────────────────────── */
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&family=Inter:wght@400;500;600;700&family=Manrope:wght@400;500;600;700&family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&display=swap');

    /* Terapkan font secara global */
    html, body, [class*="css"], .stApp {
        font-family: 'Inter', 'Manrope', sans-serif;
        background-color: #F8F6F2 !important;
        color: #3D3D3D !important;
    }

    h1, h2, h3, h4, h5, h6 {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 700 !important;
        color: #3D3D3D !important;
    }

    /* Tampilan Gambar */
    [data-testid="stImage"] img {
        max-height: 280px;
        object-fit: cover;
        border-radius: 16px;
    }

    /* ── Penyesuaian Ruang Kosong (Spacing) ───────────────────────── */
    .block-container {
        padding-top: 2rem !important;
        padding-bottom: 3rem !important;
        max-width: 76rem;
    }

    /* ── Custom Sidebar ────────────────────────────────────────────── */
    [data-testid="stSidebar"] {
        background-color: #F0ECE3 !important;
        border-right: 1px solid rgba(109, 139, 116, 0.15) !important;
    }
    
    [data-testid="stSidebarNavLink"] {
        border-radius: 12px !important;
        margin: 4px 10px !important;
        padding: 10px 14px !important;
        color: #3D3D3D !important;
        font-weight: 500 !important;
        transition: all 0.2s ease-in-out;
    }
    
    [data-testid="stSidebarNavLink"]:hover {
        background-color: rgba(123, 174, 127, 0.1) !important;
        color: #6D8B74 !important;
    }
    
    [data-testid="stSidebarNavLink"][aria-current="page"] {
        background-color: rgba(123, 174, 127, 0.2) !important;
        color: #6D8B74 !important;
        font-weight: 700 !important;
        box-shadow: inset 3px 0 0 #7BAE7F;
    }

    /* ── KPI Card (Modern Warm Soft Card) ─────────────────────────── */
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid rgba(123, 174, 127, 0.15);
        border-radius: 20px;
        padding: 1.5rem 1rem;
        text-align: center;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
        height: 165px !important;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        overflow: hidden;
        box-shadow: 0 4px 16px rgba(61, 61, 61, 0.03);
    }
    
    .kpi-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 10px 24px rgba(123, 174, 127, 0.08);
        border-color: rgba(123, 174, 127, 0.3);
    }
    
    .kpi-icon {
        font-size: 2.2rem;
        margin-bottom: 0.4rem;
        line-height: 1;
    }
    
    .kpi-value {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.5rem;
        font-weight: 700;
        color: #3D3D3D;
        white-space: nowrap;
        line-height: 1.2;
    }
    
    .kpi-value.danger {
        color: #E26D5C !important;
    }
    
    .kpi-value.warning {
        color: #C97B63 !important;
    }
    
    .kpi-label {
        font-family: 'Inter', sans-serif;
        font-size: 0.82rem;
        font-weight: 600;
        color: #6D8B74;
        text-transform: uppercase;
        letter-spacing: 0.03em;
        margin-top: 0.2rem;
    }
    
    .kpi-delta {
        font-size: 0.76rem;
        color: #8C887F;
        margin-top: 0.2rem;
        font-weight: 500;
    }

    /* ── Badge Risiko Modern ──────────────────────────────────────── */
    .badge-urgent {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        padding: 0.25rem 0.75rem;
        border-radius: 12px;
        font-size: 0.76rem;
        font-weight: 600;
        font-family: 'Plus Jakarta Sans', sans-serif;
        white-space: nowrap;
    }
    
    .badge-kritis {
        background: rgba(226, 109, 92, 0.08);
        color: #E26D5C;
        border: 1px solid rgba(226, 109, 92, 0.2);
    }
    
    .badge-waspada {
        background: rgba(201, 123, 99, 0.08);
        color: #C97B63;
        border: 1px solid rgba(201, 123, 99, 0.2);
    }
    
    .badge-sehat {
        background: rgba(123, 174, 127, 0.08);
        color: #7BAE7F;
        border: 1px solid rgba(123, 174, 127, 0.2);
    }

    /* ── Warning/Notification Card ────────────────────────────────── */
    .notif-card {
        background: #FFFFFF;
        border: 1px solid rgba(233, 223, 200, 0.35);
        border-left: 5px solid;
        border-radius: 16px;
        padding: 1.1rem 1.3rem;
        margin-bottom: 0.75rem;
        box-shadow: 0 4px 12px rgba(61, 61, 61, 0.02);
        transition: all 0.2s ease-in-out;
    }
    
    .notif-card:hover {
        background: #FAF9F6;
        transform: translateX(4px);
        box-shadow: 0 6px 16px rgba(61, 61, 61, 0.03);
    }
    
    .notif-kritis { border-left-color: #E26D5C; }
    .notif-waspada { border-left-color: #C97B63; }
    .notif-sehat { border-left-color: #7BAE7F; }

    /* ── Progress Bar ────────────────────────────────────────────── */
    .stock-progress {
        height: 8px;
        border-radius: 99px;
        background: #EAE5DB;
        overflow: hidden;
        margin-top: 0.3rem;
    }
    
    .stock-progress-fill {
        height: 100%;
        border-radius: 99px;
        transition: width 0.6s cubic-bezier(0.4, 0, 0.2, 1);
    }

    /* ── Section Header ───────────────────────────────────────────── */
    .section-header {
        display: flex;
        align-items: center;
        gap: 0.6rem;
        margin: 1.5rem 0 0.8rem;
    }
    
    .section-header-text {
        margin: 0;
        font-weight: 700;
        font-size: 1.25rem;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        color: #3D3D3D;
    }

    /* ── Divider ─────────────────────────────────────────────────── */
    .gradient-divider {
        height: 1px;
        border: none;
        margin: 1.75rem 0;
        background: linear-gradient(90deg,
            transparent, rgba(233, 223, 200, 0.6) 20%,
            rgba(233, 223, 200, 0.6) 80%, transparent);
    }

    /* ── Sidebar Branding & Profile Card ────────────────────────── */
    .sidebar-brand {
        text-align: center;
        padding: 1.2rem 0 0.5rem;
    }
    
    .sidebar-brand-icon {
        font-size: 2.8rem;
        margin-bottom: 0.2rem;
    }
    
    .sidebar-brand-title {
        margin: 0;
        font-weight: 800;
        font-size: 1.35rem;
        color: #3D3D3D !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
    }
    
    .sidebar-brand-sub {
        color: #6D8B74;
        font-size: 0.76rem;
        margin-top: 0.2rem;
        font-weight: 500;
    }
    
    .sidebar-profile-card {
        background: #FFFFFF;
        border: 1px solid rgba(123, 174, 127, 0.15);
        border-radius: 16px;
        padding: 0.9rem 1rem;
        margin-top: 0.75rem;
        box-shadow: 0 4px 10px rgba(61, 61, 61, 0.02);
    }

    /* ── Status Dot ───────────────────────────────────────────────── */
    .status-dot {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        margin-right: 8px;
    }
    
    .status-dot.online {
        background: #7BAE7F;
        box-shadow: 0 0 6px rgba(123, 174, 127, 0.6);
    }
    
    .status-dot.offline {
        background: #E26D5C;
        box-shadow: 0 0 6px rgba(226, 109, 92, 0.6);
    }

    /* ── Elegant Forms & Buttons ──────────────────────────────────── */
    div.stButton > button {
        border-radius: 12px !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 600 !important;
        padding: 0.5rem 1.25rem !important;
        transition: all 0.2s ease-in-out !important;
    }
    
    div.stButton > button[kind="primary"] {
        background-color: #7BAE7F !important;
        color: #FFFFFF !important;
        border: 1px solid #7BAE7F !important;
        box-shadow: 0 4px 12px rgba(123, 174, 127, 0.2) !important;
    }
    
    div.stButton > button[kind="primary"]:hover {
        background-color: #6D9D72 !important;
        border-color: #6D9D72 !important;
        transform: translateY(-1px);
        box-shadow: 0 6px 16px rgba(123, 174, 127, 0.3) !important;
    }
    
    div.stButton > button[kind="secondary"] {
        background-color: #FFFFFF !important;
        color: #3D3D3D !important;
        border: 1px solid #E9DFC8 !important;
    }
    
    div.stButton > button[kind="secondary"]:hover {
        background-color: #FBFBF9 !important;
        border-color: #C97B63 !important;
        color: #C97B63 !important;
    }

    .stTextInput input, .stNumberInput input, .stSelectbox select, .stTextArea textarea, .stDateInput input {
        border-radius: 12px !important;
        border: 1px solid #E9DFC8 !important;
        padding: 0.6rem 0.9rem !important;
        background-color: #FFFFFF !important;
        color: #3D3D3D !important;
        font-size: 0.92rem !important;
        transition: all 0.2s ease !important;
    }
    
    .stTextInput input:focus, .stNumberInput input:focus, .stSelectbox select:focus, .stTextArea textarea:focus, .stDateInput input:focus {
        border-color: #7BAE7F !important;
        box-shadow: 0 0 0 2px rgba(123, 174, 127, 0.2) !important;
    }

    /* ── Modern Table Styling ─────────────────────────────────────── */
    div[data-testid="stTable"] table, div.stDataFrame {
        border-collapse: separate !important;
        border-spacing: 0 !important;
        border: 1px solid rgba(233, 223, 200, 0.4) !important;
        border-radius: 16px !important;
        overflow: hidden !important;
        box-shadow: 0 4px 12px rgba(61, 61, 61, 0.01) !important;
    }
    
    div[data-testid="stTable"] th {
        background-color: #F0ECE3 !important;
        color: #3D3D3D !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 600 !important;
        padding: 0.8rem 1rem !important;
        border-bottom: 1px solid rgba(233, 223, 200, 0.4) !important;
    }
    
    div[data-testid="stTable"] td {
        padding: 0.8rem 1rem !important;
        border-bottom: 1px solid rgba(233, 223, 200, 0.2) !important;
    }
    
    div[data-testid="stTable"] tr:nth-child(even) {
        background-color: #FBFBF9 !important;
    }
    
    div[data-testid="stTable"] tr:hover {
        background-color: rgba(123, 174, 127, 0.05) !important;
    }

    /* ── Page Header layout helper ────────────────────────────────── */
    .page-header-container {
        margin-bottom: 2rem;
        padding-bottom: 1rem;
        border-bottom: 1px solid rgba(233, 223, 200, 0.4);
    }
    
    .page-title {
        margin: 0;
        font-size: 2.1rem;
        font-weight: 800;
        color: #3D3D3D;
        line-height: 1.15;
    }
    
    .page-subtitle {
        color: #6D8B74;
        font-size: 0.95rem;
        margin-top: 0.3rem;
        margin-bottom: 0;
        font-weight: 500;
    }

    /* Card khusus model/informasi di view */
    .warm-card {
        background: #FFFFFF;
        border: 1px solid rgba(123, 174, 127, 0.15);
        border-radius: 18px;
        padding: 1.25rem;
        box-shadow: 0 4px 15px rgba(61, 61, 61, 0.02);
    }
    </style>
    """,
        unsafe_allow_html=True,
    )
