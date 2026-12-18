"""Datos de un encuentro: lo único que cambia de una edición a otra.

Se guardan en un fichero por encuentro con extensión ``.rcap`` («Renovación Carismática
Autorización Paterna»), en formato TOML (ver ``encuentros/ejemplo-enj26.rcap``).
"""

from __future__ import annotations

import json
import re
import sys
import tomllib
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from .fechas import fecha_larga, leer_fecha, lista, texto_fechas

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
# Dentro de un ejecutable de PyInstaller los recursos (logos) están en sys._MEIPASS.
EMPAQUETADO = getattr(sys, "frozen", False)
RAIZ_RECURSOS = Path(getattr(sys, "_MEIPASS", RAIZ_PROYECTO))
DIR_LOGOS = RAIZ_RECURSOS / "logos"
LOGO_RCCE = DIR_LOGOS / "rcce.png"

# Datos fijos de la RCCE que aparecen en los textos legales.
DIRECCION_RCCE = "C/ Higinio Rodríguez, 59 local A, 28018 Madrid"

LEYENDA_POR_DEFECTO = ["Ministerio Nacional de Jóvenes"]
LOGO_SECUNDARIO_POR_DEFECTO = DIR_LOGOS / "logo-mnj.png"
ICONO_APLICACION = DIR_LOGOS / "icono.png"

# Organizadores habituales: leyenda y distintivo secundario (accesos rápidos de la GUI).
ORGANIZADORES = {
    "MNJ": ("Ministerio Nacional de Jóvenes", LOGO_SECUNDARIO_POR_DEFECTO),
    "MNN": ("Ministerio Nacional de Niños", DIR_LOGOS / "logo-mnn.png"),
}

# Extensión de los ficheros de encuentro. Los .toml de versiones anteriores se siguen
# abriendo (el contenido es el mismo).
EXTENSION = ".rcap"
EXTENSIONES_ADMITIDAS = (EXTENSION, ".toml")

_UN_DIA = timedelta(days=1)

_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ErrorDatos(ValueError):
    """Los datos del encuentro no son válidos."""


@dataclass
class Lugar:
    nombre: str          # «Seminario de Rozas»
    direccion: str       # «Carretera 501, km 69.5 (28649)»
    localidad: str       # «Rozas de Puerto Real»
    provincia: str       # «Madrid»

    @property
    def localidad_y_provincia(self) -> str:
        """«Sigüenza (Guadalajara)»; solo «Madrid» si coinciden."""
        if not self.provincia or self.provincia.casefold() == self.localidad.casefold():
            return self.localidad
        return f"{self.localidad} ({self.provincia})"

    @property
    def completo(self) -> str:
        """«Seminario de Rozas. Carretera 501, km 69.5 (28649), Rozas de Puerto Real, Madrid»."""
        partes = [self.direccion, self.localidad]
        if self.provincia.casefold() != self.localidad.casefold():
            partes.append(self.provincia)
        partes = [p for p in partes if p]
        return f"{self.nombre}. {', '.join(partes)}" if partes else self.nombre

    @property
    def direccion_y_localidad(self) -> str:
        """«C/ Mayor, 10 (27600), Sarria (Lugo)» (columna de la tabla del itinerario)."""
        return ", ".join(p for p in (self.direccion, self.localidad_y_provincia) if p)

    def errores(self, donde: str = "del lugar") -> list[str]:
        errores = []
        if not self.nombre.strip():
            errores.append(f"Falta el nombre {donde}.")
        if not self.localidad.strip():
            errores.append(f"Falta la localidad {donde}.")
        return errores


@dataclass
class Etapa:
    """Alojamiento de una noche en un encuentro itinerante (peregrinación…)."""

    noche: date
    lugar: Lugar

    @property
    def texto_noche(self) -> str:
        return fecha_larga(self.noche)


@dataclass
class Organizador:
    """Órgano de servicio, ministerio o grupo que convoca (guía de estilo, apdo. 03)."""

    leyenda: list[str] = field(default_factory=lambda: list(LEYENDA_POR_DEFECTO))
    logo: Path | None = LOGO_SECUNDARIO_POR_DEFECTO


