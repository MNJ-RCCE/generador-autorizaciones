"""Autorización paterna general para participar en el encuentro."""

from __future__ import annotations

from docx.document import Document as DocumentoWord
from docx.enum.text import WD_ALIGN_PARAGRAPH

from ..maquetacion import campo, lineas_estimadas, nuevo_documento, parrafo, tabla_datos, titulo
from ..modelo import Encuentro

TITULO = "Autorización paterna"

# Itinerario (encuentros con alojamiento distinto cada noche).
CABECERAS_ITINERARIO = ["Noche del", "Alojamiento", "Dirección y localidad"]
ANCHOS_ITINERARIO = [3.3, 5.7, 8.0]
TAM_ITINERARIO = 8.5
# Líneas de tabla que caben en la primera página junto al resto de la autorización;
# si el itinerario ocupa más, va en un anexo en la página siguiente.
MAX_LINEAS_EN_PAGINA = 6


def filas_itinerario(e: Encuentro) -> list[list[str]]:
    return [[et.texto_noche, et.lugar.nombre, et.lugar.direccion_y_localidad]
            for et in e.etapas_ordenadas]


def itinerario_en_anexo(e: Encuentro) -> bool:
    filas = filas_itinerario(e)
    lineas = sum(lineas_estimadas(f, ANCHOS_ITINERARIO, TAM_ITINERARIO) for f in filas)
    return lineas > MAX_LINEAS_EN_PAGINA


def _tabla_itinerario(doc, e: Encuentro) -> None:
    tabla_datos(doc, CABECERAS_ITINERARIO, filas_itinerario(e), ANCHOS_ITINERARIO,
                TAM_ITINERARIO)


def _punto_participacion(e: Encuentro, anexo: bool) -> str:
    inicio = ("2. Que en calidad de representante legal del menor, presta su consentimiento "
              f"para la participación de éste en {e.articulo} **{e.nombre}, {e.texto_fechas}")
    if not e.itinerante:
        return (f"{inicio}, hospedándose en {e.lugar.completo}**, cuyo contenido y "
                "desarrollo declara conocer plenamente.")
    donde = ("que figuran en el **anexo** de esta autorización" if anexo
             else "que se indican a continuación")
    return (f"{inicio}**, con el itinerario y los alojamientos {donde}, cuyo contenido y "
            "desarrollo declara conocer plenamente" + ("." if anexo else ":"))


def construir(e: Encuentro) -> DocumentoWord:
    doc = nuevo_documento(e, TITULO)
    anexo = e.itinerante and itinerario_en_anexo(e)

    titulo(doc, e.titulo, 13)
    titulo(doc, "AUTORIZACIÓN PATERNA", 15, antes=4, despues=8)

    campo(doc, "D./Dña. \t,", 16.7)
    campo(doc, "con D.N.I. o NIE nº \t,", 9.0)
    campo(doc, "con domicilio en \t")
    campo(doc, "y número de teléfono \t, como padre/madre/representante legal del menor", 7.5)
    campo(doc, "\t, autoriza su participación en el evento indicado más abajo "
               "(en adelante, el «Evento») y, asimismo, manifiesta:", 10.5)

    puntos = [
        "1. Que es titular de la patria potestad y, por tanto, representante legal "
        "del menor antes referido.",

        _punto_participacion(e, anexo),

        "3. Que autoriza a la Renovación Carismática Católica en España (en adelante, "
        "RCCE) el uso de los datos del menor siempre en relación con el Evento.",

        "4. Que autoriza a los responsables del Evento a tomar las medidas que a su "
        "juicio sean precisas en caso de urgente enfermedad, accidente y/o intervención "
        "quirúrgica, después de haber oído a los facultativos __y sólo en el caso de no "
        "haber sido posible nuestra localización__ en el domicilio indicado en este "
        "formulario, renunciando a plantear por nuestra parte reclamación alguna por "
        "las posibles consecuencias de tales medidas.",

        "5. Que autoriza a incorporar los datos de carácter personal facilitados en un "
        "fichero automatizado cuyo responsable y destinatario es RCCE a los únicos "
        "efectos de la adecuada gestión del Evento.",
    ]
    for i, punto in enumerate(puntos):
        parrafo(doc, punto, antes=10 if i == 0 else 4)
        if i == 1 and e.itinerante and not anexo:
            _tabla_itinerario(doc, e)

    parrafo(doc, "Los datos de carácter personal facilitados no serán utilizados con fines "
                 "promocionales, publicitarios o comerciales. En cualquier momento, Usted "
                 "podrá ejercitar los derechos de acceso, rectificación, oposición y "
                 "cancelación respecto a sus datos personales y/o a los del menor en Calle "
                 "Higinio Rodríguez, número 59, 28018 de Madrid.", antes=4)

    parrafo(doc, "6. Que autoriza el uso de la imagen del menor dentro de las actividades y "
                 "proyectos publicitarios que se lleven a cabo en el Evento. *(**En caso de "
                 "no autorizar el uso de la imagen del menor** con estos fines, debe "
                 "comunicarlo al correo de contacto de la organización, que en este Evento "
                 f"es el siguiente: **{e.correo}**).*", antes=4)

    parrafo(doc, "RCCE le informa de que, atendiendo a su estricta política de seguridad y "
                 "protección del menor, los datos enviados para participar en el Evento serán "
                 "destruidos una vez utilizados en el Evento.", antes=4)

    campo(doc, "En \t, a \t de \t de \t.", 5.0, 7.0, 11.0, 13.0, antes=18)

    campo(doc, "\t", 8.0, antes=40, despues=0)
    parrafo(doc, "Fdo.: Padre/Madre/Representante legal", alineacion=WD_ALIGN_PARAGRAPH.LEFT)

    if anexo:
        doc.add_page_break()
        titulo(doc, e.titulo, 13)
        titulo(doc, "ANEXO A LA AUTORIZACIÓN PATERNA", 15, antes=4, despues=2)
        titulo(doc, "Itinerario y alojamientos", 11, negrita=False, despues=10)
        campo(doc, "**Nombre y apellidos del menor:** \t", antes=0, despues=10)
        _tabla_itinerario(doc, e)
    return doc
