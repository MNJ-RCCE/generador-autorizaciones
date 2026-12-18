"""Genera los iconos de la aplicación a partir de logos/icono.svg.

    python empaquetado/icono.py

Crea en logos/:
  icono.png   512 px: icono de la ventana y del paquete de Linux
  icono.ico   16–256 px: ejecutable de Windows
  icono.icns  16–1024 px: aplicación de macOS

Cada tamaño se rasteriza directamente desde el SVG (con el motor SVG de Qt) en lugar de
reducir una imagen grande, para que los iconos pequeños salgan nítidos. Necesita PySide6
y Pillow (extras «escritorio» y «dev»). Vuelve a ejecutarlo si cambia icono.svg.
"""

import sys
from io import BytesIO
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

LOGOS = Path(__file__).resolve().parent.parent / "logos"
TAMANOS_ICO = (16, 20, 24, 32, 40, 48, 64, 128, 256)
TAMANOS_ICNS = (16, 32, 64, 128, 256, 512, 1024)


def rasterizar(svg: QSvgRenderer, lado: int) -> Image.Image:
    imagen = QImage(lado, lado, QImage.Format.Format_ARGB32)
    imagen.fill(Qt.GlobalColor.transparent)
    pintor = QPainter(imagen)
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
    pintor.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    svg.render(pintor)
    pintor.end()
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    imagen.save(buffer, "PNG")
    return Image.open(BytesIO(bytes(buffer.data()))).convert("RGBA")


def main() -> None:
    QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    svg = QSvgRenderer(str(LOGOS / "icono.svg"))
    if not svg.isValid():
        raise SystemExit("No se ha podido leer logos/icono.svg")
    imagenes = {n: rasterizar(svg, n) for n in sorted({*TAMANOS_ICO, *TAMANOS_ICNS, 512})}

    imagenes[512].save(LOGOS / "icono.png", optimize=True)
    ico = [imagenes[n] for n in TAMANOS_ICO]
    ico[-1].save(LOGOS / "icono.ico", sizes=[(n, n) for n in TAMANOS_ICO],
                 append_images=ico[:-1])
    icns = [imagenes[n] for n in TAMANOS_ICNS]
    icns[-1].save(LOGOS / "icono.icns", append_images=icns[:-1])
    print("Generados icono.png, icono.ico e icono.icns en", LOGOS)


if __name__ == "__main__":
    main()
