"""Maquetación común según la Hoja de Estilo Oficial de la RCCE (dic. 2026).

- Logo oficial arriba a la izquierda (6,5–7,5 cm de ancho) con la leyenda del
  convocante debajo en azul corporativo.
- Distintivo secundario (MNJ, grupo…) arriba a la derecha, siempre menor.
- Filete azul bajo la cabecera y pie con el convocante y «RCCE» en azul.
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.document import Document as DocumentoWord
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.image.image import Image as ImagenDocx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph

from .modelo import LOGO_RCCE, Encuentro, Organizador

# --- Guía de estilo -------------------------------------------------------------

AZUL = RGBColor(0x51, 0x9A, 0xC8)    # Azul corporativo #519AC8
ROJO = RGBColor(0xF5, 0x38, 0x49)    # Rojo corporativo #F53849
NEGRO = RGBColor(0x00, 0x00, 0x00)   # PANTONE Black C

FUENTE = "Calibri"
TAM_TEXTO = Pt(10)

ANCHO_LOGO_RCCE = Cm(6.5)            # guía: 6,5–7,5 cm
SECUNDARIO_MAX_ALTO = Cm(1.4)
SECUNDARIO_MAX_ANCHO = Cm(4.0)

# A4 con márgenes de 2 cm → 17 cm de caja de texto.
ANCHO_TEXTO = Cm(17)
ANCHO_TEXTO_CM = 17.0


# --- Documento base -------------------------------------------------------------

def _fuente_en_estilo(estilo, nombre: str) -> None:
    estilo.font.name = nombre
    rfonts = estilo.element.get_or_add_rPr().get_or_add_rFonts()
    for atributo in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(atributo), nombre)


def nuevo_documento(encuentro: Encuentro, titulo: str) -> DocumentoWord:
    doc = Document()

    seccion = doc.sections[0]
    seccion.page_width, seccion.page_height = Cm(21), Cm(29.7)
    seccion.left_margin = seccion.right_margin = Cm(2)
    seccion.top_margin = Cm(4.0)
    seccion.bottom_margin = Cm(2.0)
    seccion.header_distance = Cm(1.0)
    seccion.footer_distance = Cm(0.8)

    normal = doc.styles["Normal"]
    _fuente_en_estilo(normal, FUENTE)
    normal.font.size = TAM_TEXTO
    normal.font.color.rgb = NEGRO
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.1

    _cabecera(seccion, encuentro.organizador)
    _pie(seccion, encuentro.organizador)

    props = doc.core_properties
    props.title = f"{titulo} – {encuentro.nombre_corto}"
    props.author = encuentro.organizador.leyenda[0]
    props.subject = encuentro.nombre
    props.comments = "Renovación Carismática Católica en España (RCCE)"
    return doc


def _cabecera(seccion, organizador: Organizador) -> None:
    cabecera = seccion.header
    cabecera.is_linked_to_previous = False

    tabla = cabecera.add_table(1, 2, ANCHO_TEXTO)
    # El párrafo vacío que trae la cabecera quedaría encima de la tabla.
    vacio = cabecera.paragraphs[0]._p
    vacio.getparent().remove(vacio)
    sin_bordes(tabla, sin_margen_lateral=True)

    anchos = (Cm(11), Cm(6))
    fijar_anchos(tabla, anchos)
    izq, der = tabla.rows[0].cells
    for celda in (izq, der):
        celda.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP

    # Marca principal + leyenda del convocante.
    p = izq.paragraphs[0]
    _sin_espacios(p)
    imagen(p, LOGO_RCCE, width=ANCHO_LOGO_RCCE)
    for i, linea in enumerate(organizador.leyenda):
        p = izq.add_paragraph()
        _sin_espacios(p)
        p.paragraph_format.left_indent = Cm(0.1)
        if i == 0:
            p.paragraph_format.space_before = Pt(3)
        run = p.add_run(linea)
        run.font.size = Pt(11)
        run.font.color.rgb = AZUL

    # Distintivo secundario, a menor escala.
    p = der.paragraphs[0]
    _sin_espacios(p)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if organizador.logo is not None:
        ancho, alto = _tamano_secundario(organizador.logo)
        imagen(p, organizador.logo, width=ancho, height=alto)

    # Filete azul bajo la cabecera.
    filete = cabecera.add_paragraph()
    _sin_espacios(filete)
    filete.paragraph_format.space_before = Pt(6)
    borde_inferior(filete, "519AC8", grosor_octavos=8)


def _tamano_secundario(ruta: Path) -> tuple[Emu, Emu]:
    imagen = ImagenDocx.from_file(str(ruta))
    proporcion = imagen.px_width / imagen.px_height
    alto = SECUNDARIO_MAX_ALTO
    ancho = Emu(int(alto * proporcion))
    if ancho > SECUNDARIO_MAX_ANCHO:
        ancho = SECUNDARIO_MAX_ANCHO
        alto = Emu(int(ancho / proporcion))
    return ancho, alto


def _pie(seccion, organizador: Organizador) -> None:
    pie = seccion.footer
    pie.is_linked_to_previous = False

    p = pie.paragraphs[0]
    _sin_espacios(p)
    run = p.add_run(" — ".join(organizador.leyenda))
    run.bold = True
    run.font.size = Pt(8.5)

    p = pie.add_paragraph()
    _sin_espacios(p)
    run = p.add_run("Renovación Carismática Católica en España (RCCE)")
    run.font.size = Pt(8.5)
    run.font.color.rgb = AZUL


# --- Utilidades de párrafo ------------------------------------------------------

_MARCAS = re.compile(r"(\*\*|__|\*)")


def texto(parrafo: Paragraph, contenido: str, tam: Pt | None = None, color: RGBColor | None = None,
          negrita: bool = False, cursiva: bool = False) -> Paragraph:
    """Añade texto con un marcado mínimo: **negrita**, *cursiva*, __subrayado__.

    Los tabuladores («\\t») se conservan para rellenar con línea hasta la
    siguiente tabulación.
    """
    estado = {"**": negrita, "*": cursiva, "__": False}
    for trozo in _MARCAS.split(contenido):
        if trozo in estado:
            estado[trozo] = not estado[trozo]
            continue
        if not trozo:
            continue
        run = parrafo.add_run(trozo)
        run.bold = estado["**"] or None
        run.italic = estado["*"] or None
        run.underline = estado["__"] or None
        if tam is not None:
            run.font.size = tam
        if color is not None:
            run.font.color.rgb = color
    return parrafo


def parrafo(doc, contenido: str = "", *, alineacion=WD_ALIGN_PARAGRAPH.JUSTIFY,
            antes: float = 0, despues: float | None = None, sangria: float = 0,
            **formato) -> Paragraph:
    p = doc.add_paragraph()
    p.alignment = alineacion
    p.paragraph_format.space_before = Pt(antes)
    if despues is not None:
        p.paragraph_format.space_after = Pt(despues)
    if sangria:
        p.paragraph_format.left_indent = Cm(sangria)
    if contenido:
        texto(p, contenido, **formato)
    return p


def campo(doc, contenido: str, *paradas_cm: float, antes: float = 6, sangria: float = 0,
          **formato) -> Paragraph:
    """Línea de un formulario: cada «\\t» del texto se rellena con una línea
    hasta la parada correspondiente (en cm desde el margen). Sin paradas, la
    línea llega hasta el margen derecho.
    """
    p = parrafo(doc, contenido, alineacion=WD_ALIGN_PARAGRAPH.LEFT, antes=antes,
                sangria=sangria, **formato)
    paradas = paradas_cm or (ANCHO_TEXTO_CM,)
    for parada in paradas:
        alineacion = (WD_TAB_ALIGNMENT.RIGHT if parada >= ANCHO_TEXTO_CM - 0.01
                      else WD_TAB_ALIGNMENT.LEFT)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(parada), alineacion, WD_TAB_LEADER.LINES)
    return p


def titulo(doc, contenido: str, tam: float, *, antes: float = 0, despues: float = 2,
           color: RGBColor | None = None, negrita: bool = True) -> Paragraph:
    return parrafo(doc, contenido, alineacion=WD_ALIGN_PARAGRAPH.CENTER, antes=antes,
                   despues=despues, tam=Pt(tam), color=color, negrita=negrita)


# --- Utilidades XML -------------------------------------------------------------

def imagen(p: Paragraph, ruta: Path, **tamano) -> None:
    """Imagen en línea sin separación lateral (LibreOffice añade 0,32 cm si falta)."""
    forma = p.add_run().add_picture(str(ruta), **tamano)
    for lado in ("distT", "distB", "distL", "distR"):
        forma._inline.set(lado, "0")


def _sin_espacios(p: Paragraph) -> None:
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0


def borde_inferior(p: Paragraph, color_hex: str, grosor_octavos: int = 6) -> None:
    _borde(p, "bottom", color_hex, grosor_octavos)


def borde_superior(p: Paragraph, color_hex: str = "000000", grosor_octavos: int = 6) -> None:
    _borde(p, "top", color_hex, grosor_octavos)


def _borde(p: Paragraph, lado: str, color_hex: str, grosor_octavos: int) -> None:
    pPr = p._p.get_or_add_pPr()
    bordes = OxmlElement("w:pBdr")
    linea = OxmlElement(f"w:{lado}")
    linea.set(qn("w:val"), "single")
    linea.set(qn("w:sz"), str(grosor_octavos))
    linea.set(qn("w:space"), "1")
    linea.set(qn("w:color"), color_hex)
    bordes.append(linea)
    # Respetar el orden de hijos de w:pPr que exige el esquema OOXML.
    pPr.insert_element_before(
        bordes, "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap",
        "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi",
        "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing",
        "w:mirrorIndents", "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
        "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr",
        "w:pPrChange",
    )


def fijar_anchos(tabla: Table, anchos) -> None:
    """Anchos fijos coherentes en rejilla y celdas (Word y LibreOffice los respetan así)."""
    tabla.autofit = False
    for columna, ancho in zip(tabla.columns, anchos):
        columna.width = ancho
    for fila in tabla.rows:
        for celda, ancho in zip(fila.cells, anchos):
            celda.width = ancho
    tblW = tabla._tbl.tblPr.find(qn("w:tblW"))
    if tblW is not None:
        tblW.set(qn("w:type"), "dxa")
        tblW.set(qn("w:w"), str(int(sum(anchos) / 635)))  # EMU → twips


def sin_bordes(tabla: Table, sin_margen_lateral: bool = False) -> None:
    tblPr = tabla._tbl.tblPr
    _bordes_tabla(tabla, {})
    if sin_margen_lateral:
        margenes = OxmlElement("w:tblCellMar")
        for lado in ("left", "right"):
            elemento = OxmlElement(f"w:{lado}")
            elemento.set(qn("w:w"), "0")
            elemento.set(qn("w:type"), "dxa")
            margenes.append(elemento)
        tblPr.insert_element_before(margenes, "w:tblLook", "w:tblCaption",
                                    "w:tblDescription", "w:tblPrChange")


# --- Tablas de datos ------------------------------------------------------------

# Caracteres por cm de una línea en Calibri a 1 pt (para estimar cuánto ocupa un texto).
_CARACTERES_CM_PT = 62.0


def lineas_estimadas(textos: list[str], anchos_cm: list[float], tam: float) -> int:
    """Líneas que ocupará la fila más alta de cada fila de una tabla (aproximado)."""
    caracteres_cm = _CARACTERES_CM_PT / tam
    lineas = 1
    for contenido, ancho in zip(textos, anchos_cm):
        capacidad = max(1, int((ancho - 0.4) * caracteres_cm))
        lineas = max(lineas, -(-len(contenido) // capacidad))
    return lineas


def tabla_datos(doc, cabeceras: list[str], filas: list[list[str]], anchos_cm: list[float],
                tam: float = 8.5) -> Table:
    """Tabla con cabecera en azul corporativo y filetes horizontales finos."""
    tabla = doc.add_table(rows=1 + len(filas), cols=len(cabeceras))
    fijar_anchos(tabla, [Cm(a) for a in anchos_cm])
    _bordes_tabla(tabla, {
        "top": ("single", "519AC8"), "bottom": ("single", "519AC8"),
        "insideH": ("single", "BFBFBF"),
        "left": None, "right": None, "insideV": None,
    })

    for i, (fila, valores) in enumerate(zip(tabla.rows, [cabeceras, *filas])):
        es_cabecera = i == 0
        if es_cabecera:
            fila._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        for celda, valor in zip(fila.cells, valores):
            celda.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if es_cabecera:
                _sombreado(celda, "519AC8")
            p = celda.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.0
            texto(p, valor, tam=Pt(tam), negrita=es_cabecera,
                  color=RGBColor(0xFF, 0xFF, 0xFF) if es_cabecera else None)
    return tabla


def _sombreado(celda, color_hex: str) -> None:
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color_hex)
    celda._tc.get_or_add_tcPr().insert_element_before(
        shd, "w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText", "w:vAlign",
        "w:hideMark")


def _bordes_tabla(tabla: Table, lados: dict) -> None:
    bordes = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        elemento = OxmlElement(f"w:{lado}")
        estilo = lados.get(lado)
        if estilo is None:
            elemento.set(qn("w:val"), "nil")
        else:
            elemento.set(qn("w:val"), estilo[0])
            elemento.set(qn("w:sz"), "4")
            elemento.set(qn("w:space"), "0")
            elemento.set(qn("w:color"), estilo[1])
        bordes.append(elemento)
    tabla._tbl.tblPr.insert_element_before(bordes, "w:shd", "w:tblLayout", "w:tblCellMar",
                                           "w:tblLook", "w:tblCaption", "w:tblDescription",
                                           "w:tblPrChange")
