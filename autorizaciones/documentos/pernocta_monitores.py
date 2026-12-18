"""Autorización para que los monitores pernocten en los espacios de descanso de los menores."""

from __future__ import annotations

from docx.document import Document as DocumentoWord
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from ..maquetacion import borde_superior, campo, fijar_anchos, nuevo_documento, parrafo, sin_bordes, texto, titulo
from ..modelo import Encuentro

TITULO = "Autorización pernocta monitores"


def construir(e: Encuentro) -> DocumentoWord:
    doc = nuevo_documento(e, TITULO)

    titulo(doc, e.titulo, 13)
    titulo(doc, "AUTORIZACIÓN PATERNA", 15, antes=4, despues=12)

    parrafo(doc, "**PARA PERNOCTA DE MONITORES EN ESPACIOS DE DESCANSO DE MENORES**", despues=10)
    parrafo(doc, "**DATOS DE LOS PADRES / MADRES / TUTORES LEGALES**", despues=2)

    for n in (1, 2):
        campo(doc, f"{n}.  D./D.ña \t", antes=8, sangria=0.6)
        campo(doc, "DNI/NIE nº \t", antes=4, sangria=1.2)

    parrafo(doc, "En calidad de **padres/madres/tutores legales** del menor:", antes=14)
    campo(doc, "**Nombre y apellidos del menor:** \t", antes=6)
    campo(doc, "**Fecha de nacimiento:** \t / \t / \t", 5.2, 6.6, 8.4, antes=6)

    parrafo(doc, "**AUTORIZAN**", antes=14)
    if e.itinerante:
        donde = f"que se desarrollará en {e.localidades}"
        en_cada = " en cada uno de los alojamientos del itinerario"
    else:
        donde = f"que tendrá lugar en {e.lugar.localidad_y_provincia}"
        en_cada = ""
    parrafo(
        doc,
        f"Que el menor participe en {e.con_articulo} {e.organizado} por la Renovación "
        f"Carismática Católica en España, {donde} {e.texto_fechas} y, **autorizan "
        "expresamente** a que, durante el desarrollo de la actividad, **uno o varios monitores "
        "responsables designados por la organización pernocten en el mismo espacio, estancia "
        f"o instalación destinada al descanso del grupo de menores{en_cada}**, con la "
        "**única finalidad** de garantizar su **seguridad, "
        "supervisión, descanso adecuado y mantenimiento del orden**, actuando en todo "
        "momento conforme a la **legislación vigente**, a las **normas internas de la "
        "actividad** y a los **protocolos de protección del menor** de la entidad "
        "organizadora.",
        antes=4,
    )

    campo(doc, "Fecha: \t", 6.0, antes=18)

    # Firmas de ambos tutores, una junto a otra.
    firmas = doc.add_table(rows=1, cols=2)
    sin_bordes(firmas)
    fijar_anchos(firmas, (Cm(8.5), Cm(8.5)))
    for celda, n in zip(firmas.rows[0].cells, (1, 2)):
        hueco = celda.paragraphs[0]           # espacio para firmar
        hueco.paragraph_format.space_before = Pt(60)
        pie = celda.add_paragraph()
        pie.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pie.paragraph_format.right_indent = Cm(1)
        borde_superior(pie)
        texto(pie, f"Firma padre/madre/tutor legal {n}")
    return doc
