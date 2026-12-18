"""Ventana principal: formulario del encuentro, vista previa y generación."""

from __future__ import annotations

import html
import re
from datetime import date
from pathlib import Path

from PySide6.QtCore import QDate, QEvent, QObject, QSettings, QStandardPaths, Qt, QUrl
from PySide6.QtGui import QAction, QCloseEvent, QDesktopServices, QKeySequence, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDateEdit, QFileDialog, QFormLayout, QFrame,
    QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
    QApplication, QRadioButton, QScrollArea, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget,
)

from .. import __version__
from ..documentos import DOCUMENTOS, generar
from ..modelo import (
    EMPAQUETADO, EXTENSION, EXTENSIONES_ADMITIDAS, ICONO_APLICACION, LEYENDA_POR_DEFECTO,
    LOGO_SECUNDARIO_POR_DEFECTO, ORGANIZADORES, RAIZ_PROYECTO, RAIZ_RECURSOS, Encuentro,
    ErrorDatos, Lugar, Organizador, cargar, guardar,
)
from .itinerario import TablaItinerario

DIR_TEXTOS = RAIZ_RECURSOS / "textos"
FILTRO_ENCUENTROS = (f"Encuentros (*{EXTENSION});;"
                     "Encuentros de versiones anteriores (*.toml)")

AZUL = "#519AC8"
ROJO = "#F53849"

ESTILO = f"""
QMainWindow {{ background: #f6f8fa; }}
#banner {{ background: white; border-bottom: 3px solid {AZUL}; }}
#tituloApp {{ font-size: 18px; color: #1f2329; }}
#subtituloApp {{ color: #6b7280; }}
QGroupBox {{
    font-weight: bold; border: 1px solid #d8dee4; border-radius: 6px;
    margin-top: 12px; padding: 10px 8px 8px 8px; background: white;
}}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; color: {AZUL}; }}
QPushButton#generar {{
    background: {AZUL}; color: white; font-weight: bold; font-size: 14px;
    border: none; border-radius: 5px; padding: 10px;
}}
QPushButton#generar:hover {{ background: #3f87b5; }}
QPushButton#generar:disabled {{ background: #b8d4e6; }}
"""


def _dir_datos() -> Path:
    """Carpeta de trabajo: el proyecto en desarrollo; «Documentos/Autorizaciones» empaquetado."""
    if EMPAQUETADO:
        documentos = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DocumentsLocation)
        return Path(documentos) / "Autorizaciones"
    return RAIZ_PROYECTO