@dataclass
class Encuentro:
    nombre: str                  # «Encuentro Nacional de Jóvenes»
    fecha_inicio: date
    fecha_fin: date
    correo: str                  # correo de contacto de la organización
    lugar: Lugar | None = None   # alojamiento único para todo el encuentro…
    etapas: list[Etapa] = field(default_factory=list)   # …o uno por noche (itinerario)
    siglas: str = ""             # «ENJ'26» (opcional)
    articulo: str = "el"         # «el» Encuentro / «la» Pascua…
    organizador: Organizador = field(default_factory=Organizador)
    pregunta_natacion: bool = True   # ficha médica: ¿preguntar el nivel de natación?

    # --- Textos derivados -------------------------------------------------

    @property
    def titulo(self) -> str:
        """«ENCUENTRO NACIONAL DE JÓVENES – ENJ'26»."""
        titulo = self.nombre.upper()
        return f"{titulo} – {self.siglas}" if self.siglas else titulo

    @property
    def nombre_corto(self) -> str:
        return self.siglas or self.nombre

    @property
    def con_articulo(self) -> str:
        """«el Encuentro Nacional de Jóvenes»."""
        return f"{self.articulo} {self.nombre}"

    @property
    def organizado(self) -> str:
        return "organizada" if self.articulo == "la" else "organizado"

    @property
    def texto_fechas(self) -> str:
        return texto_fechas(self.fecha_inicio, self.fecha_fin)

    # --- Alojamiento ------------------------------------------------------

    @property
    def itinerante(self) -> bool:
        return bool(self.etapas)

    @property
    def etapas_ordenadas(self) -> list[Etapa]:
        return sorted(self.etapas, key=lambda e: e.noche)

    @property
    def noches(self) -> list[date]:
        """Noches del encuentro: de la fecha de inicio a la víspera de la de fin."""
        return [date.fromordinal(o)
                for o in range(self.fecha_inicio.toordinal(), self.fecha_fin.toordinal())]

    @property
    def localidades(self) -> str:
        """«Sarria, Portomarín y Santiago de Compostela» (sin repetir, en orden)."""
        if not self.itinerante:
            return self.lugar.localidad_y_provincia if self.lugar else ""
        vistas: list[str] = []
        for etapa in self.etapas_ordenadas:
            if etapa.lugar.localidad not in vistas:
                vistas.append(etapa.lugar.localidad)
        return lista(vistas)

    # --- Validación -------------------------------------------------------

    def errores(self) -> list[str]:
        errores = []
        if not self.nombre.strip():
            errores.append("Falta el nombre del encuentro.")
        if self.fecha_fin < self.fecha_inicio:
            errores.append("La fecha de fin es anterior a la de inicio.")
        errores += self._errores_alojamiento()
        if not self.correo.strip():
            errores.append("Falta el correo de contacto.")
        elif not _CORREO.match(self.correo.strip()):
            errores.append(f"El correo «{self.correo}» no parece válido.")
        if self.articulo not in ("el", "la"):
            errores.append("El artículo debe ser «el» o «la».")
        if not any(l.strip() for l in self.organizador.leyenda):
            errores.append("Falta la leyenda del organizador.")
        if self.organizador.logo is not None and not self.organizador.logo.is_file():
            errores.append(f"No se encuentra el logo secundario: {self.organizador.logo}")
        if not LOGO_RCCE.is_file():
            errores.append(f"No se encuentra el logo oficial de la RCCE: {LOGO_RCCE}")
        return errores

    def _errores_alojamiento(self) -> list[str]:
        if self.lugar is not None and self.etapas:
            return ["Indica un lugar único o un itinerario por noches, no ambos."]
        if self.lugar is not None:
            return self.lugar.errores()
        if not self.etapas:
            return ["Falta el lugar del encuentro (o el itinerario por noches)."]

        errores = []
        vistas: set[date] = set()
        for etapa in self.etapas_ordenadas:
            donde = f"del alojamiento de la noche del {etapa.texto_noche}"
            errores += etapa.lugar.errores(donde)
            if etapa.noche in vistas:
                errores.append(f"La noche del {etapa.texto_noche} está repetida.")
            vistas.add(etapa.noche)
            if not self.fecha_inicio <= etapa.noche < max(self.fecha_fin, self.fecha_inicio + _UN_DIA):
                errores.append(f"La noche del {etapa.texto_noche} está fuera de las fechas "
                               "del encuentro.")
        return errores

    def avisos(self) -> list[str]:
        """Posibles descuidos que no impiden generar los documentos."""
        if not self.itinerante:
            return []
        con_alojamiento = {e.noche for e in self.etapas}
        return [f"No hay alojamiento para la noche del {fecha_larga(n)}."
                for n in self.noches if n not in con_alojamiento]

    def validar(self) -> None:
        errores = self.errores()
        if errores:
            raise ErrorDatos("\n".join(errores))


# --- Lectura y escritura de ficheros TOML -------------------------------------

def _resolver_ruta(valor: str, base: Path) -> Path:
    """Rutas relativas: primero junto al fichero del encuentro, luego en los recursos."""
    ruta = Path(valor).expanduser()
    if ruta.is_absolute():
        return ruta
    for candidata in (base / ruta, RAIZ_RECURSOS / ruta):
        if candidata.exists():
            return candidata.resolve()
    return (base / ruta).resolve()


