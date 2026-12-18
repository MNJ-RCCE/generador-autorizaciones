from datetime import date
from pathlib import Path

import pytest
from docx import Document

from autorizaciones.documentos import DOCUMENTOS, generar
from autorizaciones.fechas import leer_fecha, texto_fechas
from autorizaciones.modelo import (
    RAIZ_PROYECTO, Encuentro, ErrorDatos, Lugar, Organizador, a_toml, cargar, guardar,
)

EJEMPLO = RAIZ_PROYECTO / "encuentros" / "ejemplo-enj26.toml"


# --- Fechas ---------------------------------------------------------------------

@pytest.mark.parametrize("inicio, fin, esperado", [
    ((2026, 12, 4), (2026, 12, 8), "del 4 al 8 de diciembre de 2026"),
    ((2026, 2, 13), (2026, 2, 15), "los días 13, 14 y 15 de febrero de 2026"),
    ((2026, 2, 14), (2026, 2, 15), "los días 14 y 15 de febrero de 2026"),
    ((2026, 7, 1), (2026, 7, 1), "el día 1 de julio de 2026"),
    ((2026, 7, 29), (2026, 8, 3), "del 29 de julio al 3 de agosto de 2026"),
    ((2026, 12, 30), (2027, 1, 2), "del 30 de diciembre de 2026 al 2 de enero de 2027"),
])
def test_texto_fechas(inicio, fin, esperado):
    assert texto_fechas(date(*inicio), date(*fin)) == esperado


def test_fechas_invertidas():
    with pytest.raises(ValueError):
        texto_fechas(date(2026, 12, 8), date(2026, 12, 4))


@pytest.mark.parametrize("texto", ["4/12/2026", "04-12-2026", "2026-12-04", "4.12.2026"])
def test_leer_fecha(texto):
    assert leer_fecha(texto) == date(2026, 12, 4)


# --- Modelo ---------------------------------------------------------------------

def test_cargar_ejemplo():
    e = cargar(EJEMPLO)
    assert e.titulo == "ENCUENTRO NACIONAL DE JÓVENES – ENJ'26"
    assert e.lugar.completo == ("Seminario de Rozas. Carretera 501, km 69.5 (28649), "
                                "Rozas de Puerto Real, Madrid")
    assert e.organizador.logo is not None and e.organizador.logo.is_file()
    assert e.errores() == []


def test_ida_y_vuelta_toml(tmp_path):
    original = cargar(EJEMPLO)
    ruta = tmp_path / "copia.toml"
    guardar(original, ruta)
    assert cargar(ruta) == original


def test_localidad_y_provincia():
    assert Lugar("Casa", "", "Sigüenza", "Guadalajara").localidad_y_provincia == "Sigüenza (Guadalajara)"
    assert Lugar("Casa", "", "Madrid", "Madrid").localidad_y_provincia == "Madrid"
    assert Lugar("Casa", "C/ Mayor 1", "Madrid", "Madrid").completo == "Casa. C/ Mayor 1, Madrid"


def test_validacion():
    e = cargar(EJEMPLO)
    e.correo = "no-es-un-correo"
    e.fecha_fin = date(2026, 12, 1)
    with pytest.raises(ErrorDatos) as info:
        e.validar()
    assert "correo" in str(info.value) and "fecha de fin" in str(info.value)


# --- Generación ------------------------------------------------------------------

def _todo_el_texto(ruta: Path) -> str:
    doc = Document(str(ruta))
    partes = [p.text for p in doc.paragraphs]
    for tabla in doc.tables:
        partes += [c.text for fila in tabla.rows for c in fila.cells]
    seccion = doc.sections[0]
    for zona in (seccion.header, seccion.footer):
        partes += [p.text for p in zona.paragraphs]
        for tabla in zona.tables:
            partes += [c.text for fila in tabla.rows for c in fila.cells]
    return "\n".join(partes)


def test_genera_los_tres_documentos(tmp_path):
    rutas = generar(cargar(EJEMPLO), tmp_path)
    assert len(rutas) == len(DOCUMENTOS)
    paterna, pernocta, ficha = (_todo_el_texto(r) for r in rutas)

    assert "en el Encuentro Nacional de Jóvenes, del 4 al 8 de diciembre de 2026, " \
           "hospedándose en Seminario de Rozas." in paterna
    assert "inscripciones@rccejovenes.es" in paterna
    assert "Ministerio Nacional de Jóvenes" in paterna

    assert "tendrá lugar en Rozas de Puerto Real (Madrid) del 4 al 8 de diciembre de 2026" in pernocta
    assert "Firma padre/madre/tutor legal 2" in pernocta

    assert "ENCUENTRO NACIONAL DE JÓVENES – ENJ'26" in ficha
    assert "natación" not in ficha  # desactivada en el ejemplo


