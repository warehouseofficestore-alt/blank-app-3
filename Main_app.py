import urllib.parse
import numpy as np
import pandas as pd
from PIL import Image
import streamlit as st

st.set_page_config(page_title="AquaCheck Advanced Lab", layout="centered")

DEFAULT_READINGS = [
    {
        "muestra": "M-01 (Demo)",
        "ph": 7.2,
        "turbidez": 1.1,
        "dureza": 110.0,
        "tds": 240.0,
        "plomo": 0.002,
        "coliformes": "Ausente",
        "estado": "APTO",
        "calibrada": False,
        "accion": "Mantener monitoreo rutinario.",
    },
    {
        "muestra": "M-02 (Demo)",
        "ph": 6.4,
        "turbidez": 5.8,
        "dureza": 390.0,
        "tds": 820.0,
        "plomo": 0.018,
        "coliformes": "Detectado",
        "estado": "ALERTA",
        "calibrada": False,
        "accion": "Filtrar, elevar pH hacia 7.0-7.4, revisar TDS/dureza y desinfectar.",
    },
]

if "readings" not in st.session_state:
    st.session_state.readings = [dict(r) for r in DEFAULT_READINGS]

if "pro_unlocked" not in st.session_state:
    st.session_state.pro_unlocked = False

if "payment_refs" not in st.session_state:
    st.session_state.payment_refs = []

if "active_module" not in st.session_state:
    st.session_state.active_module = "Inicio"

st.markdown(
    """
    <style>
    .block-container { padding-top: 2.0rem; padding-bottom: 4.5rem; }
    .aq-header {
        padding: 15px 16px;
        border-radius: 14px;
        background: linear-gradient(135deg, #0b192c, #112a46);
        border-left: 4px solid #00d4ff;
        margin-bottom: 12px;
    }
    .aq-title { font-size: 19px; font-weight: 800; color: #f8fafc; margin: 0; }
    .aq-sub { font-size: 12.5px; color: #94a3b8; margin-top: 4px; }
    .aq-card {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 12px 14px;
        margin-bottom: 10px;
    }
    .aq-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    .aq-ok { background: #123c2a; color: #4ade80; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .aq-warn { background: #421914; color: #f87171; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .aq-muted { background: #1f2937; color: #9ca3af; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 600; }
    </style>
    <div class="aq-header">
      <div class="aq-title">AQUACHECK // ADVANCED LAB</div>
      <div class="aq-sub">Certificación hídrica con perfil bacteriológico y espectroscopia</div>
    </div>
    """,
    unsafe_allow_html=True,
)

MODULES = ["Inicio", "Espectral", "Analítica", "Normas"]
current_idx = MODULES.index(st.session_state.active_module) if st.session_state.active_module in MODULES else 0
selected = st.selectbox("Módulo activo", MODULES, index=current_idx, label_visibility="collapsed")
st.session_state.active_module = selected

readings_df = pd.DataFrame(st.session_state.readings)
total_count = len(readings_df)
aptas_count = int((readings_df["estado"] == "APTO").sum()) if total_count else 0
alertas_count = int((readings_df["estado"] == "ALERTA").sum()) if total_count else 0

