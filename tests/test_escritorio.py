"""Pruebas de la aplicación de escritorio sin pantalla (Qt «offscreen»)."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QDate, QSettings  # noqa: E402

from autorizaciones.escritorio.ventana import VentanaPrincipal  # noqa: E402
from autorizaciones.modelo import RAIZ_PROYECTO, cargar  # noqa: E402

EJEMPLOS = sorted((RAIZ_PROYECTO / "encuentros").glob("ejemplo-*.toml"))


@pytest.fixture(scope="module")
def app():
    aplicacion = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    aplicacion.setOrganizationName("MNJ-RCCE-pruebas")
    aplicacion.setApplicationName("Autorizaciones-pruebas")
    yield aplicacion
    QSettings().clear()


@pytest.fixture
def ventana(app, tmp_path):
    QSettings().setValue("carpeta_salida", str(tmp_path / "salida"))
    v = VentanaPrincipal()
    yield v
    v.modificado = False
    v.close()


@pytest.mark.parametrize("ruta", EJEMPLOS, ids=lambda r: r.stem)
def test_abrir_y_leer_devuelve_lo_mismo(ventana, ruta):
    ventana.abrir_fichero(ruta)
    assert ventana.leer_encuentro() == cargar(ruta)
    assert not ventana.modificado
    assert ventana.boton_generar.isEnabled()


def test_nuevo_no_deja_generar(ventana):
    assert not ventana.boton_generar.isEnabled()
    assert "Falta el nombre del encuentro" in ventana.vista_previa.text()


def test_la_tabla_recuerda_alojamientos_al_cambiar_fechas(ventana):
    ventana.abrir_fichero(RAIZ_PROYECTO / "encuentros" / "ejemplo-peregrinacion.toml")
    assert ventana.tabla.rowCount() == 4
    ventana.fin.setDate(QDate(2027, 8, 3))          # recorta a 2 noches
    assert ventana.tabla.rowCount() == 2
    assert len(ventana.leer_encuentro().etapas) == 2
    ventana.fin.setDate(QDate(2027, 8, 5))          # vuelve a 4: se recuperan
    assert [e.lugar.localidad for e in ventana.leer_encuentro().etapas][-1] == \
        "Santiago de Compostela"
    assert ventana.modificado


def test_repetir_noche_anterior(ventana):
    ventana.abrir_fichero(RAIZ_PROYECTO / "encuentros" / "ejemplo-peregrinacion.toml")
    ventana.tabla.selectRow(1)
    ventana.tabla.repetir_noche_anterior()
    etapas = ventana.leer_encuentro().etapas
    assert etapas[1].lugar == etapas[0].lugar


def test_generar_y_guardar(ventana, tmp_path, monkeypatch):
    monkeypatch.setattr(QtWidgets.QMessageBox, "exec", lambda self: 0)
    ventana.abrir_fichero(RAIZ_PROYECTO / "encuentros" / "ejemplo-enj26.toml")
    ventana.casillas["pernocta"].setChecked(False)
    ventana.generar_documentos()
    generados = sorted(p.name for p in (tmp_path / "salida" / "ENJ'26").iterdir())
    assert generados == ["Autorización paterna - ENJ'26.docx", "Ficha médica - ENJ'26.docx"]

    ventana.siglas.setText("ENJ'26 bis")
    assert ventana.modificado
    copia = tmp_path / "copia.toml"
    assert ventana._guardar_en(copia)
    assert cargar(copia).siglas == "ENJ'26 bis" and not ventana.modificado
