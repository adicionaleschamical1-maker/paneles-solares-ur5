from io import BytesIO
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont


def _cargar_fuente(size, bold=False):
    rutas = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for ruta in rutas:
        try:
            return ImageFont.truetype(ruta, size)
        except OSError:
            continue
    return ImageFont.load_default()


def generar_tarjeta_png(registro):
    """Recibe un dict de asignación y devuelve bytes de una imagen PNG."""
    w, h = 900, 520
    bg = "#F4F6F9"
    azul = "#1B365D"      # Institucional oscuro
    celeste = "#2C5E8A"   # Acento
    blanco = "#FFFFFF"
    texto_osc = "#1F2937"
    gris = "#6B7280"

    img = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(img)

    # Encabezado
    draw.rectangle([0, 0, w, 115], fill=azul)
    f_titulo_sup = _cargar_fuente(22, bold=False)
    f_titulo = _cargar_fuente(32, bold=True)
    f_sub = _cargar_fuente(24, bold=True)
    f_label = _cargar_fuente(18, bold=False)
    f_dato = _cargar_fuente(30, bold=True)
    f_pie = _cargar_fuente(16, bold=False)

    draw.text((40, 22), "POLICÍA DE LA RIOJA  •  UNIDAD REGIONAL QUINTA", fill="#D1D5DB", font=f_titulo_sup)
    draw.text((40, 56), "PANELES SOLARES RUTA 38", fill=blanco, font=f_titulo)

    # Tarjeta blanca central
    draw.rounded_rectangle([35, 140, w - 35, h - 55], radius=16, fill=blanco, outline="#D1D5DB", width=2)

    # Bloque fecha y horario
    fecha_txt = f"{registro.get('Día', '')} {registro.get('Fecha', '')}"
    horario_txt = f"{registro.get('Horario Inicio', '')} a {registro.get('Horario Fin', '')} hs"

    draw.rounded_rectangle([60, 165, w - 60, 250], radius=12, fill=celeste)
    draw.text((85, 178), "FECHA DEL SERVICIO", fill="#E5E7EB", font=f_label)
    draw.text((85, 203), fecha_txt, fill=blanco, font=f_sub)

    draw.text((520, 178), "HORARIO", fill="#E5E7EB", font=f_label)
    draw.text((520, 203), horario_txt, fill=blanco, font=f_sub)

    # Datos del efectivo
    draw.text((65, 285), "EFECTIVO DESIGNADO", fill=gris, font=f_label)
    nombre = registro.get("Apellido y Nombre", "SIN ASIGNAR")
    draw.text((65, 315), nombre, fill=texto_osc, font=f_dato)

    draw.text((65, 375), "JERARQUÍA", fill=gris, font=f_label)
    jerarquia = registro.get("Jerarquía", "-") or "-"
    draw.text((65, 400), jerarquia, fill=texto_osc, font=f_sub)

    draw.text((520, 375), "ESTADO", fill=gris, font=f_label)
    estado = registro.get("Estado", "Pendiente")
    draw.text((520, 400), estado, fill=celeste, font=f_sub)

    # Pie
    emitido = datetime.now().strftime("%d/%m/%Y %H:%M")
    draw.text((40, h - 38), f"Servicio Adicional  •  Emitido: {emitido}", fill=gris, font=f_pie)

    buffer = BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer.getvalue()
