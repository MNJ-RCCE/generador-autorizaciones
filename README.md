# Autorizaciones

Genera en `.docx` los documentos que se piden a los participantes de cada encuentro,
maquetados según la **Hoja de Estilo Oficial de la RCCE** (comunicado 009-26):

| Clave        | Documento                                                    |
| ------------ | ------------------------------------------------------------ |
| `paterna`  | Autorización paterna para participar en el encuentro        |
| `pernocta` | Autorización para que los monitores duerman con los menores |
| `ficha`    | Ficha médica del participante                               |

## Instalación

```bash
git clone https://github.com/MNJ-RCCE/generador-autorizaciones.git
cd generador-autorizaciones
python3 -m venv .venv
.venv/bin/pip install -e ".[escritorio,dev]"   # escritorio = PySide6; dev = pytest, PyInstaller
```

Requiere Python 3.11 o posterior. La consola solo necesita `python-docx`.

## Aplicación de escritorio

```bash
.venv/bin/autorizaciones-escritorio                     # o: python -m autorizaciones.escritorio
.venv/bin/autorizaciones-escritorio encuentros/ejemplo-enj26.rcap
```

- Formulario con calendario para las fechas y, para encuentros itinerantes, una tabla con
  una fila por noche (se ajusta sola al cambiar las fechas; «Repetir la noche anterior»
  copia el alojamiento de la fila de encima).
- La **vista previa** muestra el título, las fechas tal y como saldrán en los documentos y
  lo que falta por completar; el botón *Generar* se activa cuando todo es correcto.
- *Archivo → Guardar* escribe el mismo `.rcap` que usa la consola: los ficheros sirven
  para las dos. Para abrir uno, también se puede **arrastrar** a la ventana.
- *Ayuda → Ayuda rápida* (F1) resume el uso; el texto de *Acerca de* está en
  `textos/acerca_de.md`.
- En el ejecutable empaquetado, los encuentros y los documentos se guardan por defecto en
  `Documentos/Autorizaciones/`.

### Ejecutables para Windows, macOS y Linux

```bash
.venv/bin/pyinstaller --noconfirm empaquetado/autorizaciones.spec
```

Genera `dist/Autorizaciones.exe` en Windows (un único fichero, sin instalar nada),
`dist/Autorizaciones.app` en macOS o la carpeta `dist/autorizaciones/` en Linux. Cada
sistema debe compilarse en sí mismo; el flujo
[`compilar.yml`](.github/workflows/compilar.yml) compila los tres en GitHub (pestaña
*Actions → Compilar ejecutables → Run workflow*, o al subir una etiqueta `vX.Y.Z`) y los
deja como *artifacts* descargables: `Autorizaciones-Windows`, `Autorizaciones-macOS` y
`Autorizaciones-Linux`.

#### Paquetes de Linux

`Autorizaciones-Linux` trae un paquete por familia. Se instala en `/opt/autorizaciones`,
con el lanzador en el menú de aplicaciones y el comando `autorizaciones`:

| Distribución             | Instalación                                                     |
| ------------------------ | --------------------------------------------------------------- |
| Debian, Ubuntu, Mint…    | `sudo apt install ./autorizaciones_1.0.0-1_amd64.deb`           |
| Fedora, RHEL, Rocky…     | `sudo dnf install ./autorizaciones-1.0.0-1.x86_64.rpm`          |
| Arch, Manjaro, EndeavourOS | `sudo pacman -U autorizaciones-1.0.0-1-x86_64.pkg.tar.zst`    |

El mismo comando también genera sin abrir la ventana, como la versión de consola:
`autorizaciones generar mi-encuentro.rcap` (los documentos van a `./salida/`).

