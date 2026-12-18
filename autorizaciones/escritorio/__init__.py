"""Aplicación de escritorio (PySide6).

    autorizaciones-escritorio [fichero.rcap]        abre la ventana
    autorizaciones-escritorio generar fichero.rcap  igual que la consola, sin ventana

La segunda forma permite usar el ejecutable empaquetado desde la terminal (y probarlo
en la compilación) aunque no incluya la orden ``autorizaciones`` de la consola.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from ..modelo import DIR_LOGOS

ORDENES_CONSOLA = {"generar", "documentos", "nuevo"}


def _consola(argumentos: list[str]) -> int:
    import os

    from ..cli import main as main_consola

    # Un ejecutable sin consola (Windows, macOS) no tiene salida estándar.
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    return main_consola(argumentos)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
    if len(argv) > 1 and argv[1] in ORDENES_CONSOLA:
        return _consola(argv[1:])

    if sys.platform == "win32":
        # Sin un identificador propio, Windows agrupa la ventana con python.exe y la barra
        # de tareas muestra el icono de Python en lugar del de la aplicación.
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "es.rccejovenes.autorizaciones")

    app = QApplication(argv)
    app.setApplicationName("Autorizaciones")
    app.setOrganizationName("MNJ-RCCE")
    app.setWindowIcon(QIcon(str(DIR_LOGOS / "icono.png")))
    app.setStyle("Fusion")

    # Calendario, diálogos y botones estándar en castellano.
    QLocale.setDefault(QLocale(QLocale.Language.Spanish, QLocale.Country.Spain))
    traductor = QTranslator(app)
    if traductor.load(QLocale(), "qtbase", "_",
                      QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(traductor)

    from .ventana import VentanaPrincipal  # tras crear QApplication

    ruta = Path(argv[1]) if len(argv) > 1 else None
    ventana = VentanaPrincipal(ruta)
    ventana.show()
    return app.exec()
