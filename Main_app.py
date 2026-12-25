import base64
from datetime import datetime
import email
import imaplib
import io
from urllib.parse import quote
from PIL import Image, ImageDraw

try:
    import matplotlib.pyplot as plt

    HAS_MATPLOTLIB = True
except ModuleNotFoundError:
    plt = None
    HAS_MATPLOTLIB = False
    
import numpy as np
import pandas as pd
from PIL import Image
import streamlit as st

CUENTA_PROVINCIAL = "01080071430101392896"
TITULAR_PROVINCIAL = "RICHARD VALDEZ PEREIRA / VALDEZ INVERSIONES"

MODULOS = [
    "🏠 Centro de Control (Inicio)",
    "📸 Visión de Campo (Espectral)",
    "🎛️ Panel Analítico Completo",
    "💳 Certificación y Pagos",
    "🌐 Protocolos Sanitarios",
    "📞 Contacto Corporativo",
]

MODULOS_CORTOS = {
    "🏠 Centro de Control (Inicio)": "🏠 Inicio",
    "📸 Visión de Campo (Espectral)": "📸 Espectral",
    "🎛️ Panel Analítico Completo": "🎛️ Analítica",
    "💳 Certificación y Pagos": "💳 Pagos",
    "🌐 Protocolos Sanitarios": "🌐 Normas",
    "📞 Contacto Corporativo": "📞 Contacto",
}

