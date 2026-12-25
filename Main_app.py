import streamlit as st
import pandas as pd

st.set_page_config(page_title="AquaCheck Advanced Lab", layout="centered")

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
        .aq-row { display: flex; justify-content: space-between; align-items: center; }
        .aq-ok { background: #123c2a; color: #4ade80; padding: 3px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }
        .aq-warn { background: #42191d; color: #f87171; padding: 3px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    </style>
    <div class="aq-header">
        <div class="aq-title">AQUACHECK // ADVANCED LAB</div>
        <div class="aq-sub">Certificacion hidrica con perfil bacteriologico y espectroscopia</div>
    </div>
    """,
    unsafe_allow_html=True,
)

SECTIONS = ["Inicio", "Espectral", "Analítica", "Pagos", "Normas", "Contacto"]
tab = st.selectbox("Seccion", SECTIONS, label_visibility="collapsed")

sample_df = st.session_state.get(
    "readings_df",
    pd.DataFrame(
        [
            {"Muestra": "M-01", "pH": 7.2, "Turbidez (NTU)": 1.1, "Coliformes": "Ausente", "Estado": "APTO"},
            {"Muestra": "M-02", "pH": 6.4, "Turbidez (NTU)": 5.8, "Coliformes": "Detectado", "Estado": "ALERTA"},
        ]
    ),
)

if tab == "Inicio":
    st.subheader("Resumen de Certificacion")
    st.markdown(
        f"""
        <div class="aq-card">
            <div class="aq-row"><b>Muestras registradas</b><span>{len(sample_df)}</span></div>
            <div class="aq-row"><b>Aptas</b><span>{int((sample_df["Estado"] == "APTO").sum())}</span></div>
            <div class="aq-row"><b>Alertas</b><span>{int((sample_df["Estado"] == "ALERTA").sum())}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.info("Elige Espectral para calibrar una foto o Analítica para revisar cada muestra.")

elif tab == "Espectral":
    st.subheader("Captura y Calibracion Espectral")
    img = st.file_uploader("Sube foto de tira o cubeta (JPG/PNG)", type=["jpg", "jpeg", "png"])
    ref_white = st.checkbox("Inclui referencia blanca en el encuadre", value=True)
    if img is not None:
        st.image(img, caption="Muestra cargada", use_container_width=True)
        if not ref_white:
            st.warning("Sin referencia blanca la lectura pierde precision. Activa calibracion manual.")
        st.success("Lectura lista para procesar (conecta aqui tu pipeline OpenCV/LAB).")
    else:
        st.caption("Aun no hay imagen cargada.")

elif tab == "Analítica":
    st.subheader("Historial y Perfil Bacteriologico")
    if sample_df.empty:
        st.warning("No hay registros disponibles.")
    else:
        for _, row in sample_df.iterrows():
            badge = "aq-ok" if row["Estado"] == "APTO" else "aq-warn"
            st.markdown(
                f"""
                <div class="aq-card">
                    <div class="aq-row"><b>{row["Muestra"]}</b><span class="{badge}">{row["Estado"]}</span></div>
                    <div style="margin-top:6px;font-size:13px;color:#c9d1d9;">
                        pH: <b>{row["pH"]}</b> | Turbidez: <b>{row["Turbidez (NTU)"]} NTU</b> | Coliformes: <b>{row["Coliformes"]}</b>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

elif tab == "Pagos":
    st.subheader("Planes y Verificacion")
    st.write("Plan Basico: historial local. Analisis detallado en imagen: $2. Plan Pro: PDF certificable y reportes por WhatsApp.")
    ref = st.text_input("Referencia o comprobante de pago")
    if st.button("Enviar para revision", use_container_width=True):
        if ref.strip():
            st.success(f"Comprobante {ref.strip()} registrado en estado pendiente.")
        else:
            st.error("Ingresa una referencia valida.")

elif tab == "Normas":
    st.subheader("Umbrales de Referencia")
    st.table(
        pd.DataFrame(
            [
                {"Parametro": "pH", "Rango sugerido": "6.5 - 8.5"},
                {"Parametro": "Turbidez", "Rango sugerido": "<= 5.0 NTU"},
                {"Parametro": "Coliformes", "Rango sugerido": "0 UFC / 100 mL"},
            ]
        )
    )

elif tab == "Contacto":
    st.subheader("Soporte Tecnico")
    st.write("Canal de soporte: [CONFIGURAR_WHATSAPP_O_CORREO_REAL]")
    st.caption("Incluye el ID de muestra y la captura del error al reportar.")
    