def _limpiar_nombre(texto: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', "-", texto).strip() or "encuentro"


def _texto(nombre: str) -> str:
    """Texto en Markdown de la carpeta «textos» ({version} se sustituye)."""
    try:
        texto = (DIR_TEXTOS / nombre).read_text(encoding="utf-8")
    except OSError:
        return f"**Autorizaciones** {__version__}"
    return texto.replace("{version}", __version__)


def _fichero_soltado(evento) -> Path | None:
    """El encuentro que se arrastra sobre la ventana, si es un único fichero admitido."""
    urls = evento.mimeData().urls() if evento.mimeData().hasUrls() else []
    if len(urls) != 1 or not urls[0].isLocalFile():
        return None
    ruta = Path(urls[0].toLocalFile())
    return ruta if ruta.suffix.lower() in EXTENSIONES_ADMITIDAS else None


def _qdate(d: date) -> QDate:
    return QDate(d.year, d.month, d.day)


class VentanaPrincipal(QMainWindow):
    def __init__(self, ruta: Path | None = None):
        super().__init__()
        self.ajustes = QSettings()
        self.ruta_actual: Path | None = None
        self.modificado = False
        self._cargando = False
        self.logo_secundario: Path | None = LOGO_SECUNDARIO_POR_DEFECTO

        self.setStyleSheet(ESTILO)
        self.resize(1180, 820)
        self._crear_menu()
        self._crear_interfaz()

        # Arrastrar un encuentro a cualquier parte de la ventana lo abre. Se intercepta
        # en la aplicación porque los campos de texto aceptarían la ruta como texto.
        self.setAcceptDrops(True)
        QApplication.instance().installEventFilter(self)

        if ruta is not None:
            self.abrir_fichero(ruta)
        else:
            self.nuevo(preguntar=False)

    # ===== Construcción de la interfaz ===========================================

    def _crear_menu(self) -> None:
        archivo = self.menuBar().addMenu("&Archivo")
        for texto, atajo, accion in (
            ("&Nuevo encuentro", QKeySequence.StandardKey.New, self.nuevo),
            ("&Abrir…", QKeySequence.StandardKey.Open, self.abrir),
            ("&Guardar", QKeySequence.StandardKey.Save, self.guardar),
            ("Guardar &como…", QKeySequence.StandardKey.SaveAs, self.guardar_como),
        ):
            a = QAction(texto, self)
            a.setShortcut(atajo)
            a.triggered.connect(lambda _=False, f=accion: f())
            archivo.addAction(a)
        archivo.addSeparator()
        salir = QAction("&Salir", self)
        salir.setShortcut(QKeySequence.StandardKey.Quit)
        salir.triggered.connect(self.close)
        archivo.addAction(salir)

        ayuda = self.menuBar().addMenu("A&yuda")
        rapida = QAction("Ayuda &rápida", self)
        rapida.setShortcut(QKeySequence.StandardKey.HelpContents)
        rapida.triggered.connect(self._ayuda)
        ayuda.addAction(rapida)
        acerca = QAction("&Acerca de…", self)
        acerca.triggered.connect(self._acerca_de)
        ayuda.addAction(acerca)

    def _crear_interfaz(self) -> None:
        central = QWidget()
        raiz = QVBoxLayout(central)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)
        raiz.addWidget(self._banner())

        cuerpo = QHBoxLayout()
        cuerpo.setContentsMargins(12, 4, 12, 12)
        cuerpo.setSpacing(12)

        formulario = QWidget()
        columna = QVBoxLayout(formulario)
        columna.setContentsMargins(0, 0, 4, 0)
        columna.addWidget(self._grupo_encuentro())
        columna.addWidget(self._grupo_alojamiento(), 1)
        columna.addWidget(self._grupo_organizador())
        columna.addWidget(self._grupo_ficha())
        columna.addStretch()
        scroll = QScrollArea()
        scroll.setWidget(formulario)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        cuerpo.addWidget(scroll, 3)

        cuerpo.addWidget(self._panel_derecho(), 0)
        raiz.addLayout(cuerpo, 1)
        self.setCentralWidget(central)

    def _banner(self) -> QWidget:
        banner = QWidget(objectName="banner")
        fila = QHBoxLayout(banner)
        fila.setContentsMargins(16, 10, 16, 10)
        logo = QLabel()
        logo.setPixmap(QPixmap(str(ICONO_APLICACION)).scaledToHeight(
            56, Qt.TransformationMode.SmoothTransformation))
        fila.addWidget(logo)
        fila.addSpacing(18)
        textos = QVBoxLayout()
        textos.addWidget(QLabel("Generador de autorizaciones", objectName="tituloApp"))
        textos.addWidget(QLabel("Autorización paterna, pernocta de monitores y ficha médica "
                                "según la hoja de estilo de la RCCE",
                                objectName="subtituloApp"))
        fila.addLayout(textos)
        fila.addStretch()
        return banner

    def _linea(self, marcador: str = "") -> QLineEdit:
        campo = QLineEdit()
        campo.setPlaceholderText(marcador)
        campo.textChanged.connect(self._cambio)
        return campo

    def _grupo_encuentro(self) -> QGroupBox:
        grupo = QGroupBox("Encuentro")
        form = QFormLayout(grupo)

        self.nombre = self._linea("Encuentro Nacional de Jóvenes")
        self.articulo = QComboBox()
        self.articulo.addItems(["el", "la"])
        self.articulo.setToolTip("«el» Encuentro… organizado / «la» Pascua… organizada")
        self.articulo.currentIndexChanged.connect(self._cambio)
        fila_nombre = QHBoxLayout()
        fila_nombre.addWidget(self.articulo)
        fila_nombre.addWidget(self.nombre, 1)
        form.addRow("Nombre:", fila_nombre)

        self.siglas = self._linea("ENJ'26 (opcional: título y nombre de los ficheros)")
        form.addRow("Siglas:", self.siglas)

        self.inicio, self.fin = QDateEdit(), QDateEdit()
        for campo in (self.inicio, self.fin):
            campo.setCalendarPopup(True)
            campo.setDisplayFormat("dddd, d 'de' MMMM 'de' yyyy")
            campo.setMinimumWidth(240)
            campo.dateChanged.connect(self._fechas_cambiadas)
        fila_fechas = QHBoxLayout()
        fila_fechas.addWidget(QLabel("del"))
        fila_fechas.addWidget(self.inicio)
        fila_fechas.addWidget(QLabel("al"))
        fila_fechas.addWidget(self.fin)
        fila_fechas.addStretch()
        form.addRow("Fechas:", fila_fechas)

        self.correo = self._linea("inscripciones@rccejovenes.es")
        self.correo.setToolTip("Contacto para no autorizar el uso de la imagen del menor")
        form.addRow("Correo de contacto:", self.correo)
        return grupo

    def _grupo_alojamiento(self) -> QGroupBox:
        grupo = QGroupBox("Alojamiento")
        caja = QVBoxLayout(grupo)

        self.radio_unico = QRadioButton("El mismo sitio todas las noches")
        self.radio_itinerario = QRadioButton(
            "Un alojamiento distinto cada noche (peregrinación, itinerario…)")
        self.modo_alojamiento = QButtonGroup(self)
        self.modo_alojamiento.addButton(self.radio_unico, 0)
        self.modo_alojamiento.addButton(self.radio_itinerario, 1)
        self.modo_alojamiento.idToggled.connect(self._modo_cambiado)
        fila = QHBoxLayout()
        fila.addWidget(self.radio_unico)
        fila.addWidget(self.radio_itinerario)
        fila.addStretch()
        caja.addLayout(fila)

        self.pila_alojamiento = QStackedWidget()

        unico = QWidget()
        form = QFormLayout(unico)
        form.setContentsMargins(0, 4, 0, 0)
        self.lugar_nombre = self._linea("Seminario de Rozas")
        self.lugar_direccion = self._linea("Carretera 501, km 69.5 (28649)")
        self.lugar_localidad = self._linea("Rozas de Puerto Real")
        self.lugar_provincia = self._linea("Madrid")
        form.addRow("Casa:", self.lugar_nombre)
        form.addRow("Dirección y C.P.:", self.lugar_direccion)
        form.addRow("Localidad:", self.lugar_localidad)
        form.addRow("Provincia:", self.lugar_provincia)
        self.pila_alojamiento.addWidget(unico)

        itinerario = QWidget()
        caja_it = QVBoxLayout(itinerario)
        caja_it.setContentsMargins(0, 4, 0, 0)
        self.tabla = TablaItinerario()
        self.tabla.cambiado.connect(self._cambio)
        caja_it.addWidget(self.tabla, 1)
        fila_botones = QHBoxLayout()
        repetir = QPushButton("Repetir la noche anterior")
        repetir.setToolTip("Copia en las filas seleccionadas el alojamiento de la fila de encima")
        repetir.clicked.connect(self.tabla.repetir_noche_anterior)
        fila_botones.addWidget(repetir)
        ayuda = QLabel("Una fila por noche, según las fechas. Doble clic para escribir.")
        ayuda.setStyleSheet("color: #6b7280;")
        fila_botones.addWidget(ayuda)
        fila_botones.addStretch()
        caja_it.addLayout(fila_botones)
        self.pila_alojamiento.addWidget(itinerario)

        caja.addWidget(self.pila_alojamiento, 1)
        return grupo

    def _grupo_organizador(self) -> QGroupBox:
        grupo = QGroupBox("Organizador (cabecera de los documentos)")
        form = QFormLayout(grupo)
        accesos = QHBoxLayout()
        for siglas, (nombre, _logo) in ORGANIZADORES.items():
            boton = QPushButton(siglas)
            boton.setToolTip(f"{nombre}: leyenda y logo")
            boton.clicked.connect(lambda _=False, s=siglas: self.poner_organizador(s))
            accesos.addWidget(boton)
        accesos.addStretch()
        form.addRow("Accesos rápidos:", accesos)
        self.leyenda = self._linea(LEYENDA_POR_DEFECTO[0])
        self.leyenda.setToolTip("Aparece en azul bajo el logo de la RCCE y en el pie de página")
        form.addRow("Leyenda:", self.leyenda)
        self.diocesis = self._linea("Solo grupos de oración: «Diócesis de Barcelona»")
        form.addRow("Segunda línea:", self.diocesis)

        fila = QHBoxLayout()
        self.vista_logo = QLabel()
        self.vista_logo.setFixedSize(150, 56)
        self.vista_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.vista_logo.setStyleSheet("background: white; border: 1px solid #d8dee4;")
        fila.addWidget(self.vista_logo)
        for texto, accion in (("Elegir…", self._elegir_logo),
                              ("Sin logo", lambda: self._poner_logo(None))):
            boton = QPushButton(texto)
            boton.clicked.connect(lambda _=False, f=accion: f())
            fila.addWidget(boton)
        fila.addStretch()
        form.addRow("Logo secundario:", fila)
        return grupo

    def _grupo_ficha(self) -> QGroupBox:
        grupo = QGroupBox("Ficha médica")
        caja = QVBoxLayout(grupo)
        self.natacion = QCheckBox("Incluir la pregunta sobre el nivel de natación")
        self.natacion.toggled.connect(self._cambio)
        caja.addWidget(self.natacion)
        return grupo

    def _panel_derecho(self) -> QWidget:
        panel = QWidget()
        panel.setFixedWidth(360)
        caja = QVBoxLayout(panel)
        caja.setContentsMargins(0, 0, 0, 0)

        grupo = QGroupBox("Vista previa")
        v = QVBoxLayout(grupo)
        self.vista_previa = QLabel()
        self.vista_previa.setWordWrap(True)
        self.vista_previa.setTextFormat(Qt.TextFormat.RichText)
        self.vista_previa.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.vista_previa.setSizePolicy(QSizePolicy.Policy.Preferred,
                                        QSizePolicy.Policy.Expanding)
        v.addWidget(self.vista_previa)
        caja.addWidget(grupo, 1)

        grupo = QGroupBox("Documentos")
        v = QVBoxLayout(grupo)
        self.casillas: dict[str, QCheckBox] = {}
        for clave, tipo in DOCUMENTOS.items():
            casilla = QCheckBox(tipo.titulo)
            casilla.setToolTip(tipo.descripcion)
            casilla.setChecked(True)
            casilla.toggled.connect(self._actualizar_vista_previa)
            self.casillas[clave] = casilla
            v.addWidget(casilla)
        caja.addWidget(grupo)

        grupo = QGroupBox("Carpeta de destino")
        v = QVBoxLayout(grupo)
        fila = QHBoxLayout()
        defecto = str(_dir_datos() / "salida")
        self.carpeta = QLineEdit(str(self.ajustes.value("carpeta_salida", defecto)))
        self.carpeta.textChanged.connect(self._actualizar_vista_previa)
        fila.addWidget(self.carpeta, 1)
        elegir = QPushButton("Elegir…")
        elegir.clicked.connect(self._elegir_carpeta)
        fila.addWidget(elegir)
        v.addLayout(fila)
        self.destino = QLabel()
        self.destino.setWordWrap(True)
        self.destino.setStyleSheet("color: #6b7280;")
        v.addWidget(self.destino)
        caja.addWidget(grupo)

        self.boton_generar = QPushButton("Generar documentos", objectName="generar")
        self.boton_generar.clicked.connect(self.generar_documentos)
        caja.addWidget(self.boton_generar)
        return panel

    # ===== Paso de datos entre formulario y modelo =============================

    def leer_encuentro(self) -> Encuentro:
        leyenda = [self.leyenda.text().strip() or LEYENDA_POR_DEFECTO[0]]
        if self.diocesis.text().strip():
            leyenda.append(self.diocesis.text().strip())
        itinerante = self.radio_itinerario.isChecked()
        lugar = None if itinerante else Lugar(
            nombre=self.lugar_nombre.text().strip(),
            direccion=self.lugar_direccion.text().strip(),
            localidad=self.lugar_localidad.text().strip(),
            provincia=self.lugar_provincia.text().strip(),
        )
        return Encuentro(
            nombre=self.nombre.text().strip(),
            articulo=self.articulo.currentText(),
            siglas=self.siglas.text().strip(),
            fecha_inicio=self.inicio.date().toPython(),
            fecha_fin=self.fin.date().toPython(),
            correo=self.correo.text().strip(),
            lugar=lugar,
            etapas=self.tabla.etapas() if itinerante else [],
            organizador=Organizador(leyenda=leyenda, logo=self.logo_secundario),
            pregunta_natacion=self.natacion.isChecked(),
        )

    def poner_encuentro(self, e: Encuentro) -> None:
        self._cargando = True
        try:
            self.nombre.setText(e.nombre)
            self.articulo.setCurrentText(e.articulo)
            self.siglas.setText(e.siglas)
            self.inicio.setDate(_qdate(e.fecha_inicio))
            self.fin.setDate(_qdate(e.fecha_fin))
            self.correo.setText(e.correo)

            lugar = e.lugar or Lugar("", "", "", "")
            self.lugar_nombre.setText(lugar.nombre)
            self.lugar_direccion.setText(lugar.direccion)
            self.lugar_localidad.setText(lugar.localidad)
            self.lugar_provincia.setText(lugar.provincia)
            self.tabla.cargar(e.etapas, e.noches)
            (self.radio_itinerario if e.itinerante else self.radio_unico).setChecked(True)
            self.pila_alojamiento.setCurrentIndex(1 if e.itinerante else 0)

            leyenda = e.organizador.leyenda
            self.leyenda.setText(leyenda[0] if leyenda else "")
            self.diocesis.setText(" · ".join(leyenda[1:]))
            self._poner_logo(e.organizador.logo)
            self.natacion.setChecked(e.pregunta_natacion)
        finally:
            self._cargando = False
        self.modificado = False
        self._actualizar_vista_previa()
        self._actualizar_titulo()

    # ===== Reacciones a cambios ==================================================

    def _cambio(self, *_args) -> None:
        if self._cargando:
            return
        self.modificado = True
        self._actualizar_titulo()
        self._actualizar_vista_previa()

    def _fechas_cambiadas(self, *_args) -> None:
        if not self._cargando:
            if self.sender() is self.inicio and self.fin.date() < self.inicio.date():
                self.fin.setDate(self.inicio.date())
        inicio, fin = self.inicio.date().toPython(), self.fin.date().toPython()
        noches = [date.fromordinal(o) for o in range(inicio.toordinal(), fin.toordinal())]
        self.tabla.poner_noches(noches)
        self._cambio()

    def _modo_cambiado(self, id_boton: int, marcado: bool) -> None:
        if marcado:
            self.pila_alojamiento.setCurrentIndex(id_boton)
            self._cambio()

    def poner_organizador(self, siglas: str) -> None:
        """Acceso rápido: leyenda y logo de un organizador habitual (MNJ, MNN…)."""
        nombre, logo = ORGANIZADORES[siglas]
        self.leyenda.setText(nombre)
        self.diocesis.clear()
        self._poner_logo(logo)

    def _poner_logo(self, ruta: Path | None) -> None:
        self.logo_secundario = ruta
        if ruta is None:
            self.vista_logo.setPixmap(QPixmap())
            self.vista_logo.setText("(sin logo)")
        else:
            self.vista_logo.setPixmap(QPixmap(str(ruta)).scaled(
                140, 48, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))
        self._cambio()

    def _actualizar_titulo(self) -> None:
        nombre = self.ruta_actual.name if self.ruta_actual else "Sin guardar"
        marca = " •" if self.modificado else ""
        self.setWindowTitle(f"{nombre}{marca} — Autorizaciones")

    def _carpeta_destino(self, e: Encuentro) -> Path:
        return Path(self.carpeta.text().strip()) / _limpiar_nombre(e.nombre_corto)

    def _actualizar_vista_previa(self, *_args) -> None:
        if self._cargando:
            return
        e = self.leer_encuentro()
        esc = html.escape
        partes = [f"<p style='font-size:13px'><b>{esc(e.titulo or '(sin nombre)')}</b></p>"]
        try:
            partes.append(f"<p>{esc(e.texto_fechas.capitalize())}</p>")
        except ValueError:
            pass
        if e.itinerante and e.etapas:
            partes.append(f"<p>Itinerario por {esc(e.localidades)} "
                          f"({len(e.etapas)} noche{'s' if len(e.etapas) != 1 else ''})</p>")
        elif e.lugar and e.lugar.nombre:
            partes.append(f"<p>{esc(e.lugar.completo)}</p>")

        errores, avisos = e.errores(), e.avisos()
        if not any(c.isChecked() for c in self.casillas.values()):
            errores.append("Marca al menos un documento.")
        if errores:
            partes.append(f"<p style='color:{ROJO}'><b>Falta por completar:</b></p><ul>"
                          + "".join(f"<li style='color:{ROJO}'>{esc(x)}</li>" for x in errores)
                          + "</ul>")
        if avisos:
            partes.append("<ul>" + "".join(f"<li style='color:#b7791f'>{esc(x)}</li>"
                                          for x in avisos) + "</ul>")
        if not errores:
            partes.append("<p style='color:#2f855a'><b>✓ Listo para generar</b></p>")
        self.vista_previa.setText("".join(partes))
        self.boton_generar.setEnabled(not errores)
        self.destino.setText(f"Se guardarán en: {self._carpeta_destino(e)}")

    # ===== Acciones ==============================================================

    def nuevo(self, preguntar: bool = True) -> None:
        if preguntar and not self._confirmar_descartar():
            return
        hoy = date.today()
        self.ruta_actual = None
        self.poner_encuentro(Encuentro(
            nombre="", fecha_inicio=hoy, fecha_fin=hoy, correo="",
            lugar=Lugar("", "", "", ""), pregunta_natacion=False,
        ))

    def abrir(self) -> None:
        if not self._confirmar_descartar():
            return
        carpeta = self.ajustes.value("carpeta_encuentros", str(_dir_datos() / "encuentros"))
        ruta, _ = QFileDialog.getOpenFileName(self, "Abrir encuentro", str(carpeta),
                                              FILTRO_ENCUENTROS)
        if ruta:
            self.abrir_fichero(Path(ruta))

    def abrir_fichero(self, ruta: Path) -> None:
        try:
            encuentro = cargar(ruta)
        except (ErrorDatos, OSError) as error:
            QMessageBox.critical(self, "No se puede abrir", f"{ruta.name}:\n\n{error}")
            return
        self.ruta_actual = ruta
        self.ajustes.setValue("carpeta_encuentros", str(ruta.parent))
        self.poner_encuentro(encuentro)

    def guardar(self) -> bool:
        if self.ruta_actual is None:
            return self.guardar_como()
        return self._guardar_en(self.ruta_actual)

    def guardar_como(self) -> bool:
        e = self.leer_encuentro()
        carpeta = Path(self.ajustes.value("carpeta_encuentros", str(_dir_datos() / "encuentros")))
        carpeta.mkdir(parents=True, exist_ok=True)
        sugerido = re.sub(r"[^\w]+", "-", e.nombre_corto.lower()).strip("-") or "encuentro"
        ruta, _ = QFileDialog.getSaveFileName(self, "Guardar encuentro",
                                              str(carpeta / f"{sugerido}{EXTENSION}"),
                                              f"Encuentros (*{EXTENSION})")
        if not ruta:
            return False
        ruta = Path(ruta)
        if ruta.suffix.lower() != EXTENSION:
            ruta = ruta.with_suffix(EXTENSION)
        self.ajustes.setValue("carpeta_encuentros", str(ruta.parent))
        return self._guardar_en(ruta)

    def _guardar_en(self, ruta: Path) -> bool:
        try:
            guardar(self.leer_encuentro(), ruta)
        except OSError as error:
            QMessageBox.critical(self, "No se puede guardar", str(error))
            return False
        self.ruta_actual = ruta
        self.modificado = False
        self._actualizar_titulo()
        self.statusBar().showMessage(f"Guardado en {ruta}", 5000)
        return True

    def generar_documentos(self) -> None:
        e = self.leer_encuentro()
        claves = [c for c, casilla in self.casillas.items() if casilla.isChecked()]
        destino = self._carpeta_destino(e)
        try:
            rutas = generar(e, destino, claves)
        except ErrorDatos as error:
            QMessageBox.warning(self, "Faltan datos", str(error))
            return
        except PermissionError as error:
            QMessageBox.critical(
                self, "No se puede escribir",
                f"No se ha podido guardar {Path(error.filename or '').name or 'el documento'}."
                "\n\n¿Está abierto en Word? Ciérralo y vuelve a intentarlo.")
            return
        except OSError as error:
            QMessageBox.critical(self, "No se puede escribir", str(error))
            return

        self.ajustes.setValue("carpeta_salida", self.carpeta.text().strip())
        lista = "\n".join(f"  • {r.name}" for r in rutas)
        caja = QMessageBox(self)
        caja.setIcon(QMessageBox.Icon.Information)
        caja.setWindowTitle("Documentos generados")
        caja.setText(f"Se han generado {len(rutas)} documento(s) en:\n{destino}\n\n{lista}")
        abrir = caja.addButton("Abrir carpeta", QMessageBox.ButtonRole.AcceptRole)
        caja.addButton("Cerrar", QMessageBox.ButtonRole.RejectRole)
        caja.exec()
        if caja.clickedButton() is abrir:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(destino)))

    def _elegir_logo(self) -> None:
        ruta, _ = QFileDialog.getOpenFileName(self, "Logo secundario", str(_dir_datos()),
                                              "Imágenes (*.png *.jpg *.jpeg)")
        if ruta:
            self._poner_logo(Path(ruta))

    def _elegir_carpeta(self) -> None:
        carpeta = QFileDialog.getExistingDirectory(self, "Carpeta de destino",
                                                   self.carpeta.text())
        if carpeta:
            self.carpeta.setText(carpeta)

    def _confirmar_descartar(self) -> bool:
        if not self.modificado:
            return True
        respuesta = QMessageBox.question(
            self, "Cambios sin guardar", "¿Quieres guardar los cambios de este encuentro?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel)
        if respuesta == QMessageBox.StandardButton.Save:
            return self.guardar()
        return respuesta == QMessageBox.StandardButton.Discard

    def _mostrar_texto(self, titulo: str, fichero: str) -> None:
        caja = QMessageBox(self)
        caja.setWindowTitle(titulo)
        caja.setIconPixmap(self.windowIcon().pixmap(64, 64))
        caja.setTextFormat(Qt.TextFormat.MarkdownText)
        caja.setText(_texto(fichero))
        caja.exec()

    def _ayuda(self) -> None:
        self._mostrar_texto("Ayuda rápida", "ayuda.md")

    def _acerca_de(self) -> None:
        self._mostrar_texto("Acerca de Autorizaciones", "acerca_de.md")

    # ===== Arrastrar y soltar ====================================================

    def eventFilter(self, objeto: QObject, evento: QEvent) -> bool:
        tipo = evento.type()
        if (tipo in (QEvent.Type.DragEnter, QEvent.Type.DragMove, QEvent.Type.Drop)
                and isinstance(objeto, QWidget) and objeto.window() is self
                and _fichero_soltado(evento) is not None):
            evento.acceptProposedAction()
            if tipo == QEvent.Type.Drop:
                self.soltar_fichero(_fichero_soltado(evento))
            return True
        return super().eventFilter(objeto, evento)

    def soltar_fichero(self, ruta: Path) -> None:
        if self._confirmar_descartar():
            self.abrir_fichero(ruta)

    def closeEvent(self, evento: QCloseEvent) -> None:
        if self._confirmar_descartar():
            evento.accept()
        else:
            evento.ignore()
