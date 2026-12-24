import email
import imaplib
from datetime import datetime
from urllib.parse import quote

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image

st.set_page_config(
    page_title="AquaCheck Pro - Laboratorio Avanzado",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: linear-gradient(135deg, #0d1117 0%, #161b22 100%); color: #c9d1d9; }
    .cyber-title { font-size: 2.4rem; font-weight: 900; background: linear-gradient(90deg, #00f0ff, #7000ff); -webkit-background-clip: text; -webkit-text-fill-color: transparent; text-transform: uppercase; letter-spacing: 1.5px; margin-bottom: 0px; }
    .cyber-subtitle { color: #8b949e; font-size: 1.05rem; border-left: 3px solid #00f0ff; padding-left: 10px; margin-bottom: 24px; }
    .cyber-card { background: rgba(22, 27, 34, 0.9); border: 1px solid #30363d; border-radius: 14px; padding: 20px; margin-bottom: 16px; }
    .stButton>button { background: linear-gradient(90deg, #00f0ff 0%, #0077ff 100%); color: #0d1117; font-weight: 800; border-radius: 8px; padding: 10px 18px; width: 100%; }
    </style>
    """,
    unsafe_allow_html=True,
)

# Estado inicial seguro para evitar errores si cambian de modulo
defaults = {
    "tipo_fuente": "Agua Potable",
    "ph": 7.2,
    "hardness": 150.0,
    "solids": 500.0,
    "turbidity": 2.0,
    "coliformes": "Ausente (0 UFC)",
    "lead": 0.005,
    "pago_aprobado": False,
    "ref_aprobada": "",
    "analisis_procesado": False,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def obtener_credenciales_gmail():
    gmail_cfg = st.secrets.get("gmail", {})
    user = gmail_cfg.get("email_usuario") or st.secrets.get("GMAIL_USER")
    password = gmail_cfg.get("password_app") or st.secrets.get("GMAIL_APP_PASSWORD")
    return user, password


def verificar_pago_gmail_imap(referencia_usuario: str) -> tuple[bool, str]:
    ref = (referencia_usuario or "").strip()
    if len(ref) < 4:
        return False, "Ingresa una referencia valida de al menos 4 caracteres."

    mail_user, mail_pass = obtener_credenciales_gmail()
    if not mail_user or not mail_pass:
        return False, "Verificacion automatica no configurada aun en Secrets. Envia tu capture por WhatsApp para validar."

    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com", timeout=15)
        mail.login(mail_user, mail_pass)
        mail.select("inbox")

        status, messages = mail.search(None, f'(BODY "{ref}")')
        if status != "OK":
            mail.logout()
            return False, "No se pudo consultar la bandeja en este momento."

        msg_ids = messages[0].split()
        for msg_id in reversed(msg_ids[-15:]):
            res, msg_data = mail.fetch(msg_id, "(RFC822)")
            if res != "OK":
                continue
            for part in msg_data:
                if isinstance(part, tuple):
                    msg = email.message_from_bytes(part[1])
                    cuerpo = ""
                    if msg.is_multipart():
                        for p in msg.walk():
                            if p.get_content_type() == "text/plain":
                                payload = p.get_payload(decode=True)
                                if payload:
                                    cuerpo += payload.decode(errors="ignore").lower()
                    else:
                        payload = msg.get_payload(decode=True)
                        if payload:
                            cuerpo = payload.decode(errors="ignore").lower()
                    if ref.lower() in cuerpo:
                        mail.logout()
                        return True, "Pago verificado en correo."

        mail.logout()
        return False, "No se encontro esa referencia en el correo todavia."
    except Exception:
        return False, "Error temporal al conectar con el correo. Intenta de nuevo o valida por WhatsApp."


def evaluar_muestra(ph, hardness, solids, turbidity, coliformes, lead):
    alertas = []
    acciones = []

    if not (6.5 <= ph <= 8.5):
        alertas.append("pH fuera de rango (6.5 - 8.5)")
        acciones.append("Ajustar pH con reductor o incrementador segun prueba fisica.")
    if turbidity > 5.0:
        alertas.append("Turbidez alta (> 5.0 NTU)")
        acciones.append("Filtrar y clarificar antes de consumir.")
    if str(coliformes).lower() not in ["ausente (0 ufc)", "ausente", "negativo", "0"]:
        alertas.append("Posible presencia bacteriologica")
        acciones.append("Hervir, clorar o desinfectar y confirmar en laboratorio.")
    if lead > 0.01:
        alertas.append("Plomo por encima de 0.01 mg/L")
        acciones.append("Suspender consumo directo y usar filtracion certificada.")
    if hardness > 300:
        alertas.append("Dureza alta")
        acciones.append("Evaluar ablandador para proteger tuberias y equipos.")

    if not alertas:
        return "PRE-APTO", "Clase A", "Mantener control preventivo y validar en laboratorio."
    return "ALERTA / NO APTO", "Clase D", " ".join(acciones)


st.markdown('<p class="cyber-title">💧 AquaCheck // Advanced Lab</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="cyber-subtitle">Pre-diagnostico hidrico, espectroscopia movil y certificacion rapida</p>',
    unsafe_allow_html=True,
)

MODO_CENTRO = "🏠 Centro de Control (Inicio)"
MODO_CAMARA = "📸 Visión de Campo (Espectral)"
MODO_PANEL = "🎛️ Panel Analítico Completo"
MODO_PAGOS = "💳 Certificación y Pagos"
MODO_PROTOCOLOS = "🌐 Protocolos Sanitarios"
MODO_CONTACTO = "📞 Contacto Corporativo"

st.sidebar.markdown("### 🎛️ NÚCLEO OPERATIVO")
modo_app = st.sidebar.radio(
    "Seleccionar Módulo:",
    [MODO_CENTRO, MODO_CAMARA, MODO_PANEL, MODO_PAGOS, MODO_PROTOCOLOS, MODO_CONTACTO],
)

# Acceso admin oculto tras clave en Secrets (nunca visible para clientes)
admin_pin_secreto = st.secrets.get("ADMIN_PIN", "")
if admin_pin_secreto:
    with st.sidebar.expander("Soporte / Admin"):
        pin_ingresado = st.text_input("PIN", type="password")
        if pin_ingresado == str(admin_pin_secreto):
            st.session_state["pago_aprobado"] = True
            st.session_state["ref_aprobada"] = "ADMIN-VALIDADO"
            st.success("Acceso liberado.")

st.sidebar.markdown("---")
st.sidebar.caption(
    "Aviso Legal: AquaCheck es una herramienta digital de pre-diagnostico. "
    "Se requiere validacion de laboratorio para confirmar potabilidad final."
)

if modo_app == MODO_CENTRO:
    st.markdown(
        '<div class="cyber-card"><h3>🚀 Diagnostico de agua en minutos</h3>'
        "<p>Revisa tu agua con camara o parametros, recibe una recomendacion clara y descarga tu certificado por <b>3.00 USD</b>.</p></div>",
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns(3)
    c1.metric("Plan por reporte", "3.00 USD", "Pago Movil / Ref")
    c2.metric("Tiempo estimado", "< 2 min", "Flujo movil")
    c3.metric("Compartir", "WhatsApp", "Listo para clientes")

elif modo_app == MODO_CAMARA:
    st.markdown(
        '<div class="cyber-card"><h3>📷 Captura Espectral</h3>'
        "<p>Toma una foto de la muestra con buena luz para ver su perfil RGB preliminar.</p></div>",
        unsafe_allow_html=True,
    )
    foto = st.camera_input("Sensor Optico de Campo")
    if foto:
        img = Image.open(foto).convert("RGB")
        arr = np.array(img)
        alto, ancho, _ = arr.shape
        linea = arr[alto // 2, :, :] / 255.0
        df_esp = pd.DataFrame(
            {
                "Longitud de Onda (nm)": np.linspace(400, 700, ancho),
                "Rojo": linea[:, 0],
                "Verde": linea[:, 1],
                "Azul": linea[:, 2],
            }
        ).set_index("Longitud de Onda (nm)")
        st.line_chart(df_esp, height=280)
        st.info("Vista previa optica lista. Pasa al Panel Analitico para emitir tu reporte.")

elif modo_app == MODO_PANEL:
    st.sidebar.header("Variables de Laboratorio")
    st.session_state["tipo_fuente"] = st.sidebar.selectbox(
        "Origen", ["Agua Potable", "Piscina", "Tanque", "Industrial"], index=0
    )
    st.session_state["ph"] = st.sidebar.slider("pH", 0.0, 14.0, float(st.session_state["ph"]))
    st.session_state["hardness"] = st.sidebar.number_input("Dureza (mg/L)", 0.0, 500.0, float(st.session_state["hardness"]))
    st.session_state["solids"] = st.sidebar.number_input("TDS (ppm)", 0.0, 50000.0, float(st.session_state["solids"]))
    st.session_state["turbidity"] = st.sidebar.slider("Turbidez (NTU)", 0.0, 10.0, float(st.session_state["turbidity"]))
    st.session_state["coliformes"] = st.sidebar.selectbox(
        "Coliformes", ["Ausente (0 UFC)", "Presente"], index=0
    )
    st.session_state["lead"] = st.sidebar.number_input("Plomo Pb (mg/L)", 0.0, 0.5, float(st.session_state["lead"]), format="%.3f")

    estado, clase, accion = evaluar_muestra(
        st.session_state["ph"],
        st.session_state["hardness"],
        st.session_state["solids"],
        st.session_state["turbidity"],
        st.session_state["coliformes"],
        st.session_state["lead"],
    )

    col_a, col_b = st.columns([1.4, 1])
    with col_a:
        df_res = pd.DataFrame(
            {
                "Parametro": ["Origen", "pH", "Dureza", "TDS", "Turbidez", "Coliformes", "Plomo"],
                "Valor": [
                    st.session_state["tipo_fuente"],
                    st.session_state["ph"],
                    st.session_state["hardness"],
                    st.session_state["solids"],
                    st.session_state["turbidity"],
                    st.session_state["coliformes"],
                    st.session_state["lead"],
                ],
            }
        )
        st.dataframe(df_res, use_container_width=True)

    with col_b:
        st.markdown('<div class="cyber-card">', unsafe_allow_html=True)
        if estado == "PRE-APTO":
            st.success(f"Estado: {estado} ({clase})")
        else:
            st.error(f"Estado: {estado} ({clase})")
        st.write(f"**Accion sugerida:** {accion}")
        st.write("Desbloquea el certificado oficial con referencia de pago por **3.00 USD**.")
        if st.button("Ir a Certificacion y Pagos"):
            st.session_state["analisis_procesado"] = True
            st.info("Selecciona '💳 Certificación y Pagos' en el menu lateral.")
        st.markdown("</div>", unsafe_allow_html=True)

elif modo_app == MODO_PAGOS:
    st.markdown('<div class="cyber-card"><h3>💳 Certificación y Pagos</h3></div>', unsafe_allow_html=True)

    st.info(
        "**Datos de Pago Movil / Transferencia:**\n"
        "- Monto: **3.00 USD** (o equivalente en Bs a tasa oficial)\n"
        "- Titular: Richard Oscar Valdez Pereira\n"
        "- C.I.: `V 7.128.648` | Telefono: `0424-4131429`\n"
        "- Provincial: `0108 0071 4301 0139 2896`\n"
        "- BDV: `01020327990000391573`"
    )

    ref_pago = st.text_input("Referencia de Pago Movil", value=st.session_state["ref_aprobada"])
    if st.button("Verificar Pago Nacional"):
        ok, msg = verificar_pago_gmail_imap(ref_pago)
        if ok:
            st.session_state["pago_aprobado"] = True
            st.session_state["ref_aprobada"] = ref_pago.strip()
            st.success(msg)
        else:
            st.warning(msg)

    estado, clase, accion = evaluar_muestra(
        st.session_state["ph"],
        st.session_state["hardness"],
        st.session_state["solids"],
        st.session_state["turbidity"],
        st.session_state["coliformes"],
        st.session_state["lead"],
    )

    resumen_wa = (
        f"AquaCheck Pre-Diagnostico ({st.session_state['tipo_fuente']}): "
        f"Estado {estado} ({clase}). pH {st.session_state['ph']}, Turbidez {st.session_state['turbidity']} NTU. "
        f"Accion: {accion}"
    )
    wa_url = f"https://wa.me/?text={quote(resumen_wa)}"
    st.link_button("📲 Compartir resumen por WhatsApp", wa_url)

    if st.session_state["pago_aprobado"]:
        certificado = (
            "====================================================\n"
            "AQUACHECK PRO - CERTIFICADO DE PRE-DIAGNOSTICO HIDRICO\n"
            "====================================================\n"
            f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"Referencia: {st.session_state['ref_aprobada']}\n"
            f"Origen: {st.session_state['tipo_fuente']}\n"
            f"Estado: {estado} ({clase})\n"
            f"pH: {st.session_state['ph']} | Dureza: {st.session_state['hardness']} mg/L\n"
            f"TDS: {st.session_state['solids']} ppm | Turbidez: {st.session_state['turbidity']} NTU\n"
            f"Coliformes: {st.session_state['coliformes']} | Plomo: {st.session_state['lead']} mg/L\n"
            f"Recomendacion: {accion}\n"
            "Aviso: Pre-diagnostico digital; requiere validacion de laboratorio.\n"
        )
        st.download_button(
            "📥 Descargar Certificado Oficial (.txt)",
            data=certificado,
            file_name="Certificado_AquaCheck_Pro.txt",
            mime="text/plain",
        )
    else:
        st.caption(
            f"Si el correo tarda, envia tu capture al WhatsApp +58 424 4131429 con tu referencia. "
            f"Link directo: https://wa.me/584244131429?text={quote('Hola, realice un pago para AquaCheck. Ref: ' + (ref_pago or ''))}"
        )

elif modo_app == MODO_PROTOCOLOS:
    st.markdown(
        '<div class="cyber-card"><h4>Estándares de Referencia</h4>'
        "<p>• <b>pH:</b> 6.5 a 8.5<br>• <b>Turbidez:</b> <= 5.0 NTU<br>• <b>Coliformes:</b> 0 UFC</p></div>",
        unsafe_allow_html=True,
    )

else:
    st.markdown(
        '<div class="cyber-card"><p><b>WhatsApp:</b> +58 424 4131429</p>'
        "<p><b>Correos:</b> warehouseofficestore@gmail.com | valdezinversionesships@gmail.com</p>"
        "<p><b>Ubicacion:</b> Valencia, Carabobo, Venezuela</p></div>",
        unsafe_allow_html=True,
    )
    
 
        

        
            