def _fecha(valor, campo: str) -> date:
    if isinstance(valor, date):
        return valor
    try:
        return leer_fecha(str(valor))
    except ValueError as e:
        raise ErrorDatos(f"Fecha no válida en «{campo}»: {valor!r}") from e


def _texto(seccion: dict, clave: str, defecto: str | None = None) -> str:
    valor = seccion.get(clave, defecto)
    if valor is None:
        raise ErrorDatos(f"Falta el campo obligatorio «{clave}».")
    return str(valor).strip()


def _lugar(seccion: dict) -> Lugar:
    return Lugar(
        nombre=_texto(seccion, "nombre"),
        direccion=_texto(seccion, "direccion", ""),
        localidad=_texto(seccion, "localidad"),
        provincia=_texto(seccion, "provincia", ""),
    )


def desde_dict(datos: dict, base: Path = RAIZ_PROYECTO) -> Encuentro:
    enc = datos.get("encuentro", {})
    org = datos.get("organizador", {})
    ficha = datos.get("ficha_medica", {})

    leyenda = org.get("leyenda", LEYENDA_POR_DEFECTO)
    if isinstance(leyenda, str):
        leyenda = [leyenda]

    if "logo" in org:
        logo = _resolver_ruta(org["logo"], base) if org["logo"] else None
    else:
        logo = LOGO_SECUNDARIO_POR_DEFECTO

    return Encuentro(
        nombre=_texto(enc, "nombre"),
        siglas=_texto(enc, "siglas", ""),
        articulo=_texto(enc, "articulo", "el").lower(),
        fecha_inicio=_fecha(enc.get("fecha_inicio"), "fecha_inicio"),
        fecha_fin=_fecha(enc.get("fecha_fin"), "fecha_fin"),
        correo=_texto(enc, "correo"),
        lugar=_lugar(datos["lugar"]) if "lugar" in datos else None,
        etapas=[Etapa(noche=_fecha(et.get("noche"), "etapas.noche"), lugar=_lugar(et))
                for et in datos.get("etapas", [])],
        organizador=Organizador(leyenda=[str(l) for l in leyenda], logo=logo),
        pregunta_natacion=bool(ficha.get("pregunta_natacion", True)),
    )


def cargar(ruta: Path) -> Encuentro:
    ruta = Path(ruta)
    try:
        with ruta.open("rb") as f:
            datos = tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        raise ErrorDatos(f"El fichero {ruta} no es TOML válido: {e}") from e
    return desde_dict(datos, base=ruta.resolve().parent)


def _toml(valor) -> str:
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, list):
        return "[" + ", ".join(_toml(v) for v in valor) + "]"
    return json.dumps(str(valor), ensure_ascii=False)


def _ruta_para_guardar(ruta: Path) -> str:
    try:
        return ruta.resolve().relative_to(RAIZ_RECURSOS.resolve()).as_posix()
    except ValueError:
        return str(ruta)


def _lineas_lugar(lugar: Lugar) -> list[str]:
    return [
        f"nombre = {_toml(lugar.nombre)}",
        f"direccion = {_toml(lugar.direccion)}",
        f"localidad = {_toml(lugar.localidad)}",
        f"provincia = {_toml(lugar.provincia)}",
    ]


def a_toml(e: Encuentro) -> str:
    leyenda = e.organizador.leyenda
    logo = _ruta_para_guardar(e.organizador.logo) if e.organizador.logo else ""
    lineas = [
        "# Datos del encuentro para generar las autorizaciones.",
        "",
        "[encuentro]",
        f"nombre = {_toml(e.nombre)}",
        f"siglas = {_toml(e.siglas)}",
        f"articulo = {_toml(e.articulo)}  # «el» o «la»",
        f"fecha_inicio = {_toml(e.fecha_inicio)}",
        f"fecha_fin = {_toml(e.fecha_fin)}",
        f"correo = {_toml(e.correo)}",
        "",
    ]
    if e.lugar is not None:
        lineas += ["[lugar]", *_lineas_lugar(e.lugar), ""]
    for etapa in e.etapas_ordenadas:
        lineas += ["[[etapas]]", f"noche = {_toml(etapa.noche)}", *_lineas_lugar(etapa.lugar), ""]
    lineas += [
        "[organizador]",
        f"leyenda = {_toml(leyenda[0] if len(leyenda) == 1 else leyenda)}",
        f"logo = {_toml(logo)}  # vacío = sin logo secundario",
        "",
        "[ficha_medica]",
        f"pregunta_natacion = {_toml(e.pregunta_natacion)}",
        "",
    ]
    return "\n".join(lineas)


def guardar(e: Encuentro, ruta: Path) -> None:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(a_toml(e), encoding="utf-8")
