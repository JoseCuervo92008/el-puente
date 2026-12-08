"""Pruebas oficiales: sumario diario del BOE (API de datos abiertos)."""
from __future__ import annotations

import logging
from datetime import date

import requests

from .comun import USER_AGENT, tokens

log = logging.getLogger(__name__)
API = "https://www.boe.es/datosabiertos/api/boe/sumario/{:%Y%m%d}"


def _items(nodo, salida):
    if isinstance(nodo, dict):
        if "titulo" in nodo and ("url_html" in nodo or "url_pdf" in nodo):
            url = nodo.get("url_html") or nodo.get("url_pdf")
            if isinstance(url, dict):
                url = url.get("texto")
            salida.append({"titulo": nodo["titulo"], "url": url})
        for v in nodo.values():
            _items(v, salida)
    elif isinstance(nodo, list):
        for v in nodo:
            _items(v, salida)


def sumario(dia: date | None = None) -> list[dict]:
    dia = dia or date.today()
    try:
        r = requests.get(API.format(dia), headers={"Accept": "application/json", "User-Agent": USER_AGENT}, timeout=30)
        if r.status_code == 404:
            return []  # domingo o día sin BOE
        r.raise_for_status()
        salida: list[dict] = []
        _items(r.json(), salida)
        return salida
    except Exception as e:
        log.warning("No se pudo leer el BOE de %s: %s", dia, e)
        return []


def relacionados(grupo: dict, items: list[dict], maximo: int = 5) -> list[dict]:
    """Disposiciones del BOE que comparten palabras con los titulares del grupo."""
    genericas = {"resoluc", "noviemb", "diciemb", "public", "2026", "2027", "convoca", "proceso", "general", "por", "ministe", "secreta", "orden", "real", "decreto"}
    clave = set().union(*(tokens(a["titulo"]) for a in grupo["articulos"])) - genericas
    puntuados = []
    for it in items:
        comunes = len(clave & tokens(it["titulo"]))
        if comunes >= 3:
            puntuados.append((comunes, it))
    puntuados.sort(key=lambda x: -x[0])
    return [it for _, it in puntuados[:maximo]]
