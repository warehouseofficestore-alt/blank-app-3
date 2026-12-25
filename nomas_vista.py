import streamlit as st

NORMAS = {
    "Agua Potable (OMS)": {
        "ph": ("pH", 6.5, 8.5, "Ajustar alcalinidad o aireacion."),
        "turbidez": ("Turbidez (NTU)", 0.0, 5.0, "Filtrar y repetir lectura."),
        "tds": ("TDS (ppm)", 0.0, 500.0, "Revisar osmosis o dilucion."),
        "dureza": ("Dureza (mg/L)", 0.0, 200.0, "Evaluar ablandamiento."),
        "plomo": ("Plomo (mg/L)", 0.0, 0.01, "Restringir consumo y revisar tuberias."),
        "coliformes": ("Coliformes (UFC/100mL)", 0.0, 0.0, "Cloracion de choque y nueva toma."),
    },
    "Piscina": {
        "ph": ("pH", 7.2, 7.8, "Ajustar pH por etapas."),
        "turbidez": ("Turbidez (NTU)", 0.0, 2.0, "Retrolavar filtro y flocular."),
        "tds": ("TDS (ppm)", 0.0, 1500.0, "Renovar agua parcialmente."),
        "dureza": ("Dureza calcica (mg/L)", 150.0, 400.0, "Balancear calcio."),
        "plomo": ("Plomo (mg/L)", 0.0, 0.01, "Bloquear uso y purgar lineas."),
        "coliformes": ("Coliformes (UFC/100mL)", 0.0, 0.0, "Cloracion superactiva."),
    },
}

MUESTRAS_DEMO = [
    {"nombre": "Muestra #1 (Apta)", "ph": 7.2, "turbidez": 1.2, "tds": 220, "dureza": 110, "plomo": 0.0, "coliformes": 0},
    {"nombre": "Muestra #2 (Alerta)", "ph": 6.0, "turbidez": 7.5, "tds": 640, "dureza": 280, "plomo": 0.02, "coliformes": 2},
]


def mostrar_normas():
    st.subheader("4. Normas")
    norma_sel = st.selectbox("Norma de referencia", list(NORMAS.keys()))
    muestra_sel = st.selectbox(
        "Muestra a revisar",
        MUESTRAS_DEMO,
        format_func=lambda m: m["nombre"],
    )

    reglas = NORMAS[norma_sel]
    alertas = 0

    for clave, (etiqueta, minimo, maximo, accion) in reglas.items():
        valor = muestra_sel[clave]
        fuera = valor < minimo or valor > maximo
        if fuera:
            alertas += 1
            st.error(f"{etiqueta}: {valor} (fuera de {minimo}-{maximo}) -> {accion}")
        else:
            st.success(f"{etiqueta}: {valor} (dentro de {minimo}-{maximo})")

    st.info(f"Resultado: {'APTA' if alertas == 0 else f'ALERTA ({alertas} parametros)'}")

    if st.button("Solicitar analisis en imagen ($2)", use_container_width=True):
        st.session_state["pedir_imagen_2usd"] = muestra_sel["nombre"]
        st.warning("Solicitud de $2 guardada en esta sesion.")
        
