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
    .stApp {
        background: radial-gradient(circle at top right, #13293d 0%, #0b121a 55%, #070b10 100%);
        color: #f1f5f9;
    }
    .hero-box {
        background: linear-gradient(135deg, rgba(14, 165, 233, 0.18), rgba(16, 185, 129, 0.10));
        border: 1px solid rgba(125, 211, 252, 0.28);
        border-radius: 16px;
        padding: 18px;
        margin-bottom: 12px;
    }
    .hero-badge {
        display: inline-block;
        background: rgba(56, 189, 248, 0.16);
        color: #7dd3fc;
        font-size: 0.72rem;
        font-weight: 800;
        letter-spacing: 0.6px;
        padding: 4px 10px;
        border-radius: 999px;
        margin-bottom: 8px;
    }
    .hero-title {
        font-size: 1.48rem;
        font-weight: 900;
        line-height: 1.15;
        color: #ffffff;
        margin: 0 0 6px 0;
    }
    .hero-copy {
        color: #cbd5e1;
        font-size: 0.9rem;
        line-height: 1.4;
        margin: 0 0 10px 0;
    }
    .use-chips {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
    }
    .use-chip {
        background: rgba(15, 23, 42, 0.75);
        border: 1px solid rgba(148, 163, 184, 0.28);
        color: #e2e8f0;
        font-size: 0.72rem;
        font-weight: 600;
        padding: 3px 9px;
        border-radius: 999px;
    }
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 8px;
        margin-bottom: 12px;
    }
    .kpi-card {
        background: #f8fafc;
        color: #0f172a;
        border-radius: 10px;
        padding: 9px 10px;
        border-top: 3px solid #0284c7;
        min-width: 0;
    }
    .kpi-label {
        font-size: 0.64rem;
        font-weight: 800;
        text-transform: uppercase;
        color: #475569;
        line-height: 1.1;
        margin-bottom: 2px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .kpi-value {
        font-size: 1rem;
        font-weight: 900;
        color: #0f172a;
        line-height: 1.2;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .kpi-sub {
        font-size: 0.66rem;
        color: #0369a1;
        font-weight: 600;
        line-height: 1.15;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .preview-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 8px;
        margin-top: 10px;
        margin-bottom: 12px;
    }
    .preview-ok {
        background: rgba(16, 185, 129, 0.14);
        border: 1px solid rgba(52, 211, 153, 0.45);
        border-radius: 12px;
        padding: 11px 12px;
    }
    .preview-alert {
        background: rgba(239, 68, 68, 0.14);
        border: 1px solid rgba(248, 113, 113, 0.45);
        border-radius: 12px;
        padding: 11px 12px;
    }
    .preview-title {
        font-size: 0.82rem;
        font-weight: 800;
        color: #ffffff;
        margin-bottom: 3px;
    }
    .preview-text {
        font-size: 0.74rem;
        color: #cbd5e1;
        line-height: 1.3;
    }
    .cyber-card {
        background: rgba(15, 23, 42, 0.88);
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 14px;
        padding: 15px 16px;
        margin-bottom: 12px;
    }
    .stButton>button {
        background: linear-gradient(90deg, #0284c7 0%, #0ea5e9 100%);
        color: #ffffff;
        font-weight: 800;
        border-radius: 10px;
        padding: 10px 14px;
        border: none;
        width: 100%;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

MODO_CENTRO = "🏠 Centro de Control (Inicio)"
MODO_CAMARA = "📸 Visión de Campo (Espectral)"
MODO_PANEL = "🎛️ Panel Analítico Completo"
MODO_PAGOS = "💳 Certificación y Pagos"
MODO_PROTOCOLOS = "🌐 Protocolos Sanitarios"
MODO_CONTACTO = "📞 Contacto Corporativo"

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
    "modo_actual": MODO_CENTRO,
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
        return False, "Ingresa una referencia válida de al menos 4 caracteres."

    mail_user, mail_pass = obtener_credenciales_gmail()
    if not mail_user or not mail_pass:
        return (
            False,
            "Verificación automática no configurada aún en Secrets. Envía tu capture por WhatsApp para validar.",
        )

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
        return False, "No se encontró esa referencia en el correo todavía."
    except Exception:
        return False, "Error temporal al conectar con el correo. Intenta de nuevo o valida por WhatsApp."


def evaluar_muestra(ph, hardness, solids, turbidity, coliformes, lead):
    alertas = []
    acciones = []

    if not (6.5 <= ph <= 8.5):
        alertas.append("pH fuera de rango (6.5 - 8.5)")
        acciones.append("Ajustar pH con reductor o incrementador según prueba física.")
    if turbidity > 5.0:
        alertas.append("Turbidez alta (> 5.0 NTU)")
        acciones.append("Filtrar y clarificar antes de consumir.")
    if str(coliformes).lower() not in ["ausente (0 ufc)", "ausente", "negativo", "0"]:
        alertas.append("Posible presencia bacteriológica")
        acciones.append("Hervir, clorar o desinfectar y confirmar en laboratorio.")
    if lead > 0.01:
        alertas.append("Plomo por encima de 0.01 mg/L")
        acciones.append("Suspender consumo directo y usar filtración certificada.")
    if hardness > 300:
        alertas.append("Dureza alta")
        acciones.append("Evaluar ablandador para proteger tuberías y equipos.")

    if not alertas:
        return "PRE-APTO", "Clase A", "Mantener control preventivo y validar en laboratorio."
    return "ALERTA / NO APTO", "Clase D", " ".join(acciones)


opciones_menu = [
    MODO_CENTRO,
    MODO_CAMARA,
    MODO_PANEL,
    MODO_PAGOS,
    MODO_PROTOCOLOS,
    MODO_CONTACTO,
]

st.sidebar.markdown("### 🎛️ NÚCLEO OPERATIVO")
modo_app = st.sidebar.radio(
    "Seleccionar Módulo:",
    opciones_menu,
    index=opciones_menu.index(st.session_state["modo_actual"]),
)
st.session_state["modo_actual"] = modo_app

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
    "Aviso Legal: AquaCheck es una herramienta digital de pre-diagnóstico. "
    "Se requiere validación de laboratorio para confirmar potabilidad final."
)

if modo_app == MODO_CENTRO:
    st.markdown(
        """
        <div class="hero-box">
            <div class="hero-badge">AQUACHECK PRO</div>
            <h1 class="hero-title">Diagnóstico de agua claro y verificable</h1>
            <p class="hero-copy">
                Lectura óptica por cámara, evaluación de parámetros y reporte listo para compartir.
            </p>
            <div class="use-chips">
                <span class="use-chip">Hogares y tanques</span>
                <span class="use-chip">Piscinas</span>
                <span class="use-chip">Condominios</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">Certificado</div>
                <div class="kpi-value">3.00 USD</div>
                <div class="kpi-sub">Pago Móvil</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Duración</div>
                <div class="kpi-value">&lt; 2 min</div>
                <div class="kpi-sub">En navegador</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Salida</div>
                <div class="kpi-value">WhatsApp</div>
                <div class="kpi-sub">Reporte + TXT</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    b1, b2 = st.columns(2)
    with b1:
        if st.button("Analizar muestra ahora"):
            st.session_state["modo_actual"] = MODO_PANEL
            st.rerun()
    with b2:
        link_inv = quote("Revisa el estado de tu agua en minutos con AquaCheck desde el teléfono.")
        st.link_button("Compartir app", f"https://wa.me/?text={link_inv}")

    st.markdown(
        """
        <div class="preview-grid">
            <div class="preview-ok">
                <div class="preview-title">PRE-APTO // Clase A</div>
                <div class="preview-text">pH 6.5-8.5, turbidez &le; 5 NTU y sin coliformes. Control preventivo.</div>
            </div>
            <div class="preview-alert">
                <div class="preview-title">ALERTA // Acción inmediata</div>
                <div class="preview-text">Detecta desvíos críticos y sugiere filtración o corrección.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

elif modo_app == MODO_CAMARA:
    st.markdown(
        '<div class="cyber-card"><h3>📷 Captura Espectral</h3>'
        "<p>Toma una foto de la muestra con buena luz para ver su perfil RGB preliminar.</p></div>",
        unsafe_allow_html=True,
    )
    foto = st.camera_input("Sensor Óptico de Campo")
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
        if st.button("Ir al Panel Analítico"):
            st.session_state["modo_actual"] = MODO_PANEL
            st.rerun()

elif modo_app == MODO_PANEL:
    st.sidebar.header("Variables de Laboratorio")
    origenes = ["Agua Potable", "Piscina", "Tanque", "Industrial"]
    st.session_state["tipo_fuente"] = st.sidebar.selectbox(
        "Origen",
        origenes,
        index=origenes.index(st.session_state["tipo_fuente"])
        if st.session_state["tipo_fuente"] in origenes
        else 0,
    )
    st.session_state["ph"] = st.sidebar.slider("pH", 0.0, 14.0, float(st.session_state["ph"]))
    st.session_state["hardness"] = st.sidebar.number_input(
        "Dureza (mg/L)", 0.0, 500.0, float(st.session_state["hardness"])
    )
    st.session_state["solids"] = st.sidebar.number_input(
        "TDS (ppm)", 0.0, 50000.0, float(st.session_state["solids"])
    )
    st.session_state["turbidity"] = st.sidebar.slider(
        "Turbidez (NTU)", 0.0, 10.0, float(st.session_state["turbidity"])
    )
    col_opts = ["Ausente (0 UFC)", "Presente"]
    st.session_state["coliformes"] = st.sidebar.selectbox(
        "Coliformes",
        col_opts,
        index=col_opts.index(st.session_state["coliformes"])
        if st.session_state["coliformes"] in col_opts
        else 0,
    )
    st.session_state["lead"] = st.sidebar.number_input(
        "Plomo Pb (mg/L)", 0.0, 0.5, float(st.session_state["lead"]), format="%.3f"
    )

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
                "Parámetro": ["Origen", "pH", "Dureza", "TDS", "Turbidez", "Coliformes", "Plomo"],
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
        st.write(f"**Acción sugerida:** {accion}")
        st.write("Desbloquea el certificado oficial con referencia de pago por **3.00 USD**.")
        if st.button("Ir a Certificación y Pagos"):
            st.session_state["analisis_procesado"] = True
            st.session_state["modo_actual"] = MODO_PAGOS
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

elif modo_app == MODO_PAGOS:
    st.markdown('<div class="cyber-card"><h3>💳 Certificación y Pagos</h3></div>', unsafe_allow_html=True)

    st.info(
        "**Datos de Pago Móvil / Transferencia:**\n"
        "- Monto: **3.00 USD** (o equivalente en Bs a tasa oficial)\n"
        "- Titular: Richard Oscar Valdez Pereira\n"
        "- C.I.: `V 7.128.648` | Teléfono: `0424-4131429`\n"
        "- Provincial: `0108 0071 4301 0139 2896`\n"
        "- BDV: `01020327990000391573`"
    )

    ref_pago = st.text_input("Referencia de Pago Móvil", value=st.session_state["ref_aprobada"])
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
        f"AquaCheck Pre-Diagnóstico ({st.session_state['tipo_fuente']}): "
        f"Estado {estado} ({clase}). pH {st.session_state['ph']}, Turbidez {st.session_state['turbidity']} NTU. "
        f"Acción: {accion}"
    )
    wa_url = f"https://wa.me/?text={quote(resumen_wa)}"
    st.link_button("📲 Compartir resumen por WhatsApp", wa_url)

    if st.session_state["pago_aprobado"]:
        certificado = (
            "====================================================\n"
            "AQUACHECK PRO - CERTIFICADO DE PRE-DIAGNÓSTICO HÍDRICO\n"
            "====================================================\n"
            f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"Referencia: {st.session_state['ref_aprobada']}\n"
            f"Origen: {st.session_state['tipo_fuente']}\n"
            f"Estado: {estado} ({clase})\n"
            f"pH: {st.session_state['ph']} | Dureza: {st.session_state['hardness']} mg/L\n"
            f"TDS: {st.session_state['solids']} ppm | Turbidez: {st.session_state['turbidity']} NTU\n"
            f"Coliformes: {st.session_state['coliformes']} | Plomo: {st.session_state['lead']} mg/L\n"
            f"Recomendación: {accion}\n"
            "Aviso: Pre-diagnóstico digital; requiere validación de laboratorio.\n"
        )
        st.download_button(
            "📥 Descargar Certificado Oficial (.txt)",
            data=certificado,
            file_name="Certificado_AquaCheck_Pro.txt",
            mime="text/plain",
        )
    else:
        st.caption(
            f"Si el correo tarda, envía tu capture al WhatsApp +58 424 4131429 con tu referencia. "
            f"Link directo: https://wa.me/584244131429?text={quote('Hola, realicé un pago para AquaCheck. Ref: ' + (ref_pago or ''))}"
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
        "<p><b>Ubicación:</b> Valencia, Carabobo, Venezuela</p></div>",
        unsafe_allow_html=True,
    )
    
