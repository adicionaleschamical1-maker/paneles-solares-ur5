import calendar
from datetime import date, datetime

DIAS_SEMANA_ES = {
    0: "Lunes",
    1: "Martes",
    2: "Miércoles",
    3: "Jueves",
    4: "Viernes",
    5: "Sábado",
    6: "Domingo",
}


def parsear_fecha(valor):
    """Convierte texto DD/MM/AA, DD/MM/AAAA o YYYY-MM-DD a objeto date."""
    if isinstance(valor, date):
        return valor
    texto = str(valor).strip()
    for fmt in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d", "%d-%m-%Y", "%d-%m-%y"):
        try:
            return datetime.strptime(texto, fmt).date()
        except ValueError:
            continue
    return None


def parsear_turnos(texto):
    """Convierte '11:00-19:00|1, 19:00-07:00|1' en una lista de dicts."""
    turnos = []
    if not texto:
        return turnos
    for bloque in str(texto).split(","):
        bloque = bloque.strip()
        if not bloque:
            continue
        if "|" in bloque:
            franja, cant_str = bloque.split("|", 1)
            cantidad = int(cant_str.strip()) if cant_str.strip().isdigit() else 1
        else:
            franja = bloque
            cantidad = 1
        if "-" in franja:
            inicio, fin = franja.split("-", 1)
            turnos.append(
                {
                    "inicio": inicio.strip(),
                    "fin": fin.strip(),
                    "cantidad": cantidad,
                }
            )
    return turnos


def generar_grilla_turnos(mes, anio, feriados_set, config_turnos):
    """Genera todos los turnos vacíos del mes según tipo de día y feriados."""
    _, num_dias = calendar.monthrange(anio, mes)
    fechas = [date(anio, mes, dia) for dia in range(1, num_dias + 1)]
    return generar_grilla_fechas(fechas, feriados_set, config_turnos)


def generar_grilla_fechas(fechas_lista, feriados_set, config_turnos):
    """Genera los turnos vacíos únicamente para las fechas elegidas."""
    grilla = []

    for actual in sorted(set(fechas_lista)):
        wd = actual.weekday()

        if actual in feriados_set:
            tipo_dia = "FER"
            turnos_dia = config_turnos["FER"]
        elif wd == 5:
            tipo_dia = "SAB"
            turnos_dia = config_turnos["SAB"]
        elif wd == 6:
            tipo_dia = "DOM"
            turnos_dia = config_turnos["DOM"]
        else:
            tipo_dia = "LV"
            turnos_dia = config_turnos["LV"]

        for t in turnos_dia:
            for _ in range(t["cantidad"]):
                grilla.append(
                    {
                        "fecha": actual,
                        "fecha_str": actual.strftime("%d/%m/%Y"),
                        "dia_nombre": DIAS_SEMANA_ES[wd],
                        "tipo_dia": tipo_dia,
                        "inicio": t["inicio"],
                        "fin": t["fin"],
                    }
                )
    return grilla


