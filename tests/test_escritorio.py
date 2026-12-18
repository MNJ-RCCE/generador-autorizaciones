"""Pruebas de la aplicación de escritorio sin pantalla (Qt «offscreen»)."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QDate, QMimeData, QPointF, QSettings, Qt, QUrl  # noqa: E402
from PySide6.QtGui import QDragEnterEvent, QDropEvent  # noqa: E402

from autorizaciones.escritorio.ventana import VentanaPrincipal  # noqa: E402
from autorizaciones.modelo import RAIZ_PROYECTO, cargar  # noqa: E402

EJEMPLOS = sorted((RAIZ_PROYECTO / "encuentros").glob("ejemplo-*.rcap"))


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
    ventana.abrir_fichero(RAIZ_PROYECTO / "encuentros" / "ejemplo-peregrinacion.rcap")
    assert ventana.tabla.rowCount() == 4
    ventana.fin.setDate(QDate(2027, 8, 3))          # recorta a 2 noches
    assert ventana.tabla.rowCount() == 2
    assert len(ventana.leer_encuentro().etapas) == 2
    ventana.fin.setDate(QDate(2027, 8, 5))          # vuelve a 4: se recuperan
    assert [e.lugar.localidad for e in ventana.leer_encuentro().etapas][-1] == \
        "Santiago de Compostela"
    assert ventana.modificado


def test_repetir_noche_anterior(ventana):
    ventana.abrir_fichero(RAIZ_PROYECTO / "encuentros" / "ejemplo-peregrinacion.rcap")
    ventana.tabla.selectRow(1)
    ventana.tabla.repetir_noche_anterior()
    etapas = ventana.leer_encuentro().etapas
    assert etapas[1].lugar == etapas[0].lugar


def test_generar_y_guardar(ventana, tmp_path, monkeypatch):
    monkeypatch.setattr(QtWidgets.QMessageBox, "exec", lambda self: 0)
    ventana.abrir_fichero(RAIZ_PROYECTO / "encuentros" / "ejemplo-enj26.rcap")
    ventana.casillas["pernocta"].setChecked(False)
    ventana.generar_documentos()
    generados = sorted(p.name for p in (tmp_path / "salida" / "ENJ'26").iterdir())
    assert generados == ["Autorización paterna - ENJ'26.docx", "Ficha médica - ENJ'26.docx"]

    ventana.siglas.setText("ENJ'26 bis")
    assert ventana.modificado
    copia = tmp_path / "copia.rcap"
    assert ventana._guardar_en(copia)
    assert cargar(copia).siglas == "ENJ'26 bis" and not ventana.modificado


def _soltar(destino, ruta):
    """Simula arrastrar y soltar un fichero (el constructor con QPoint, aunque PySide
    reciente lo marque obsoleto, funciona también con PySide 6.6)."""
    datos = QMimeData()
    datos.setUrls([QUrl.fromLocalFile(str(ruta))])
    centro = destino.rect().center()
    entrar = QDragEnterEvent(centro, Qt.DropAction.CopyAction, datos,
                             Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    QtWidgets.QApplication.sendEvent(destino, entrar)
    soltar = QDropEvent(QPointF(centro), Qt.DropAction.CopyAction, datos,
                        Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    QtWidgets.QApplication.sendEvent(destino, soltar)
    return entrar.isAccepted()


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_arrastrar_un_encuentro_lo_abre(ventana):
    ruta = RAIZ_PROYECTO / "encuentros" / "ejemplo-enj26.rcap"
    # Sobre un campo de texto: se abre el encuentro en vez de pegar la ruta.
    assert _soltar(ventana.correo, ruta)
    assert ventana.ruta_actual == ruta
    assert ventana.leer_encuentro() == cargar(ruta)


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_arrastrar_otro_tipo_de_fichero_no_hace_nada(ventana, tmp_path):
    otro = tmp_path / "notas.txt"
    otro.write_text("hola", encoding="utf-8")
    _soltar(ventana, otro)
    assert ventana.ruta_actual is None


def test_guardar_como_usa_rcap(ventana, tmp_path, monkeypatch):
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName",
                        lambda *a, **k: (str(tmp_path / "mi-encuentro"), ""))
    ventana.abrir_fichero(RAIZ_PROYECTO / "encuentros" / "ejemplo-enj26.rcap")
    assert ventana.guardar_como()
    assert ventana.ruta_actual == tmp_path / "mi-encuentro.rcap"


def test_textos_de_ayuda():
    from autorizaciones import __version__
    from autorizaciones.escritorio.ventana import _texto
    assert __version__ in _texto("acerca_de.md")
    assert ".rcap" in _texto("ayuda.md")


@pytest.mark.parametrize("siglas", ["MNJ", "MNN"])
def test_accesos_rapidos_de_organizador(ventana, siglas):
    from autorizaciones.modelo import ORGANIZADORES
    nombre, logo = ORGANIZADORES[siglas]
    ventana.diocesis.setText("Diócesis de Burgos")
    ventana.poner_organizador(siglas)
    organizador = ventana.leer_encuentro().organizador
    assert organizador.leyenda == [nombre]
    assert organizador.logo == logo and logo.exists()
