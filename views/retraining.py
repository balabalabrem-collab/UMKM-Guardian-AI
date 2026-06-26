"""Halaman Retraining Model — latih ulang model Forecasting & Klasifikasi.

Model yang digunakan:
- Forecasting:  XGBoost Regressor  — prediksi volume penjualan
- Klasifikasi:  CatBoost Classifier — klasifikasi risiko produk

Menyimpan metrik (MAE/RMSE/Accuracy) ke tabel ml_training_log, menampilkan
riwayat performa, dan informasi model aktif. Mendukung jadwal retraining.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from lib import config, db, icons, ml, ui

SCHEDULE_OPTIONS = {
    "manual": "Manual",
    "mingguan": "Mingguan",
    "bulanan": "Bulanan",
}
SCHEDULE_DELTA = {"mingguan": timedelta(days=7), "bulanan": timedelta(days=30)}


def _due_banner(log: pd.DataFrame) -> None:
    """Menampilkan status apakah retraining sudah jatuh tempo."""
    if log.empty:
        st.info("Model belum pernah dilatih ulang. Gunakan tombol di bawah untuk melatih model pertama kali.")
        return
    for model_type in ["forecasting", "klasifikasi"]:
        active = log[(log["model_type"] == model_type) & (log["is_active"])]
        if active.empty:
            continue
        row = active.iloc[0]
        sched = row["retrain_schedule"]
        trained_at = pd.to_datetime(row["trained_at"])
        if sched in SCHEDULE_DELTA:
            due = trained_at + SCHEDULE_DELTA[sched]
            if datetime.now() >= due:
                st.warning(
                    f"{icons.icon_alert_triangle(16)} Retraining **{model_type}** ({SCHEDULE_OPTIONS[sched]}) "
                    f"jatuh tempo hari ini ({due:%d %b %Y})."
                )
            else:
                st.success(
                    f"{icons.icon_check_circle(16)} Model **{model_type}** terkini. Jadwal berikutnya: {due:%d %b %Y}."
                )


def _clean_html(html: str) -> str:
    return " ".join([line.strip() for line in html.splitlines()])


def _model_info_card(model_type: str, model_name: str, log: pd.DataFrame) -> None:
    """Menampilkan kartu informasi model aktif dengan desain premium dan aksen warna khusus."""
    active = log[(log["model_type"] == model_type) & (log["is_active"])]

    # Tetapkan warna aksen berdasarkan tipe model
    accent_color = "#6D8B74" if model_type == "forecasting" else "#7BAE7F"
    accent_bg = "rgba(109, 139, 116, 0.08)" if model_type == "forecasting" else "rgba(123, 174, 127, 0.08)"
    accent_border = "rgba(109, 139, 116, 0.2)" if model_type == "forecasting" else "rgba(123, 174, 127, 0.2)"
    card_border = "rgba(109, 139, 116, 0.25)" if model_type == "forecasting" else "rgba(123, 174, 127, 0.25)"

    if active.empty:
        html = f"""
        <div class="warm-card" style="margin-bottom: 0.8rem; border-color: rgba(140, 136, 127, 0.2);">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.4rem;">
                <span style="font-weight: 700; color: #3D3D3D; font-size: 0.95rem; font-family: 'Plus Jakarta Sans', sans-serif;">{model_name}</span>
                <span style="background-color: rgba(140, 136, 127, 0.08); color: #8C887F; font-size: 0.65rem; font-weight: 700; padding: 0.25rem 0.6rem; border-radius: 8px; border: 1px solid rgba(140, 136, 127, 0.15); text-transform: uppercase;">Tidak Aktif</span>
            </div>
            <div style="color: #6D8B74; font-size: 0.78rem; margin-top: 0.5rem;">
                Belum pernah di-training. Latih model terlebih dahulu.
            </div>
        </div>
        """
        st.markdown(_clean_html(html), unsafe_allow_html=True)
        return

    row = active.iloc[0]
    trained_at = pd.to_datetime(row["trained_at"]).strftime("%d %b %Y %H:%M")
    rows_count = int(row["training_data_rows"]) if pd.notna(row["training_data_rows"]) else 0
    schedule_label = SCHEDULE_OPTIONS.get(row['retrain_schedule'], '—')

    if model_type == "forecasting":
        mae = f"{row['mae_score']:.4f}" if pd.notna(row["mae_score"]) else "—"
        rmse = f"{row['rmse_score']:.4f}" if pd.notna(row["rmse_score"]) else "—"

        metrics_html = f"""
        <div style="background: rgba(109, 139, 116, 0.05); padding: 0.5rem 0.6rem; border-radius: 8px; border: 1px solid rgba(109, 139, 116, 0.1); border-left: 3px solid #6D8B74; flex: 1; text-align: left;">
            <div style="color: #6D8B74; font-size: 0.65rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.1rem;">MAE Score</div>
            <div style="color: #6D8B74; font-weight: 700; font-size: 0.95rem; font-family: 'Inter', sans-serif;">{mae}</div>
        </div>
        <div style="background: rgba(109, 139, 116, 0.05); padding: 0.5rem 0.6rem; border-radius: 8px; border: 1px solid rgba(109, 139, 116, 0.1); border-left: 3px solid #6D8B74; flex: 1; text-align: left;">
            <div style="color: #6D8B74; font-size: 0.65rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.1rem;">RMSE Score</div>
            <div style="color: #6D8B74; font-weight: 700; font-size: 0.95rem; font-family: 'Inter', sans-serif;">{rmse}</div>
        </div>
        <div style="background: rgba(140, 136, 127, 0.03); padding: 0.5rem 0.6rem; border-radius: 8px; border: 1px solid rgba(140, 136, 127, 0.08); border-left: 3px solid #8C887F; flex: 1; text-align: left;">
            <div style="color: #8C887F; font-size: 0.65rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.1rem;">Baris Data</div>
            <div style="color: #3D3D3D; font-weight: 700; font-size: 0.95rem; font-family: 'Inter', sans-serif;">{rows_count:,}</div>
        </div>
        """.replace(",", ".")
    else:
        acc = f"{row['accuracy_score'] * 100:.1f}%" if pd.notna(row["accuracy_score"]) else "—"

        metrics_html = f"""
        <div style="background: rgba(123, 174, 127, 0.05); padding: 0.5rem 0.6rem; border-radius: 8px; border: 1px solid rgba(123, 174, 127, 0.1); border-left: 3px solid #7BAE7F; flex: 1; text-align: left;">
            <div style="color: #7BAE7F; font-size: 0.65rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.1rem;">Accuracy Score</div>
            <div style="color: #7BAE7F; font-weight: 700; font-size: 0.95rem; font-family: 'Inter', sans-serif;">{acc}</div>
        </div>
        <div style="background: rgba(140, 136, 127, 0.03); padding: 0.5rem 0.6rem; border-radius: 8px; border: 1px solid rgba(140, 136, 127, 0.08); border-left: 3px solid #8C887F; flex: 1; text-align: left;">
            <div style="color: #8C887F; font-size: 0.65rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.1rem;">Baris Data</div>
            <div style="color: #3D3D3D; font-weight: 700; font-size: 0.95rem; font-family: 'Inter', sans-serif;">{rows_count:,}</div>
        </div>
        <div style="background: rgba(201, 123, 99, 0.05); padding: 0.5rem 0.6rem; border-radius: 8px; border: 1px solid rgba(201, 123, 99, 0.1); border-left: 3px solid #C97B63; flex: 1; text-align: left;">
            <div style="color: #C97B63; font-size: 0.65rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.1rem;">Library ML</div>
            <div style="color: #C97B63; font-weight: 700; font-size: 0.95rem; font-family: 'Inter', sans-serif;">CatBoost</div>
        </div>
        """.replace(",", ".")

    card_html = f"""
    <div class="warm-card" style="margin-bottom: 0.8rem; border-color: {card_border}; border-top: 4px solid {accent_color};">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.4rem;">
            <span style="font-weight: 700; color: #3D3D3D; font-size: 0.95rem; letter-spacing: -0.01em;">{model_name}</span>
            <span style="background-color: {accent_bg}; color: {accent_color}; font-size: 0.65rem; font-weight: 700; padding: 0.25rem 0.6rem; border-radius: 8px; border: 1px solid {accent_border}; text-transform: uppercase; letter-spacing: 0.05em;">Aktif</span>
        </div>
        <div style="color: #8C887F; font-size: 0.72rem; margin-bottom: 0.8rem; border-bottom: 1px solid rgba(233, 223, 200, 0.5); padding-bottom: 0.4rem;">
            Terakhir dilatih: <span style="color: #3D3D3D; font-weight: 600;">{trained_at}</span> &middot; Jadwal: <span style="color: #3D3D3D; font-weight: 600;">{schedule_label}</span>
        </div>
        <div style="display: flex; gap: 0.6rem; justify-content: space-between;">
            {metrics_html}
        </div>
    </div>
    """

    st.markdown(_clean_html(card_html), unsafe_allow_html=True)


def render() -> None:
    umkm = ui.current_umkm()
    umkm_id = int(umkm["umkm_id"])

    ui.page_header(
        title="Retraining Model",
        description="Latih ulang model AI dari data terbaru & pantau performanya.",
        badge_text="Model Ready",
        badge_type="sehat",
    )

    log = db.get_training_log()
    _due_banner(log)

    ui.gradient_divider()

    # ── Informasi Model Aktif ────────────────────────────────────
    ui.section_header(icons.icon_brain(24), "Model Aktif")
    col_m1, col_m2 = st.columns(2)
    with col_m1:
        _model_info_card("forecasting", "📊 XGBoost Regressor (Forecasting)", log)
    with col_m2:
        _model_info_card("klasifikasi", "🧠 CatBoost Classifier (Klasifikasi Risiko)", log)

    ui.gradient_divider()

    # ── Kontrol Retraining ───────────────────────────────────────
    col1, col2 = st.columns([1, 2])
    with col1:
        schedule = st.selectbox(
            "Jadwal Retraining", list(SCHEDULE_OPTIONS.keys()),
            format_func=lambda k: SCHEDULE_OPTIONS[k],
        )
        st.caption(
            "Jadwal disimpan bersama hasil training. Saat jatuh tempo, "
            "banner peringatan akan muncul di halaman ini."
        )

    c1, c2, c3 = st.columns(3)
    with c1:
        run_fc = st.button("Retrain Forecasting", width="stretch",
                           help="XGBoost Regressor — prediksi volume penjualan")
    with c2:
        run_cls = st.button("Retrain Klasifikasi", width="stretch",
                            help="CatBoost Classifier — klasifikasi risiko produk")
    with c3:
        run_all = st.button("Retrain Keduanya", type="primary", width="stretch")

    if run_fc or run_all:
        with st.spinner("AI sedang melatih ulang model forecasting (XGBoost Regressor)..."):
            try:
                res = ml.retrain_forecasting(schedule=schedule, umkm_id=umkm_id)
                st.success(
                    f"✅ Forecasting selesai · {res['rows']:,} baris · "
                    f"MAE {res['mae']:.2f} · RMSE {res['rmse']:.2f}".replace(",", ".")
                )
            except Exception as exc:  # noqa: BLE001
                st.error(f"Gagal retrain forecasting: {exc}")

    if run_cls or run_all:
        with st.spinner("AI sedang melatih ulang model klasifikasi (CatBoost Classifier)..."):
            try:
                res = ml.retrain_classification(schedule=schedule, umkm_id=umkm_id)
                st.success(
                    f"✅ Klasifikasi selesai · {res['rows']:,} baris · "
                    f"Accuracy {res['accuracy']*100:.1f}%".replace(",", ".")
                )
            except Exception as exc:  # noqa: BLE001
                st.error(f"Gagal retrain klasifikasi: {exc}")

    if run_fc or run_cls or run_all:
        log = db.get_training_log()

    ui.gradient_divider()
    ui.section_header(icons.icon_bar_chart(24), "Riwayat Performa Model")
    if log.empty:
        st.info("Belum ada riwayat retraining.")
        return

    disp = log.copy()
    disp["trained_at"] = pd.to_datetime(disp["trained_at"]).dt.strftime("%d %b %Y %H:%M")
    disp["is_active"] = disp["is_active"].map({True: "Aktif", False: "—"})
    disp = disp.rename(columns={
        "model_type": "Tipe",
        "model_name": "Model",
        "trained_at": "Waktu",
        "training_data_rows": "Baris Data",
        "mae_score": "MAE",
        "rmse_score": "RMSE",
        "accuracy_score": "Accuracy",
        "is_active": "Status",
        "retrain_schedule": "Jadwal",
    })
    st.dataframe(
        disp[["Tipe", "Model", "Waktu", "Baris Data", "MAE", "RMSE",
              "Accuracy", "Jadwal", "Status"]],
        width="stretch", hide_index=True,
        column_config={
            "Accuracy": st.column_config.NumberColumn(format="%.3f"),
            "MAE": st.column_config.NumberColumn(format="%.2f"),
            "RMSE": st.column_config.NumberColumn(format="%.2f"),
        },
    )

    # Tren metrik antar waktu
    fc_hist = log[log["model_type"] == "forecasting"].sort_values("trained_at")
    if len(fc_hist) > 1:
        st.caption("Tren MAE Forecasting (XGBoost Regressor)")
        st.line_chart(fc_hist.set_index("trained_at")["mae_score"])
    cls_hist = log[log["model_type"] == "klasifikasi"].sort_values("trained_at")
    if len(cls_hist) > 1:
        st.caption("Tren Accuracy Klasifikasi (CatBoost Classifier)")
        st.line_chart(cls_hist.set_index("trained_at")["accuracy_score"])
