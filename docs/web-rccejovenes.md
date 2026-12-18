# Integración con rccejovenes.es: ficheros `.rcap` y descarga de la aplicación

Propuesta para el equipo de la web **rccejovenes.es**. Se piden dos cosas:

1. Que la ficha de cada encuentro ofrezca un botón **«Descargar datos para las
   autorizaciones (.rcap)»**. Ese fichero se abre con la aplicación *Autorizaciones*, que
   genera los documentos con los datos ya rellenos.
2. Una página de **descarga de la aplicación**. Debe proponer el sistema operativo del
   visitante y permitir igualmente descargar cualquiera de los demás.

---

## 1. Contexto: la aplicación *Autorizaciones*

*Autorizaciones* es una aplicación de escritorio libre (GPLv3). Genera en Word (`.docx`)
los documentos que se piden a los participantes de un encuentro:

- la autorización paterna;
- la autorización de pernocta de los monitores;
- la ficha médica.

Los documentos siguen la hoja de estilo oficial de la RCCE.

- Código: <https://github.com/MNJ-RCCE/generador-autorizaciones>
- Sistemas: Windows, macOS (Apple Silicon) y Linux (`.deb`, `.rpm` y Arch).

La aplicación lee y guarda los datos de cada encuentro en un fichero **`.rcap`**
(«Renovación Carismática Autorización Paterna»). Si la web genera ese fichero, el
organizador solo tiene que abrirlo (o arrastrarlo a la ventana) y pulsar *Generar
documentos*.

---

## 2. Generador de `.rcap` a partir de un encuentro

### 2.1. Qué debe hacer la web

En la página de cada encuentro (o en el panel de administración) habrá un enlace o botón
que descargue `<siglas-o-nombre>.rcap` con los datos de ese encuentro.

Se puede generar en el servidor (PHP, Node…) o en el navegador (JavaScript con un
`Blob`): el formato es texto plano y no hace falta ninguna biblioteca.

Cabeceras recomendadas si se sirve desde el servidor:

```
Content-Type: application/toml; charset=utf-8
Content-Disposition: attachment; filename="enj-26.rcap"
```

### 2.2. Formato del fichero

