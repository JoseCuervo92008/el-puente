"""Registro de memoria: promesas, medidas, juicios e hitos con su cronología.

Las noticias que la IA vincula a un elemento añaden una entrada a su
cronología, marcada como automática para revisión humana. Las sugerencias de
nuevos elementos se guardan aparte y no se publican hasta que alguien las apruebe.
"""
from __future__ import annotations

from datetime import date

from .comun import DATOS, escribir_json, leer_json

RUTA = DATOS / "registro.json"
RUTA_SUGERENCIAS = DATOS / "registro_sugerencias.json"


def cargar() -> dict:
    return leer_json(RUTA, {"elementos": []})


def resumen(registro: dict) -> list[dict]:
    return [{"id": e["id"], "titulo": e["titulo"], "tipo": e["tipo"], "estado": e["estado"]} for e in registro["elementos"]]


def aplicar(registro: dict, noticia: dict) -> None:
    por_id = {e["id"]: e for e in registro["elementos"]}
    hoy = date.today().isoformat()
    for enlace in noticia.get("registro", []):
        e = por_id.get(enlace["id"])
        if not e:
            continue
        crono = e.setdefault("cronologia", [])
        if any(c.get("noticia") == noticia["id"] for c in crono):
            continue
        crono.append(
            {
                "fecha": hoy,
                "hecho": enlace["actualizacion"],
                "noticia": noticia["id"],
                "fuente": noticia["fuentes"][0]["url"] if noticia.get("fuentes") else None,
                "automatico": True,
            }
        )
    sug = noticia.get("sugerencia_registro")
    if sug:
        sugerencias = leer_json(RUTA_SUGERENCIAS, [])
        if not any(s["titulo"] == sug["titulo"] for s in sugerencias):
            sugerencias.append({**sug, "fecha": hoy, "noticia": noticia["id"]})
            escribir_json(RUTA_SUGERENCIAS, sugerencias)


def guardar(registro: dict) -> None:
    escribir_json(RUTA, registro)
