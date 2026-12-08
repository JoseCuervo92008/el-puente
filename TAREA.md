# Tarea programada: edición de El Puente

Instrucciones para la sesión de Claude que genera cada edición (8:00, 14:00 y 21:30, hora de Madrid). La lectura de periódicos la hace GitHub Actions; Claude solo redacta. La edición NUNCA se publica directamente: queda como borrador (pull request) para que el editor la apruebe.

Trabaja siempre en la rama `borrador`. Usa `git -c push.negotiate=true push` para subir.

## 1. Preparar la rama y pedir titulares

```bash
pip install -q -r requirements.txt
git fetch origin main --depth=50
git fetch origin borrador --depth=50 || true
```

- Si existe `origin/borrador`: `git checkout -B borrador origin/borrador` y después `git merge --no-edit -X theirs origin/main` (si falla por historia superficial, haz `git fetch --depth=200` de ambas ramas y repite).
- Si no existe: `git checkout -B borrador origin/main`.

Escribe la fecha y hora actual en `trabajo/solicitud.txt`, haz commit («Solicitud de edición») y súbelo: `git push -u origin borrador`.

## 2. Esperar los titulares

El flujo «Preparar titulares» de GitHub Actions lee los periódicos y sube un commit «Titulares preparados…» a `borrador` (1-3 minutos). Comprueba cada 30 segundos con `git fetch origin borrador` y `git log origin/borrador -1 --format=%s`, hasta 12 minutos. Cuando aparezca, `git reset --hard origin/borrador`.

Si en 12 minutos no aparece, termina e indica que el flujo de GitHub no ha respondido.

## 3. Redactar

Lee `trabajo/pendientes.json`. Si `grupos` está vacío, termina: no hay nada nuevo.

Para cada grupo, siguiendo al pie de la letra `instrucciones` (regla del espejo, sin clickbait, sin inventar hechos, cifras, citas ni URLs), escribe una noticia con el `formato` indicado. Usa solo la información de los titulares, entradillas y documentos del BOE recibidos. Omite un grupo si no hay información suficiente o es publicidad.

Guarda el resultado en `trabajo/redactadas.json` como un objeto `{ "<id del grupo>": <noticia> }`. Comprueba que es JSON válido con `python -c "import json;json.load(open('trabajo/redactadas.json'))"`.

## 4. Subir y abrir el borrador

Haz commit de `trabajo/redactadas.json` («Redacción DD/MM HH:MM») y súbelo a `borrador`.

Si no hay un pull request abierto desde `borrador` hacia `main`, ábrelo con la API de GitHub (`gh api repos/JoseCuervo92008/el-puente/pulls -f head=borrador -f base=main -f title="Edición en preparación" -f body="Añadiendo fotos y resumen…"`). El flujo «Completar el borrador» añade las fotos, enlaza la memoria y escribe el resumen con las casillas en un par de minutos.

**No hagas merge ni publiques en `main`**: eso lo decide el editor.
