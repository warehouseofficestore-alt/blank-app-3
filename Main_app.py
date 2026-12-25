import datetime
import io
import numpy as np
from PIL import Image
import streamlit as st

st.set_page_config(
    page_title="AquaCheck",
    page_icon="💧",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# --- Estado inicial ---
if "historial" not in st.session_state:
    st.session_state["historial"] = []
if "plan" not in st.session_state:
    st.session_state["plan"] = "Gratis"
if "referencia_pendiente" not in st.session_state:
    st.session_state["referencia_pendiente"] = None

st.title("AquaCheck")
st.caption("Analisis rapido de agua desde tu movil")

# --- Menu de modulos operativos ---
tab_escaner, tab_historial, tab_reporte, tab_pro = st.tabs(
    ["Escaner", "Historial", "WhatsApp", "Plan Pro"]
)


def analizar_imagen(imagen: Image.Image) -> dict:
    """Analiza brillo y tono promedio de la zona central de la muestra."""
    img_rgb = imagen.convert("RGB")
    ancho, alto = img_rgb.size

    # Recorte central (40% del centro) para evitar bordes y sombras
    x1, x2 = int(ancho * 0.3), int(ancho * 0.7)
    y1, y2 = int(alto * 0.3), int(alto * 0.7)
    centro = np.array(img_rgb.crop((x1, y1, x2, y2)), dtype=np.float32)

    r, g, b = centro[:, :, 0].mean(), centro[:, :, 1].mean(), centro[:, :, 2].mean()
    brillo = float((r + g + b) / 3.0)

    # Validacion de luz para evitar falsas lecturas
    if brillo < 55:
        estado = "Revisar luz"
        nivel = "warning"
        accion = "La imagen esta muy oscura. Acercate a una fuente de luz blanca y repite la toma."
    elif brillo > 235:
        estado = "Revisar luz"
        nivel = "warning"
        accion = "Hay demasiado reflejo o sobreexposicion. Evita el flash directo y repite la toma."
    else:
        # Indicador preliminar de claridad / colorimetria basica
        saturacion = float(max(r, g, b) - min(r, g, b))
        if saturacion < 35 and b >= r:
            estado = "Apto (preliminar)"
            nivel = "success"
            accion = "Tono claro y estable. Mantener control rutinario y registrar en el historial."
        elif g > r + 15 and g > b + 10:
            estado = "No apto / Revisar"
            nivel = "error"
            accion = "Se detecta tono verdoso. Verificar nivel de cloro libre y filtracion."
        else:
            estado = "Precaucion"
            nivel = "warning"
            accion = "Variacion de color detectada. Confirmar con tira reactiva o repetir en fondo blanco."

    return {
        "fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "r": round(float(r), 1),
        "g": round(float(g), 1),
        "b": round(float(b), 1),
        "brillo": round(brillo, 1),
        "estado": estado,
        "nivel": nivel,
        "accion": accion,
    }


with tab_escaner:
    st.subheader("1. Captura la muestra")
    st.info("Coloca el recipiente o tira reactiva sobre un fondo blanco con buena luz natural.")

    metodo = st.radio(
        "Elige como cargar la imagen:",
        ["Usar camara", "Subir foto de galeria"],
        horizontal=True,
    )

    archivo_img = None
    if metodo == "Usar camara":
        archivo_img = st.camera_input("Toca para tomar la foto de la muestra")
    else:
        archivo_img = st.file_uploader(
            "Selecciona una foto (JPG o PNG)",
            type=["jpg", "jpeg", "png"],
        )

    if archivo_img is not None:
        bytes_img = archivo_img.getvalue()
        imagen = Image.open(io.BytesIO(bytes_img))
        st.image(imagen, caption="Muestra capturada", use_container_width=True)

        if st.button("Analizar muestra ahora", type="primary", use_container_width=True):
            resultado = analizar_imagen(imagen)
            st.session_state["historial"].insert(0, resultado)
            st.session_state["ultimo_resultado"] = resultado

            if resultado["nivel"] == "success":
                st.success(f"Estado: {resultado['estado']}")
            elif resultado["nivel"] == "error":
                st.error(f"Estado: {resultado['estado']}")
            else:
                st.warning(f"Estado: {resultado['estado']}")

            st.write(f"**Accion recomendada:** {resultado['accion']}")

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Brillo", resultado["brillo"])
            c2.metric("R", resultado["r"])
            c3.metric("G", resultado["g"])
            c4.metric("B", resultado["b"])
    else:
        st.caption("Esperando imagen para habilitar el analisis.")


with tab_historial:
    st.subheader("Historial de lecturas")
    if not st.session_state["historial"]:
        st.write("Aun no tienes lecturas guardadas. Realiza tu primer analisis en la pestana Escaner.")
    else:
        for idx, item in enumerate(st.session_state["historial"], start=1):
            with st.expander(f"{idx}. {item['fecha']} | {item['estado']}"):
                st.write(f"**Accion:** {item['accion']}")
                st.write(
                    f"Brillo: {item['brillo']} | RGB: ({item['r']}, {item['g']}, {item['b']})"
                )

        if st.button("Limpiar historial", use_container_width=True):
            st.session_state["historial"] = []
            st.rerun()


with tab_reporte:
    st.subheader("Compartir por WhatsApp")
    ultimo = st.session_state.get("ultimo_resultado")
    if ultimo:
        texto = (
            f"Reporte AquaCheck ({ultimo['fecha']})\n"
            f"Estado: {ultimo['estado']}\n"
            f"Accion: {ultimo['accion']}\n"
            f"RGB: ({ultimo['r']}, {ultimo['g']}, {ultimo['b']}) | Brillo: {ultimo['brillo']}\n"
            f"Prueba la app con mi codigo: AQUA-PRO"
        )
    else:
        texto = (
            "Estoy probando AquaCheck para revisar el estado del agua desde el movil. "
            "Usa mi codigo de referido: AQUA-PRO"
        )

    st.text_area("Copia y envia este mensaje:", value=texto, height=150)
    st.caption("Tip: envia el reporte a tus clientes o encargados para demostrar seguimiento.")


with tab_pro:
    st.subheader("Plan actual y activacion")
    st.metric("Plan", st.session_state["plan"])
    st.markdown(
        """
        **Beneficios Plan Pro:**
        - Analisis ilimitados y calibracion avanzada
        - Historial multi-sitio para piscinas o clientes
        - Reportes listos para enviar por WhatsApp
        """
    )

    with st.form("form_pago_pro"):
        referencia = st.text_input("Numero de referencia o comprobante de pago")
        enviar = st.form_submit_button("Registrar comprobante", use_container_width=True)
        if enviar:
            if referencia.strip():
                st.session_state["referencia_pendiente"] = referencia.strip()
                st.success("Comprobante registrado. Queda pendiente de verificacion manual.")
            else:
                st.error("Ingresa un numero de referencia valido.")

    if st.session_state["referencia_pendiente"]:
        st.info(f"Referencia en revision: {st.session_state['referencia_pendiente']}")
        
