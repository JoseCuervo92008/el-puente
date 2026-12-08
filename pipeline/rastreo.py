"""Lectura de titulares desde los RSS de los medios de referencia.

Solo se guardan titular, entradilla corta, enlace y fecha: El Puente nunca
republica el texto ni las fotos de otros medios, solo enlaza a ellos.
"""
from __future__ import annotations

import concurrent.futures as cf
import email.utils
import hashlib
import logging
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

import requests

from .comun import USER_AGENT, fuentes, limpiar_html

log = logging.getLogger(__name__)

NS_ATOM = "{http://www.w3.org/2005/Atom}"


def _fecha(texto: str | None) -> datetime | None:
    if not texto:
        return None
    texto = texto.strip()
    try:
        d = email.utils.parsedate_to_datetime(texto)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(texto.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d


def _texto(el, *nombres) -> str | None:
    for n in nombres:
        hijo = el.find(n)
        if hijo is not None and (hijo.text or "").strip():
            return hijo.text
    return None


def parsear_feed(xml: bytes, fuente: dict) -> list[dict]:
    """Convierte un RSS 2.0 o Atom en una lista de titulares."""
    try:
        raiz = ET.fromstring(xml)
    except ET.ParseError:
        # Algunos feeds traen basura antes del XML
        inicio = xml.find(b"<")
        raiz = ET.fromstring(xml[inicio:]) if inicio > 0 else None
        if raiz is None:
            return []
    items = raiz.findall(".//item") or raiz.findall(f".//{NS_ATOM}entry")
    salida = []
    for it in items:
        titulo = limpiar_html(_texto(it, "title", f"{NS_ATOM}title"))
        if not titulo:
            continue
        enlace = _texto(it, "link", "guid")
        if enlace is None:
            l = it.find(f"{NS_ATOM}link")
            enlace = l.get("href") if l is not None else None
        if not enlace:
            continue
        desc = limpiar_html(_texto(it, "description", f"{NS_ATOM}summary", f"{NS_ATOM}content"))
        fecha = _fecha(_texto(it, "pubDate", "{http://purl.org/dc/elements/1.1/}date", f"{NS_ATOM}updated", f"{NS_ATOM}published"))
        enlace = enlace.strip()
        salida.append(
            {
                "id": hashlib.sha1(enlace.encode()).hexdigest()[:12],
                "fuente": fuente["id"],
                "titulo": titulo,
                "entradilla": desc[:400],
                "url": enlace,
                "fecha": fecha.isoformat() if fecha else None,
            }
        )
    return salida


def descubrir_rss(url_portada: str, sesion: requests.Session) -> list[str]:
    """Busca <link rel="alternate" type="application/rss+xml"> en la portada."""
    r = sesion.get(url_portada, timeout=20)
    r.raise_for_status()
    encontrados = re.findall(
        r'<link[^>]+type=["\']application/(?:rss|atom)\+xml["\'][^>]*>', r.text, flags=re.I
    )
    urls = []
    for etiqueta in encontrados:
        m = re.search(r'href=["\']([^"\']+)', etiqueta)
        if m:
            urls.append(requests.compat.urljoin(url_portada, m.group(1)))
    return urls


def _leer_fuente(fuente: dict, sesion: requests.Session) -> list[dict]:
    for url in fuente.get("rss", []):
        try:
            r = sesion.get(url, timeout=20)
            r.raise_for_status()
            items = parsear_feed(r.content, fuente)
            if items:
                return items
        except Exception as e:  # red, XML roto, 404...
            log.warning("No se pudo leer %s (%s): %s", fuente["id"], url, e)
    # Último recurso: autodescubrimiento desde la portada
    try:
        for url in descubrir_rss(fuente["url"], sesion)[:2]:
            r = sesion.get(url, timeout=20)
            if r.ok:
                items = parsear_feed(r.content, fuente)
                if items:
                    log.info("RSS descubierto para %s: %s (actualiza config/fuentes.json)", fuente["id"], url)
                    return items
    except Exception as e:
        log.warning("Autodescubrimiento fallido para %s: %s", fuente["id"], e)
    return []


def rastrear(horas: int = 36, solo_referencia: bool = True) -> list[dict]:
    """Lee todos los medios de referencia y devuelve los titulares recientes."""
    elegidas = [f for f in fuentes() if f.get("referencia") or not solo_referencia]
    sesion = requests.Session()
    sesion.headers["User-Agent"] = USER_AGENT
    limite = datetime.now(timezone.utc) - timedelta(hours=horas)
    todos: list[dict] = []
    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        for items in pool.map(lambda f: _leer_fuente(f, sesion), elegidas):
            for it in items:
                if it["fecha"] and datetime.fromisoformat(it["fecha"]) < limite:
                    continue
                todos.append(it)
    log.info("Leídos %d titulares de %d medios", len(todos), len(elegidas))
    return todos
