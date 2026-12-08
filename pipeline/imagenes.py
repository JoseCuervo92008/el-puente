"""Fotos con licencia libre desde Wikimedia Commons, con su atribución.

Nunca se usa la foto del medio original. Solo se aceptan licencias que
permiten la reutilización (dominio público, CC0, CC BY, CC BY-SA).
"""
from __future__ import annotations

import logging
import re

import requests

from .comun import USER_AGENT, limpiar_html

log = logging.getLogger(__name__)
API = "https://commons.wikimedia.org/w/api.php"
LICENCIAS_OK = re.compile(r"^(public domain|pd|cc0|cc by(-sa)? [0-9.]+)", re.I)


def buscar(consulta: str) -> dict | None:
    if not consulta:
        return None
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"{consulta} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 10,
        "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1200,
    }
    try:
        r = requests.get(API, params=params, headers={"User-Agent": USER_AGENT}, timeout=20)
        r.raise_for_status()
        paginas = (r.json().get("query") or {}).get("pages", {})
    except Exception as e:
        log.warning("Commons no disponible para '%s': %s", consulta, e)
        return None
    for p in sorted(paginas.values(), key=lambda p: p.get("index", 99)):
        info = (p.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        licencia = (meta.get("LicenseShortName") or {}).get("value", "")
        if not LICENCIAS_OK.match(licencia.strip()):
            continue
        if info.get("width", 0) < 800:
            continue
        return {
            "url": info.get("thumburl") or info.get("url"),
            "autor": limpiar_html((meta.get("Artist") or {}).get("value", "Autor desconocido"))[:120],
            "licencia": licencia,
            "licencia_url": (meta.get("LicenseUrl") or {}).get("value"),
            "origen": info.get("descriptionurl"),
        }
    return None