# -------------------- INICIO --------------------
if selected == "Inicio":
    st.subheader("Módulos del Laboratorio")

    c1, c2, c3 = st.columns(3)
    c1.metric("Muestras", total_count)
    c2.metric("Aptas", aptas_count)
    c3.metric("En Alerta", alertas_count)

    st.markdown(
        """
        <div class="aq-card">
          <div class="aq-row"><b>1. Módulo Espectral</b><span class="aq-muted">Captura</span></div>
          <div style="font-size:12.5px;color:#94a3b8;margin-top:4px;">Sube una foto de la muestra o tira reactiva para estimar pH y turbidez con control de iluminación.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Abrir Espectral", use_container_width=True, key="go_esp"):
        st.session_state.active_module = "Espectral"
        st.rerun()

    st.markdown(
        """
        <div class="aq-card">
          <div class="aq-row"><b>2. Módulo Analítica</b><span class="aq-muted">Historial y Reporte</span></div>
          <div style="font-size:12.5px;color:#94a3b8;margin-top:4px;">Revisa resultados guardados, alertas sanitarias y genera el reporte exportable para WhatsApp.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Abrir Analítica", use_container_width=True, key="go_ana"):
        st.session_state.active_module = "Analítica"
        st.rerun()

    st.markdown(
        """
        <div class="aq-card">
          <div class="aq-row"><b>3. Módulo Normas</b><span class="aq-muted">Referencia</span></div>
          <div style="font-size:12.5px;color:#94a3b8;margin-top:4px;">Consulta los rangos orientativos de calidad de agua y criterios de alerta.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Abrir Normas", use_container_width=True, key="go_nor"):
        st.session_state.active_module = "Normas"
        st.rerun()

# -------------------- ESPECTRAL --------------------
elif selected == "Espectral":
    st.subheader("Módulo Espectral")
    sample_id = st.text_input("Código de muestra", value=f"M-{total_count + 1:02d}")
    ref_white = st.checkbox("Foto tomada con referencia blanca e iluminación difusa", value=False)

    col_a, col_b = st.columns(2)
    with col_a:
        dureza_in = st.number_input("Dureza total (mg/L)", min_value=0.0, value=120.0, step=10.0)
        tds_in = st.number_input("TDS (ppm)", min_value=0.0, value=260.0, step=10.0)
    with col_b:
        plomo_in = st.number_input("Plomo (mg/L)", min_value=0.0, value=0.002, step=0.001, format="%.3f")
        coliformes_in = st.selectbox("Coliformes", ["Ausente", "Detectado"])

    uploaded = st.file_uploader("Sube o toma una captura de la muestra", type=["jpg", "jpeg", "png"])

    if uploaded is not None:
        try:
            image = Image.open(uploaded).convert("RGB")
            arr = np.asarray(image, dtype=np.float32)
            mean_rgb = arr.mean(axis=(0, 1))
            brightness = float(mean_rgb.mean())

            st.image(image, caption=f"Vista previa: {sample_id}", use_container_width=True)
            st.markdown(
                f"""
                <div class="aq-card">
                  <div class="aq-row"><span>Brillo promedio</span><b>{brightness:.1f} / 255</b></div>
                  <div class="aq-row"><span>Canal R / G / B</span><b>{mean_rgb[0]:.0f} / {mean_rgb[1]:.0f} / {mean_rgb[2]:.0f}</b></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if brightness < 45 or brightness > 235:
                st.warning("Iluminación fuera de rango. Repite la foto con luz difusa para evitar sesgos.")

            ph_est = round(float(np.clip(7.2 + (mean_rgb[1] - mean_rgb[0]) * 0.015, 5.5, 8.8)), 1)
            turb_est = round(float(np.clip((255.0 - brightness) * 0.04, 0.2, 12.0)), 1)

            dentro_norma = (
                6.5 <= ph_est <= 8.5
                and turb_est <= 5.0
                and dureza_in <= 300.0
                and tds_in <= 1000.0
                and plomo_in <= 0.01
                and coliformes_in != "Detectado"
                and ref_white
            )
            estado_est = "APTO" if dentro_norma else "ALERTA"
            accion_est = (
                "Parámetros preliminares dentro de rango."
                if estado_est == "APTO"
                else "Verificar referencia blanca, corregir parámetros fuera de rango y confirmar microbiología."
            )

            st.markdown(
                f"""
                <div class="aq-card">
                  <div class="aq-row"><b>Resultado preliminar</b><span class="{'aq-ok' if estado_est == 'APTO' else 'aq-warn'}">{estado_est}</span></div>
                  <div style="font-size:13px;color:#c9d1d9;margin-top:4px;">pH est.: <b>{ph_est}</b> | Turbidez est.: <b>{turb_est} NTU</b></div>
                  <div style="font-size:12px;color:#9ec5fe;margin-top:4px;">{accion_est}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if st.button("Guardar lectura en Analítica", use_container_width=True, type="primary"):
                st.session_state.readings.append(
                    {
                        "muestra": sample_id.strip() or f"M-{total_count + 1:02d}",
                        "ph": ph_est,
                        "turbidez": turb_est,
                        "dureza": float(dureza_in),
                        "tds": float(tds_in),
                        "plomo": float(plomo_in),
                        "coliformes": coliformes_in,
                        "estado": estado_est,
                        "calibrada": bool(ref_white),
                        "accion": accion_est,
                    }
                )
                st.success("Lectura guardada. Abre Analítica para revisarla y generar el reporte.")
        except Exception as exc:
            st.error(f"No se pudo leer la imagen: {exc}")
    else:
        st.caption("Sube una captura para calcular métricas ópticas preliminares.")

# -------------------- ANALÍTICA + REPORTE (CON PAGO CONDICIONAL) --------------------
elif selected == "Analítica":
    st.subheader("Módulo Analítica y Reporte")
    filtro = st.radio("Filtrar por estado", ["Todos", "APTO", "ALERTA"], horizontal=True)
    filtered = readings_df if filtro == "Todos" else readings_df[readings_df["estado"] == filtro]

    if filtered.empty:
        st.warning("No hay muestras para el filtro seleccionado.")
    else:
        for _, row in filtered.iterrows():
            badge = "aq-ok" if row["estado"] == "APTO" else "aq-warn"
            calib_txt = "Calibración: Ref. blanca" if row["calibrada"] else "Calibración: Demo / Sin ref."
            st.markdown(
                f"""
                <div class="aq-card">
                  <div class="aq-row">
                    <b>{row['muestra']}</b>
                    <span class="{badge}">{row['estado']}</span>
                  </div>
                  <div style="margin-top:4px;font-size:13px;color:#c9d1d9;">
                    pH: <b>{row['ph']}</b> | Turbidez: <b>{row['turbidez']} NTU</b> | Dureza: <b>{row['dureza']} mg/L</b>
                  </div>
                  <div style="margin-top:4px;font-size:13px;color:#c9d1d9;">
                    TDS: <b>{row['tds']} ppm</b> | Plomo: <b>{row['plomo']} mg/L</b> | Coliformes: <b>{row['coliformes']}</b>
                  </div>
                  <div style="margin-top:6px;font-size:12px;color:#9ec5fe;">{row['accion']}</div>
                  <div style="margin-top:4px;font-size:11px;color:#8b949e;">{calib_txt}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()
        st.markdown("### Reporte Exportable")
        selected_name = st.selectbox("Selecciona una muestra para el reporte", filtered["muestra"].tolist())
        sel_row = filtered[filtered["muestra"] == selected_name].iloc[0]

        resumen_basico = (
            f"AQUACHECK // RESUMEN BASICO\n"
            f"Muestra: {sel_row['muestra']} | Estado: {sel_row['estado']}\n"
            f"pH: {sel_row['ph']} | Turbidez: {sel_row['turbidez']} NTU\n"
            f"Dureza: {sel_row['dureza']} mg/L | TDS: {sel_row['tds']} ppm\n"
            f"Plomo: {sel_row['plomo']} mg/L | Coliformes: {sel_row['coliformes']}\n"
            f"Acción: {sel_row['accion']}"
        )
        st.code(resumen_basico, language="text")

        with st.expander("Generar Reporte Detallado en Imagen ($2)", expanded=False):
            st.caption("El resumen básico de arriba es gratuito. El análisis detallado en imagen requiere registrar un comprobante de pago de $2.")
            ref = st.text_input("Referencia de pago", placeholder="Ej. REF-2026-8841", key="report_pay_ref")
            if st.button("Registrar pago y desbloquear reporte ($2)", use_container_width=True, type="primary"):
                clean_ref = (ref or "").strip()
                if len(clean_ref) >= 6:
                    if clean_ref not in st.session_state.payment_refs:
                        st.session_state.payment_refs.append(clean_ref)
                    st.session_state.pro_unlocked = True
                    st.success(f"Referencia {clean_ref} registrada en revisión manual. Solicitud de reporte detallado habilitada.")
                else:
                    st.error("Ingresa una referencia válida de al menos 6 caracteres.")

            if st.session_state.pro_unlocked:
                wa_text = (
                    f"{resumen_basico}\n"
                    f"Solicitud: Análisis detallado en imagen ($2)\n"
                    f"Referencia: {st.session_state.payment_refs[-1] if st.session_state.payment_refs else 'N/A'}"
                )
                wa_url = "https://wa.me/?text=" + urllib.parse.quote(wa_text)
                st.link_button("Enviar solicitud y reporte por WhatsApp", wa_url, use_container_width=True)

# -------------------- NORMAS --------------------
elif selected == "Normas":
    st.subheader("Módulo Normas y Umbrales de Referencia")
    st.table(
        pd.DataFrame(
            [
                {"Parámetro": "pH", "Rango orientativo": "6.5 - 8.5"},
                {"Parámetro": "Turbidez", "Rango orientativo": "<= 5.0 NTU"},
                {"Parámetro": "Dureza total", "Rango orientativo": "<= 300 mg/L CaCO3"},
                {"Parámetro": "TDS", "Rango orientativo": "<= 1000 ppm"},
                {"Parámetro": "Plomo", "Rango orientativo": "<= 0.01 mg/L"},
                {"Parámetro": "Coliformes", "Rango orientativo": "Ausente / 0 UFC por 100 mL"},
            ]
        )
    )
    st.caption("La estimación por cámara no sustituye un ensayo microbiológico o de metales acreditado.")
    
    
    
