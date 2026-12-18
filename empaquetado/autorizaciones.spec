# -*- mode: python ; coding: utf-8 -*-
# Empaquetado de la aplicación de escritorio con PyInstaller.
#
#   pyinstaller empaquetado/autorizaciones.spec
#
# Windows → dist/Autorizaciones.exe (un único fichero, no necesita instalar nada)
# macOS   → dist/Autorizaciones.app
# Linux   → dist/autorizaciones/ (carpeta; empaquetado/linux/nfpm.yaml crea .deb, .rpm y Arch)
# Cada sistema se compila en su propio sistema (o con .github/workflows/compilar.yml).

import os
import re
import sys
from pathlib import Path

raiz = Path(SPECPATH).parent
sys.path.insert(0, str(raiz))
from autorizaciones import __version__  # noqa: E402


# --- Depuración del paquete de Linux --------------------------------------------------
# Los plugins opcionales de Qt arrastran módulos que la aplicación no usa (teclado
# virtual, QML/Quick, PDF), y el plugin de tema GTK mete en el paquete el GTK de la
# máquina de compilación con todas sus dependencias, que chocarían con las del sistema
# donde se instale. Se quitan y después se conservan solo las bibliotecas sueltas que
# siga necesitando (NEEDED de ELF) algo de lo que queda.
SOBRAN = ("virtualkeyboard", "qt6pdf", "/libqpdf", "qt6qml", "qt6quick", "libqgtk3")
# Se usan siempre las del sistema: los drivers de Mesa que se cargan con OpenGL exigen un
# libstdc++ tan nuevo como el de la distribución, y el de la máquina de compilación (la
# más antigua soportada) les haría fallar. Las dependencias del paquete las garantizan.
DEL_SISTEMA = {"libstdc++.so.6", "libgcc_s.so.1"}


def _necesita(ruta):
    import subprocess
    salida = subprocess.run(["readelf", "-d", ruta], capture_output=True, text=True).stdout
    return set(re.findall(r"\(NEEDED\).*\[(.+?)\]", salida))


def depurar_linux(binarios, datos):
    sobra = lambda destino: any(x in destino.lower() for x in SOBRAN)
    # Raíces: módulos de Python, Qt y sus plugins (en subcarpetas) y libpython, que el
    # cargador de PyInstaller abre con dlopen. Lo demás son dependencias sueltas.
    raices = [b for b in binarios if not sobra(b[0])
              and ("/" in b[0] or b[0].startswith("libpython"))]
    sueltas = {b[0]: b for b in binarios
               if "/" not in b[0] and b not in raices and b[0] not in DEL_SISTEMA}
    usadas, pendientes = set(), list(raices)
    while pendientes:
        for nombre in _necesita(pendientes.pop()[1]):
            if nombre in sueltas and nombre not in usadas:
                usadas.add(nombre)
                pendientes.append(sueltas[nombre])

    quitadas = {b[0] for b in binarios if sobra(b[0])} | (set(sueltas) - usadas)
    for b in raices:
        rotas = _necesita(b[1]) & quitadas
        if rotas:
            raise SystemExit(f"{b[0]} necesita {rotas}, que se ha quitado")
    conservadas = raices + [sueltas[n] for n in usadas]

    destinos = {b[0] for b in conservadas}
    def enlace_valido(d):   # (destino, objetivo relativo, "SYMLINK")
        if d[2] != "SYMLINK":
            return True
        return os.path.normpath(os.path.join(os.path.dirname(d[0]), d[1])) in destinos
    return conservadas, [d for d in datos if enlace_valido(d)]

logos = raiz / "logos"
datos = [(str(logos / f), "logos") for f in ("rcce.png", "logo-mnj.png", "logo-mnn.png", "icono.png")]
datos += [(str(f), "textos") for f in (raiz / "textos").glob("*.md")]
# Icono incrustado en el ejecutable, en el formato nativo de cada sistema (se generan
# desde logos/icono.svg con empaquetado/icono.py).
icono = str(logos / ("icono.icns" if sys.platform == "darwin" else "icono.ico"))

a = Analysis(
    [str(raiz / "empaquetado" / "lanzador.py")],
    pathex=[str(raiz)],
    datas=datos,
    excludes=["tkinter", "pytest", "PyInstaller"],
    # python-docx abre sus plantillas con rutas como «docx/parts/../templates/…»: en Linux
    # y macOS cada carpeta de la ruta debe existir en disco, así que sus módulos se
    # guardan como ficheros y no dentro del archivo comprimido del ejecutable.
    module_collection_mode={"docx": "py"},
)

if sys.platform.startswith("linux"):
    a.binaries, a.datas = depurar_linux(a.binaries, a.datas)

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
elif sys.platform.startswith("linux"):
    # En carpeta: arranca al instante (el modo de un solo fichero descomprime ~100 MB
    # en cada inicio) y es lo habitual para instalar en /opt desde un paquete.
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="autorizaciones",
              console=False, upx=False)
    coll = COLLECT(exe, a.binaries, a.datas, name="autorizaciones", upx=False)
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="Autorizaciones",
              console=False, icon=icono, upx=False)
