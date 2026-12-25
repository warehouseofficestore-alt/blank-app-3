import urllib.parse
import numpy as np
import pandas as pd
from PIL import Image
import streamlit as st

st.set_page_config(
    page_title="AquaCheck Advanced Lab",
    layout="centered",
    initial_sidebar_state="expanded",
)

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

MODULES = ["Inicio", "Espectral", "Analitica", "Normas"]

if "readings" not in st.session_state:
    st.session_state.readings = [dict(r) for r in DEFAULT_READINGS]
if "pro_unlocked" not in st.session_state:
    st.session_state.pro_unlocked = False
if "payment_refs" not in st.session_state:
    st.session_state.payment_refs = []
if "active_module" not in st.session_state or st.session_state.active_module not in MODULES:
    st.session_state.active_module = "Inicio"
if "selected_sample_name" not in st.session_state:
    st.session_state.selected_sample_name = None
if "pending_module" not in st.session_state:
    st.session_state.pending_module = None
if "pending_save_redirect" not in st.session_state:
    st.session_state.pending_save_redirect = None

if st.session_state.pending_module in MODULES:
    target_module = st.session_state.pending_module
    st.session_state.pending_module = None
    st.session_state.active_module = target_module
    st.session_state["sidebar_menu"] = target_module


def go_to(module_name: str, sample_name: str | None = None):
    if module_name in MODULES:
        if sample_name is not None:
            st.session_state.selected_sample_name = sample_name
        st.session_state.pending_module = module_name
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
        margin-bottom: 12px;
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
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 10px 12px;
        margin: 8px 0 10px 0;
        font-size: 12.5px;
        color: #cbd5e1;
        line-height: 1.5;
    }
    .aq-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    .aq-ok { background: #123c2a; color: #4ade80; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .aq-warn { background: #421914; color: #f87171; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .aq-muted { background: #1f2937; color: #9ca3af; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 600; }
    </style>
    """,
    unsafe_allow_html=True,
)

readings_df = pd.DataFrame(st.session_state.readings)
total_count = len(readings_df)
aptas_count = int((readings_df["estado"] == "APTO").sum()) if total_count else 0
alertas_count = int((readings_df["estado"] == "ALERTA").sum()) if total_count else 0
plan_estado = "PRO PENDIENTE" if st.session_state.pro_unlocked else "BASICO"

# -------------------- MENU LATERAL DESPLEGABLE (EN ORDEN) --------------------
if "sidebar_menu" not in st.session_state:
    st.session_state["sidebar_menu"] = st.session_state.active_module

with st.sidebar:
    st.markdown("### AquaCheck Menu")
    selected_sidebar = st.radio(
        "Modulos en orden",
        MODULES,
        key="sidebar_menu",
        format_func=lambda m: {
            "Inicio": "1. Inicio",
            "Espectral": "2. Espectral",
            "Analitica": "3. Analitica",
            "Normas": "4. Normas",
        }.get(m, m),
    )
    if selected_sidebar != st.session_state.active_module:
        st.session_state.active_module = selected_sidebar
        st.rerun()

    st.divider()
    st.caption(f"Muestras: {total_count} | Aptas: {aptas_count} | Alertas: {alertas_count}")
    st.caption(f"Plan: {plan_estado}")

current_module = st.session_state.active_module

# -------------------- CABECERA PRINCIPAL --------------------
st.markdown(
    '<div class="aq-header">'
    '<div class="aq-title">AQUACHECK // ADVANCED LAB</div>'
    '<p class="aq-sub">Certificacion hidrica con perfil bacteriologico y espectroscopia</p>'
    "</div>",
    unsafe_allow_html=True,
)


def render_module_nav(title: str, next_module: str | None = None, next_label: str = "Siguiente"):
    cols = st.columns([2.6, 1.2, 1.2] if next_module else [3.4, 1.4])
    with cols[0]:
        st.subheader(title)
    with cols[1]:
        if st.button("Inicio", use_container_width=True, key="home_" + title):
            go_to("Inicio")
    if next_module:
        with cols[2]:
            if st.button(next_label, use_container_width=True, key="next_" + title):
                go_to(next_module)


# -------------------- PAGINA 1: INICIO --------------------
if current_module == "Inicio":
    st.subheader("Resumen de Certificacion")

    kpi_html = (
        '<div class="aq-kpi-grid">'
        '<div class="aq-kpi"><div class="aq-kpi-val">' + str(total_count) + '</div><div class="aq-kpi-lbl">Muestras</div></div>'
        '<div class="aq-kpi"><div class="aq-kpi-val">' + str(aptas_count) + '</div><div class="aq-kpi-lbl">Aptas</div></div>'
        '<div class="aq-kpi"><div class="aq-kpi-val">' + str(alertas_count) + '</div><div class="aq-kpi-lbl">Alertas</div></div>'
        "</div>"
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

    st.markdown(
        '<div class="aq-card"><div class="aq-row"><b>Estado de plan</b><span class="aq-muted">'
        + plan_estado
        + "</span></div>"
        '<div style="font-size:12px;color:#94a3b8;margin-top:4px;">'
        "Las muestras marcadas como (Demo) son de referencia hasta guardar una captura en Espectral."
        "</div></div>",
        unsafe_allow_html=True,
    )

    modulos_orden = [
        ("Espectral", "Modulo 2 · Captura", "Calibra con luz difusa y referencia blanca para estimar pH y turbidez."),
        ("Analitica", "Modulo 3 · Historial y Reporte", "Revisa muestras, alertas, resumen gratuito y reporte detallado ($2)."),
        ("Normas", "Modulo 4 · Referencia", "Consulta los umbrales orientativos para validar cada lectura."),
    ]
    for name, tag, desc in modulos_orden:
        card_html = (
            '<div class="aq-card">'
            '<div class="aq-row"><b>' + name + '</b><span class="aq-muted">' + tag + "</span></div>"
            '<div style="font-size:12.5px;color:#94a3b8;margin-top:4px;">' + desc + "</div>"
            "</div>"
        )
        st.markdown(card_html, unsafe_allow_html=True)
        if st.button("Abrir " + name, use_container_width=True, key="open_" + name):
            go_to(name)

# -------------------- PAGINA 2: ESPECTRAL --------------------
elif current_module == "Espectral":
    render_module_nav("Modulo Espectral", next_module="Analitica", next_label="Analitica")

    sample_id = st.text_input("Codigo de muestra", value=f"M-{total_count + 1:02d}")
    ref_white = st.checkbox("Foto tomada con referencia blanca e iluminacion difusa", value=False)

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

            st.image(image, caption="Vista previa: " + sample_id, use_container_width=True)
            rgb_html = (
                '<div class="aq-card">'
                '<div class="aq-row"><span>Brillo promedio</span><b>' + f"{brightness:.1f} / 255" + "</b></div>"
                '<div class="aq-row"><span>Canal R / G / B</span><b>'
                + f"{mean_rgb[0]:.0f} / {mean_rgb[1]:.0f} / {mean_rgb[2]:.0f}"
                + "</b></div></div>"
            )
            st.markdown(rgb_html, unsafe_allow_html=True)

            if brightness < 45 or brightness > 235:
                st.warning("Iluminacion fuera de rango. Repite la foto con luz difusa para evitar ses
                
        
    
                
        

    
            
    
    
    