Se compilan en Ubuntu 22.04 y funcionan en esa versión y posteriores (Debian 12+,
Fedora, RHEL 10, Arch…), solo en x86_64. Para crearlos en local hace falta
[nfpm](https://nfpm.goreleaser.com/):

```bash
.venv/bin/pyinstaller --noconfirm empaquetado/autorizaciones.spec
for f in deb rpm archlinux; do
  VERSION=1.0.0 nfpm package -f empaquetado/linux/nfpm.yaml -p $f -t dist/paquetes/
done
```

Los ejecutables no están firmados: la primera vez Windows SmartScreen pide «Más
información → Ejecutar de todas formas». En macOS, tras el primer intento de abrirla, hay
que ir a *Ajustes del Sistema → Privacidad y seguridad → Abrir igualmente* (desde macOS 15
ya no basta con clic derecho → *Abrir*).

#### Firma de los ejecutables (descartada por ahora)

Se decidió no firmarlos porque todas las opciones tienen coste. Por si se retoma:

- **Titular**: el certificado identifica al editor. Como el MNJ no puede tener personalidad
  jurídica propia (comunicado 009-26), iría a nombre de la RCCE (con el visto bueno del
  ESN) o de una persona física.
- **macOS** (lo que más se nota): Apple Developer Program, 99 €/año → certificado
  *Developer ID Application*. PyInstaller firma si se indica `codesign_identity` (y, si
  hace falta, `entitlements_file`) en el `.spec`; después se notariza con
  `xcrun notarytool submit … --wait` y `xcrun stapler staple Autorizaciones.app`.
  Así se abre con doble clic, sin avisos.
- **Windows**: desde 2023 la clave debe estar en hardware o en la nube (Azure Trusted
  Signing, ~10 $/mes; o un certificado OV con firma en la nube, 100–300 €/año) y se firma
  con `signtool` o la acción correspondiente tras compilar. Aun firmado, SmartScreen avisa
  hasta que el ejecutable gana reputación; lo que mejora es que aparece el editor y hay
  menos falsos positivos de antivirus. Gratis solo si el proyecto fuera código abierto
  (SignPath Foundation).
- En GitHub Actions, certificados y contraseñas irían como *secrets* del repositorio, con
  pasos extra en `compilar.yml` para firmar (y notarizar en macOS).

## Consola

```bash
# Asistente: pregunta los datos, los guarda en encuentros/ y genera los documentos
.venv/bin/autorizaciones nuevo

# Generar a partir de un encuentro ya guardado
.venv/bin/autorizaciones generar encuentros/ejemplo-enj26.rcap

# Solo algunos documentos y en otra carpeta
.venv/bin/autorizaciones generar encuentros/ejemplo-enj26.rcap -d paterna ficha -s ~/Escritorio/ENJ

# Lista de documentos disponibles
.venv/bin/autorizaciones documentos
```

Por defecto los ficheros se escriben en `salida/<siglas>/`.

## Datos de cada encuentro

Cada encuentro se describe en un fichero `.rcap` («Renovación Carismática Autorización
Paterna»), que por dentro es TOML (los `.toml` de versiones anteriores se siguen abriendo);
parte de
[`encuentros/ejemplo-enj26.rcap`](encuentros/ejemplo-enj26.rcap).

| Campo                              | Dónde se usa                                                                                            |
| ---------------------------------- | -------------------------------------------------------------------------------------------------------- |
| `encuentro.nombre`               | Título de los tres documentos y cuerpo de las autorizaciones                                            |
| `encuentro.siglas`               | Título («… – ENJ'26») y nombre de los ficheros (opcional)                                           |
| `encuentro.articulo`             | «**el** Encuentro… organiza**do**» / «**la** Pascua… organiza**da**»       |
| `encuentro.fecha_inicio/fin`     | Se redactan solas: «del 4 al 8 de diciembre de 2026», «los días 13, 14 y 15 de febrero de 2026»…   |
| `encuentro.correo`               | Autorización paterna: contacto para no autorizar el uso de la imagen                                    |
| `lugar.*`                        | Paterna: casa y dirección completas. Pernocta: «Localidad (Provincia)»                                |
| `[[etapas]]` (en vez de `lugar`) | Encuentro itinerante: un alojamiento por noche (`noche` + los campos de `lugar`). Ver abajo             |
| `organizador.leyenda`            | Leyenda azul bajo el logo de la RCCE y pie de página. Para un grupo de oración, lista con la diócesis |
| `organizador.logo`               | Distintivo secundario arriba a la derecha (`""` = ninguno)                                             |
| `ficha_medica.pregunta_natacion` | Incluye o no la pregunta del nivel de natación                                                          |

### Encuentros itinerantes (peregrinaciones…)

Si se duerme en un sitio distinto cada noche, en lugar de `[lugar]` se pone un bloque
`[[etapas]]` por noche; ver
[`encuentros/ejemplo-peregrinacion.rcap`](encuentros/ejemplo-peregrinacion.rcap).
El asistente lo pregunta («¿Se duerme todas las noches en el mismo sitio?») y, al pedir
cada noche, Intro repite el alojamiento de la anterior.

- **Autorización paterna**: el punto 2 remite a una tabla *Noche · Alojamiento · Dirección
  y localidad*. Si la tabla cabe (unas 5 noches), va en la misma página; si no, pasa a un
  **anexo** en la página 2, con un hueco para el nombre del menor.
- **Pernocta**: «…que se desarrollará en Sarria, Portomarín y Santiago de Compostela…» y
  autoriza la pernocta «en cada uno de los alojamientos del itinerario».
- Se avisa de las noches sin alojamiento y se rechazan las repetidas o fuera de fechas.

## Estructura

```
autorizaciones/
  modelo.py          datos del encuentro, validación y lectura/escritura TOML
  fechas.py          redacción de fechas en castellano
  maquetacion.py     cabecera, pie, colores y utilidades según la guía de estilo
  documentos/        un módulo por documento + catálogo (DOCUMENTOS)
  cli.py             interfaz de consola
  escritorio/        aplicación de escritorio (PySide6): ventana e itinerario
empaquetado/         especificación de PyInstaller y lanzador
logos/               rcce.svg (original), rcce.png (generado), logo-mnj.png, logo-mnn.png,
                     icono.svg (icono de la aplicación) e icono.png/.ico/.icns (generados)
docs/                propuesta de integración con la web rccejovenes.es
encuentros/          ficheros TOML de cada encuentro
tests/
```

La lógica (`modelo`, `documentos.generar`) no depende de ninguna interfaz: la consola
y la aplicación de escritorio la usan por igual.

Para añadir un documento: crea un módulo en `documentos/` con `TITULO` y
`construir(encuentro)` y regístralo en `documentos/__init__.py`.

### Regenerar `logos/rcce.png`

El `.docx` necesita el logo en PNG. Si cambia `rcce.svg`:

```bash
sed 's/viewBox="0 0 605.63 144.66"/viewBox="-10 -10 640 165"/' logos/rcce.svg > /tmp/rcce.svg
rsvg-convert -w 2400 /tmp/rcce.svg -o /tmp/rcce.png
python3 -c "from PIL import Image; im=Image.open('/tmp/rcce.png'); im.crop(im.getchannel('A').getbbox()).save('logos/rcce.png')"
```

### Icono de la aplicación

`logos/icono.svg` es la paloma de la RCCE (copiada sin alterar de `rcce.svg`) sobre un
formulario. De él salen `icono.png` (ventana y paquete de Linux), `icono.ico` (ejecutable
de Windows) e `icono.icns` (aplicación de macOS). Si cambia el SVG:

```bash
.venv/bin/python empaquetado/icono.py
```

## Tests

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests
```

Las pruebas de la aplicación de escritorio se saltan si PySide6 no está instalado.

## Licencia

Este programa es software libre: puedes redistribuirlo y modificarlo bajo los términos de
la [Licencia Pública General de GNU](LICENSE) publicada por la Free Software Foundation,
versión 3 o (a tu elección) cualquier versión posterior. Se distribuye con la esperanza de
que sea útil, pero **sin ninguna garantía**. Consulta el fichero [LICENSE](LICENSE).

Los logotipos de `logos/` son propiedad de la Renovación Carismática Católica en España y
no están cubiertos por esta licencia; su uso se rige por la hoja de estilo oficial de la
RCCE.
