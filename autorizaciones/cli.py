"""Interfaz de consola.

    autorizaciones nuevo                      asistente: pregunta los datos, guarda y genera
    autorizaciones generar FICHERO.rcap       genera los documentos de un encuentro guardado
    autorizaciones documentos                 lista los documentos disponibles
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import TypeVar

from .documentos import DOCUMENTOS, generar
from .fechas import fecha_corta, fecha_larga, leer_fecha
from .modelo import (
    LEYENDA_POR_DEFECTO,
    LOGO_SECUNDARIO_POR_DEFECTO,
    EMPAQUETADO,
    EXTENSION,
    RAIZ_PROYECTO,
    RAIZ_RECURSOS,
    Encuentro,
    ErrorDatos,
    Etapa,
    Lugar,
    Organizador,
    cargar,
    guardar,
)

# En el ejecutable empaquetado la carpeta del programa no es escribible: se usa la actual.
_BASE = Path.cwd() if EMPAQUETADO else RAIZ_PROYECTO
DIR_ENCUENTROS = _BASE / "encuentros"
DIR_SALIDA = _BASE / "salida"

T = TypeVar("T")


# --- Preguntas en consola -----------------------------------------------------------

def preguntar(etiqueta: str, defecto: str | None = None, *, obligatorio: bool = True,
              convertir: Callable[[str], T] = str) -> T:
    sufijo = f" [{defecto}]" if defecto else ""
    while True:
        respuesta = input(f"{etiqueta}{sufijo}: ").strip()
        if not respuesta and defecto is not None:
            respuesta = defecto
        if not respuesta and obligatorio:
            print("  Este dato es obligatorio.")
            continue
        try:
            return convertir(respuesta)
        except ValueError as e:
            print(f"  Valor no válido: {e}")


def preguntar_si_no(etiqueta: str, defecto: bool) -> bool:
    opciones = "S/n" if defecto else "s/N"
    while True:
        respuesta = input(f"{etiqueta} [{opciones}]: ").strip().lower()
        if not respuesta:
            return defecto
        if respuesta in ("s", "si", "sí"):
            return True
        if respuesta in ("n", "no"):
            return False
        print("  Responde «s» o «n».")


def _articulo(texto: str) -> str:
    texto = texto.lower()
    if texto not in ("el", "la"):
        raise ValueError("escribe «el» o «la»")
    return texto


def _correo(texto: str) -> str:
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", texto):
        raise ValueError("no parece un correo electrónico")
    return texto


def _logo(texto: str) -> Path | None:
    if texto in ("-", "ninguno"):
        return None
    ruta = Path(texto).expanduser()
    if not ruta.is_absolute():
        ruta = RAIZ_RECURSOS / ruta
    if not ruta.is_file():
        raise ValueError(f"no existe {ruta}")
    return ruta


def preguntar_lugar(anterior: Lugar | None = None) -> Lugar:
    """Pide un alojamiento; con «anterior», Intro repite sus datos (noches seguidas)."""
    nombre = preguntar("Nombre de la casa (p. ej. Seminario de Rozas)",
                       anterior.nombre if anterior else None)
    mismo = anterior is not None and nombre == anterior.nombre
    return Lugar(
        nombre=nombre,
        direccion=preguntar("Dirección con código postal (opcional)",
                            anterior.direccion if mismo else "", obligatorio=False),
        localidad=preguntar("Localidad", anterior.localidad if mismo else None),
        provincia=preguntar("Provincia", anterior.provincia if anterior else "",
                            obligatorio=False),
    )


def preguntar_itinerario(inicio, fin) -> list[Etapa]:
    print("Indica el alojamiento de cada noche (Intro repite el de la noche anterior).")
    etapas: list[Etapa] = []
    anterior = None
    for ordinal in range(inicio.toordinal(), fin.toordinal()):
        noche = date.fromordinal(ordinal)
        print(f"\n-- Noche del {fecha_larga(noche)} --")
        anterior = preguntar_lugar(anterior)
        etapas.append(Etapa(noche=noche, lugar=anterior))
    return etapas


def asistente() -> Encuentro:
    print("\n== Datos del encuentro ==")
    nombre = preguntar("Nombre del encuentro (p. ej. Encuentro Nacional de Jóvenes)")
    articulo = preguntar("Artículo («el» Encuentro, «la» Pascua…)", "el", convertir=_articulo)
    siglas = preguntar("Siglas o nombre corto (p. ej. ENJ'26; opcional)", "", obligatorio=False)
    inicio = preguntar("Fecha de inicio (dd/mm/aaaa)", convertir=leer_fecha)
    while True:
        fin = preguntar("Fecha de fin (dd/mm/aaaa)", fecha_corta(inicio), convertir=leer_fecha)
        if fin >= inicio:
            break
        print("  La fecha de fin no puede ser anterior a la de inicio.")
    correo = preguntar("Correo de contacto de la organización", convertir=_correo)

    print("\n== Alojamiento ==")
    lugar, etapas = None, []
    if fin > inicio and not preguntar_si_no("¿Se duerme todas las noches en el mismo sitio?", True):
        etapas = preguntar_itinerario(inicio, fin)
    else:
        lugar = preguntar_lugar()

    print("\n== Organizador (cabecera de los documentos) ==")
    leyenda = preguntar("Leyenda bajo el logo de la RCCE", LEYENDA_POR_DEFECTO[0])
    diocesis = preguntar("Diócesis (solo grupos de oración; opcional)", "", obligatorio=False)
    logo_defecto = LOGO_SECUNDARIO_POR_DEFECTO.relative_to(RAIZ_RECURSOS).as_posix()
    logo = preguntar("Logo secundario («-» para ninguno)", logo_defecto, convertir=_logo)

    print("\n== Ficha médica ==")
    natacion = preguntar_si_no("¿Incluir la pregunta sobre el nivel de natación?", False)

    return Encuentro(
        nombre=nombre, articulo=articulo, siglas=siglas,
        fecha_inicio=inicio, fecha_fin=fin, correo=correo, lugar=lugar, etapas=etapas,
        organizador=Organizador(leyenda=[leyenda] + ([diocesis] if diocesis else []), logo=logo),
        pregunta_natacion=natacion,
    )


def _nombre_fichero(encuentro: Encuentro) -> str:
    base = encuentro.nombre_corto.lower()
    base = re.sub(r"[^\w]+", "-", base).strip("-")
    return f"{base or 'encuentro'}{EXTENSION}"


# --- Comandos -------------------------------------------------------------------

def _directorio_salida(args, encuentro: Encuentro) -> Path:
    if args.salida:
        return Path(args.salida)
    return DIR_SALIDA / re.sub(r'[<>:"/\\|?*]', "-", encuentro.nombre_corto)


def _escribir(encuentro: Encuentro, args) -> int:
    directorio = _directorio_salida(args, encuentro)
    rutas = generar(encuentro, directorio, args.documentos)
    print(f"\nGenerados {len(rutas)} documento(s) en {directorio}:")
    for ruta in rutas:
        print(f"  · {ruta.name}")
    return 0


def _resumen(e: Encuentro) -> None:
    print("\nResumen:")
    print(f"  Título:       {e.titulo}")
    print(f"  Fechas:       {e.texto_fechas}")
    if e.itinerante:
        print("  Itinerario:")
        for etapa in e.etapas_ordenadas:
            print(f"    {etapa.texto_noche:<24} {etapa.lugar.nombre}, {etapa.lugar.localidad}")
    else:
        print(f"  Lugar:        {e.lugar.completo}")
    print(f"  Correo:       {e.correo}")
    print(f"  Organizador:  {' / '.join(e.organizador.leyenda)}")


def cmd_nuevo(args) -> int:
    encuentro = asistente()
    _resumen(encuentro)
    for aviso in encuentro.avisos():
        print(f"  ! {aviso}")
    errores = encuentro.errores()
    if errores:
        print("\n".join(f"  ✗ {e}" for e in errores), file=sys.stderr)
        return 1

    if preguntar_si_no("\n¿Guardar los datos para reutilizarlos más adelante?", True):
        defecto = args.guardar or str(DIR_ENCUENTROS / _nombre_fichero(encuentro))
        ruta = Path(preguntar("Fichero", defecto))
        if ruta.exists() and not preguntar_si_no(f"{ruta} ya existe. ¿Sobrescribir?", False):
            print("No se ha guardado.")
        else:
            guardar(encuentro, ruta)
            print(f"Guardado en {ruta}")

    if not preguntar_si_no("¿Generar ahora los documentos?", True):
        return 0
    return _escribir(encuentro, args)


def cmd_generar(args) -> int:
    encuentro = cargar(Path(args.fichero))
    for aviso in encuentro.avisos():
        print(f"Aviso: {aviso}", file=sys.stderr)
    return _escribir(encuentro, args)


def cmd_documentos(_args) -> int:
    for clave, tipo in DOCUMENTOS.items():
        print(f"  {clave:<10} {tipo.descripcion}")
    return 0


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="autorizaciones",
        description="Genera las autorizaciones y la ficha médica de un encuentro (.docx) "
                    "según la hoja de estilo de la RCCE.",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    opciones_salida = argparse.ArgumentParser(add_help=False)
    opciones_salida.add_argument(
        "-d", "--documentos", nargs="+", choices=list(DOCUMENTOS), metavar="DOC",
        help=f"documentos a generar: {', '.join(DOCUMENTOS)} (por defecto, todos)")
    opciones_salida.add_argument(
        "-s", "--salida", help="carpeta de destino (por defecto, salida/<siglas>)")

    p = sub.add_parser("nuevo", parents=[opciones_salida],
                       help="asistente para introducir los datos de un encuentro")
    p.add_argument("-g", "--guardar", help="fichero .rcap donde guardar los datos")
    p.set_defaults(func=cmd_nuevo)

    p = sub.add_parser("generar", parents=[opciones_salida],
                       help="genera los documentos a partir de un fichero .rcap")
    p.add_argument("fichero", help="fichero .rcap con los datos del encuentro")
    p.set_defaults(func=cmd_generar)

    p = sub.add_parser("documentos", help="lista los documentos disponibles")
    p.set_defaults(func=cmd_documentos)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ErrorDatos, FileNotFoundError, KeyError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nCancelado.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