def estado_guardia_en_fecha(modalidad, fecha_inicio_ciclo, fecha_objetivo):
    """
    Devuelve el estado del efectivo en una fecha dada:
    - Para 24x48: 'G24', 'FRANCO_1', 'FRANCO_2'
    - Para 8x16: 'G8_1', 'G8_2', 'FRANCO_1'
    - Para ADMIN (ciclo rotativo de 14 días, iniciando un lunes de 00):
        Días 0..3   (Lu-Ju sem 1): 'ADMIN_M' (00: 08:00 a 13:00)
        Días 4..6   (Vi-Do sem 1): 'ADMIN_FRANCO'
        Días 7..10  (Lu-Ju sem 2): 'ADMIN_T' (0: 18:00 a 22:00)
        Días 11..13 (Vi-Do sem 2): 'ADMIN_TURNO' (2: mañana y tarde)
    """
    mod = str(modalidad).strip().upper()

    if not fecha_inicio_ciclo:
        return "SIN_CICLO"

    delta = (fecha_objetivo - fecha_inicio_ciclo).days

    if mod == "24X48":
        ciclo = delta % 3
        if ciclo == 0:
            return "G24"
        elif ciclo == 1:
            return "FRANCO_1"
        else:
            return "FRANCO_2"

    if mod == "8X16":
        ciclo = delta % 3
        if ciclo == 0:
            return "G8_1"
        elif ciclo == 1:
            return "G8_2"
        else:
            return "FRANCO_1"

    if mod in ("ADMIN", "ADMIN_M", "00"):
        ciclo = delta % 14
        if 0 <= ciclo <= 3:
            return "ADMIN_M"
        elif 4 <= ciclo <= 6:
            return "ADMIN_FRANCO"
        elif 7 <= ciclo <= 10:
            return "ADMIN_T"
        else:
            return "ADMIN_TURNO"

    if mod in ("ADMIN_T", "0"):
        ciclo = (delta + 7) % 14
        if 0 <= ciclo <= 3:
            return "ADMIN_M"
        elif 4 <= ciclo <= 6:
            return "ADMIN_FRANCO"
        elif 7 <= ciclo <= 10:
            return "ADMIN_T"
        else:
            return "ADMIN_TURNO"

    return "DESCONOCIDO"


def hora_a_minutos(hhmm):
    h, m = str(hhmm).strip().split(":")
    return int(h) * 60 + int(m)


def evaluar_disponibilidad(efectivo, turno, bloqueos_dni, permitir_recorte_11hs=True):
    """
    Retorna (disponible: bool, es_excepcion: bool, motivo: str)
    """
    fecha = turno["fecha"]
    inicio_min = hora_a_minutos(turno["inicio"])

    # 1. Bloqueo por otro servicio (R, T, P, BR, U) en el mismo día
    if fecha in bloqueos_dni:
        codigos = ", ".join(bloqueos_dni[fecha])
        return False, False, f"Otro servicio ({codigos})"

    estado = estado_guardia_en_fecha(
        efectivo["modalidad"], efectivo["fecha_inicio_ciclo"], fecha
    )

    if estado in ("SIN_CICLO", "DESCONOCIDO"):
        return False, False, "Falta modalidad o fecha inicio ciclo"

    # Personal de guardia 24x48
    if estado == "G24":
        return False, False, "De guardia 24x48"
    if estado == "FRANCO_2":
        return True, False, "2° día de franco"
    if estado == "FRANCO_1":
        if inicio_min >= 12 * 60:
            return True, False, "1° día de franco (descanso ideal)"
        if inicio_min >= 10 * 60 + 30 and permitir_recorte_11hs:
            return True, True, "1° día de franco (descanso reducido)"
        return False, False, "Sale de guardia 06:00 (sin descanso)"

    # Personal de guardia 8x16
    if estado == "G8_1":
        return False, False, "De guardia 8x16 (día 1)"
    if estado == "G8_2":
        return False, False, "De guardia 8x16 (día 2)"

    # Personal administrativo rotativo (ciclo 14 días)
    if estado == "ADMIN_FRANCO":
        return True, False, "Admin de franco (Vi-Do)"

    if estado == "ADMIN_TURNO":
        return False, False, "Admin de turno mañana y tarde (Vi-Do)"

    if estado == "ADMIN_M":  # 00: 08:00 a 13:00
        if inicio_min >= 13 * 60:
            return True, False, "Admin mañana libre tarde/noche"
        return False, False, "Choca con horario oficina mañana (08:00-13:00)"

    if estado == "ADMIN_T":  # 0: 18:00 a 22:00
        if turno["inicio"] == "19:00" and turno["fin"] == "07:00":
            return False, False, "Choca con horario oficina tarde (18:00-22:00)"
        return True, False, "Admin tarde (verificar cruce)"

    return False, False, "No disponible"


