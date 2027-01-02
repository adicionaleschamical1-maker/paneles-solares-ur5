import calendar
from datetime import date, timedelta
import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials

from motor import (
    parsear_fecha,
    parsear_turnos,
    generar_grilla_fechas,
    asignar_mes,
)
from tarjetas import generar_tarjeta_png

# ==========================================
# CONFIGURACIÓN GENERAL
# ==========================================
st.set_page_config(
    page_title="UR V - Paneles Solares Ruta 38",
    page_icon="👮‍♂️",
    layout="centered",
    initial_sidebar_state="expanded",
    menu_items={},
)

SHEET_ID = "1z6uUeVIUGM1fKbt6q6QwUPadwWCV4zMBBFmRRnhiSTU"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

# ==========================================
# ESTILOS VISUALES INSTITUCIONALES
# ==========================================
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        font-size: 14px;
    }
    .stApp { background-color: #f4f7f9; }

    /* ---------- OCULTAR CHROME DE STREAMLIT ---------- */
    #MainMenu { visibility: hidden; }
    header[data-testid="stHeader"] { background: transparent; }
    footer { visibility: hidden; }
    div[data-testid="stToolbar"] { display: none; }
    div[data-testid="stDecoration"] { display: none; }
    div[data-testid="stStatusWidget"] { display: none; }

    /* ---------- CONTENEDOR ---------- */
    .block-container {
        padding-top: 0.5rem !important;
        padding-bottom: 2rem !important;
        max-width: 960px !important;
        margin: 0 auto !important;
    }

    /* ---------- ENCABEZADO INSTITUCIONAL STICKY ---------- */
    .header-container {
        background: linear-gradient(135deg, #001f3f 0%, #003366 100%);
        color: white;
        padding: 1.2rem 1.4rem;
        border-radius: 0 0 14px 14px;
        text-align: center;
        margin: -0.5rem -1rem 1.3rem -1rem;
        box-shadow: 0 8px 18px rgba(0,31,63,0.26);
        border-bottom: 5px solid #D4AF37;
        position: sticky;
        top: 0;
        z-index: 999;
    }
    .header-inst {
        font-size: 1.35rem;
        font-weight: 800;
        letter-spacing: 1px;
        text-transform: uppercase;
        line-height: 1.25;
    }
    .header-sub {
        font-size: 0.95rem;
        font-weight: 600;
        color: #e2e8f0;
        margin-top: 6px;
        letter-spacing: 0.4px;
    }
    .badge-inst {
        background: rgba(212, 175, 55, 0.22);
        border: 1.5px solid #D4AF37;
        display: inline-block;
        padding: 4px 14px;
        border-radius: 16px;
        font-size: 0.78rem;
        font-weight: 700;
        color: #FFD700;
        letter-spacing: 1px;
        margin-top: 8px;
    }

    h1, h2, h3, h4 {
        color: #002060 !important;
        font-weight: 700 !important;
    }

    .sec-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #002060;
        margin: 1.1rem 0 0.6rem 0;
        padding-bottom: 6px;
        border-bottom: 2px solid #e2e8f0;
    }
    .sep {
        border: none;
        border-top: 1px solid #e2e8f0;
        margin: 1.2rem 0;
    }

    /* ---------- TARJETA BIENVENIDA ---------- */
    .welcome-card {
        background: #ffffff;
        border-radius: 12px;
        padding: 14px 16px;
        border-left: 5px solid #D4AF37;
        box-shadow: 0 3px 10px rgba(0,0,0,0.06);
        margin-bottom: 1rem;
        color: #1e293b;
        line-height: 1.5;
    }
    .welcome-title {
        font-size: 0.95rem;
        font-weight: 700;
        color: #002060;
        margin-bottom: 4px;
    }

    /* ---------- TARJETAS KPI ---------- */
    .kpi-card {
        background: white;
        border-radius: 10px;
        padding: 12px 10px;
        box-shadow: 0 3px 8px rgba(0,0,0,0.07);
        border-left: 4px solid #002060;
        text-align: center;
        display: flex;
        flex-direction: column;
        justify-content: center;
        height: 82px;
        margin-bottom: 8px;
    }
    .kpi-title {
        font-size: 0.68rem;
        color: #64748b;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.4px;
    }
    .kpi-value {
        font-size: 1.3rem;
        font-weight: 800;
        color: #002060;
        margin-top: 4px;
    }
    .kpi-ok { border-left-color: #28a745; }
    .kpi-ok .kpi-value { color: #1e7e34; }
    .kpi-warn { border-left-color: #d97706; }
    .kpi-warn .kpi-value { color: #b45309; }
    .kpi-alert { border-left-color: #d9534f; }
    .kpi-alert .kpi-value { color: #d9534f; }

    /* ---------- INPUTS ---------- */
    input, textarea, select {
        border-radius: 8px !important;
        border: 1px solid #cbd5e1 !important;
    }

    /* ---------- BOTONES GRANDES CON EFECTO 3D ---------- */
    .stButton > button, .stDownloadButton > button {
        width: 100% !important;
        min-height: 52px !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        font-size: 0.98rem !important;
        letter-spacing: 0.3px !important;
        background: linear-gradient(180deg, #003380 0%, #002060 100%) !important;
        color: #ffffff !important;
        border: 1px solid #001540 !important;
        border-bottom: 5px solid #001133 !important;
        padding: 0.7rem 1rem !important;
        box-shadow: 0 5px 10px rgba(0, 20, 60, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.22) !important;
        transition: all 0.12s ease !important;
        margin-bottom: 0.5rem !important;
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        background: linear-gradient(180deg, #0040a0 0%, #002a7a 100%) !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 7px 14px rgba(0, 20, 60, 0.30), inset 0 1px 0 rgba(255, 255, 255, 0.28) !important;
    }
    .stButton > button:active, .stDownloadButton > button:active {
        transform: translateY(3px) !important;
        border-bottom: 2px solid #001133 !important;
        box-shadow: 0 2px 4px rgba(0, 20, 60, 0.22) !important;
    }

    /* ---------- CAJAS DE MENSAJE ---------- */
    .ok-box {
        background: #ffffff;
        border-left: 5px solid #28a745;
        padding: 12px 16px;
        border-radius: 10px;
        box-shadow: 0 3px 8px rgba(0,0,0,0.06);
        color: #1e7e34;
        font-weight: 700;
        text-align: center;
        margin: 12px 0;
        font-size: 0.98rem;
    }
    .info-box {
        background: #fffbeb;
        border: 1px solid #fde68a;
        border-left: 5px solid #d97706;
        padding: 12px 16px;
        border-radius: 10px;
        margin: 10px 0;
        font-size: 0.92rem;
        line-height: 1.45;
        color: #1e293b;
    }
    .warn-box {
        background: #fff7ed;
        border: 1px solid #fed7aa;
        border-left: 5px solid #ea580c;
        padding: 12px 16px;
        border-radius: 10px;
        margin: 10px 0;
        font-size: 0.92rem;
        line-height: 1.45;
        color: #7c2d12;
        font-weight: 600;
    }
    .error-box {
        background: #fef2f2;
        border: 1px solid #fecaca;
        border-left: 5px solid #dc2626;
        padding: 12px 16px;
        border-radius: 10px;
        margin: 10px 0;
        font-size: 0.92rem;
        line-height: 1.45;
        color: #7f1d1d;
        font-weight: 600;
    }

    /* ---------- TABS ---------- */
    button[data-baseweb="tab"] {
        font-weight: 700 !important;
        color: #002060 !important;
    }
    div[data-baseweb="tab-highlight"] {
        background-color: #D4AF37 !important;
        height: 3px !important;
    }

    /* ---------- TABLA ---------- */
    div[data-testid="stDataFrame"] {
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 3px 10px rgba(0,0,0,0.06);
        border: 1px solid #e2e8f0;
    }

    /* ---------- SIDEBAR ---------- */
    section[data-testid="stSidebar"] {
        background-color: #ffffff;
        border-right: 2px solid #e2e8f0;
    }

    /* ---------- FOOTER INSTITUCIONAL ---------- */
    .footer-inst {
        text-align: center;
        padding: 1.2rem 0 0.5rem;
        margin-top: 2rem;
        border-top: 1px solid #e2e8f0;
        color: #64748b;
        font-size: 0.8rem;
    }
    .footer-sub { font-size: 0.72rem; margin-top: 2px; }

    /* ---------- TRANSICIÓN FADE-IN ---------- */
    .block-container > div {
        animation: fadeIn 0.18s ease-out;
    }
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(4px); }
        to { opacity: 1; transform: translateY(0); }
    }

    /* ---------- RESPONSIVE ---------- */
    @media (max-width: 640px) {
        .header-inst { font-size: 1.05rem; }
        .header-sub { font-size: 0.8rem; }
        .badge-inst { font-size: 0.7rem; padding: 3px 10px; }
        .sec-title { font-size: 1.05rem; }
        .stButton > button { min-height: 48px !important; }
    }
    </style>

    <div class="header-container">
        <div class="header-inst">👮‍♂️ POLICÍA DE LA PROVINCIA DE LA RIOJA</div>
        <div class="header-sub">UNIDAD REGIONAL QUINTA — PANELES SOLARES RUTA 38</div>
        <div class="badge-inst">DISTRIBUCIÓN AUTOMÁTICA DE SERVICIOS</div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ==========================================
# HELPERS DE UI
# ==========================================
def seccion(titulo, icono=""):
    st.markdown(f'<h2 class="sec-title">{icono} {titulo}</h2>', unsafe_allow_html=True)


def separador():
    st.markdown('<hr class="sep">', unsafe_allow_html=True)


def msg_ok(texto):
    st.markdown(f'<div class="ok-box">✅ {texto}</div>', unsafe_allow_html=True)


def msg_info(texto):
    st.markdown(f'<div class="info-box">ℹ️ {texto}</div>', unsafe_allow_html=True)


def msg_warn(texto):
    st.markdown(f'<div class="warn-box">⚠️ {texto}</div>', unsafe_allow_html=True)


def msg_error(texto):
    st.markdown(f'<div class="error-box">❌ {texto}</div>', unsafe_allow_html=True)


def footer():
    st.markdown(
        """
        <div class="footer-inst">
            <div>Policía de la Provincia de La Rioja — UR V</div>
            <div class="footer-sub">Sistema de Distribución Paneles Solares Ruta 38 · v1.0</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==========================================
# CONEXIÓN Y LECTURA DE GOOGLE SHEETS
# ==========================================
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


def leer_planilla_actual(sh):
    try:
        ws = sh.worksheet("Plantillas Paneles Ruta 38")
        return ws.get_all_records()
    except Exception:
        return []


# ==========================================
# PANEL LATERAL DE CONFIGURACIÓN
# ==========================================
with st.sidebar:
    st.markdown("### ⚙️ Panel de Configuración")
    mes = st.number_input("Mes", min_value=1, max_value=12, value=1)
    anio = st.number_input("Año", min_value=2026, max_value=2035, value=2027)

    _, num_dias = calendar.monthrange(anio, mes)
    dias_disponibles = list(range(1, num_dias + 1))
    dias_elegidos = st.multiselect(
        "Elegí los días a diagramar",
        options=dias_disponibles,
        default=[1],
        format_func=lambda d: f"{d:02d}/{mes:02d}/{anio}",
    )
    fechas_elegidas = {date(anio, mes, d) for d in dias_elegidos}

    sentido = st.radio("Sentido de desempate", ["A-Z", "Z-A"], horizontal=True)
    permitir_11hs = st.checkbox(
        "Permitir descanso reducido (turnos 10:30 / 11:00)", value=True
    )

    st.markdown("#### 📅 Feriados del mes")
    feriados_txt = st.text_area(
        "Uno por línea o separados por coma (DD/MM/AAAA)",
        value="01/01/2027",
        height=70,
    )

    st.markdown("#### 🕒 Plantilla de turnos")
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

# ==========================================
# CONTENIDO PRINCIPAL
# ==========================================
st.markdown(
    """
    <div class="welcome-card">
        <div class="welcome-title">📋 Gestión de turnos por días y tarjetas</div>
        Elegí en el panel lateral el mes, año, feriados y exactamente los días que querés diagramar.
        El sistema tiene en cuenta los días ya guardados en la planilla para mantener la rotación y los descansos.
        Al guardar, los días intermedios no seleccionados quedarán en la planilla con los datos del efectivo vacíos y Estado "Pendiente".
    </div>
    """,
    unsafe_allow_html=True,
)

tab_simular, tab_tarjeta = st.tabs(["📅 Simular y Guardar Días", "📲 Tarjeta WhatsApp"])

with tab_simular:
    seccion("Generación de propuesta para días elegidos", "🗓️")
    if st.button("🚀 Generar propuesta para los días elegidos", key="btn_generar"):
        if not fechas_elegidas:
            msg_error("Seleccioná al menos un día en el panel lateral.")
        else:
            try:
                sh = conectar_sheet()
                personal = leer_personal(sh)
                bloqueos = leer_bloqueos(sh)
                planilla_actual = leer_planilla_actual(sh)

                # Conservar todo lo ya guardado EXCEPTO los días elegidos ahora
                historial_previo = [
                    r
                    for r in planilla_actual
                    if parsear_fecha(r.get("Fecha", ""))
                    and parsear_fecha(r.get("Fecha", "")) not in fechas_elegidas
                ]

                grilla = generar_grilla_fechas(
                    fechas_elegidas, feriados_set, config_turnos
                )
                resultados, conteo = asignar_mes(
                    personal,
                    grilla,
                    bloqueos,
                    sentido,
                    permitir_11hs,
                    historial_previo=historial_previo,
                )
                st.session_state["resultados"] = resultados
                st.session_state["historial_previo"] = historial_previo
                st.session_state["conteo"] = conteo
                msg_ok(
                    f"Propuesta generada: {len(resultados)} turnos "
                    f"(considerando {len(historial_previo)} registros previos)."
                )
            except Exception as e:
                msg_error(f"Error al leer Google Sheets: {e}")

    if "resultados" in st.session_state:
        resultados = st.session_state["resultados"]
        df = pd.DataFrame(resultados)

        total_turnos = len(df)
        asignados = len(df[df["Apellido y Nombre"].str.strip() != ""])
        vacantes = total_turnos - asignados
        excepciones = len(df[df["Observación"].str.contains("EXCEPCIÓN", na=False)])

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-title">Total Turnos</div><div class="kpi-value">{total_turnos}</div></div>',
                unsafe_allow_html=True,
            )
        with k2:
            st.markdown(
                f'<div class="kpi-card kpi-ok"><div class="kpi-title">Asignados</div><div class="kpi-value">{asignados}</div></div>',
                unsafe_allow_html=True,
            )
        with k3:
            cls_v = "kpi-card kpi-alert" if vacantes > 0 else "kpi-card"
            st.markdown(
                f'<div class="{cls_v}"><div class="kpi-title">Vacantes</div><div class="kpi-value">{vacantes}</div></div>',
                unsafe_allow_html=True,
            )
        with k4:
            cls_e = "kpi-card kpi-warn" if excepciones > 0 else "kpi-card"
            st.markdown(
                f'<div class="{cls_e}"><div class="kpi-title">Excepciones</div><div class="kpi-value">{excepciones}</div></div>',
                unsafe_allow_html=True,
            )

        if vacantes > 0:
            msg_warn(
                f"Quedaron {vacantes} turno(s) sin asignar (con campos del efectivo vacíos y Estado 'Pendiente' para completar manualmente)."
            )

        st.dataframe(df, use_container_width=True, hide_index=True)

        separador()
        if st.button("💾 Guardar en 'Plantillas Paneles Ruta 38'", key="btn_guardar"):
            try:
                sh = conectar_sheet()
                ws = sh.worksheet("Plantillas Paneles Ruta 38")
                previos = st.session_state.get("historial_previo", [])
                combinado = previos + resultados

                # Identificar todas las fechas que ya tienen al menos una fila
                fechas_presentes = {
                    parsear_fecha(r.get("Fecha", ""))
                    for r in combinado
                    if parsear_fecha(r.get("Fecha", ""))
                }

                # Rellenar días intermedios faltantes (no seleccionados en la PWA)
                # con los campos del efectivo vacíos y Estado "Pendiente"
                if fechas_presentes:
                    fecha_min = min(fechas_presentes)
                    fecha_max = max(fechas_presentes)
                    fechas_faltantes = []
                    actual = fecha_min
                    while actual <= fecha_max:
                        if actual not in fechas_presentes:
                            fechas_faltantes.append(actual)
                        actual += timedelta(days=1)

                    if fechas_faltantes:
                        grilla_faltante = generar_grilla_fechas(
                            fechas_faltantes, feriados_set, config_turnos
                        )
                        for t in grilla_faltante:
                            combinado.append(
                                {
                                    "Fecha": t["fecha_str"],
                                    "Día": t["dia_nombre"],
                                    "Tipo Día": t["tipo_dia"],
                                    "Lugar": "Paneles Solares Ruta 38",
                                    "Horario Inicio": t["inicio"],
                                    "Horario Fin": t["fin"],
                                    "DNI": "",
                                    "Apellido y Nombre": "",
                                    "Jerarquía": "",
                                    "Estado": "Pendiente",
                                    "Observación": "",
                                }
                            )

                # Ordenar por fecha real y horario de inicio
                combinado.sort(
                    key=lambda r: (
                        parsear_fecha(r.get("Fecha", "")) or date.min,
                        str(r.get("Horario Inicio", "")),
                    )
                )

                df_final = pd.DataFrame(combinado)
                filas = [df_final.columns.tolist()] + df_final.astype(str).values.tolist()
                ws.clear()
                ws.update(values=filas, range_name="A1")
                msg_ok(f"Planilla actualizada ({len(df_final)} turnos totales).")
            except Exception as e:
                msg_error(f"No se pudo guardar: {e}")

with tab_tarjeta:
    seccion("Tarjeta institucional para WhatsApp", "📲")
    if "resultados" in st.session_state and st.session_state["resultados"]:
        resultados = st.session_state["resultados"]
        opciones = [
            f"{r['Fecha']} ({r['Día']}) {r['Horario Inicio']}-{r['Horario Fin']} — {r['Apellido y Nombre'] or 'SIN ASIGNAR'}"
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
            label="⬇️ Descargar imagen PNG",
            data=png_bytes,
            file_name=f"servicio_{reg['Fecha'].replace('/', '-')}_{reg['Horario Inicio'].replace(':', '')}.png",
            mime="image/png",
        )
    else:
        msg_info("Primero generá la propuesta de los días en la pestaña anterior.")

footer()
