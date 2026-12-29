import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials

from motor import (
    parsear_fecha,
    parsear_turnos,
    generar_grilla_turnos,
    asignar_mes,
)
from tarjetas import generar_tarjeta_png

st.set_page_config(
    page_title="UR V - Paneles Solares Ruta 38",
    page_icon="🛡️",
    layout="wide",
)

SHEET_ID = "1z6uUeVIUGM1fKbt6q6QwUPadwWCV4zMBBFmRRnhiSTU"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


@st.cache_resource
def conectar_sheet():
    creds = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"], scopes=SCOPES
    )
    gc = gspread.authorize(creds)
    return gc.open_by_key(SHEET_ID)


def leer_personal(sh):
    ws = sh.worksheet("personal")
    registros = ws.get_all_records()
    personal = []
    for r in registros:
        dni = str(r.get("DNI", "")).strip()
        nombre = str(r.get("Apellido y Nombre", "")).strip()
        if not dni or not nombre:
            continue
        activo_val = str(r.get("Activo", "SI")).strip().upper()
        personal.append(
            {
                "dni": dni,
                "nombre": nombre,
                "jerarquia": str(r.get("Jerarquía", "")).strip(),
                "dependencia": str(r.get("Dependencia", "")).strip(),
                "modalidad": str(r.get("Modalidad", "")).strip(),
                "fecha_inicio_ciclo": parsear_fecha(r.get("Fecha inicio ciclo", "")),
                "activo": activo_val != "NO",
            }
        )
    return personal


def leer_bloqueos(sh):
    try:
        ws = sh.worksheet("otros_servicios")
    except gspread.WorksheetNotFound:
        return {}
    bloqueos = {}
    for r in ws.get_all_records():
        dni = str(r.get("DNI", "")).strip()
        fecha = parsear_fecha(r.get("Fecha", ""))
        codigo = str(r.get("Código", "")).strip()
        if dni and fecha:
            bloqueos.setdefault(dni, {}).setdefault(fecha, []).append(codigo or "OTRO")
    return bloqueos


st.title("🛡️ UR V — Distribución Paneles Solares Ruta 38")

# Panel lateral de configuración (Administrador)
with st.sidebar:
    st.header("Panel de Configuración")
    mes = st.number_input("Mes", min_value=1, max_value=12, value=1)
    anio = st.number_input("Año", min_value=2026, max_value=2035, value=2027)
    sentido = st.radio("Sentido de desempate", ["A-Z", "Z-A"], horizontal=True)
    permitir_11hs = st.checkbox(
        "Permitir descanso reducido (turnos 10:30 / 11:00)", value=True
    )

    st.subheader("Feriados del mes")
    feriados_txt = st.text_area(
        "Uno por línea o separados por coma (DD/MM/AAAA)",
        value="01/01/2027",
        height=70,
    )

    st.subheader("Plantilla de turnos")
    turno_lv = st.text_input("Lunes a Viernes", value="19:00-07:00|1")
    turno_sab = st.text_input("Sábado", value="11:00-19:00|1, 19:00-07:00|1")
    turno_dom = st.text_input("Domingo", value="07:00-19:00|1, 19:00-07:00|1")
    turno_fer = st.text_input("Feriado Nacional", value="07:00-19:00|1, 19:00-07:00|1")

# Parsear feriados
feriados_set = set()
for parte in feriados_txt.replace("\n", ",").split(","):
    f = parsear_fecha(parte)
    if f:
        feriados_set.add(f)

config_turnos = {
    "LV": parsear_turnos(turno_lv),
    "SAB": parsear_turnos(turno_sab),
    "DOM": parsear_turnos(turno_dom),
    "FER": parsear_turnos(turno_fer),
}

tab_simular, tab_tarjeta = st.tabs(["📅 Simular y Guardar Mes", "📲 Tarjeta WhatsApp"])

with tab_simular:
    if st.button("Generar propuesta del mes", type="primary"):
        try:
            sh = conectar_sheet()
            personal = leer_personal(sh)
            bloqueos = leer_bloqueos(sh)
            grilla = generar_grilla_turnos(mes, anio, feriados_set, config_turnos)
            resultados, conteo = asignar_mes(
                personal, grilla, bloqueos, sentido, permitir_11hs
            )
            st.session_state["resultados"] = resultados
            st.session_state["conteo"] = conteo
            st.success(f"Propuesta generada: {len(resultados)} turnos.")
        except Exception as e:
            st.error(f"Error al leer Google Sheets: {e}")

    if "resultados" in st.session_state:
        df = pd.DataFrame(st.session_state["resultados"])
        st.dataframe(df, use_container_width=True, hide_index=True)

        if st.button("Guardar en 'Plantillas Paneles Ruta 38'"):
            try:
                sh = conectar_sheet()
                ws = sh.worksheet("Plantillas Paneles Ruta 38")
                filas = [df.columns.tolist()] + df.astype(str).values.tolist()
                ws.clear()
                ws.update("A1", filas)
                st.success("Planilla actualizada en Google Sheets.")
            except Exception as e:
                st.error(f"No se pudo guardar: {e}")

with tab_tarjeta:
    if "resultados" in st.session_state and st.session_state["resultados"]:
        resultados = st.session_state["resultados"]
        opciones = [
            f"{r['Fecha']} ({r['Día']}) {r['Horario Inicio']}-{r['Horario Fin']} — {r['Apellido y Nombre']}"
            for r in resultados
        ]
        idx = st.selectbox(
            "Elegí un turno para generar la tarjeta:",
            range(len(opciones)),
            format_func=lambda i: opciones[i],
        )
        reg = resultados[idx]
        png_bytes = generar_tarjeta_png(reg)
        st.image(png_bytes, caption="Vista previa de tarjeta para WhatsApp", width=520)
        st.download_button(
            label="Descargar imagen PNG",
            data=png_bytes,
            file_name=f"servicio_{reg['Fecha'].replace('/', '-')}_{reg['Horario Inicio'].replace(':', '')}.png",
            mime="image/png",
        )
    else:
        st.info("Primero generá la propuesta del mes en la pestaña anterior.")
