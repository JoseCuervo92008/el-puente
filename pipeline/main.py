"""Genera una edición: rastrea, agrupa, redacta, ilustra, enlaza con la memoria y publica.

Uso:
    python -m pipeline.main                 # edición completa con IA
    python -m pipeline.main --sin-ia        # sin coste: solo titulares agrupados
    python -m pipeline.main --max 10        # limita las noticias nuevas por edición
"""
from __future__ import annotations

import argparse
import logging
import os
from datetime import datetime, timezone

from . import agrupar, boe, imagenes, publicar, rastreo, redaccion, seguimiento

log = logging.getLogger("el-puente")


def ejecutar(maximo: int, sin_ia: bool) -> None:
    titulares = rastreo.rastrear()
    if not titulares:
        log.error("No se ha leído ningún titular; se mantiene la edición anterior.")
        publicar.copiar_estaticos()
        return
    grupos = agrupar.seleccionar(agrupar.agrupar(titulares), maximo=maximo * 2)
    edicion = publicar.cargar_edicion()
    if edicion.get("demo"):  # la primera edición real sustituye a la de muestra
        edicion = {"actualizado": None, "noticias": []}
    registro = seguimiento.cargar()
    resumen_registro = seguimiento.resumen(registro)
    sumario_boe = boe.sumario()

    nuevas = 0
    for g in grupos:
        if publicar.fusionar_si_existe(edicion, g):
            continue
        if nuevas >= maximo:
            break
        # Una noticia de un solo medio necesita más peso para entrar
        if len(g["articulos"]) == 1 and g["vertical"] is None and nuevas >= maximo // 2:
            continue
        if sin_ia:
            n = redaccion.redactar_sin_ia(g)
        else:
            n = redaccion.redactar_con_ia(g, boe.relacionados(g, sumario_boe), resumen_registro)
            if n is None:
                continue
        n["id"] = g["id"]
        n["fecha"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        n["fuentes"] = publicar.fuentes_de(g)
        n["cobertura"] = g["cobertura"]
        n["imagen"] = imagenes.buscar(n.get("busqueda_imagen", ""))
        seguimiento.aplicar(registro, n)
        edicion["noticias"].append(n)
        nuevas += 1
        log.info("[%s] %s (impacto %s)", n["categoria"], n["titular"], n["impacto"])

    seguimiento.guardar(registro)
    publicar.guardar_edicion(edicion)
    publicar.copiar_estaticos()
    log.info("Edición publicada: %d noticias nuevas, %d vigentes.", nuevas, len(edicion["noticias"]))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--max", type=int, default=int(os.environ.get("EP_MAX_NOTICIAS", 15)))
    p.add_argument("--sin-ia", action="store_true")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    sin_ia = a.sin_ia or not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("EP_FORZAR_IA"))
    if sin_ia and not a.sin_ia:
        log.warning("No hay ANTHROPIC_API_KEY: se genera la edición sin IA.")
    ejecutar(a.max, sin_ia)


if __name__ == "__main__":
    main()
