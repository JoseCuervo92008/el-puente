"""Fotos con licencia libre desde Wikimedia Commons, con su atribución.

Nunca se usa la foto del medio original. Solo se aceptan licencias que
permiten la reutilización (dominio público, CC0, CC BY, CC BY-SA).
"""
from __future__ import annotations

import logging
import re
import time

import requests

from .comun import limpiar_html

log = logging.getLogger(__name__)
# Wikimedia pide que los bots se identifiquen con una dirección de contacto
AGENTE = "ElPuenteBot/0.1 (https://josecuervo92008.github.io/el-puente/)"
API = "https://commons.wikimedia.org/w/api.php"
LICENCIAS_OK = re.compile(r"^(public domain|pd|cc0|cc by(-sa)? [0-9.]+)", re.I)


PAUSA = 2.0  # segundos entre peticiones seguidas a Commons
ESPERAS = (5, 15, 45)  # segundos antes de cada reintento
MAX_ESPERA = 60  # tope para el Retry-After que pida Commons
PRESUPUESTO = 300  # espera total por reintentos en una edición, para no eternizar el flujo

_ultima = 0.0
_esperado = 0.0
_agotado = False
_sin_fotos: set[str] = set()  # consultas que Commons sí respondió, sin foto válida


SATURADO = "cirrussearch-too-busy-error"


class CommonsNoDisponible(Exception):
    """Fallo pasajero de Commons (límite de peticiones, saturación o red)."""

    def __init__(self, motivo: str, espera: float | None = None, codigo: str = ""):
        super().__init__(motivo)
        self.codigo = codigo
        self.espera = espera


def _peticion(params: dict) -> dict:
    """Una petición a la API, separada de la anterior. Los fallos pasajeros lanzan CommonsNoDisponible."""
    global _ultima
    time.sleep(max(0.0, _ultima + PAUSA - time.monotonic()))
    try:
        r = requests.get(API, params=params, headers={"User-Agent": AGENTE}, timeout=20)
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
        raise CommonsNoDisponible(f"error de la API: {error.get('code')} {error.get('info', '')}"[:200], espera, error.get("code", ""))
    return datos


def _con_reintentos(params: dict) -> dict:
    """Con el buscador saturado se insiste menos, porque quedan las categorías y las rondas de completar()."""
    global _esperado, _agotado
    if _agotado:
        raise CommonsNoDisponible("reintentos agotados en esta edición")
    for intento in range(len(ESPERAS) + 1):
        try:
            return _peticion(params)
        except CommonsNoDisponible as e:
            if intento == len(ESPERAS) or (e.codigo == SATURADO and intento >= 1):
                raise
            espera = min(MAX_ESPERA, max(ESPERAS[intento], e.espera or 0))
            if _esperado + espera > PRESUPUESTO:
                _agotado = True  # no insistir más en esta edición
                raise
            log.info("Commons: %s; reintento en %d s", e, espera)
            _esperado += espera
            time.sleep(espera)
    raise AssertionError("inalcanzable")


def _paginas(generador: dict) -> list[dict]:
    """Fotos de una búsqueda o categoría, siguiendo «continue» si la API reparte sus datos."""
    params = {
        "action": "query", "format": "json", **generador,
        "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1200,
    }
    paginas: dict[str, dict] = {}
    seguir: dict = {}
    for _ in range(5):
        datos = _con_reintentos({**params, **seguir})
        for pid, p in ((datos.get("query") or {}).get("pages") or {}).items():
            paginas.setdefault(pid, {}).update(p)
        seguir = datos.get("continue") or {}
        # Estos solo piden más resultados; el resto completa los que ya tenemos
        if not seguir or "gsroffset" in seguir or "gcmcontinue" in seguir:
            break
    return sorted(paginas.values(), key=lambda p: p.get("index", 99))


def _por_busqueda(consulta: str) -> list[dict]:
    return _paginas({
        "generator": "search", "gsrsearch": f"{consulta} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 10,
    })


def _por_categoria(consulta: str) -> list[dict]:
    """Fotos de la categoría que se llama como la consulta, o como ella sin su última palabra.

    No usa el buscador de Commons, así que funciona aunque esté saturado.
    """
    palabras = consulta.split()
    nombres = [consulta] + ([" ".join(palabras[:-1])] if len(palabras) > 2 else [])
    for nombre in nombres:
        paginas = _paginas({
            "generator": "categorymembers", "gcmtitle": f"Category:{nombre}", "gcmtype": "file", "gcmlimit": 20,
        })
        if paginas:
            # Primero las que llevan el nombre en el título: suelen mostrar justo eso
            return sorted(paginas, key=lambda p: nombre.lower() not in p.get("title", "").lower())
    return []


def _elegir(paginas: list[dict]) -> tuple[dict | None, str]:
    """La primera foto con licencia libre y tamaño suficiente, o el motivo de que no haya ninguna."""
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
        }, ""
    return None, (
        f"{len(paginas)} resultados: {sin_datos} sin datos, "
        f"{licencia_no_valida} con licencia no válida, {pequenas} pequeñas"
    )


def buscar(consulta: str) -> dict | None:
    if not consulta:
        return None
    motivos = []
    fallo = False
    # La búsqueda acierta más; la categoría es el recurso si falla
    for nombre, via in (("búsqueda", _por_busqueda), ("categoría", _por_categoria)):
        try:
            foto, motivo = _elegir(via(consulta))
        except (CommonsNoDisponible, requests.RequestException) as e:
            foto, motivo, fallo = None, str(e), True
        if foto:
            log.info("Foto para '%s' por %s: %s", consulta, nombre, foto["origen"])
            return foto
        motivos.append(f"{nombre}: {motivo}")
    if not fallo:
        _sin_fotos.add(consulta)
    log.warning("Sin foto para '%s'. %s", consulta, "; ".join(motivos))
    return None


def completar(noticias: list[dict], maximo: int = 20, rondas: int = 5, pausa: int = 20) -> int:
    """Busca foto para las noticias vigentes que no la tienen, empezando por las más recientes.

    La saturación de Commons va y viene, así que se dan varias rondas separadas en el tiempo.
    """
    global _esperado
    pendientes = [n for n in noticias if not n.get("imagen") and n.get("busqueda_imagen")]
    pendientes.sort(key=lambda n: n["fecha"], reverse=True)
    pendientes = pendientes[:maximo]
    puestas = 0
    for _ in range(rondas):
        pendientes = [n for n in pendientes if not n["imagen"] and n["busqueda_imagen"] not in _sin_fotos]
        if not pendientes or _agotado or _esperado + pausa > PRESUPUESTO:
            break
        _esperado += pausa
        time.sleep(pausa)
        for n in pendientes:
            if _agotado:
                break
            n["imagen"] = buscar(n["busqueda_imagen"])
            puestas += bool(n["imagen"])
    return puestas