Un `.rcap` es un fichero de texto **[TOML](https://toml.io/es/v1.0.0)** codificado en
**UTF-8**. Tiene estas secciones:

#### `[encuentro]` (obligatoria)

| Campo          | Tipo               | Obligatorio | Descripción |
| -------------- | ------------------ | ----------- | ----------- |
| `nombre`       | texto              | sí | Nombre completo: «Encuentro Nacional de Jóvenes». |
| `siglas`       | texto              | no | «ENJ'26». Se usa en el título y en el nombre de los ficheros. |
| `articulo`     | `"el"` o `"la"`    | no (`"el"`) | Concordancia: «**el** Encuentro… organizado» / «**la** Peregrinación… organizada». |
| `fecha_inicio` | fecha `AAAA-MM-DD` | sí | Primer día. Es una fecha TOML, **sin comillas**. |
| `fecha_fin`    | fecha `AAAA-MM-DD` | sí | Último día (igual o posterior al inicio). |
| `correo`       | texto              | sí | Correo de contacto de la organización. |

#### Alojamiento: `[lugar]` **o** `[[etapas]]` (uno de los dos, nunca ambos)

- **Un único alojamiento** para todo el encuentro: una sección `[lugar]`.
- **Itinerante** (peregrinación, campamento con varias sedes…): un bloque `[[etapas]]`
  por cada noche, con el campo `noche`.

| Campo       | Tipo  | Obligatorio | Descripción |
| ----------- | ----- | ----------- | ----------- |
| `noche`     | fecha | solo en `[[etapas]]` | Noche que se duerme allí. Debe estar entre `fecha_inicio` y el día anterior a `fecha_fin`, y no puede repetirse. |
| `nombre`    | texto | sí | «Seminario de Rozas». |
| `direccion` | texto | no | Dirección con el código postal: «Carretera 501, km 69.5 (28649)». |
| `localidad` | texto | sí | «Rozas de Puerto Real». |
| `provincia` | texto | no | «Madrid». |

Si el encuentro no tiene noches (es de un solo día), se usa `[lugar]`.

#### `[organizador]` (opcional)

| Campo     | Tipo                    | Por defecto | Descripción |
| --------- | ----------------------- | ----------- | ----------- |
| `leyenda` | texto o lista de textos | `"Ministerio Nacional de Jóvenes"` | Texto en azul bajo el logo de la RCCE. Los grupos de oración añaden una segunda línea con la diócesis: `["Grupo de oración X", "Diócesis de Burgos"]`. |
| `logo`    | texto                   | `"logos/logo-mnj.png"` | Distintivo secundario. Valores admitidos desde la web: `"logos/logo-mnj.png"` (MNJ), `"logos/logo-mnn.png"` (Ministerio Nacional de Niños) o `""` (sin logo). |

> La web no debe poner otras rutas de logo: se interpretan en el ordenador de quien abre
> el fichero. Si un grupo necesita su propio logo, lo elegirá en la aplicación.

#### `[ficha_medica]` (opcional)

| Campo               | Tipo                | Por defecto | Descripción |
| ------------------- | ------------------- | ----------- | ----------- |
| `pregunta_natacion` | `true` / `false`    | `true` | Si la ficha médica pregunta por el nivel de natación. |

### 2.3. Reglas de escritura

- **Textos**: entre comillas dobles. Hay que escapar `\` como `\\` y `"` como `\"`, y no
  incluir saltos de línea. La forma más segura de escribir un texto es usar el
  `JSON.stringify` de JavaScript o el `json_encode($t, JSON_UNESCAPED_UNICODE)` de PHP:
  el resultado es también un texto TOML válido.
- **Fechas**: `2026-07-04`, sin comillas ni hora.
- **Booleanos**: `true` / `false`, en minúscula.
- Las líneas que empiezan por `#` son comentarios.
- Si faltan datos (por ejemplo, el alojamiento aún no está cerrado), la web puede generar
  el fichero igualmente con lo que tenga. Mientras falte algo, la aplicación mostrará en
  rojo lo que queda por completar y no dejará generar los documentos.

### 2.4. Ejemplos

Encuentro con un solo alojamiento:

```toml
# Datos del encuentro para generar las autorizaciones.

[encuentro]
nombre = "Encuentro Nacional de Jóvenes"
siglas = "ENJ'26"
articulo = "el"
fecha_inicio = 2026-07-04
fecha_fin = 2026-07-08
correo = "inscripciones@rccejovenes.es"

[lugar]
nombre = "Seminario de Rozas"
direccion = "Carretera 501, km 69.5 (28649)"
localidad = "Rozas de Puerto Real"
provincia = "Madrid"

[organizador]
leyenda = "Ministerio Nacional de Jóvenes"
logo = "logos/logo-mnj.png"

[ficha_medica]
pregunta_natacion = true
```

Encuentro itinerante (una etapa por noche):

```toml
[encuentro]
nombre = "Peregrinación Joven a Santiago"
siglas = "PJS'27"
articulo = "la"
fecha_inicio = 2027-08-01
fecha_fin = 2027-08-03
correo = "inscripciones@rccejovenes.es"

[[etapas]]
noche = 2027-08-01
nombre = "Albergue Parroquial de Sarria"
direccion = "C/ Mayor, 10 (27600)"
localidad = "Sarria"
provincia = "Lugo"

[[etapas]]
noche = 2027-08-02
nombre = "Polideportivo Municipal"
direccion = "Av. de Sarria, s/n (27170)"
localidad = "Portomarín"
provincia = "Lugo"

[organizador]
leyenda = "Ministerio Nacional de Jóvenes"
logo = "logos/logo-mnj.png"

[ficha_medica]
pregunta_natacion = false
```

En el repositorio hay más ejemplos, en la carpeta `encuentros/`.

### 2.5. Implementación de referencia (JavaScript, en el navegador)

```js
// encuentro: datos que ya tiene la web del encuentro.
function generarRcap(encuentro) {
  const t = (v) => JSON.stringify(String(v ?? "").replace(/\s*\n\s*/g, " ").trim());
  const fecha = (d) => d; // "AAAA-MM-DD" tal cual, sin comillas
  const lugar = (l) => [
    `nombre = ${t(l.nombre)}`,
    `direccion = ${t(l.direccion)}`,
    `localidad = ${t(l.localidad)}`,
    `provincia = ${t(l.provincia)}`,
  ];

  const lineas = [
    "# Datos del encuentro para generar las autorizaciones.",
    "# Generado por rccejovenes.es. Ábrelo con la aplicación «Autorizaciones».",
    "",
    "[encuentro]",
    `nombre = ${t(encuentro.nombre)}`,
    `siglas = ${t(encuentro.siglas)}`,
    `articulo = ${t(encuentro.articulo === "la" ? "la" : "el")}`,
    `fecha_inicio = ${fecha(encuentro.fechaInicio)}`,
    `fecha_fin = ${fecha(encuentro.fechaFin)}`,
    `correo = ${t(encuentro.correo)}`,
    "",
  ];

  if (encuentro.etapas?.length) {           // itinerante: una etapa por noche
    for (const e of encuentro.etapas) {
      lineas.push("[[etapas]]", `noche = ${fecha(e.noche)}`, ...lugar(e), "");
    }
  } else {
    lineas.push("[lugar]", ...lugar(encuentro.lugar ?? {}), "");
  }

  // Ministerio organizador: leyenda bajo el logo de la RCCE y distintivo secundario.
  const ministerios = {
    MNJ: ["Ministerio Nacional de Jóvenes", "logos/logo-mnj.png"],
    MNN: ["Ministerio Nacional de Niños", "logos/logo-mnn.png"],
  };
  const [leyenda, logo] = ministerios[encuentro.ministerio] ?? ministerios.MNJ;
  lineas.push(
    "[organizador]",
    `leyenda = ${t(encuentro.leyenda ?? leyenda)}`,
    `logo = ${t(logo)}`,
    "",
    "[ficha_medica]",
    `pregunta_natacion = ${encuentro.preguntaNatacion === false ? "false" : "true"}`,
    "",
  );
  return lineas.join("\n");
}

function descargarRcap(encuentro) {
  const nombre = (encuentro.siglas || encuentro.nombre || "encuentro")
    .toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "")
    .replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const blob = new Blob([generarRcap(encuentro)], { type: "application/toml;charset=utf-8" });
  const a = Object.assign(document.createElement("a"), {
    href: URL.createObjectURL(blob), download: `${nombre || "encuentro"}.rcap`,
  });
  a.click();
  URL.revokeObjectURL(a.href);
}
```

Para comprobar un fichero generado, ábrelo en la aplicación, o usa la versión de consola:
`autorizaciones generar fichero.rcap`. Si hay errores, se muestran con el mismo texto que
en la aplicación.

---

## 3. Página de descarga de la aplicación

### 3.1. Ficheros disponibles

| Sistema | Fichero | Notas |
| ------- | ------- | ----- |
| Windows 10/11 (64 bits) | `Autorizaciones.exe` | No se instala: se descarga y se abre. |
| macOS (Apple Silicon, M1 o posterior) | `Autorizaciones-macOS.zip` | Se descomprime y se arrastra *Autorizaciones* a *Aplicaciones*. No hay versión para Mac con Intel. |
| Debian, Ubuntu, Mint… | `autorizaciones_<versión>-1_amd64.deb` | `sudo apt install ./autorizaciones_…deb` |
| Fedora, RHEL, Rocky… | `autorizaciones-<versión>-1.x86_64.rpm` | `sudo dnf install ./autorizaciones-…rpm` |
| Arch, Manjaro… | `autorizaciones-<versión>-1-x86_64.pkg.tar.zst` | `sudo pacman -U autorizaciones-…pkg.tar.zst` |

**Pendiente en el repositorio:** de momento GitHub Actions compila los ejecutables como
*artifacts*, que caducan y requieren iniciar sesión. Para tener enlaces fijos, el flujo
debe publicar una **Release** de GitHub en cada etiqueta `vX.Y.Z`. Así la web puede
enlazar siempre a la última versión con
`https://github.com/MNJ-RCCE/generador-autorizaciones/releases/latest/download/<fichero>`.
Esto funciona con nombres fijos (`Autorizaciones.exe`, `Autorizaciones-macOS.zip`).
Los paquetes de Linux llevan la versión en el nombre: o se publican también con un nombre
fijo, o la web consulta la API (`/repos/MNJ-RCCE/generador-autorizaciones/releases/latest`)
para obtener sus enlaces y el número de versión.

### 3.2. Comportamiento de la página

1. Detectar el sistema del visitante y mostrar un **botón principal** para él:
   «Descargar para Windows» / «para Mac» / «para Linux».
2. Debajo, siempre visible, **«Otros sistemas»** con todos los ficheros de la tabla, para
   descargarlos desde otro ordenador o si la detección falla.
3. En Linux no se puede saber la distribución de forma fiable desde el navegador. El
   botón principal muestra los tres paquetes, con su orden de instalación.
4. En móviles y tabletas (Android, iOS/iPadOS) la aplicación no funciona. Hay que
   indicarlo y mostrar igualmente la lista completa.
5. En Mac no se distingue de forma fiable Apple Silicon de Intel. Junto al botón se
   avisa: «Requiere un Mac con chip Apple (M1 o posterior)».
6. Mostrar la versión y la fecha de publicación, y enlazar al código fuente y a la
   licencia (GPLv3).

### 3.3. Detección del sistema (JavaScript)

```js
function detectarSistema() {
  const ua = navigator.userAgent;
  const plataforma = (navigator.userAgentData?.platform || navigator.platform || "").toLowerCase();
  if (/android|iphone|ipad|ipod/i.test(ua) || (plataforma === "macintel" && navigator.maxTouchPoints > 1)) {
    return "movil";                       // iPadOS se presenta como Mac con pantalla táctil
  }
  if (plataforma.startsWith("win") || /windows/i.test(ua)) return "windows";
  if (plataforma.startsWith("mac") || /mac os x/i.test(ua)) return "macos";
  if (plataforma.includes("linux") || /linux|x11/i.test(ua)) return "linux";
  return "desconocido";
}
```

Con `desconocido` o `movil` no se destaca ningún botón y se muestra la lista completa.

### 3.4. Avisos al abrir la aplicación por primera vez

La aplicación **no está firmada digitalmente**: se decidió así para no tener coste. Por
eso el sistema muestra un aviso la primera vez que se abre, y conviene explicarlo junto al
botón de descarga:

- **Windows** (SmartScreen, «Windows protegió su PC»): pulsar *Más información* →
  *Ejecutar de todas formas*.
- **macOS** («no se puede abrir porque es de un desarrollador no identificado»): hacer
  clic derecho (o Ctrl+clic) sobre *Autorizaciones* → *Abrir* → *Abrir*. En macOS 15 o
  posterior: *Ajustes del Sistema* → *Privacidad y seguridad* → *Abrir igualmente*.
- **Linux**: no hay aviso. Tras instalar el paquete aparece en el menú de aplicaciones
  como *Autorizaciones*.

---

## 4. Resumen de tareas

**Web (rccejovenes.es)**

- [ ] Botón «Descargar datos para las autorizaciones (.rcap)» en cada encuentro (§ 2).
- [ ] Campos que la ficha del encuentro aún no tenga: artículo (el/la), correo de contacto,
      alojamiento o etapas, ministerio organizador (MNJ/MNN) y la pregunta de natación.
- [ ] Página de descarga con detección del sistema y lista completa (§ 3).

**Repositorio de la aplicación**

- [ ] Publicar una Release de GitHub en cada etiqueta con nombres de fichero estables
      (§ 3.1).
- [ ] (Opcional) Que el sistema abra los `.rcap` con la aplicación al hacer doble clic
      (asociación de tipo de fichero en Linux y macOS; en Windows requiere un instalador).
