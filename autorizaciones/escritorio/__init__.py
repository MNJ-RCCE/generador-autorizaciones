"""Aplicación de escritorio (PySide6). Arranque: ``autorizaciones-escritorio [fichero.toml]``."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from ..modelo import DIR_LOGOS


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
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
