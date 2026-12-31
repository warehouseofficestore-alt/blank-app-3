import io
import urllib.parse
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
import streamlit as st

st.set_page_config(
    page_title="AquaCheck Advanced Lab",
    layout="centered",
    initial_sidebar_state="collapsed",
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
    img = Image.new("RGB", (width, height), (8, 12, 18))
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, width, 110], fill=(15, 25, 38))
    draw.rectangle([0, 0, 10, height], fill=(0, 212, 255))

    draw.text((34, 24), "AQUACHECK // REPORTE DETALLADO", fill=(248, 250, 252))
    draw.text((34, 62), "Certificacion hidrica con perfil bacteriologico y espectroscopia", fill=(148, 163, 184))

    estado = str(row["estado"])
    badge_bg = (18, 60, 42) if estado == "APTO" else (66, 25, 20)
    badge_fg = (74, 222, 128) if estado == "APTO" else (248, 113, 113)
    draw.rounded_rectangle([680, 32, 860, 78], radius=16, fill=badge_bg)
    draw.text((732, 46), estado, fill=badge_fg)

    draw.rounded_rectangle([34, 134, 866, 212], radius=14, fill=(17, 22, 29), outline=(42, 54, 68))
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
        draw.rounded_rectangle([x, y, x + 264, y + 92], radius=12, fill=(17, 22, 29), outline=(42, 54, 68))
        draw.text((x + 18, y + 16), lbl, fill=(148, 163, 184))
        draw.text((x + 18, y + 48), val, fill=(248, 250, 252))

    draw.rounded_rectangle([34, 458, 866, 548], radius=14, fill=(13, 19, 28), outline=(42, 54, 68))
    draw.text((54, 476), "Accion recomendada:", fill=(56, 189, 248))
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
    .stApp { background-color: #070a0f; color: #e6edf3; }
    [data-testid="stSidebar"] { background-color: #0c1118; border-right: 1px solid #1f2937; }
    .block-container { padding-top: 2.1rem; padding-bottom: 4.5rem; max-width: 720px; }
    .aq-header {
        padding: 15px 17px;
        border-radius: 14px;
        background: linear-gradient(135deg, #0b1320 0%, #102033 100%);
        border: 1px solid rgba(0, 212, 255, 0.28);
        border-left: 4px solid #00d4ff;
        margin-bottom: 12px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
    }
    .aq-title {
        font-size: 18px;
        font-weight: 800;
        color: #f8fafc;
        margin: 0 0 4px 0;
        line-height: 1.2;
        letter-spacing: 0.02em;
    }
    .aq-sub { font-size: 12px; color: #94a3b8; margin: 0; line-height: 1.35; }
    .aq-kpi-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 8px;
        margin-bottom: 12px;
    }
    .aq-kpi {
        background: #0e141d;
        border: 1px solid #232d3b;
        border-radius: 12px;
        padding: 11px 8px;
        text-align: center;
    }
    .aq-kpi-val { font-size: 20px; font-weight: 800; color: #f8fafc; line-height: 1.1; }
    .aq-kpi-lbl { font-size: 11px; color: #8b949e; margin-top: 3px; }
    .aq-card {
        background: #0e141d;
        border: 1px solid #232d3b;
        border-radius: 12px;
        padding: 12px 14px;
        margin-bottom: 10px;
    }
    .aq-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    .aq-ok { background: #103324; color: #4ade80; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .aq-warn { background: #3b1714; color: #f87171; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .aq-muted { background: #17202c; color: #9ec5fe; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 600; }
    div.stButton > button {
        border-radius: 10px;
        border: 1px solid #2b384a;
        background-color: #111824;
        color: #f1f5f9;
        font-weight: 600;
    }
    div.stButton > button:hover { border-color: #00d4ff; }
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
    if total_count == 0 and st.button("Restaurar demos", use_container_width=True, key="sb_restore"):
        st.session_state.readings = [dict(r) for r in DEFAULT_READINGS]
        st.rerun()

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

    st.markdown(
        '<div class="aq-card"><div class="aq-row"><b>Estado de plan</b><span class="aq-muted">'
        + plan_estado
        + "</span></div>"
        '<div style="font-size:12px;color:#94a3b8;margin-top:4px;">'
        "Las muestras marcadas como (Demo) son de referencia hasta guardar una captura en Espectral."
        "</div></div>",
        unsafe_allow_html=True,
    )

    modulos_orden = [
        ("Espectral", "Modulo 2 · Captura", "Calibra con luz difusa y referencia blanca para estimar pH y turbidez."),
        ("Analitica", "Modulo 3 · Historial y Reporte", "Revisa muestras, alertas, resumen gratuito y reporte detallado ($2)."),
        ("Normas", "Modulo 4 · Referencia", "Validador interactivo de parametros y umbrales orientativos."),
    ]
    for name, tag, desc in modulos_orden:
        card_html = (
            '<div class="aq-card">'
            '<div class="aq-row"><b>' + name + '</b><span class="aq-muted">' + tag + "</span></div>"
            '<div style="font-size:12.5px;color:#94a3b8;margin-top:4px;">' + desc + "</div>"
            "</div>"
        )
        st.markdown(card_html, unsafe_allow_html=True)
        if st.button("Abrir " + name, use_container_width=True, key="open_" + name):
            go_to(name)

elif current_module == "Espectral":
    render_module_nav("Modulo Espectral", next_module="Analitica", next_label="Analitica")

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

            clean_sample = sample_id.strip() or f"M-{total_count + 1:02d}"
            if st.button("Guardar lectura y abrir Analitica", use_container_width=True, type="primary"):
                st.session_state.readings.append(
                    {
                        "muestra": clean_sample,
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
                st.session_state.pending_save_redirect = clean_sample
        except Exception as exc:
            st.error("No se pudo leer la imagen: " + str(exc))
    else:
        st.caption("Sube una captura para calcular metricas opticas preliminares.")

    if st.session_state.pending_save_redirect:
        sample_redirect = st.session_state.pending_save_redirect
        st.session_state.pending_save_redirect = None
        go_to("Analitica", sample_name=sample_redirect)

    if st.button("Consultar Normas de referencia", use_container_width=True):
        go_to("Normas")

elif current_module == "Analitica":
    render_module_nav("Modulo Analitica", next_module="Normas", next_label="Normas")

    col_f, col_d = st.columns([2.2, 1.3])
    with col_f:
        filtro = st.radio("Filtrar por estado", ["Todos", "APTO", "ALERTA"], horizontal=True)
    with col_d:
        has_demo = any("(Demo)" in str(r.get("muestra", "")) for r in st.session_state.readings)
        if has_demo:
            if st.button("Limpiar demos", use_container_width=True):
                st.session_state.readings = [
                    r for r in st.session_state.readings if "(Demo)" not in str(r.get("muestra", ""))
                ]
                st.rerun()
        elif not st.session_state.readings:
            if st.button("Restaurar demos", use_container_width=True):
                st.session_state.readings = [dict(r) for r in DEFAULT_READINGS]
                st.rerun()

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
        names = filtered["muestra"].tolist()
        default_idx = names.index(st.session_state.selected_sample_name) if st.session_state.selected_sample_name in names else 0
        selected_name = st.selectbox("Selecciona una muestra para el reporte", names, index=default_idx)
        st.session_state.selected_sample_name = selected_name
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
    with st.expander("Solicitar Reporte Detallado en Imagen ($2)", expanded=False):
        st.caption(
            "Estimación referencial; no sustituye un laboratorio certificado. "
            "Resumen gratuito arriba; para solicitar la tarjeta en imagen paga por Pago Móvil:"
        )
        pm_banco = st.secrets.get("PAGOMOVIL_BANCO", "Provincial") if hasattr(st, "secrets") else "Provincial"
        pm_cedula = st.secrets.get("PAGOMOVIL_CEDULA", "V-7.128.648") if hasattr(st, "secrets") else "V-7.128.648"
        pm_telefono = st.secrets.get("PAGOMOVIL_TELEFONO", "0424-413-1429") if hasattr(st, "secrets") else "0424-413-1429"
        st.info(f"Pago Móvil: {pm_banco} | C.I.: {pm_cedula} | {pm_telefono} | $2 o eq. Bs")

        with st.form(f"form_pago_img_{selected_name}", clear_on_submit=False):
            banco_origen = st.selectbox("Banco desde donde pagaste", ["Provincial", "BDV", "Otro"])
            ref = st.text_input("Referencia de pago", placeholder="Ej. REF-2026-0341", key=f"report_pay_ref_{selected_name}")
            monto_bs = st.text_input("Monto en Bs (opcional)", placeholder="Ej. 120.00")
            enviado = st.form_submit_button("Registrar pago y habilitar reporte ($2)", use_container_width=True, type="primary")

        if enviada:
            ref_limpia = ref.strip()
            if len(ref_limpia) < 4:
                st.error("Ingresa una referencia valida (minimo 4 caracteres).")
            else:
                import csv, os, urllib.parse
                from datetime import datetime

                reg = {
                    "fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "muestra": str(selected_name),
                    "banco_origen": banco_origen,
                    "referencia": ref_limpia,
                    "monto_bs": monto_bs.strip(),
                    "estado": "Aprobado automatico",
                    "correo": "warehouseofficestore@gmail.com",
                }
                ruta_csv = "solicitudes_imagen_aquacheck.csv"
                existe = os.path.exists(ruta_csv)
                with open(ruta_csv, "a", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=list(reg.keys()))
                    if not existe:
                        w.writeheader()
                    w.writerow(reg)

                st.session_state[f"pago_img_{selected_name}"] = reg
                st.session_state[f"reporte_listo_{selected_name}"] = True

    pago_guardado = st.session_state.get(f"pago_img_{selected_name}")
    if pago_guardado:
        st.success(
            f"Pago aceptado - {pago_guardado['banco_origen']} | Ref: {pago_guardado['referencia']}"
                    )
        try:
            img_bytes = build_detailed_report_card(
                sel_row,
                str(pago_guardado["referencia"]),
            )
            st.image(
                img_bytes,
                caption="Reporte detallado en imagen (generado automaticamente)",
                use_container_width=True,
            )
            st.download_button(
                "Descargar tarjeta PNG",
                data=img_bytes,
                file_name=f"{str(selected_name).replace(' ', '_')}_reporte.png",
                mime="image/png",
                key=f"dl_png_{selected_name}_{pago_guardado['referencia']}",
                use_container_width=True,
            )
        except Exception as exc:
            st.warning(f"No se pudo renderizar la tarjeta PNG: {exc}")
            
        )

        # Reporte detallado real armado con los datos medidos de sel_row
        estado_txt = str(sel_row.get("estado", "N/A"))
        ph_val = str(sel_row.get("ph", "N/A"))
        turb_val = str(sel_row.get("turbidez", "N/A"))
        dur_val = str(sel_row.get("dureza", "N/A"))
        tds_val = str(sel_row.get("tds", "N/A"))
        plomo_val = str(sel_row.get("plomo", "N/A"))
        colif_val = str(sel_row.get("coliformes", "N/A"))
        accion_val = str(sel_row.get("accion", "Verificar tratamiento segun norma."))

        diagnostico = (
            "Requiere intervencion inmediata antes de consumo o uso recreativo."
            if any(k in estado_txt.lower() for k in ["no apto", "critico", "alerta", "fuera"])
            else "Parametros dentro de rango referencial; mantener monitoreo."
        )

        reporte_detallado = (
            "AQUACHECK // REPORTE DETALLADO VERIFICADO\n"
            f"Fecha emision: {pago_guardado['fecha']}\n"
            f"Muestra: {pago_guardado['muestra']} | Estado: {estado_txt}\n"
            f"Referencia Pago Movil: {pago_guardado['referencia']} ({pago_guardado['banco_origen']})\n"
            "----------------------------------------\n"
            f"pH: {ph_val} | Turbidez: {turb_val} NTU | Dureza: {dur_val} mg/L\n"
            f"TDS: {tds_val} ppm | Plomo: {plomo_val} mg/L | Coliformes: {colif_val}\n"
            "----------------------------------------\n"
            f"Diagnostico: {diagnostico}\n"
            f"Accion recomendada: {accion_val}\n"
            "Nota: Estimacion referencial basada en captura; no sustituye ensayo de laboratorio."
        )

        st.markdown("### Reporte Detallado Emitido")
        st.code(reporte_detallado, language="text")

        st.download_button(
            "Descargar reporte detallado (.txt)",
            data=reporte_detallado.encode("utf-8"),
            file_name=f"{str(selected_name).replace(' ', '_')}_reporte_detallado.txt",
            mime="text/plain",
            use_container_width=True,
        )

        msg = urllib.parse.quote(
            f"AquaCheck Reporte | Muestra: {pago_guardado['muestra']} | "
            f"Ref: {pago_guardado['referencia']} | Estado: {estado_txt} | "
            f"Accion: {accion_val}"
        )
        st.link_button(
            "Compartir resumen por WhatsApp (+58 424 413 1429)",
            f"https://wa.me/584244131429?text={msg}",
            use_container_width=True,
        )
        
            
if current_module == "Normas": import normas_vista; normas_vista.mostrar_normas()


        
        
    


