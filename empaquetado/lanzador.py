"""Punto de entrada para PyInstaller (no admite el ``__main__`` de un paquete)."""

import sys

from autorizaciones.escritorio import main

if __name__ == "__main__":
    sys.exit(main())
