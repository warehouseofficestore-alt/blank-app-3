import urllib.parse
import numpy as np
import pandas as pd
from PIL import Image
import streamlit as st

st.set_page_config(page_title="AquaCheck Advanced Lab", layout="centered")

if "readings" not in st.session_state:
    st.session_state.readings = [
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
            "dureza": 290.0,
            "tds": 620.0,
            "plomo": 0.018,
            "coliformes": "Detectado",
            "estado": "ALERTA",
            "calibrada": False,
            "accion": "Filtrar, elevar pH hacia 7.0-7.4, revisar TDS/dureza y desinfectar.",
        },
    ]

if "pro_unlocked" not in st.session_state:
    st.session_state.pro_unlocked = False

if "payment_refs" not in st.session_state:
    st.session_state.payment_refs = []

st.markdown(
    """
    <style>
        .block-container { padding-top: 2.2rem; padding-bottom: 4.5rem; }
        .aq-header {
            padding: 15px 16px;
            border-radius: 14px;
            background: linear-gradient(135deg, #0b192c, #112a46);
            border-left: 4px solid #00d4ff;
            margin-bottom: 12px;
        }
        .aq-title { font-size: 19px; font-weight: 800; color: #f0f6fc; margin: 0; }
        .aq-sub { font-size: 12.5px; color: #9ec5fe; margin-top: 4px; }
        .aq-card {
            background: #161b22;
            border: 1px solid #30363d;
            border-radius: 12px;
            padding: 12px 14px;
            margin-bottom: 10px;
        }
        .aq-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
        .aq-ok { background: #123c2a; color: #4ade80; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
        .aq-warn { background: #42191d; color: #f87171; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
        .aq-muted { background: #1f2937; color: #93c5fd; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    </style>
    <div class="aq-header">
        <div class="aq-title">AQUACHECK // ADVANCED LAB</div>
        <div class="aq-sub">Certificación hídrica con perfil bacteriológico y espectroscopía</div>
    </div>
    """,
    unsafe_allow_html=True,
)

SECTIONS = ["Inicio", "Espectral", "Analítica", "Pagos", "Normas", "Contacto"]
tab = st.selectbox("Sección", SECTIONS, label_visibility="collapsed")

readings_df = pd.DataFrame(st.session_state.readings)
total_count = len(readings_df)
aptas_count = int((readings_df["estado"] == "APTO").sum()) if total_count else 0
alertas_count = int((readings_df["estado"] == "ALERTA").sum()) if total_count else 0
plan_label = "PRO ACTIVO (PENDIENTE/VERIFICADO)" if st.session_state.pro_unlocked else "BÁSICO"

