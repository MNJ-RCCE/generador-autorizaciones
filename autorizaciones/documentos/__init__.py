"""Catálogo de documentos que se pueden generar.

Para añadir un documento nuevo basta con crear su módulo (con ``TITULO`` y
``construir(encuentro)``) y registrarlo en ``DOCUMENTOS``.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from docx.document import Document as DocumentoWord

from ..modelo import Encuentro
from . import autorizacion_paterna, ficha_medica, pernocta_monitores


@dataclass(frozen=True)
class TipoDocumento:
    clave: str
    titulo: str
    descripcion: str
    construir: Callable[[Encuentro], DocumentoWord]

    def nombre_fichero(self, encuentro: Encuentro) -> str:
        nombre = f"{self.titulo} - {encuentro.nombre_corto}.docx"
        return re.sub(r'[<>:"/\\|?*]', "-", nombre)


DOCUMENTOS: dict[str, TipoDocumento] = {
    d.clave: d
    for d in (
        TipoDocumento("paterna", autorizacion_paterna.TITULO,
                      "Autorización paterna para participar en el encuentro",
                      autorizacion_paterna.construir),
        TipoDocumento("pernocta", pernocta_monitores.TITULO,
                      "Autorización para que los monitores duerman con los menores",
                      pernocta_monitores.construir),
        TipoDocumento("ficha", ficha_medica.TITULO,
                      "Ficha médica del participante",
                      ficha_medica.construir),
    )
}


def generar(encuentro: Encuentro, directorio: Path,
            claves: Iterable[str] | None = None) -> list[Path]:
    """Valida el encuentro y escribe los .docx pedidos (todos si ``claves`` es None)."""
    encuentro.validar()
    claves = list(claves) if claves else list(DOCUMENTOS)
    desconocidas = [c for c in claves if c not in DOCUMENTOS]
    if desconocidas:
        raise KeyError(f"Documento desconocido: {', '.join(desconocidas)}")

    directorio = Path(directorio)
    directorio.mkdir(parents=True, exist_ok=True)
    rutas = []
    for clave in claves:
        tipo = DOCUMENTOS[clave]
        ruta = directorio / tipo.nombre_fichero(encuentro)
        tipo.construir(encuentro).save(str(ruta))
        rutas.append(ruta)
    return rutas
