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

MODULES = ["Inicio", "Espectral", "Analitica", "Normas"]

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
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="aq-header">'
    '<div class="aq-title">AQUACHECK // ADVANCED LAB</div>'
    '<p class="aq-sub">Certificacion hidrica con perfil bacteriologico y espectroscopia</p>'
    "</div>",
    unsafe_allow_html=True,
)

if "nav_selector" not in st.session_state:
    st.session_state["nav_selector"] = st.session_state.active_module

selected_nav = st.selectbox(
    "Indice de modulos",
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
        if st.button("Inicio", use_container_width=True, key="home_" + title):
            go_to("Inicio")


if current_module == "Inicio":
    st.subheader("Modulos del Laboratorio")
    kpi_html = (
        '<div class="aq-kpi-grid">'
        '<div class="aq-kpi"><div class="aq-kpi-val">' + str(total_count) + '</div><div class="aq-kpi-lbl">Muestras</div></div>'
        '<div class="aq-kpi"><div class="aq-kpi-val">' + str(aptas_count) + '</div><div class="aq-kpi-lbl">Aptas</div></div>'
        '<div class="aq-kpi"><div class="aq-kpi-val">' + str(alertas_count) + '</div><div class="aq-kpi-lbl">En Alerta</div></div>'
        "</div>"
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

    modulos_info = [
        ("Espectral", "Captura", "Foto de muestra o tira reactiva con control de luz y referencia blanca."),
        ("Analitica", "Historial y Reporte", "Resultados, alertas sanitarias, resumen gratis y reporte detallado ($2)."),
        ("Normas", "Referencia", "Umbrales orientativos de pH, turbidez, dureza, TDS, plomo y coliformes."),
    ]
    for name, tag, desc in modulos_info:
        card_html = (
            '<div class="aq-card">'
            '<div class="aq-row"><b>Modulo ' + name + '</b><span class="aq-muted">' + tag + "</span></div>"
            '<div style="font-size:12.5px;color:#94a3b8;margin-top:4px;">' + desc + "</div>"
            "</div>"
        )
        st.markdown(card_html, unsafe_allow_html=True)
        if st.button("Abrir " + name, use_container_width=True, key="open_" + name):
            go_to(name)

elif current_module == "Espectral":
    render_module_top_bar("Modulo Espectral")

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
                st.warning("Iluminacion fuera de rango. Repite la foto con luz difusa para evitar sesgos.")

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
                "Parametros preliminares dentro de rango."
                if estado_est == "APTO"
                else "Verificar referencia blanca, corregir parametros fuera de rango y confirmar microbiologia."
            )

            badge_cls = "aq-ok" if estado_est == "APTO" else "aq-warn"
            res_html = (
                '<div class="aq-card">'
                '<div class="aq-row"><b>Resultado preliminar</b><span class="' + badge_cls + '">' + estado_est + "</span></div>"
                '<div style="font-size:13px;color:#c9d1d9;margin-top:4px;">pH est.: <b>'
                + str(ph_est)
                + "</b> | Turbidez est.: <b>"
                + str(turb_est)
                + ' NTU</b></div>'
                '<div style="font-size:12px;color:#9ec5fe;margin-top:4px;">' + accion_est + "</div>"
                "</div>"
            )
            st.markdown(res_html, unsafe_allow_html=True)

            if st.button("Guardar lectura en Analitica", use_container_width=True, type="primary"):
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
                go_to("Analitica")
        except Exception as exc:
            st.error("No se pudo leer la imagen: " + str(exc))
    else:
        st.caption("Sube una captura para calcular metricas opticas preliminares.")

elif current_module == "Analitica":
    render_module_top_bar("Modulo Analitica")

    filtro = st.radio("Filtrar por estado", ["Todos", "APTO", "ALERTA"], horizontal=True)
    filtered = readings_df if filtro == "Todos" else readings_df[readings_df["estado"] == filtro]

    if filtered.empty:
        st.warning("No hay muestras para el filtro seleccionado.")
    else:
        for _, row in filtered.iterrows():
            badge = "aq-ok" if row["estado"] == "APTO" else "aq-warn"
            calib_txt = "Calibracion: Ref. blanca" if row["calibrada"] else "Calibracion: Demo / Sin ref."
            item_html = (
                '<div class="aq-card">'
                '<div class="aq-row"><b>' + str(row["muestra"]) + '</b><span class="' + badge + '">' + str(row["estado"]) + "</span></div>"
                '<div style="margin-top:4px;font-size:13px;color:#c9d1d9;">'
                "pH: <b>" + str(row["ph"]) + "</b> | Turbidez: <b>" + str(row["turbidez"]) + " NTU</b> | Dureza: <b>" + str(row["dureza"]) + " mg/L</b>"
                "</div>"
                '<div style="margin-top:4px;font-size:13px;color:#c9d1d9;">'
                "TDS: <b>" + str(row["tds"]) + " ppm</b> | Plomo: <b>" + str(row["plomo"]) + " mg/L</b> | Coliformes: <b>" + str(row["coliformes"]) + "</b>"
                "</div>"
                '<div style="margin-top:6px;font-size:12px;color:#9ec5fe;">' + str(row["accion"]) + "</div>"
                '<div style="margin-top:4px;font-size:11px;color:#8b949e;">' + calib_txt + "</div>"
                "</div>"
            )
            st.markdown(item_html, unsafe_allow_html=True)

        st.divider()
        st.markdown("### Reporte Exportable")
        selected_name = st.selectbox("Selecciona una muestra para el reporte", filtered["muestra"].tolist())
        sel_row = filtered[filtered["muestra"] == selected_name].iloc[0]

        resumen_basico = (
            "AQUACHECK // RESUMEN BASICO\n"
            f"Muestra: {sel_row['muestra']} | Estado: {sel_row['estado']}\n"
            f"pH: {sel_row['ph']} | Turbidez: {sel_row['turbidez']} NTU\n"
            f"Dureza: {sel_row['dureza']} mg/L | TDS: {sel_row['tds']} ppm\n"
            f"Plomo: {sel_row['plomo']} mg/L | Coliformes: {sel_row['coliformes']}\n"
            f"Accion: {sel_row['accion']}"
        )
        st.code(resumen_basico, language="text")
        st.download_button(
            "Descargar resumen basico (.txt)",
            data=resumen_basico.encode("utf-8"),
            file_name=str(sel_row["muestra"]).replace(" ", "_") + "_resumen.txt",
            mime="text/plain",
            use_container_width=True,
        )

        with st.expander("Generar Reporte Detallado en Imagen ($2)", expanded=False):
            st.caption("El resumen basico es gratuito. Para el reporte detallado en imagen, realiza el Pago Movil y registra la referencia.")
            pm_banco = st.secrets.get("PAGOMOVIL_BANCO", "[CONFIGURAR_BANCO]") if hasattr(st, "secrets") else "[CONFIGURAR_BANCO]"
            pm_tel = st.secrets.get("PAGOMOVIL_TELEFONO", "[CONFIGURAR_TELEFONO]") if hasattr(st, "secrets") else "[CONFIGURAR_TELEFONO]"
            pm_ci = st.secrets.get("PAGOMOVIL_CI", "V 7.128.648") if hasattr(st, "secrets") else "V 7.128.648"

            pm_html = (
                '<div class="aq-pm">'
                "<b>Datos de Pago Movil (discreto):</b><br>"
                "Banco: <b>" + str(pm_banco) + "</b> · Telefono: <b>" + str(pm_tel) + "</b> · Titular: <b>" + str(pm_ci) + "</b>"
                "</div>"
            )
            st.markdown(pm_html, unsafe_allow_html=True)

            ref = st.text_input("Referencia de pago", placeholder="Ej. REF-2026-8841", key="report_pay_ref")
            if st.button("Registrar pago y habilitar reporte ($2)", use_container_width=True, type="primary"):
                clean_ref = (ref or "").strip()
                if len(clean_ref) >= 6:
                    if clean_ref not in st.session_state.payment_refs:
                        st.session_state.payment_refs.append(clean_ref)
                    st.session_state.pro_unlocked = True
                    st.success("Referencia " + clean_ref + " registrada en revision manual. Reporte detallado habilitado.")
                else:
                    st.error("Ingresa una referencia valida de al menos 6 caracteres.")

            if st.session_state.pro_unlocked and st.session_state.payment_refs:
                ultima_ref = st.session_state.payment_refs[-1]
                wa_text = (
                    resumen_basico
                    + "\nSolicitud: Reporte detallado en imagen ($2)\nRef. Pago Movil: "
                    + ultima_ref
                )
                wa_url = "https://wa.me/?text=" + urllib.parse.quote(wa_text)
                st.link_button("Enviar reporte detallado por WhatsApp", wa_url, use_container_width=True)
            else:
                st.info("Bloqueado: registra una referencia de pago valida para habilitar el envio del reporte detallado.")

elif current_module == "Normas":
    render_module_top_bar("Modulo Normas")

    st.table(
        pd.DataFrame(
            [
                {"Parametro": "pH", "Rango orientativo": "6.5 - 8.5"},
                {"Parametro": "Turbidez", "Rango orientativo": "<= 5.0 NTU"},
                {"Parametro": "Dureza total", "Rango orientativo": "<= 300 mg/L CaCO3"},
                {"Parametro": "TDS", "Rango orientativo": "<= 1000 ppm"},
                {"Parametro": "Plomo", "Rango orientativo": "<= 0.01 mg/L"},
                {"Parametro": "Coliformes", "Rango orientativo": "Ausente / 0 UFC por 100 mL"},
            ]
        )
    )
    st.caption("La estimacion por camara no sustituye un ensayo microbiologico o de metales acreditado.")
    
                
        

    
            
    
    
    
