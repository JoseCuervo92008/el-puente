"""Edición redactada por una sesión de Claude (suscripción), sin API de pago.

Dos pasos, con la redacción en medio:

    python -m pipeline.tarea preparar     # rastrea y agrupa -> trabajo/pendientes.json
    (Claude lee trabajo/pendientes.json y escribe trabajo/redactadas.json)
    python -m pipeline.tarea integrar     # valida, añade fotos y memoria, publica en site/data
    python -m pipeline.tarea cuerpo       # resumen para el borrador -> trabajo/cuerpo.md
"""
from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone

from pydantic import ValidationError

from . import agrupar, boe, borrador, imagenes, publicar, rastreo, redaccion, seguimiento
from .comun import RAIZ, escribir_json, fuentes, leer_json, partidos

TRABAJO = RAIZ / "trabajo"
log = logging.getLogger("el-puente")


def preparar(maximo: int = 15) -> None:
    titulares = rastreo.rastrear()
    grupos = agrupar.seleccionar(agrupar.agrupar(titulares), maximo=maximo * 2)
    edicion = publicar.cargar_edicion()
    if edicion.get("demo"):
        edicion = {"actualizado": None, "noticias": []}
    nuevos = [g for g in grupos if not publicar.fusionar_si_existe(edicion, g)]
    # Las noticias de un solo medio solo entran si sobra sitio
    nuevos.sort(key=lambda g: (len(g["articulos"]) == 1 and g["vertical"] is None, -g["relevancia"]))
    nuevos = nuevos[:maximo]
    publicar.guardar_edicion(edicion)  # guarda la cobertura añadida a noticias ya publicadas
    sumario = boe.sumario()
    registro = seguimiento.resumen(seguimiento.cargar())
    meta = {f["id"]: f for f in fuentes()}
    tareas = []
    for g in nuevos:
        for a in g["articulos"]:
            f = meta.get(a["fuente"], {})
            a["medio"], a["linea"], a["nota"] = f.get("nombre"), f.get("ideologia"), f.get("nota")
        tareas.append({"id": g["id"], "articulos": g["articulos"], "boe": boe.relacionados(g, sumario), "_grupo": g})
    escribir_json(TRABAJO / "grupos.json", [t.pop("_grupo") for t in tareas])
    escribir_json(
        TRABAJO / "pendientes.json",
        {
            "instrucciones": redaccion.SISTEMA,
            "formato": redaccion.Noticia.model_json_schema(),
            "partidos": [{"id": p["id"], "nombre": p["nombre_largo"]} for p in partidos()],
            "registro": registro,
            "grupos": tareas,
        },
    )
    print(f"{len(tareas)} grupos por redactar en trabajo/pendientes.json ({len(titulares)} titulares leídos)")


def integrar() -> None:
    grupos = {g["id"]: g for g in leer_json(TRABAJO / "grupos.json", [])}
    redactadas = leer_json(TRABAJO / "redactadas.json", {})
    edicion = publicar.cargar_edicion()
    anteriores = list(edicion["noticias"])
    registro = seguimiento.cargar()
    ids_registro = {e["id"] for e in registro["elementos"]}
    ids_partidos = {p["id"] for p in partidos()}
    ok = 0
    for gid, datos in redactadas.items():
        g = grupos.get(gid)
        if not g or any(n["id"] == gid for n in edicion["noticias"]):
            continue
        try:
            n = redaccion.Noticia.model_validate(datos).model_dump()
        except ValidationError as e:
            log.warning("Noticia %s descartada por formato: %s", gid, e.errors()[:2])
            continue
        validas = {a["url"] for a in g["articulos"]} | {b["url"] for b in boe.relacionados(g, [])}
        for p in n["pruebas"]:
            if p["url"] and not (p["url"] in validas or p["url"].startswith("https://www.boe.es/")):
                p["url"] = None
        n["posturas"] = [p for p in n["posturas"] if p["partido"] in ids_partidos]
        n["registro"] = [r for r in n["registro"] if r["id"] in ids_registro]
        n["impacto"] = max(1, min(10, int(n["impacto"])))
        n.update(
            id=gid,
            fecha=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            fuentes=publicar.fuentes_de(g),
            cobertura=g["cobertura"],
            imagen=imagenes.buscar(n.get("busqueda_imagen", "")),
            generado_por="claude-suscripcion",
        )
        seguimiento.aplicar(registro, n)
        edicion["noticias"].append(n)
        ok += 1
    # Con las fotos de la edición nueva ya pedidas, se reintentan las que faltaban de antes
    fotos = imagenes.completar(anteriores)
    seguimiento.guardar(registro)
    publicar.guardar_edicion(edicion)
    publicar.copiar_estaticos()
    print(f"{ok} noticias nuevas integradas; {len(edicion['noticias'])} vigentes; {fotos} fotos añadidas a noticias anteriores.")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    if orden == "preparar":
        preparar()
    elif orden == "integrar":
        integrar()
    elif orden == "cuerpo":
        texto, n = borrador.cuerpo()
        (TRABAJO / "cuerpo.md").write_text(texto, encoding="utf-8")
        print(n)
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
