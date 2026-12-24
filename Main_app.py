import email
import imaplib
import io
from datetime import datetime
from urllib.parse import quote

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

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
MODO_PAGOS = "💳 Reporte Visual y Pagos"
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
    "rgb_promedio": (14, 165, 233),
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
        return "PRE-APTO", "Clase A", "Mantener control preventivo y validar en laboratorio.", alertas
    return "ALERTA / NO APTO", "Clase D", " ".join(acciones), alertas


def _cargar_fuente(tamano, negrita=False):
    rutas = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if negrita else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if negrita else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for r in rutas:
        try:
            return ImageFont.truetype(r, tamano)
        except Exception:
            pass
    return ImageFont.load_default()


def generar_reporte_visual(
    tipo_fuente, ph, hardness, solids, turbidity, coliformes, lead, rgb_promedio, referencia="", marca_agua=False
):
    estado, clase, accion, alertas = evaluar_muestra(ph, hardness, solids, turbidity, coliformes, lead)

    ancho, alto = 1080, 1420
    img = Image.new("RGB", (ancho, alto), "#070d14")
    draw = ImageDraw.Draw(img, "RGBA")

    # Fondo degradado sutil posmoderno
    for y in range(alto):
        t = y / alto
        r = int(7 + (16 - 7) * t)
        g = int(13 + (32 - 13) * t)
        b = int(20 + (48 - 20) * t)
        draw.line([(0, y), (ancho, y)], fill=(r, g, b))

    # Acento geométrico superior
    color_acento = (16, 185, 129) if estado == "PRE-APTO" else (239, 68, 68)
    draw.ellipse([780, -140, 1220, 300], fill=(color_acento[0], color_acento[1], color_acento[2], 32))
    draw.ellipse([-120, 1080, 320, 1520], fill=(14, 165, 233, 28))

    f_badge = _cargar_fuente(22, True)
    f_titulo = _cargar_fuente(48, True)
    f_sub = _cargar_fuente(24, False)
    f_h2 = _cargar_fuente(26, True)
    f_txt = _cargar_fuente(21, False)
    f_num = _cargar_fuente(28, True)

    # Encabezado
    draw.rounded_rectangle([54, 48, 360, 92], radius=22, fill=(14, 165, 233, 45), outline=(56, 189, 248, 120), width=2)
    draw.text((78, 58), "AQUACHECK // REPORT", font=f_badge, fill="#7dd3fc")
    draw.text((54, 112), "Informe Espectroscópico Hídrico", font=f_titulo, fill="#ffffff")
    fecha_str = datetime.now().strftime("%Y-%m-%d  %H:%M")
    draw.text((54, 174), f"Origen: {tipo_fuente}   •   Fecha: {fecha_str}", font=f_sub, fill="#94a3b8")

    # Tarjeta de estado + ilustración de vaso/reservorio
    draw.rounded_rectangle([54, 224, 1026, 560], radius=28, fill=(15, 23, 42, 220), outline=(148, 163, 184, 55), width=2)

    # Vaso / reservorio estilizado
    vx1, vy1, vx2, vy2 = 104, 268, 314, 514
    draw.rounded_rectangle([vx1, vy1, vx2, vy2], radius=24, fill=(30, 41, 59, 180), outline=(226, 232, 240, 150), width=3)
    # Nivel de agua según estado y turbidez
    if estado == "PRE-APTO":
        agua_color = (14, 165, 233, 185) if turbidity <= 2.5 else (45, 212, 191, 175)
    else:
        agua_color = (245, 158, 11, 185) if turbidity > 5 else (239, 68, 68, 175)
    draw.rounded_rectangle([vx1 + 8, vy1 + 58, vx2 - 8, vy2 - 8], radius=18, fill=agua_color)
    # Onda superior y burbujas / partículas
    draw.ellipse([vx1 + 18, vy1 + 48, vx2 - 18, vy1 + 72], fill=(255, 255, 255, 70))
    num_part = int(min(18, max(3, turbidity * 2)))
    rng = np.random.default_rng(int(ph * 100 + turbidity * 10))
    for _ in range(num_part):
        px = int(rng.integers(vx1 + 26, vx2 - 26))
        py = int(rng.integers(vy1 + 86, vy2 - 24))
        pr = int(rng.integers(4, 9))
        draw.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(255, 255, 255, 115))
    draw.text((132, 524), "SIMULACIÓN ÓPTICA", font=_cargar_fuente(15, True), fill="#94a3b8")

    # Estado al lado derecho del vaso
    draw.rounded_rectangle([364, 272, 650, 322], radius=16, fill=(color_acento[0], color_acento[1], color_acento[2], 55), outline=color_acento, width=2)
    draw.text((388, 285), f"{estado}  •  {clase}", font=f_badge, fill="#ffffff")

    draw.text((364, 344), f"pH {ph:.1f}   |   Turbidez {turbidity:.1f} NTU", font=f_num, fill="#ffffff")
    draw.text((364, 392), f"Dureza: {hardness:.0f} mg/L   •   TDS: {solids:.0f} ppm", font=f_txt, fill="#cbd5e1")
    draw.text((364, 428), f"Plomo (Pb): {lead:.3f} mg/L   •   Coliformes: {coliformes}", font=f_txt, fill="#cbd5e1")
    r_avg, g_avg, b_avg = rgb_promedio
    draw.text((364, 470), "Firma espectral RGB:", font=f_txt, fill="#94a3b8")
    draw.rounded_rectangle([590, 470, 660, 496], radius=6, fill=(int(r_avg), int(g_avg), int(b_avg)))
    draw.text((674, 471), f"({int(r_avg)}, {int(g_avg)}, {int(b_avg)})", font=f_txt, fill="#e2e8f0")

    # Gráfico de barras de parámetros
    draw.rounded_rectangle([54, 590, 1026, 945], radius=24, fill=(15, 23, 42, 210), outline=(148, 163, 184, 45), width=2)
    draw.text((84, 616), "Perfil Gráfico de Parámetros vs. Rango Ideal", font=f_h2, fill="#ffffff")

    metricas = [
        ("pH", ph / 14.0, f"{ph:.1f}", 6.5 <= ph <= 8.5),
        ("Turbidez", min(1.0, turbidity / 10.0), f"{turbidity:.1f} NTU", turbidity <= 5.0),
        ("Dureza", min(1.0, hardness / 500.0), f"{hardness:.0f} mg/L", hardness <= 300.0),
        ("TDS", min(1.0, solids / 1000.0), f"{solids:.0f} ppm", solids <= 1000.0),
        ("Plomo", min(1.0, lead / 0.05), f"{lead:.3f} mg/L", lead <= 0.01),
    ]
    bx_start, bw_max = 260, 600
    by = 674
    for label, ratio, val_txt, ok in metricas:
        draw.text((84, by), label, font=f_txt, fill="#cbd5e1")
        draw.rounded_rectangle([bx_start, by + 4, bx_start + bw_max, by + 28], radius=12, fill=(30, 41, 59, 255))
        bar_w = max(18, int(bw_max * max(0.02, min(1.0, ratio))))
        b_col = (14, 165, 233) if ok else (239, 68, 68)
        draw.rounded_rectangle([bx_start, by + 4, bx_start + bar_w, by + 28], radius=12, fill=b_col)
        draw.text((bx_start + bw_max + 18, by), val_txt, font=f_txt, fill="#f8fafc")
        by += 50

    # Bloque de bacterias, trazas y recomendación
    draw.rounded_rectangle([54, 974, 1026, 1290], radius=24, fill=(15, 23, 42, 210), outline=(148, 163, 184, 45), width=2)
    draw.text((84, 1002), "Análisis de Bacterias, Trazas y Acción Sugerida", font=f_h2, fill="#ffffff")

    col_txt = "Negativo / Ausente (0 UFC)" if "ausente" in str(coliformes).lower() else "Alerta: posible presencia bacteriana"
    draw.text((84, 1054), f"• Bacteriológico (Coliformes): {col_txt}", font=f_txt, fill="#e2e8f0")
    traza_pb = "Dentro de límite (≤ 0.01 mg/L)" if lead <= 0.01 else "ALERTA: Plomo elevado (> 0.01 mg/L)"
    draw.text((84, 1092), f"• Trazas metálicas (Pb): {traza_pb}", font=f_txt, fill="#e2e8f0")
    draw.text((84, 1130), f"• Alertas detectadas: {len(alertas)}", font=f_txt, fill="#e2e8f0")

    # Envolver texto de recomendación
    palabras = f"Recomendación: {accion}".split()
    lineas, actual = [], ""
    for p in palabras:
        if len(actual + " " + p) <= 78:
            actual = (actual + " " + p).strip()
        else:
            lineas.append(actual)
            actual = p
    if actual:
        lineas.append(actual)
    ly = 1178
    for ln in lineas[:3]:
        draw.text((84, ly), ln, font=f_txt, fill="#7dd3fc")
        ly += 30

    # Pie
    ref_txt = f"Ref: {referencia}" if referencia else "Vista Previa Digital"
    draw.text((54, 1320), f"AquaCheck Pro  •  {ref_txt}", font=f_badge, fill="#64748b")
    draw.text(
        (54, 1356),
        "Pre-diagnóstico digital basado en lectura óptica y datos ingresados. Confirmar potabilidad en laboratorio.",
        font=_cargar_fuente(17, False),
        fill="#64748b",
    )

    if marca_agua:
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        f_wm = _cargar_fuente(68, True)
        odraw.text((190, 620), "VISTA PREVIA", font=f_wm, fill=(255, 255, 255, 55))
        odraw.text((150, 710), "REPORTE 2.00 USD", font=f_wm, fill=(56, 189, 248, 65))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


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
                Prueba tu muestra gratis desde el navegador. Si deseas la imagen visual HD con gráfico,
                simulación del agua y trazas, la descargas al final por 2.00 USD.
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
                <div class="kpi-label">Pre-diagnóstico</div>
                <div class="kpi-value">Gratis</div>
                <div class="kpi-sub">Sin registro</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Duración</div>
                <div class="kpi-value">&lt; 2 min</div>
                <div class="kpi-sub">En navegador</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Reporte HD</div>
                <div class="kpi-value">2.00 USD</div>
                <div class="kpi-sub">Imagen PNG</div>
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
        link_inv = quote("Revisa el estado de tu agua gratis en minutos con AquaCheck desde el teléfono.")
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
        "<p>Toma una foto de la muestra con buena luz para extraer su firma RGB e integrarla al reporte visual.</p></div>",
        unsafe_allow_html=True,
    )
    foto = st.camera_input("Sensor Óptico de Campo")
    if foto:
        img = Image.open(foto).convert("RGB")
        arr = np.array(img)
        a
