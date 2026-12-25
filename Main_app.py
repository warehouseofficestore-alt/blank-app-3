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

MODULES = ["Inicio", "Espectral", "Analítica", "Normas"]

if "readings" not in st.session_state:
    st.session_state.readings = [dict(r) for r in DEFAULT_READINGS]
if "pro_unlocked" not in st.session_state:
    st.session_state.pro_unlocked = False
if "payment_refs" not in st.session_state:
    st.session_state.payment_refs = []
if "active_module" not in st.session_state or st.session_state.active_module not in MODULES:
    st.session_state.active_module = "Inicio"


def go_to(module_name: str):
    if module_name in MODULES:
        st.session_state.active_module = module_name
        st.session_state["nav_selector"] = module_name
        st.rerun()


st.markdown(
    """
    <style>
    .block-container { padding-top: 2.2rem; padding-bottom: 4.5rem; max-width: 720px; }
    .aq-header {
        padding: 14px 16px;
        border-radius: 14px;
        background: linear-gradient(135deg, #0b192c, #112a46);
        border-left: 4px solid #00d4ff;
        margin-bottom: 10px;
    }
    .aq-title {
        font-size: 18px;
        font-weight: 800;
        color: #f8fafc;
        margin: 0 0 4px 0;
        line-height: 1.2;
        overflow-wrap: anywhere;
    }
    .aq-sub {
        font-size: 12px;
        color: #94a3b8;
        margin: 0;
        line-height: 1.35;
    }
    .aq-kpi-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 8px;
        margin-bottom: 12px;
    }
    .aq-kpi {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 10px 8px;
        text-align: center;
    }
    .aq-kpi-val { font-size: 20px; font-weight: 800; color: #f8fafc; line-height: 1.1; }
    .aq-kpi-lbl { font-size: 11px; color: #94a3b8; margin-top: 3px; }
    .aq-card {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 12px 14px;
        margin-bottom: 10px;
    }
    .aq-pm {
        background: #0f172a;
        border: 1px dashed #334155;
        border-radius: 10px;
        padding: 10px 12px;
        margin: 8px 0 10px 0;
        font-size: 12px;
        color: #cbd5e1;
        line-height: 1.45;
    }
    .aq-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    .aq-ok { background: #123c2a; color: #4ade80; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .aq-warn { background: #421914; color: #f87171; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .aq-muted { background: #1f2937; color: #9ca3af; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 600; }
    </style>
    <div class="aq-header">
      <div class="aq-title">AQUACHECK // ADVANCED LAB</div>
      <p class="aq-sub">Certificación hídrica con perfil bacteriológico y espectroscopia</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if "nav_selector" not in st.session_state:
    st.session_state["nav_selector"] = st.session_state.active_module

selected_nav = st.selectbox(
    "Índice de módulos",
    MODULES,
    key="nav_selector",
    label_visibility="collapsed",
)
if selected_nav != st.session_state.active_module:
    st.session_state.active_module = selected_nav

current_module = st.session_state.active_module

readings_df = pd.DataFrame(st.session_state.readings)
total_count = len(readings_df)
aptas_count = int((readings_df["estado"] == "APTO").sum()) if total_count else 0
alertas_count = int((readings_df["estado"] == "ALERTA").sum()) if total_count else 0


def render_module_top_bar(title: str):
    col_t, col_b = st.columns([3, 1.2])
    with col_t:
        st.subheader(title)
    with col_b:
        if st.button("Inicio", use_container_width=True, key=f"home_{title}"):
            go_to("Inicio")


# -------------------- PÁGINA 1: INICIO --------------------
if current_module == "Inicio":
    st.subheader("Módulos del Laboratorio")
    st.markdown(
        f"""
        <div class="aq-kpi-grid">
          <div class="aq-kpi"><div class="aq-kpi-val">{total_count}</div><div class="aq-kpi-lbl">Muestras</div></div>
          <div class="aq-kpi"><div class="aq-kpi-val">{aptas_count}</div><div class="aq-kpi-lbl">Aptas</div></div>
          <div class="aq-kpi"><div class="aq-kpi-val">{alertas_count}</div><div class="aq-kpi-lbl">En Alerta</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    modulos_info = [
        ("Espectral", "Captura", "Foto de muestra o tira reactiva con control de luz y referencia blanca."),
        ("Analítica", "Historial y Reporte", "Resultados, alertas sanitarias, resumen gratis y reporte detallado ($2)."),
        ("Normas", "Referencia", "Umbrales orientativos de pH, turbidez, dureza, TDS, plomo y coliformes."),
    ]
    for name, tag, desc in modulos_info:
        st.markdown(
            f"""
            <div class="aq-card">
              <div class="aq-row"><b>Módulo {name}</b><span class="aq-muted">{tag}</span></div>
              <div style="font-size:12.5px;color:#94a3b8;margin-top:4px;">{desc}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(f"Abrir {name}", use_container_width=True, key=f"open_{name}"):
            go_to(name)

# -------------------- PÁGINA 2: ESPECTRAL --------------------
elif current_module == "Espectral":
    render_module_top_bar("Módulo Espectral")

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
                <div class="
                
        

    
            
    
    
    
