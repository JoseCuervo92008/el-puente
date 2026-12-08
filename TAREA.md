# Tarea programada: edición de El Puente

Instrucciones para la sesión de Claude que genera cada edición (8:00, 14:00 y 21:30, hora de Madrid). La edición NUNCA se publica directamente: se deja como borrador (pull request) para que el editor la apruebe.

## Pasos

1. **Rama de borrador.** En el repositorio clonado:
   ```bash
   pip install -q -r requirements.txt
   git fetch origin main --depth=50
   git fetch origin borrador --depth=50 || true
   ```
   Si existe `origin/borrador`, trabaja sobre ella (`git checkout -B borrador origin/borrador`). Si no, crea `borrador` desde `origin/main`.

2. **Preparar.** `python -m pipeline.tarea preparar`. Deja en `trabajo/pendientes.json` los grupos de titulares por redactar, con las instrucciones editoriales (`instrucciones`), el formato exacto (`formato`), los partidos y el registro de memoria. Si no hay grupos, termina sin abrir nada.

3. **Redactar.** Lee `trabajo/pendientes.json` y, siguiendo al pie de la letra `instrucciones` (regla del espejo, sin clickbait, sin inventar hechos, cifras, citas ni URLs), escribe `trabajo/redactadas.json`: un objeto `{ "<id del grupo>": <noticia con el formato> }`. Usa solo la información de los titulares y entradillas recibidos. Si un grupo no tiene información suficiente o es claramente publicidad, no lo incluyas.

4. **Integrar.** `python -m pipeline.tarea integrar`. Valida, busca fotos libres, enlaza con la memoria y actualiza `site/data/`.

5. **Borrador.** Haz commit de `site/data` y `data` en `borrador` («Borrador de edición DD/MM HH:MM») y súbelo con `git -c push.negotiate=true push -u origin borrador`. Genera el resumen con `python -m pipeline.tarea cuerpo` (crea `trabajo/cuerpo.md`). Si no hay un pull request abierto desde `borrador` hacia `main`, ábrelo con ese cuerpo y el título «Edición para aprobar: N noticias (DD/MM HH:MM)»; si ya hay uno, actualiza su título y su cuerpo.

6. **No publiques nunca en `main`** y no hagas merge: eso lo decide el editor.

## Si algo falla

- Si muchos periódicos no responden, sigue con los que funcionen e indícalo en el cuerpo del borrador.
- Si no puedes subir el borrador, termina explicando el error en el resumen de la sesión.