def test_variantes_femenino_grupo_y_sin_logo(tmp_path):
    e = Encuentro(
        nombre="Pascua Joven", siglas="PJ'27", articulo="la",
        fecha_inicio=date(2027, 3, 25), fecha_fin=date(2027, 3, 27),
        correo="pascua@ejemplo.es",
        lugar=Lugar("Casa de Espiritualidad", "", "Sigüenza", "Guadalajara"),
        organizador=Organizador(
            leyenda=["Grupo de Oración «Jesús, te quiero»", "Diócesis de Barcelona"], logo=None),
        pregunta_natacion=True,
    )
    pernocta, ficha = (_todo_el_texto(r) for r in generar(e, tmp_path, ["pernocta", "ficha"]))
    assert "participe en la Pascua Joven organizada por la Renovación" in pernocta
    assert "Sigüenza (Guadalajara) los días 25, 26 y 27 de marzo de 2027" in pernocta
    assert "Diócesis de Barcelona" in pernocta
    assert "natación" in ficha


def test_documento_desconocido(tmp_path):
    with pytest.raises(KeyError):
        generar(cargar(EJEMPLO), tmp_path, ["inexistente"])


# --- Itinerario (alojamiento distinto cada noche) --------------------------------

from datetime import timedelta  # noqa: E402

from autorizaciones.documentos import autorizacion_paterna  # noqa: E402
from autorizaciones.modelo import Etapa  # noqa: E402

PEREGRINACION = RAIZ_PROYECTO / "encuentros" / "ejemplo-peregrinacion.toml"


def _peregrinacion(noches: int) -> Encuentro:
    inicio = date(2027, 8, 1)
    return Encuentro(
        nombre="Peregrinación a Santiago", articulo="la", siglas="PS",
        fecha_inicio=inicio, fecha_fin=inicio + timedelta(days=noches), correo="a@b.es",
        etapas=[Etapa(inicio + timedelta(days=i),
                      Lugar(f"Albergue {i}", "C/ Real, 1", f"Pueblo {i % 3}", "Lugo"))
                for i in range(noches)],
    )


def test_cargar_peregrinacion_e_ida_y_vuelta(tmp_path):
    e = cargar(PEREGRINACION)
    assert e.itinerante and e.lugar is None and len(e.etapas) == 4
    assert e.localidades == "Sarria, Portomarín y Santiago de Compostela"
    assert e.errores() == [] and e.avisos() == []
    guardar(e, tmp_path / "copia.toml")
    assert cargar(tmp_path / "copia.toml") == e


def test_itinerario_en_la_misma_pagina(tmp_path):
    e = cargar(PEREGRINACION)
    assert not autorizacion_paterna.itinerario_en_anexo(e)
    paterna, pernocta = (_todo_el_texto(r) for r in generar(e, tmp_path, ["paterna", "pernocta"]))
    assert "con el itinerario y los alojamientos que se indican a continuación" in paterna
    assert "domingo 1 de agosto" in paterna and "Albergue Parroquial de Sarria" in paterna
    assert "C/ Mayor, 10 (27600), Sarria (Lugo)" in paterna
    assert "ANEXO" not in paterna
    assert "que se desarrollará en Sarria, Portomarín y Santiago de Compostela" in pernocta
    assert "en cada uno de los alojamientos del itinerario" in pernocta


def test_itinerario_largo_va_en_anexo(tmp_path):
    e = _peregrinacion(10)
    assert autorizacion_paterna.itinerario_en_anexo(e)
    (ruta,) = generar(e, tmp_path, ["paterna"])
    paterna = _todo_el_texto(ruta)
    assert "que figuran en el anexo de esta autorización" in paterna
    assert "ANEXO A LA AUTORIZACIÓN PATERNA" in paterna
    assert "Albergue 9" in paterna


def test_validacion_itinerario():
    e = _peregrinacion(3)
    e.etapas.append(Etapa(e.etapas[0].noche, Lugar("Otro", "", "X", "")))   # repetida
    e.etapas.append(Etapa(date(2027, 9, 1), Lugar("Lejos", "", "Y", "")))   # fuera de fechas
    errores = " ".join(e.errores())
    assert "repetida" in errores and "fuera de las fechas" in errores

    e = _peregrinacion(3)
    del e.etapas[1]
    assert e.errores() == []
    assert e.avisos() == ["No hay alojamiento para la noche del lunes 2 de agosto."]

    e = _peregrinacion(2)
    e.lugar = Lugar("Casa", "", "Z", "")
    assert any("no ambos" in x for x in e.errores())

    e.etapas, e.lugar = [], None
    assert any("Falta el lugar" in x for x in e.errores())
