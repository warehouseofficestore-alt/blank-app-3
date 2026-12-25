import io
import urllib.parse
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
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


def build_detailed_report_card(row: pd.Series, ref_code: str) -> bytes:
    width, height = 900, 620
    img = Image.new("RGB", (width, height), (11, 25, 44))
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, width, 110], fill=(17, 42, 70))
    draw.rectangle([0, 0, 12, height], fill=(0, 212, 255))

    draw.text((34, 24), "AQUACHECK // REPORTE DETALLADO", fill=(248, 250, 252))
    draw.text((34, 62), "Certificacion hidrica con perfil bacteriologico y espectroscopia", fill=(148, 163, 184))

    estado = str(row["estado"])
    badge_bg = (18, 60, 42) if estado == "APTO" else (66, 25, 20)
    badge_fg = (74, 222, 128) if estado == "APTO" else (248, 113, 113)
    draw.rounded_rectangle([680, 32, 860, 78], radius=16, fill=badge_bg)
    draw.text((732, 46), estado, fill=badge_fg)

    draw.rounded_rectangle([34, 134, 866, 212], radius=14, fill=(22, 27, 34), outline=(48, 54, 61))
    calib = "Ref. blanca calibrada" if bool(row["calibrada"]) else "Demo / Sin ref. blanca"
    draw.text((54, 152), f"Muestra: {row['muestra']}", fill=(248, 250, 252))
    draw.text((54, 180), f"Calibracion: {calib}   |   Ref. Pago: {ref_code}", fill=(148, 163, 184))

    params = [
        ("pH", f"{row['ph']}"),
        ("Turbidez", f"{row['turbidez']} NTU"),
        ("Dureza", f"{row['dureza']} mg/L"),
        ("TDS", f"{row['tds']} ppm"),
        ("Plomo", f"{row['plomo']} mg/L"),
        ("Coliformes", f"{row['coliformes']}"),
    ]
    coords = [
        (34, 234), (318, 234), (602, 234),
        (34, 344), (318, 344), (602, 344),
    ]
    for (lbl, val), (x, y) in zip(params, coords):
        draw.rounded_rectangle([x, y, x + 264, y + 92], radius=12, fill=(22, 27, 34), outline=(48, 54, 61))
        draw.text((x + 18, y + 16), lbl, fill=(148, 163, 184))
        draw.text((x + 18, y + 48), val, fill=(248, 250, 252))

    draw.rounded_rectangle([34, 458, 866, 548], radius=14, fill=(15, 23, 42), outline=(51, 65, 85))
    draw.text((54, 476), "Accion recomendada:", fill=(158, 197, 254))
    accion_txt = str(row["accion"])
    draw.text((54, 506), accion_txt[:92], fill=(226, 232, 240))
    if len(accion_txt) > 92:
        draw.text((54, 526), accion_txt[92:184], fill=(226, 232, 240))

    draw.text((34, 574), "Estimacion optica orientativa. No sustituye ensayo de laboratorio acreditado.", fill=(100, 116, 139))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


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

    st.
    
        
    
                
        

    
            
    
    
    
