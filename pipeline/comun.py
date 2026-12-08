"""Utilidades compartidas: rutas, configuración y normalización de texto."""
from __future__ import annotations

import html
import json
import re
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "config"
DATOS = RAIZ / "data"
SITIO = RAIZ / "site"
SITIO_DATOS = SITIO / "data"

USER_AGENT = "ElPuenteBot/0.1 (+agregador de titulares; respeta robots.txt)"

# Agrupación de ideologías en las tres miradas que elige el lector
MIRADA = {
    "izquierda": "izquierda",
    "centro-izquierda": "izquierda",
    "centro": "centro",
    "sin-linea": "centro",
    "centro-derecha": "derecha",
    "derecha": "derecha",
}


def leer_json(ruta: Path, defecto=None):
    if not ruta.exists():
        return defecto
    with ruta.open(encoding="utf-8") as f:
        return json.load(f)


def escribir_json(ruta: Path, datos) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    tmp.replace(ruta)


def fuentes() -> list[dict]:
    return leer_json(CONFIG / "fuentes.json")["fuentes"]


def partidos() -> list[dict]:
    return leer_json(CONFIG / "partidos.json")["partidos"]


def categorias() -> list[dict]:
    return leer_json(CONFIG / "categorias.json")["categorias"]


_TAGS = re.compile(r"<[^>]+>")
_ESPACIOS = re.compile(r"\s+")


def limpiar_html(texto: str | None) -> str:
    if not texto:
        return ""
    texto = html.unescape(_TAGS.sub(" ", texto))
    return _ESPACIOS.sub(" ", texto).strip()


def sin_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


STOPWORDS = set(
    """a al algo ante antes como con contra cual cuando de del desde donde dos durante e el ella ellas ellos en entre era es esa ese eso esta este esto estos fue fueron ha han hasta hay la las le les lo los mas me mi muy no nos o otra otro para pero por que se sea segun ser si sin sobre su sus tambien tras tu un una uno unos y ya yo hoy ayer manana tras asi aunque cada todo todos toda todas este esta estan sera son va van dice dicen ultima hora directo video fotos claves""".split()
)


def tokens(texto: str) -> set[str]:
    """Palabras significativas de un titular, normalizadas."""
    t = sin_acentos(texto.lower())
    palabras = re.findall(r"[a-z0-9ñ]+", t)
    return {p[:7] for p in palabras if len(p) > 2 and p not in STOPWORDS}
