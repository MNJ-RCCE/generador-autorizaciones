"""Tabla editable con el alojamiento de cada noche (encuentros itinerantes)."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem

from ..fechas import fecha_larga
from ..modelo import Etapa, Lugar

COLUMNAS = ["Noche", "Alojamiento", "Dirección y C.P.", "Localidad", "Provincia"]


def _valores(lugar: Lugar | None) -> list[str]:
    if lugar is None:
        return ["", "", "", ""]
    return [lugar.nombre, lugar.direccion, lugar.localidad, lugar.provincia]


class TablaItinerario(QTableWidget):
    """Una fila por noche. Recuerda lo escrito aunque cambien las fechas del encuentro,
    para que al ampliar o recortar el periodo no se pierdan los alojamientos."""

    cambiado = Signal()

    def __init__(self, parent=None):
        super().__init__(0, len(COLUMNAS), parent)
        self.setHorizontalHeaderLabels(COLUMNAS)
        self.verticalHeader().setVisible(False)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setAlternatingRowColors(True)
        self.setMinimumHeight(180)
        cabecera = self.horizontalHeader()
        cabecera.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        cabecera.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        cabecera.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        cabecera.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        cabecera.setSectionResizeMode(4, QHeaderView.ResizeMode.Interactive)
        self.setColumnWidth(3, 140)
        self.setColumnWidth(4, 110)

        self._noches: list[date] = []
        self._memoria: dict[date, Lugar] = {}
        self._cargando = False
        self.itemChanged.connect(self._al_cambiar)

    # --- Datos ----------------------------------------------------------------------

    def _lugar_de_fila(self, fila: int) -> Lugar | None:
        valores = []
        for columna in range(1, len(COLUMNAS)):
            item = self.item(fila, columna)
            valores.append(item.text().strip() if item else "")
        if not any(valores):
            return None
        return Lugar(*valores)

    def _guardar_en_memoria(self) -> None:
        for fila, noche in enumerate(self._noches):
            lugar = self._lugar_de_fila(fila)
            if lugar is None:
                self._memoria.pop(noche, None)
            else:
                self._memoria[noche] = lugar

    def poner_noches(self, noches: list[date]) -> None:
        if noches == self._noches:
            return
        self._guardar_en_memoria()
        self._cargando = True
        self.setRowCount(len(noches))
        for fila, noche in enumerate(noches):
            item = QTableWidgetItem(fecha_larga(noche))
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.setItem(fila, 0, item)
            for columna, valor in enumerate(_valores(self._memoria.get(noche)), start=1):
                self.setItem(fila, columna, QTableWidgetItem(valor))
        self._noches = list(noches)
        self._cargando = False

    def cargar(self, etapas: list[Etapa], noches: list[date]) -> None:
        self._memoria = {e.noche: e.lugar for e in etapas}
        self._noches = []
        self.setRowCount(0)
        self.poner_noches(noches)

    def etapas(self) -> list[Etapa]:
        etapas = []
        for fila, noche in enumerate(self._noches):
            lugar = self._lugar_de_fila(fila)
            if lugar is not None:
                etapas.append(Etapa(noche=noche, lugar=lugar))
        return etapas

    # --- Edición ----------------------------------------------------------------------

    def repetir_noche_anterior(self) -> None:
        """Copia en las filas seleccionadas el alojamiento de la fila de encima."""
        filas = sorted({i.row() for i in self.selectedIndexes()})
        if not filas and self.currentRow() >= 0:
            filas = [self.currentRow()]
        self._cargando = True
        for fila in filas:
            if fila == 0:
                continue
            for columna in range(1, len(COLUMNAS)):
                origen = self.item(fila - 1, columna)
                self.setItem(fila, columna, QTableWidgetItem(origen.text() if origen else ""))
        self._cargando = False
        self.cambiado.emit()

    def _al_cambiar(self, _item) -> None:
        if not self._cargando:
            self.cambiado.emit()
