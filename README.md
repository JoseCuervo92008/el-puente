# El Puente

Periódico digital español que funciona solo: lee cada pocas horas los titulares de decenas de medios de todas las líneas editoriales, agrupa los que cuentan el mismo hecho y publica una noticia con:

- titular informativo, sin clickbait y con la **regla del espejo** (igual sea quien sea quien actúa);
- **impacto social del 1 al 10**, categoría y etiquetas;
- **tres miradas**: izquierda, centro y derecha;
- **posición estimada de PP, PSOE, Vox, Sumar y Podemos** (marcada como no oficial hasta que un portavoz envíe la suya);
- **pruebas**: BOE del día, resoluciones judiciales, datos oficiales, con su nivel de fiabilidad;
- **cobertura** por ideología y **puntos ciegos** (lo que un lado cuenta y el otro calla);
- foto con licencia libre de Wikimedia Commons, con autor y licencia (nunca la del medio original).

Además tiene una sección de **Memoria** (promesas, medidas, juicios e hitos con cronología y fuentes, y un balance por mandato) y un **directorio de 64 periódicos** con su línea editorial, ámbito, tipo y nota de calidad.

El lector elige en la cabecera su mirada (centro por defecto), sus temas prioritarios u ocultos y el tiempo que tiene. Se recuerda con una cookie propia, sin registro.

## Estructura

```
config/            Lo que decide la línea del periódico (se edita a mano)
  fuentes.json       Directorio de medios: ideología, ámbito, tipo, nota, RSS, si es de referencia
  partidos.json      Partidos con sección de postura (y su portavoz cuando lo haya)
  categorias.json    Temas y su peso por defecto (deportes y corazón pesan menos)
  criterios_calidad.json
data/
  registro.json      La Memoria: mandatos, promesas, medidas, juicios, hitos
  registro_sugerencias.json  Elementos nuevos que propone la IA, pendientes de aprobar
  ediciones/         Hemeroteca: cada noticia caducada se archiva por día (nada se borra)
pipeline/          El motor automático (Python)
  rastreo.py         Lee los RSS (y descubre el RSS desde la portada si cambia)
  agrupar.py         Agrupa titulares del mismo hecho y mide la cobertura por ideología
  redaccion.py       Redacta cada noticia con Claude (o sin IA, en modo de respaldo)
  boe.py             Sumario del BOE del día como prueba oficial
  imagenes.py        Foto libre de Wikimedia Commons
  seguimiento.py     Enlaza noticias con la Memoria
  publicar.py        Escribe los datos de la web y archiva lo caducado
  main.py            Orquesta todo
site/              La web estática (HTML, CSS y JS sin dependencias ni rastreadores)
.github/workflows/edicion.yml   Publica 6 ediciones al día gratis con GitHub Actions + Pages
```

## Puesta en marcha (gratis salvo la IA)

1. Repositorio **público** en GitHub (GitHub Pages es gratis en repositorios públicos) con este código.
2. Clave de la API de Anthropic (console.anthropic.com → *API Keys*) guardada en el repositorio: *Settings → Secrets and variables → Actions → New repository secret*, con el nombre `ANTHROPIC_API_KEY`. Sin ella no se generan ediciones.
3. Web activada: *Settings → Pages → Source: GitHub Actions*.

## Cómo se aprueba cada edición

1. Seis veces al día, el flujo **Edición automática** genera las noticias nuevas en la rama `borrador` y abre (o actualiza) un *pull request* titulado «Edición para aprobar».
2. El *pull request* resume cada noticia con su casilla. Si desmarcas una, el flujo **Revisión del borrador** la quita en un minuto.
3. Al pulsar **Merge pull request**, el flujo **Publicar la web** actualiza la web en un par de minutos.
4. Si cierras el *pull request* sin aprobarlo, el borrador se borra y no se publica nada.

Para lanzar una edición a mano: *Actions → Edición automática (borrador) → Run workflow* (con la opción «sin IA» para probar gratis).

En tu ordenador puedes probarlo así:

```bash
pip install -r requirements.txt
python -m tests.prueba_motor          # prueba sin red ni IA
python -m pipeline.main --sin-ia      # edición real sin IA (gratis): solo titulares agrupados
python -m pipeline.main               # edición real con IA (necesita ANTHROPIC_API_KEY)
cd site && python -m http.server      # y abre http://localhost:8000
```

## Coste

Todo es gratis (GitHub Actions, GitHub Pages, RSS, BOE, Wikimedia Commons) salvo la redacción con IA, que se paga por uso. Solo se redactan las noticias nuevas; las que ya están publicadas solo suman medios.

Estimación con unas 40 noticias nuevas al día (unos 3.000 tokens de entrada y 2.500 de salida por noticia):

| Modelo (`EP_MODELO`) | Coste aproximado al mes |
|---|---|
| `claude-opus-5-5` (por defecto, máxima calidad) | ~75 $ |
| `claude-sonnet-5-5` | ~35 $ |
| `claude-haiku-5-5` | ~2 $ |

Para cambiar de modelo o de número de noticias sin tocar código: *Settings → Secrets and variables → Actions → Variables* y crea `EP_MODELO` o `EP_MAX_NOTICIAS`. Recomendación: empieza con el modelo por defecto para fijar el listón de calidad y prueba después los más baratos comparando unas cuantas noticias.

## Decisiones editoriales que puedes cambiar

- **Partidos con postura**: PP, PSOE, Vox, Sumar y Podemos, en `config/partidos.json`. Los independentistas no tienen sección; si algún día quieres dársela, basta con añadirlos.
- **Medios de referencia**: `"referencia": true` en `config/fuentes.json`. Los independentistas y los de nota baja están en el directorio pero no se rastrean por defecto.
- **Notas de calidad**: son una estimación inicial orientativa; conviene revisarlas con evidencias (rectificaciones, sentencias, verificaciones).
- **Peso de deportes y corazón**: `peso_base` en `config/categorias.json`. Cada lector puede priorizarlos igualmente desde la cabecera.

## Cosas a tener en cuenta

- **Derechos de autor**: El Puente solo muestra el titular original y enlaza al medio; nunca copia textos ni fotos. Los enlaces y los fragmentos muy breves quedan fuera del derecho de los editores de prensa (art. 32 LPI tras el RDL 24/2021).
- **Cookies**: la de preferencias es de personalización elegida por el usuario y no necesita banner. Cuando pongas publicidad (AdSense o similar), Google exige en Europa un banner de consentimiento certificado (CMP); hay opciones gratuitas.
- **Memoria**: la IA añade actualizaciones marcadas como automáticas y propone elementos nuevos en `data/registro_sugerencias.json`. Revisarlos una vez por semana mantiene la calidad.

## Siguientes pasos

1. Portavoces reales: rellenar `portavoz` en `config/partidos.json` y una vía para que envíen su postura.
2. Ampliar la sección de pruebas: CENDOJ (sentencias), INE y Banco de España (datos), Congreso (votaciones).
3. Balance de cada mandato con indicadores oficiales (paro, IPC, vivienda, deuda).
4. Difusión gratuita: canal de WhatsApp o Telegram y cuenta en Bluesky/X que publiquen solas los 5 titulares del día, boletín por correo, alta en Google News Publisher Center.
5. App móvil cuando la web funcione (la web ya se adapta al móvil).
