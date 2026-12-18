"""Utilidades para leer y escribir fechas en castellano."""

from __future__ import annotations

import re
from datetime import date

MESES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)

DIAS_SEMANA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")

# Hasta cuántos días seguidos se enumeran («los días 13, 14 y 15 de…»)
# en lugar de usar un rango («del 4 al 8 de…»).
MAX_DIAS_ENUMERADOS = 3


def _dia_mes(d: date) -> str:
    return f"{d.day} de {MESES[d.month - 1]}"


def fecha_larga(d: date) -> str:
    """«sábado 1 de agosto»."""
    return f"{DIAS_SEMANA[d.weekday()]} {_dia_mes(d)}"


def lista(elementos: list[str]) -> str:
    """«A», «A y B», «A, B y C»."""
    if len(elementos) <= 1:
        return "".join(elementos)
    return ", ".join(elementos[:-1]) + " y " + elementos[-1]


def texto_fechas(inicio: date, fin: date) -> str:
    """Describe el periodo del encuentro tal y como aparece en los documentos.

    >>> texto_fechas(date(2026, 12, 4), date(2026, 12, 8))
    'del 4 al 8 de diciembre de 2026'
    >>> texto_fechas(date(2026, 2, 13), date(2026, 2, 15))
    'los días 13, 14 y 15 de febrero de 2026'
    """
    if fin < inicio:
        raise ValueError("La fecha de fin es anterior a la de inicio.")

    if inicio == fin:
        return f"el día {_dia_mes(inicio)} de {inicio.year}"

    num_dias = (fin - inicio).days + 1
    mismo_mes = (inicio.year, inicio.month) == (fin.year, fin.month)

    if mismo_mes and num_dias <= MAX_DIAS_ENUMERADOS:
        dias = [str(inicio.day + i) for i in range(num_dias)]
        return f"los días {lista(dias)} de {MESES[inicio.month - 1]} de {inicio.year}"
    if mismo_mes:
        return f"del {inicio.day} al {_dia_mes(fin)} de {fin.year}"
    if inicio.year == fin.year:
        return f"del {_dia_mes(inicio)} al {_dia_mes(fin)} de {fin.year}"
    return f"del {_dia_mes(inicio)} de {inicio.year} al {_dia_mes(fin)} de {fin.year}"


_FORMATO_ES = re.compile(r"^\s*(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\s*$")


def leer_fecha(texto: str) -> date:
    """Acepta «4/12/2026», «04-12-2026» o el formato ISO «2026-12-04»."""
    m = _FORMATO_ES.match(texto)
    if m:
        dia, mes, anio = (int(g) for g in m.groups())
        return date(anio, mes, dia)
    return date.fromisoformat(texto.strip())


def fecha_corta(d: date) -> str:
    return d.strftime("%d/%m/%Y")
