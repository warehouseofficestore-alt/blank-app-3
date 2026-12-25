import streamlit as st
import pandas as pd

st.set_page_config(page_title="AquaCheck Advanced Lab", layout="centered")

SECTIONS = ["Inicio", "Espectral", "Analítica", "Pagos", "Normas", "Contacto"]
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "Inicio"

st.markdown(
    """
    <div style="padding:16px;border-radius:14px;background:linear-gradient(135deg,#0f2027,#203a43,#2c5364);border-left:4px solid #00d4ff;color:#fff;margin-bottom:12px;">
        <div style="font-size:20px;font-weight:800;">AQUACHECK // ADVANCED LAB</div>
        <div style="font-size:13px;opacity:0.9;">Plataforma de Certificacion Hidrica con Perfil Bacteriologico y Espectroscopia</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Navegacion coherente con st.session_state
cols = st.columns(3)
for idx, name in enumerate(SECTIONS):
    with cols[idx % 3]:
        is_active = st.session_state.active_tab == name
        if st.button(
            f"{'▸ ' if is_active else ''}{name}",
            key=f"nav_{name}",
            use_container_width=True,
            type="primary" if is_active else "secondary",
        ):
            st.session_state.active_tab = name
            st.rerun()

tab = st.session_state.active_tab

# Datos base seguros (evita pantallas vacias si aun no hay lecturas reales)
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
    c1, c2, c3 = st.columns(3)
    c1.metric("Muestras", len(sample_df))
    c2.metric("Aptas", int((sample_df["Estado"] == "APTO").sum()))
    c3.metric("Alertas", int((sample_df["Estado"] == "ALERTA").sum()))
    st.info("Selecciona Espectral para calibrar una captura o Analitica para revisar el historial.")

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
        st.caption("Aun no hay imagen cargada. Muestra de referencia desactivada.")

elif tab == "Analítica":
    st.subheader("Historial y Perfil Bacteriologico")
    if sample_df.empty:
        st.warning("No hay registros disponibles.")
    else:
        st.dataframe(sample_df, use_container_width=True, hide_index=True)
        st.line_chart(sample_df.set_index("Muestra")[["pH", "Turbidez (NTU)"]])

elif tab == "Pagos":
    st.subheader("Planes y Verificacion")
    st.write("Plan Basico: historial local. Plan Pro: PDF certificable y reportes por WhatsApp.")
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
    st.write("Canal de soporte: [CONFIGURAR_CORREO_O_WHATSAPP]")
    st.caption("Incluye el ID de muestra y la captura del error al reportar.")
    
        