if tab == "Inicio":
    st.subheader("Resumen de Certificación")
    st.markdown(
        f"""
        <div class="aq-card">
            <div class="aq-row"><span>Muestras registradas</span><b>{total_count}</b></div>
            <div class="aq-row"><span>Aptas</span><b>{aptas_count}</b></div>
            <div class="aq-row"><span>Alertas</span><b>{alertas_count}</b></div>
            <div class="aq-row"><span>Estado de plan</span><span class="aq-muted">{plan_label}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Nota de veracidad: las muestras marcadas como (Demo) son de referencia hasta guardar una captura en Espectral.")
    st.info("Flujo recomendado: 1) Calibra en Espectral, 2) Revisa acciones y exporta en Analítica, 3) Registra comprobante ($2) en Pagos.")

elif tab == "Espectral":
    st.subheader("Captura y Calibración Espectral")
    sample_id = st.text_input("Código de muestra", value=f"M-0{total_count + 1}")
    ref_white = st.checkbox("Incluye referencia blanca uniforme en el encuadre", value=True)
    img_file = st.file_uploader("Sube foto de tira o cubeta (JPG/PNG)", type=["jpg", "jpeg", "png"])

    st.markdown("**Parámetros complementarios de campo (editables)**")
    dureza_in = st.number_input("Dureza total (mg/L CaCO3)", min_value=0.0, max_value=1500.0, value=140.0, step=5.0)
    tds_in = st.number_input("TDS (ppm)", min_value=0.0, max_value=5000.0, value=280.0, step=10.0)
    plomo_in = st.number_input("Plomo estimado (mg/L)", min_value=0.0, max_value=1.0, value=0.005, step=0.001, format="%.3f")
    coliformes_in = st.selectbox("Perfil bacteriológico (coliformes)", ["No evaluado (requiere cultivo)", "Ausente", "Detectado"])

    if img_file is not None:
        try:
            image = Image.open(img_file).convert("RGB")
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
                st.warning("Iluminación fuera de rango. Repite la foto con luz difusa para evitar sesgo.")

            ph_est = round(float(np.clip(6.2 + (mean_rgb[1] - mean_rgb[0]) * 0.025, 5.5, 8.8)), 1)
            turb_est = round(float(np.clip((255.0 - brightness) * 0.04, 0.3, 12.0)), 1)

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

            if st.button("Guardar lectura en Analítica", use_container_width=True, type="primary"):
                st.session_state.readings.append(
                    {
                        "muestra": sample_id.strip() or f"M-{total_count + 1}",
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
                st.success("Lectura guardada. Abre Analítica para revisarla y exportarla.")
        except Exception as exc:
            st.error(f"No se pudo leer la imagen: {exc}")
    else:
        st.caption("Sube una captura para calcular métricas ópticas preliminares.")

elif tab == "Analítica":
    st.subheader("Historial y Perfil Bacteriológico")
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
                        <b>{row["muestra"]}</b>
                        <span class="{badge}">{row["estado"]}</span>
                    </div>
                    <div style="margin-top:6px;font-size:13px;color:#c9d1d9;">
                        pH: <b>{row["ph"]}</b> | Turbidez: <b>{row["turbidez"]} NTU</b> | Dureza: <b>{row["dureza"]} mg/L</b>
                    </div>
                    <div style="margin-top:4px;font-size:13px;color:#c9d1d9;">
                        TDS: <b>{row["tds"]} ppm</b> | Plomo: <b>{row["plomo"]} mg/L</b> | Coliformes: <b>{row["coliformes"]}</b>
                    </div>
                    <div style="margin-top:6px;font-size:12px;color:#9ec5fe;">{row["accion"]}</div>
                    <div style="margin-top:4px;font-size:11px;color:#8b949e;">{calib_txt}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()
        st.markdown("**Exportar resumen listo para WhatsApp**")
        selected_name = st.selectbox("Selecciona una muestra", filtered["muestra"].tolist())
        sel_row = filtered[filtered["muestra"] == selected_name].iloc[0]

        detalle_extra = (
            "Incluye solicitud de análisis detallado en imagen ($2)."
            if st.session_state.pro_unlocked
            else "Reporte básico (activa análisis detallado en imagen por $2 en Pagos)."
        )
        wa_text = (
            f"AQUACHECK // REPORTE HIDRICO\n"
            f"Muestra: {sel_row['muestra']} | Estado: {sel_row['estado']}\n"
            f"pH: {sel_row['ph']} | Turbidez: {sel_row['turbidez']} NTU\n"
            f"Dureza: {sel_row['dureza']} mg/L | TDS: {sel_row['tds']} ppm\n"
            f"Plomo: {sel_row['plomo']} mg/L | Coliformes: {sel_row['coliformes']}\n"
            f"Acción: {sel_row['accion']}\n"
            f"{detalle_extra}"
        )
        st.code(wa_text, language="text")
        wa_url = "https://wa.me/?text=" + urllib.parse.quote(wa_text)
        st.link_button("Abrir en WhatsApp", wa_url, use_container_width=True)

elif tab == "Pagos":
    st.subheader("Planes y Verificación")
    st.markdown(
        """
        <div class="aq-card">
            <div class="aq-row"><b>Básico</b><span class="aq-muted">$0</span></div>
            <div style="font-size:13px;color:#c9d1d9;margin-top:4px;">Historial local, parámetros completos y resumen WhatsApp.</div>
        </div>
        <div class="aq-card">
            <div class="aq-row"><b>Análisis detallado en imagen</b><span class="aq-ok">$2</span></div>
            <div style="font-size:13px;color:#c9d1d9;margin-top:4px;">Desglose óptico por muestra y registro de comprobante.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    ref = st.text_input("Referencia o comprobante de pago")
    if st.button("Registrar comprobante ($2)", use_container_width=True, type="primary"):
        clean_ref = ref.strip()
        if clean_ref:
            st.session_state.payment_refs.append(clean_ref)
            st.session_state.pro_unlocked = True
            st.success(f"Referencia {clean_ref} registrada en estado pendiente de verificación manual.")
        else:
            st.error("Ingresa una referencia válida.")

    if st.session_state.payment_refs:
        st.caption("Referencias enviadas en esta sesión: " + ", ".join(st.session_state.payment_refs))

elif tab == "Normas":
    st.subheader("Umbrales de Referencia")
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

elif tab == "Contacto":
    st.subheader("Soporte Técnico")
    st.markdown(
        f"""
        <div class="aq-card">
            <div><b>Canal:</b> [CONFIGURAR_WHATSAPP_O_CORREO]</div>
            <div style="margin-top:6px;"><b>Última muestra:</b> {readings_df.iloc[-1]["muestra"]} ({readings_df.iloc[-1]["estado"]})</div>
            <div style="margin-top:6px;"><b>Plan:</b> {plan_label}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Envía el código de muestra y la referencia de pago si solicitaste el análisis de $2.")
    
    