def asignar_mes(
    personal,
    grilla_turnos,
    bloqueos,
    sentido_desempate="A-Z",
    permitir_recorte_11hs=True,
    historial_previo=None,
):
    """
    Asigna cada turno priorizando:
    1. Menor cantidad de servicios ya asignados (incluye historial_previo)
    2. Descanso ideal antes que excepción
    3. Orden alfabético A-Z o Z-A
    """
    conteo = {p["dni"]: 0 for p in personal}
    asignados_por_fecha = {}  # dni -> set(date)

    # Cargar días previos (ya diagramados en la planilla)
    if historial_previo:
        for r in historial_previo:
            dni = str(r.get("DNI", "")).strip()
            fecha = parsear_fecha(r.get("Fecha", ""))
            nombre = str(r.get("Apellido y Nombre", "")).strip()
            if dni and fecha and nombre not in ("", "SIN ASIGNAR"):
                conteo[dni] = conteo.get(dni, 0) + 1
                asignados_por_fecha.setdefault(dni, set()).add(fecha)

    resultados = []
    reverse_alpha = sentido_desempate == "Z-A"

    for turno in grilla_turnos:
        fecha = turno["fecha"]
        candidatos_ideales = []
        candidatos_excepcion = []

        for p in personal:
            if not p.get("activo", True):
                continue
            dni = p["dni"]

            # Evitar doble servicio en el mismo día
            if fecha in asignados_por_fecha.get(dni, set()):
                continue

            bloqueos_dni = bloqueos.get(dni, {})
            disp, es_exc, motivo = evaluar_disponibilidad(
                p, turno, bloqueos_dni, permitir_recorte_11hs
            )
            if not disp:
                continue

            item = (p, motivo)
            if es_exc:
                candidatos_excepcion.append(item)
            else:
                candidatos_ideales.append(item)

        def ordenar_candidatos(lista):
            lista_ord = sorted(
                lista,
                key=lambda x: x[0]["nombre"].upper(),
                reverse=reverse_alpha,
            )
            lista_ord.sort(key=lambda x: conteo[x[0]["dni"]])
            return lista_ord

        elegido = None
        obs = ""

        if candidatos_ideales:
            elegido, motivo = ordenar_candidatos(candidatos_ideales)[0]
            obs = f"{motivo} | {sentido_desempate} (previos: {conteo[elegido['dni']]})"
        elif candidatos_excepcion:
            elegido, motivo = ordenar_candidatos(candidatos_excepcion)[0]
            obs = f"EXCEPCIÓN: {motivo} | {sentido_desempate} (previos: {conteo[elegido['dni']]})"

        if elegido:
            dni = elegido["dni"]
            conteo[dni] += 1
            asignados_por_fecha.setdefault(dni, set()).add(fecha)
            resultados.append(
                {
                    "Fecha": turno["fecha_str"],
                    "Día": turno["dia_nombre"],
                    "Tipo Día": turno["tipo_dia"],
                    "Lugar": "Paneles Solares Ruta 38",
                    "Horario Inicio": turno["inicio"],
                    "Horario Fin": turno["fin"],
                    "DNI": dni,
                    "Apellido y Nombre": elegido["nombre"],
                    "Jerarquía": elegido["jerarquia"],
                    "Estado": "Pendiente",
                    "Observación": obs,
                }
            )
        else:
            # Deja los datos del efectivo y observación vacíos para carga manual
            resultados.append(
                {
                    "Fecha": turno["fecha_str"],
                    "Día": turno["dia_nombre"],
                    "Tipo Día": turno["tipo_dia"],
                    "Lugar": "Paneles Solares Ruta 38",
                    "Horario Inicio": turno["inicio"],
                    "Horario Fin": turno["fin"],
                    "DNI": "",
                    "Apellido y Nombre": "",
                    "Jerarquía": "",
                    "Estado": "Pendiente",
                    "Observación": "",
                }
            )

    return resultados, conteo
