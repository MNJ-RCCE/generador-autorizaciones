# CLAUDE.md

Generador de documentos `.docx` para los encuentros del Ministerio Nacional de Jóvenes
(MNJ) de la Renovación Carismática Católica en España (RCCE): autorización paterna,
autorización de pernocta de monitores y ficha médica. Consola + aplicación de escritorio
(PySide6). Todo el proyecto —código, identificadores, comentarios, mensajes y
documentación— está en **castellano**; mantenlo así.

## Comandos

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[escritorio,dev]"
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests          # tests (también GUI)
.venv/bin/autorizaciones generar encuentros/ejemplo-enj26.rcap -s /tmp/salida
.venv/bin/autorizaciones-escritorio [fichero.rcap]                     # aplicación de escritorio
.venv/bin/pyinstaller --noconfirm empaquetado/autorizaciones.spec      # ejecutable
```

## Arquitectura

- `modelo.py`: `Encuentro`, `Lugar`, `Etapa`, `Organizador`; validación (`errores()`
  bloquea, `avisos()` no) y lectura/escritura TOML. **Única fuente de verdad**: la consola
  y la GUI solo construyen un `Encuentro` y llaman a `documentos.generar()`. No metas
  lógica de documentos en `cli.py` ni en `escritorio/`.
- `documentos/`: un módulo por documento (`TITULO` + `construir(encuentro)`), registrados
  en `DOCUMENTOS` de `documentos/__init__.py`.
- `maquetacion.py`: cabecera/pie según la guía de estilo y utilidades (`campo`,
  `parrafo`, `texto` con marcado `**negrita**`, `*cursiva*`, `__subrayado__`;
  `tabla_datos`).
- `fechas.py`: redacción de fechas en castellano («del 4 al 8 de…», «los días 13, 14 y 15
  de…»).
- Encuentro con un solo alojamiento → `[lugar]`; itinerante → `[[etapas]]` (una por noche).
  Nunca ambos. Los TOML antiguos con `[lugar]` deben seguir funcionando.
- Los ficheros de encuentro son TOML con extensión **`.rcap`** («Renovación Carismática
  Autorización Paterna»; `modelo.EXTENSION`). Los `.toml` antiguos se siguen abriendo.
- Textos de *Ayuda rápida* y *Acerca de*: Markdown en `textos/` (`{version}` se sustituye);
  los escribe/edita el usuario a mano, no los reescribas.

## Guía de estilo de la RCCE (comunicado 009-26, dic. 2026)

- Logo oficial (`logos/rcce.png`) arriba a la izquierda, **6,5–7,5 cm** de ancho, con la
  leyenda del convocante debajo en azul **#519AC8**. Distintivo secundario (MNJ…) arriba
  a la derecha, siempre **menor** que el oficial. Grupos de oración: la leyenda debe
  incluir la diócesis.
- Colores: rojo #F53849, azul #519AC8, negro. No alterar el logo (su SVG usa #2681BA /
  #F3061C; se ha dejado tal cual a propósito).
- El MNJ no puede tener personalidad jurídica ni NIF propios: cualquier cosa «a nombre
  de» (certificados, cuentas) iría a nombre de la RCCE.

## Trampas conocidas

- **Orden de elementos OOXML**: al añadir XML a mano (`pBdr`, `tblBorders`, `shd`…) usa
  `insert_element_before` con la lista de hermanos posteriores, no `append`; si no, Word
  puede declarar el fichero dañado.
- **Imágenes**: usa `maquetacion.imagen()`; pone `distL/distR/distT/distB = 0`. Sin eso
  LibreOffice desplaza la imagen 0,32 cm.
- **Tablas**: usa `fijar_anchos()` (rejilla y celdas coherentes).
- Las tabulaciones con línea de relleno dentro de celdas no se pintan en LibreOffice: para
  líneas de firma usa `borde_superior()`.
- **Una página por documento.** Tras cambiar maquetación o textos, compruébalo:
  `soffice --headless --convert-to pdf *.docx && pdfinfo X.pdf | grep Pages` y revisa
  visualmente con `pdftoppm -r 70 -png`. El paso del itinerario a anexo depende de
  `MAX_LINEAS_EN_PAGINA` (autorizacion_paterna.py) y `_CARACTERES_CM_PT`
  (maquetacion.py), calibrados así: ≤5 noches en página, más → anexo.
- **Ejecutable**: los recursos se resuelven con `RAIZ_RECURSOS` (`sys._MEIPASS` en
  PyInstaller), no con `RAIZ_PROYECTO`. Si añades ficheros de datos, inclúyelos en
  `datas` del `.spec`.
- **Paquetes de Linux** (`empaquetado/linux/nfpm.yaml`, trabajo `linux` del flujo): se
  compilan en Ubuntu 22.04 (la glibc más antigua soportada) con las bibliotecas xcb
  instaladas, para que PyInstaller las meta en el paquete. `depurar_linux()` en el `.spec`
  quita QML/Quick/PDF/teclado virtual y el tema GTK y conserva solo las bibliotecas que
  siguen pidiendo (NEEDED) los binarios restantes; `libstdc++` y `libgcc_s` se dejan
  fuera a propósito (Mesa exige las del sistema). Si añades bibliotecas o plugins,
  revisa las dependencias de `nfpm.yaml` con lo que pidan y no vaya en el paquete.
- **python-docx en el ejecutable**: abre sus plantillas con rutas `docx/parts/../templates`
  y en Linux/macOS cada carpeta debe existir en disco; por eso el `.spec` lo recoge con
  `module_collection_mode={"docx": "py"}`. No lo quites. Ante cualquier cambio de
  empaquetado, prueba el ejecutable con `dist/…/autorizaciones generar
  encuentros/ejemplo-peregrinacion.rcap -s /tmp/x` (el flujo de CI hace lo mismo en los
  tres sistemas): simular `sys.frozen` en desarrollo no detecta estos fallos.
- **Icono**: la fuente es `logos/icono.svg`; `.png`, `.ico` e `.icns` se generan con
  `empaquetado/icono.py` (no los edites a mano).
- Rutas de logos en los TOML: relativas a `RAIZ_RECURSOS` (`logos/logo-mnj.png`) para que
  el mismo fichero sirva en desarrollo y en el ejecutable.

## Convenciones

- Los textos legales salen de los modelos originales de la RCCE (carpeta `Ejemplos/`, solo
  en local: no se versiona); no los reescribas salvo para corregir erratas.
- Tests en `tests/`: lógica en `test_autorizaciones.py`, GUI en `test_escritorio.py`.
- Los ejecutables de Windows, macOS y Linux se compilan en GitHub Actions
  (`.github/workflows/compilar.yml`). No se firman (decisión: sin coste).
