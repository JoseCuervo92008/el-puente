"""Fotos con licencia libre desde Wikimedia Commons, con su atribución.

Nunca se usa la foto del medio original. Solo se aceptan licencias que
permiten la reutilización (dominio público, CC0, CC BY, CC BY-SA).
"""
from __future__ import annotations

import logging
import re
import time

import requests

from .comun import USER_AGENT, limpiar_html

log = logging.getLogger(__name__)
API = "https://commons.wikimedia.org/w/api.php"
LICENCIAS_OK = re.compile(r"^(public domain|pd|cc0|cc by(-sa)? [0-9.]+)", re.I)


PAUSA = 2.0  # segundos entre peticiones seguidas a Commons
ESPERAS = (5, 15, 45)  # segundos antes de cada reintento
MAX_ESPERA = 60  # tope para el Retry-After que pida Commons
PRESUPUESTO = 300  # espera total por reintentos en una edición, para no eternizar el flujo

_ultima = 0.0
_esperado = 0.0
_agotado = False


class CommonsNoDisponible(Exception):
    """Fallo pasajero de Commons (límite de peticiones, saturación o red)."""

    def __init__(self, motivo: str, espera: float | None = None):
        super().__init__(motivo)
        self.espera = espera


def _peticion(params: dict) -> dict:
    """Una petición a la API, separada de la anterior. Los fallos pasajeros lanzan CommonsNoDisponible."""
    global _ultima
    time.sleep(max(0.0, _ultima + PAUSA - time.monotonic()))
    try:
        r = requests.get(API, params=params, headers={"User-Agent": USER_AGENT}, timeout=20)
    except requests.RequestException as e:
        raise CommonsNoDisponible(f"red: {type(e).__name__}") from e
    finally:
        _ultima = time.monotonic()
    pedida = r.headers.get("Retry-After", "")
    espera = float(pedida) if pedida.isdigit() else None
    if r.status_code == 429 or r.status_code >= 500:
        raise CommonsNoDisponible(f"HTTP {r.status_code}", espera)
    r.raise_for_status()
    try:
        datos = r.json()
    except ValueError as e:
        raise CommonsNoDisponible("la respuesta no es JSON", espera) from e
    # MediaWiki también comunica errores con un HTTP 200 y un objeto «error»,
    # como «cirrussearch-too-busy-error» cuando el buscador está saturado
    if "error" in datos:
        error = datos["error"]
        raise CommonsNoDisponible(f"error de la API: {error.get('code')} {error.get('info', '')}"[:200], espera)
    return datos


def _con_reintentos(params: dict) -> dict:
    global _esperado, _agotado
    if _agotado:
        raise CommonsNoDisponible("reintentos agotados en esta edición")
    for intento in range(len(ESPERAS) + 1):
        try:
            return _peticion(params)
        except CommonsNoDisponible as e:
            if intento == len(ESPERAS):
                raise
            espera = min(MAX_ESPERA, max(ESPERAS[intento], e.espera or 0))
            if _esperado + espera > PRESUPUESTO:
                _agotado = True  # no insistir más en esta edición
                raise
            log.info("Commons: %s; reintento en %d s", e, espera)
            _esperado += espera
            time.sleep(espera)
    raise AssertionError("inalcanzable")


def _paginas(consulta: str) -> list[dict]:
    """Resultados de la búsqueda, siguiendo «continue» si la API reparte los datos de las fotos."""
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"{consulta} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 10,
        "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1200,
    }
    paginas: dict[str, dict] = {}
    seguir: dict = {}
    for _ in range(5):
        datos = _con_reintentos({**params, **seguir})
        for pid, p in ((datos.get("query") or {}).get("pages") or {}).items():
            paginas.setdefault(pid, {}).update(p)
        seguir = datos.get("continue") or {}
        # «gsroffset» solo pide más resultados; el resto completa los que ya tenemos
        if not seguir or "gsroffset" in seguir:
            break
    return sorted(paginas.values(), key=lambda p: p.get("index", 99))


def buscar(consulta: str) -> dict | None:
    if not consulta:
        return None
    try:
        paginas = _paginas(consulta)
    except (CommonsNoDisponible, requests.RequestException) as e:
        log.warning("Sin foto para '%s': Commons no disponible (%s)", consulta, e)
        return None
    sin_datos = licencia_no_valida = pequenas = 0
    for p in paginas:
        info = (p.get("imageinfo") or [{}])[0]
        if not info:
            sin_datos += 1
            continue
        meta = info.get("extmetadata") or {}
        licencia = (meta.get("LicenseShortName") or {}).get("value", "")
        if not LICENCIAS_OK.match(licencia.strip()):
            licencia_no_valida += 1
            continue
        if info.get("width", 0) < 800:
            pequenas += 1
            continue
        return {
            "url": info.get("thumburl") or info.get("url"),
            "autor": limpiar_html((meta.get("Artist") or {}).get("value", "Autor desconocido"))[:120],
            "licencia": licencia,
            "licencia_url": (meta.get("LicenseUrl") or {}).get("value"),
            "origen": info.get("descriptionurl"),
        }
    log.warning(
        "Sin foto para '%s': %d resultados (%d sin datos, %d con licencia no válida, %d pequeñas)",
        consulta, len(paginas), sin_datos, licencia_no_valida, pequenas,
    )
    return None


def completar(noticias: list[dict], maximo: int = 15) -> int:
    """Busca foto para noticias vigentes que se quedaron sin ella, empezando por las más recientes."""
    pendientes = [n for n in noticias if not n.get("imagen") and n.get("busqueda_imagen")]
    pendientes.sort(key=lambda n: n["fecha"], reverse=True)
    puestas = 0
    for n in pendientes[:maximo]:
        if _agotado:
            break
        n["imagen"] = buscar(n["busqueda_imagen"])
        puestas += bool(n["imagen"])
    return puestas
