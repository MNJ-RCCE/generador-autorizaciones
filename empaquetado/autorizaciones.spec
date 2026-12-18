# -*- mode: python ; coding: utf-8 -*-
# Empaquetado de la aplicación de escritorio con PyInstaller.
#
#   pyinstaller empaquetado/autorizaciones.spec
#
# Windows → dist/Autorizaciones.exe (un único fichero, no necesita instalar nada)
# macOS   → dist/Autorizaciones.app
# Cada sistema se compila en su propio sistema (o con .github/workflows/compilar.yml).

import sys
from pathlib import Path

raiz = Path(SPECPATH).parent
sys.path.insert(0, str(raiz))
from autorizaciones import __version__  # noqa: E402

logos = raiz / "logos"
datos = [(str(logos / f), "logos") for f in ("rcce.png", "logo-mnj.png", "icono.png")]
icono = str(logos / "icono.png")   # PyInstaller lo convierte a .ico / .icns (requiere Pillow)

a = Analysis(
    [str(raiz / "empaquetado" / "lanzador.py")],
    pathex=[str(raiz)],
    datas=datos,
    excludes=["tkinter", "pytest", "PyInstaller"],
)
pyz = PYZ(a.pure)

if sys.platform == "darwin":
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Autorizaciones",
              console=False, icon=icono)
    coll = COLLECT(exe, a.binaries, a.datas, name="Autorizaciones")
    app = BUNDLE(
        coll,
        name="Autorizaciones.app",
        icon=icono,
        bundle_identifier="es.rccejovenes.autorizaciones",
        info_plist={
            "CFBundleDisplayName": "Autorizaciones",
            "CFBundleShortVersionString": __version__,
            "NSHighResolutionCapable": True,
        },
    )
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="Autorizaciones",
              console=False, icon=icono, upx=False)
