"""Ficha médica del participante."""

from __future__ import annotations

from docx.document import Document as DocumentoWord
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from ..maquetacion import campo, nuevo_documento, parrafo, titulo
from ..modelo import DIRECCION_RCCE, Encuentro

TITULO = "Ficha médica"

LEGAL = (
    "*Manifiesto voluntariamente que de forma expresa doy mi CONSENTIMIENTO para que sean "
    "objeto de tratamiento la información de carácter personal y toda la información "
    "relacionada conmigo y, que sean incorporadas en un fichero titularidad de Renovación "
    "Carismática Católica en España, cuya finalidad es mantener el contacto con miembros y "
    "simpatizantes, así como el seguimiento de los mismos. Asimismo, una finalidad es la de "
    "poder enviar, de manera periódica, información y publicidad sobre nuestras actividades y "
    "servicios. Si en el plazo de 30 días, usted no nos manifiesta su negativa, entenderemos "
    "que presta su consentimiento para el tratamiento de los datos facilitados.*",

    "*Manifiesto que quedo informado por Renovación Carismática Católica en España que tan "
    "solo se han recogido los datos estrictamente necesarios para la prestación de los "
    "servicios. Así como que los datos facilitados no se comunicarán a terceros ajenos a ella, "
    "salvo entidades cuando sea necesaria su participación en el proceso y en los casos "
    "legalmente previstos. De acuerdo con lo dispuesto en el RGPD quedo informado de que "
    "tengo derecho a ejercitar los derechos de acceso, rectificación, cancelación/supresión, "
    "oposición, limitación o portabilidad así como para revocar el consentimiento aquí "
    "prestado sobre los datos tratados o cedidos. El Interviniente podrá dirigirse (mediante "
    "escrito, o bien, presencialmente en horario de atención al público) ante RENOVACIÓN "
    f"CARISMÁTICA CATÓLICA EN ESPAÑA, {DIRECCION_RCCE}, adjuntando fotocopia de DNI o "
    "documento identificativo equivalente.*",
)


def construir(e: Encuentro) -> DocumentoWord:
    doc = nuevo_documento(e, TITULO)

    titulo(doc, e.titulo, 13, despues=0)
    titulo(doc, "Ficha Médica", 22, negrita=False, despues=0)
    parrafo(doc, "ESCRIBIR EN MAYÚSCULAS", alineacion=WD_ALIGN_PARAGRAPH.RIGHT,
            despues=2, tam=Pt(8))

    grande = {"tam": Pt(12)}
    campo(doc, "**Nombre del participante:** \t", antes=4, **grande)
    campo(doc, "**Peso:** \t  **Edad:** \t", 7.0, 17.0, antes=6, **grande)

    campo(doc, "Nº de cartilla de la **Seguridad Social** o seguro médico: \t")
    campo(doc, "**Alergias** (a alimentos, a medicamentos, a animales, a picaduras…)")
    campo(doc, "\t")
    if e.pregunta_natacion:
        campo(doc, "Nivel de **natación** (no sabe / nivel bajo / nada correctamente): \t")
    campo(doc, "¿Ha padecido **alguna enfermedad** reseñable u operación?")
    campo(doc, "\t")
    campo(doc, "¿Está tomando alguna **medicación**? \t")
    campo(doc, "Si es así, ¿cuál es el tratamiento? (medicamento, causa, dosis…) \t")
    campo(doc, "\t")
    campo(doc, "¿Se encuentra bajo algún tipo de **régimen alimenticio**? Si es así, ¿cuál? \t")
    campo(doc, "\t")
    campo(doc, "¿Tiene alguna **discapacidad** física o intelectual? \t")
    campo(doc, "¿Qué medicamentos suele tomar **si le duele la cabeza, el estómago**…? "
               "Indique también la dosis")
    campo(doc, "\t")
    campo(doc, "**Otros comentarios de interés** (padece insomnio, enuresis, es sonámbulo, "
               "asmático, etc.)")
    campo(doc, "\t")

    campo(doc, "En \t a \t de \t de \t", 6.0, 8.5, 12.5, 15.0, antes=14)
    parrafo(doc, "**Firma** del **padre** / **madre** / **tutor** (rodear): **Certifico la "
                 "veracidad de los datos expuestos.**", antes=10, tam=Pt(11))
    campo(doc, "**Nombre:** \t", 10.0, antes=26)
    campo(doc, "**DNI:** \t", 10.0)

    parrafo(doc, "*El encuentro no se hace responsable de las consecuencias derivadas de lo "
                 "que no figure en esta ficha.*", antes=10, tam=Pt(8.5))
    for bloque in LEGAL:
        parrafo(doc, bloque, antes=3, despues=0, tam=Pt(6.5))
    return doc