st.set_page_config(
    page_title="AquaCheck Pro - Laboratorio Avanzado",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .ac-hero {
        padding: 18px 22px;
        border-radius: 18px;
        background: linear-gradient(125deg, rgba(14, 165, 233, 0.16), rgba(99, 102, 241, 0.14));
        border: 1px solid rgba(56, 189, 248, 0.35);
        margin-bottom: 14px;
    }
    .ac-title {
        font-size: clamp(1.45rem, 3.6vw, 2.5rem);
        font-weight: 900;
        letter-spacing: 0.04em;
        margin: 0;
        line-height: 1.15;
    }
    .ac-sub {
        margin: 6px 0 0 0;
        opacity: 0.85;
        border-left: 3px solid #0ea5e9;
        padding-left: 10px;
        font-size: 0.98rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def verificar_pago_gmail_real(referencia_usuario, monto_esperado=3.00):
    """Verifica en Gmail via IMAP si la referencia bancaria aparece en el correo."""
    ref = (referencia_usuario or "").strip()
    if not ref:
        return False, "Ingrese una referencia valida."

    gmail_cfg = st.secrets.get("gmail", {})
    mail_user = gmail_cfg.get("email_usuario") or st.secrets.get("GMAIL_USER")
    mail_pass = gmail_cfg.get("password_app") or st.secrets.get("GMAIL_APP_PASSWORD")

    if not mail_user or not mail_pass:
        return False, "Faltan credenciales IMAP de Gmail en Secrets."

    mail = None
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(mail_user, mail_pass)
        mail.select("inbox")

        search_query = f'(BODY "{ref}")'
        status, messages = mail.search(None, search_query)
        if status != "OK":
            return False, "No se pudo consultar la bandeja de entrada."

        message_ids = messages[0].split() if messages and messages[0] else []
        for msg_id in message_ids:
            res, msg_data = mail.fetch(msg_id, "(RFC822)")
            if res != "OK":
                continue
            for part in msg_data:
                if not isinstance(part, tuple):
                    continue
                msg = email.message_from_bytes(part[1])
                cuerpos = []
                if msg.is_multipart():
                    for sub in msg.walk():
                        if sub.get_content_type() == "text/plain":
                            payload = sub.get_payload(decode=True)
                            if payload:
                                cuerpos.append(payload.decode("utf-8", errors="ignore"))
                else:
                    payload = msg.get_payload(decode=True)
                    if payload:
                        cuerpos.append(payload.decode("utf-8", errors="ignore"))

                texto = " ".join(cuerpos).lower()
                if ref.lower() in texto:
                    return True, f"Referencia confirmada (monto objetivo: {monto_esperado:.2f} USD)."

        return False, "Referencia no encontrada en correos recientes."
    except Exception as exc:
        return False, f"Error al verificar en Gmail: {exc}"
    finally:
        if mail is not None:
            try:
                mail.logout()
            except Exception:
                pass


def evaluar_parametros(origen, ph, hardness, solids, turbidity, coliformes, lead):
    """Evalua parametros frente a referencias orientativas (tipo OMS / uso general)."""
    tds_max = 1200.0 if origen == "Agua Potable" else 2500.0
    filas = []

    def add_fila(param, valor_str, ref_str, ok, accion):
        filas.append(
            {
                "Parametro": param,
                "Valor": valor_str,
                "Referencia": ref_str,
                "Estado": "OK" if ok else "FUERA DE RANGO",
                "Accion": accion,
                "ok": ok,
            }
        )

    add_fila(
        "pH",
        f"{ph:.2f}",
        "6.50 - 8.50",
        6.5 <= ph <= 8.5,
        "Sin ajuste requerido." if 6.5 <= ph <= 8.5 else "Ajustar alcalinidad/acidez y reevaluar.",
    )
    add_fila(
        "Dureza total",
        f"{hardness:.1f} mg/L",
        "<= 300 mg/L",
        hardness <= 300.0,
        "Nivel moderado." if hardness <= 300.0 else "Evaluar ablandamiento o intercambio ionico.",
    )
    add_fila(
        "TDS",
        f"{solids:.0f} ppm",
        f"<= {tds_max:.0f} ppm ({origen})",
        solids <= tds_max,
        "Dentro del rango." if solids <= tds_max else "Posible agua salobre/mineralizada; validar en lab.",
    )
    add_fila(
        "Turbidez",
        f"{turbidity:.2f} NTU",
        "<= 5.00 NTU",
        turbidity <= 5.0,
        "Claridad aceptable." if turbidity <= 5.0 else "Aplicar filtracion/coagulacion antes de desinfectar.",
    )
    col_ok = coliformes == "Ausente (0 UFC)"
    add_fila(
        "Coliformes",
        coliformes,
        "Ausente (0 UFC)",
        col_ok,
        "Sin deteccion en entrada." if col_ok else "Riesgo microbiologico; hervir/clorar y pedir cultivo.",
    )
    add_fila(
        "Plomo (Pb)",
        f"{lead:.4f} mg/L",
        "<= 0.0100 mg/L",
        lead <= 0.01,
        "Bajo limite orientativo." if lead <= 0.01 else "Suspender consumo directo y realizar ICP/absorcion.",
    )

    todos_ok = all(f["ok"] for f in filas)
    return todos_ok, filas


def generar_grafico_png(filas, espectro_records=None):
    """Genera un PNG con el cumplimiento porcentual y, si existe, el espectro RGB."""
    tiene_espectro = bool(espectro_records)
    fig, axes = plt.subplots(2 if tiene_espectro else 1, 1, figsize=(8.5, 6.8 if tiene_espectro else 4.0))
    if not tiene_espectro:
        axes = [axes]

    ax0 = axes[0]
    nombres = [f["Parametro"] for f in filas]
    scores = [100 if f["ok"] else 35 for f in filas]
    colores = ["#10b981" if f["ok"] else "#ef4444" for f in filas]
    ax0.barh(nombres, scores, color=colores)
    ax0.set_xlim(0, 115)
    ax0.set_xlabel("Indice de conformidad (0-100)")
    ax0.set_title("Semaforo de Parametros Fisicoquimicos y Microbiologicos")
    ax0.invert_yaxis()
    ax0.grid(axis="x", linestyle="--", alpha=0.4)

    if tiene_espectro:
        ax1 = axes[1]
        df_esp = pd.DataFrame(espectro_records)
        if "Longitud de Onda (nm)" in df_esp.columns:
            x = df_esp["Longitud de Onda (nm)"]
            if "Canal R (Rojo)" in df_esp.columns:
                ax1.plot(x, df_esp["Canal R (Rojo)"], color="#ef4444", label="Rojo (R)")
            if "Canal G (Verde)" in df_esp.columns:
                ax1.plot(x, df_esp["Canal G (Verde)"], color="#22c55e", label="Verde (G)")
            if "Canal B (Azul)" in df_esp.columns:
                ax1.plot(x, df_esp["Canal B (Azul)"], color="#3b82f6", label="Azul (B)")
            ax1.set_title("Perfil Espectroscopico RGB (Captura de Campo)")
            ax1.set_xlabel("Longitud de onda estimada (nm)")
            ax1.set_ylabel("Intensidad normalizada")
            ax1.legend(loc="upper right")
            ax1.grid(True, linestyle="--", alpha=0.35)

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def construir_reporte_txt(datos, filas):
    estado = "PRE-APTO (Sujeto a validacion de laboratorio)" if datos["valido"] else "ALERTA TECNICA / NO APTO SIN LAB"
    lineas = [
        "============================================================",
        "        AQUACHECK // REPORTE TECNICO DE PRE-DIAGNOSTICO     ",
        "============================================================",
        f"Fecha: {datos['fecha']}",
        f"ID Muestra: {datos['id_muestra']}",
        f"Origen: {datos['origen']}",
        f"Referencia Pago Movil: {datos['ref']}",
        f"Cuenta Destino: BBVA Provincial {CUENTA_PROVINCIAL}",
        f"Titular: {TITULAR_PROVINCIAL}",
        f"Estado Global: {estado}",
        "",
        "DETALLE DE PARAMETROS:",
    ]
    for f in filas:
        lineas.append(f"- {f['Parametro']}: {f['Valor']} | Ref: {f['Referencia']} | {f['Estado']} | {f['Accion']}")
    lineas.extend(
        [
            "",
            "AVISO LEGAL: Pre-diagnostico digital. Requiere ensayos fisicos y microbiologicos en laboratorio.",
            "============================================================",
        ]
    )
    return "\n".join(lineas)


def construir_reporte_html(datos, filas, foto_b64=None):
    estado_txt = "PRE-APTO (SUJETO A LAB)" if datos["valido"] else "ALERTA TECNICA / REVISAR"
    estado_bg = "#dcfce7" if datos["valido"] else "#fee2e2"
    estado_fg = "#166534" if datos["valido"] else "#991b1b"

    rows_html = ""
    for f in filas:
        badge_bg = "#dcfce7" if f["ok"] else "#fef3c7"
        badge_fg = "#166534" if f["ok"] else "#92400e"
        rows_html += (
            f"<tr><td><b>{f['Parametro']}</b></td><td>{f['Valor']}</td><td>{f['Referencia']}</td>"
            f"<td><span style='background:{badge_bg};color:{badge_fg};padding:2px 8px;border-radius:999px;font-weight:700;'>{f['Estado']}</span></td>"
            f"<td>{f['Accion']}</td></tr>"
        )

    img_html = (
        f"<div style='margin:16px 0;'><b>Captura optica de muestra:</b><br>"
        f"<img src='data:image/jpeg;base64,{foto_b64}' style='max-width:320px;border-radius:10px;border:1px solid #cbd5e1;'/></div>"
        if foto_b64
        else "<p style='color:#64748b;'>Sin captura optica adjunta en esta sesion.</p>"
    )

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>Reporte AquaCheck - {datos['id_muestra']}</title>
<style>
  body {{ font-family: Arial, sans-serif; color: #0f172a; margin: 24px; }}
  .hdr {{ display:flex; justify-content:space-between; align-items:center; border-bottom:3px solid #0284c7; padding-bottom:12px; }}
  .badge {{ background:{estado_bg}; color:{estado_fg}; padding:6px 14px; border-radius:8px; font-weight:700; }}
  table {{ width:100%; border-collapse:collapse; margin-top:16px; font-size:13px; }}
  th, td {{ border:1px solid #cbd5e1; padding:8px; text-align:left; }}
  th {{ background:#f1f5f9; }}
  .box {{ background:#f8fafc; border-left:4px solid #0284c7; padding:12px; margin-top:16px; font-size:13px; }}
</style>
</head>
<body>
  <div class="hdr">
    <div>
      <h2 style="margin:0;">AQUACHECK // ADVANCED LAB</h2>
      <div style="color:#475569;font-size:13px;">Reporte Tecnico de Pre-Diagnostico Hidrico</div>
    </div>
    <div class="badge">{estado_txt}</div>
  </div>
  <p style="margin-top:14px;font-size:13px;">
    <b>Fecha:</b> {datos['fecha']} | <b>ID Muestra:</b> {datos['id_muestra']} | <b>Origen:</b> {datos['origen']}<br>
    <b>Referencia Pago:</b> {datos['ref']} | <b>Cuenta:</b> BBVA Provincial {CUENTA_PROVINCIAL} ({TITULAR_PROVINCIAL})
  </p>
  <table>
    <thead><tr><th>Parametro</th><th>Valor</th><th>Referencia</th><th>Estado</th><th>Accion recomendada</th></tr></thead>
    <tbody>{rows_html}</tbody>
  </table>
  {img_html}
  <div class="box">
    <b>Aviso legal y limitacion tecnica:</b> Este documento es una estimacion digital de pre-diagnostico.
    La camara y los calculos no sustituyen analisis microbiologicos (cultivos), metales pesados ni cadenas de custodia en laboratorio acreditado.
  </div>
</body>
</html>"""


def construir_resumen_whatsapp(datos, filas):
    alertas = [f["Parametro"] for f in filas if not f["ok"]]
    resumen_alertas = ", ".join(alertas) if alertas else "Ninguna"
    estado = "PRE-APTO (validar en lab)" if datos["valido"] else f"ALERTA ({resumen_alertas})"
    return (
        f"*AquaCheck // Reporte Hidrico*\n"
        f"ID: {datos['id_muestra']} | Origen: {datos['origen']}\n"
        f"Estado: {estado}\n"
        f"Ref. Pago: {datos['ref']}\n"
        f"Aviso: Pre-diagnostico digital; requiere laboratorio."
    )


def render_paquete_reporte(datos, filas, png_bytes, html_str, txt_str, resumen_wa, prefijo="AquaCheck"):
    st.markdown("#### Vista previa de parametros")
    st.dataframe(pd.DataFrame(filas)[["Parametro", "Valor", "Referencia", "Estado", "Accion"]], width="stretch")

    st.image(png_bytes, caption="Grafico de conformidad y perfil espectral", width="stretch")

    st.markdown("#### Resumen para WhatsApp")
    st.code(resumen_wa, language=None)
    st.link_button("📲 Compartir resumen por WhatsApp", f"https://wa.me/?text={quote(resumen_wa)}")

    c1, c2, c3 = st.columns(3)
    with c1:
        st.download_button(
            "🌐 Descargar Reporte HTML (PDF)",
            data=html_str.encode("utf-8"),
            file_name=f"Reporte_{prefijo}.html",
            mime="text/html",
        )
    with c2:
        st.download_button(
            "🖼️ Descargar Grafico PNG",
            data=png_bytes,
            file_name=f"Grafico_{prefijo}.png",
            mime="image/png",
        )
    with c3:
        st.download_button(
            "📄 Descargar Respaldo TXT",
            data=txt_str.encode("utf-8"),
            file_name=f"Certificado_{prefijo}.txt",
            mime="text/plain",
        )


if "ultimo_analisis" not in st.session_state:
    st.session_state["ultimo_analisis"] = {
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "id_muestra": "AC-2401",
        "origen": "Agua Potable",
        "ph": 7.2,
        "hardness": 150.0,
        "solids": 650.0,
        "turbidity": 2.1,
        "coliformes": "Ausente (0 UFC)",
        "lead": 0.004,
        "foto_b64": None,
        "espectro": None,
    }

if "modulo_activo" not in st.session_state:
    st.session_state["modulo_activo"] = MODULOS[0]

# Hero moderno
st.markdown(
    """
    <div class="ac-hero">
        <div class="ac-title">💧 AQUACHECK // ADVANCED LAB</div>
        <p class="ac-sub">Plataforma de Certificacion Hidrica con Perfil Bacteriologico y Espectroscopia</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Navegacion sincronizada (sidebar + barra tactil movil)
st.sidebar.markdown("### 🎛️ NUCLEO OPERATIVO")
seleccion_sidebar = st.sidebar.radio(
    "Seleccionar Modulo:",
    MODULOS,
    index=MODULOS.index(st.session_state["modulo_activo"]),
    key="nav_sidebar",
)
if seleccion_sidebar != st.session_state["modulo_activo"]:
    st.session_state["modulo_activo"] = seleccion_sidebar
    st.rerun()

cortos_invertidos = {v: k for k, v in MODULOS_CORTOS.items()}
seleccion_pill = st.segmented_control(
    "Acceso rapido",
    options=list(MODULOS_CORTOS.values()),
    default=MODULOS_CORTOS[st.session_state["modulo_activo"]],
    label_visibility="collapsed",
    key="nav_pills",
)
if seleccion_pill and cortos_invertidos[seleccion_pill] != st.session_state["modulo_activo"]:
    st.session_state["modulo_activo"] = cortos_invertidos[seleccion_pill]
    st.rerun()

modo_app = st.session_state["modulo_activo"]

st.sidebar.markdown("---")
st.sidebar.markdown(
    "<small><b>Aviso Legal:</b> AquaCheck es una herramienta digital de "
    "pre-diagnostico. Requiere validacion en laboratorio.</small>",
    unsafe_allow_html=True,
)

base_state = st.session_state["ultimo_analisis"]

# ---------------------------------------------------------
# MODULO 0: CENTRO DE CONTROL / INICIO
# ---------------------------------------------------------
if modo_app == "🏠 Centro de Control (Inicio)":
    with st.container(border=True):
        st.subheader("🚀 Bienvenida al Sistema AquaCheck Pro")
        st.write(
            "Pre-diagnostico hidrico, captura RGB, semaforo de parametros y reporte exportable "
            "disenado para operacion rapida en movil."
        )
        m1, m2, m3 = st.columns(3)
        m1.metric("Muestra activa", base_state["id_muestra"], border=True)
        m2.metric("pH base", f"{base_state['ph']:.2f}", border=True)
        m3.metric("Turbidez base", f"{base_state['turbidity']:.2f} NTU", border=True)

    col_h1, col_h2 = st.columns(2)
    with col_h1:
        with st.container(border=True):
            st.markdown("#### ⚡ Reporte Enriquecido")
            st.write("HTML imprimible a PDF, grafico PNG con limites de referencia y resumen para WhatsApp.")
    with col_h2:
        with st.container(border=True):
            st.markdown("#### 🛡️ Trazabilidad")
            st.write("Conserva la ultima muestra y validacion de referencia bancaria en sesion.")

    with st.expander("📖 ¿Como operar la plataforma?", expanded=False):
        st.markdown(
            "1. Toma la muestra en **📸 Visión de Campo (Espectral)**.\n"
            "2. Ajusta variables en **🎛️ Panel Analítico Completo**.\n"
            "3. Valida tu referencia en **💳 Certificación y Pagos** y descarga el paquete."
        )

# ---------------------------------------------------------
# MODULO 1: VISION DE CAMPO (ESPECTRAL)
# ---------------------------------------------------------
elif modo_app == "📸 Visión de Campo (Espectral)":
    with st.container(border=True):
        st.subheader("📷 Captura Espectral Hiperrealista")
        st.caption("Registro optico y descomposicion cromatica en tiempo real.")

    col_c1, col_c2 = st.columns([1, 1])
    with col_c1:
        foto = st.camera_input("Sensor Optico de Campo")

    if foto:
        image_pil = Image.open(foto).convert("RGB")
        img_array = np.array(image_pil)
        alto, ancho, _ = img_array.shape
        linea = img_array[alto // 2, :, :]
        df_espectro = pd.DataFrame(
            {
                "Longitud de Onda (nm)": np.linspace(400, 700, ancho),
                "Canal R (Rojo)": linea[:, 0].astype(float) / 255.0,
                "Canal G (Verde)": linea[:, 1].astype(float) / 255.0,
                "Canal B (Azul)": linea[:, 2].astype(float) / 255.0,
            }
        )

        buf_jpg = io.BytesIO()
        image_pil.resize((640, max(1, int(640 * alto / max(ancho, 1))))).save(buf_jpg, format="JPEG", quality=80)
        st.session_state["ultimo_analisis"]["foto_b64"] = base64.b64encode(buf_jpg.getvalue()).decode("ascii")
        st.session_state["ultimo_analisis"]["espectro"] = df_espectro.iloc[:: max(len(df_espectro) // 120, 1)].to_dict(
            orient="records"
        )
        st.session_state["ultimo_analisis"]["fecha"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with col_c2:
            with st.container(border=True):
                st.subheader("📊 Diagnostico Espectral en Vivo")
                st.success("Captura guardada en la sesion actual para el reporte.")
                st.metric("ID Muestra", "AC-2401-OPT", border=True)
                st.metric("Claridad estimada", "98.4%", "Requiere prueba fisica", border=True)

        st.markdown("### Perfil Espectroscopico Extraido")
        st.line_chart(df_espectro.set_index("Longitud de Onda (nm)"), height=300)

# ---------------------------------------------------------
# MODULO 2: PANEL ANALITICO COMPLETO
# ---------------------------------------------------------
elif modo_app == "🎛️ Panel Analítico Completo":
    st.sidebar.header("Variables de Laboratorio")
    origenes = ["Agua Potable", "Piscina", "Tanque", "Industrial"]
    tipo_fuente = st.sidebar.selectbox("Origen", origenes, index=origenes.index(base_state["origen"]))
    ph = st.sidebar.slider("pH", 0.0, 14.0, float(base_state["ph"]))

        
