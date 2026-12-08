"""Escribe los datos que lee la web estática."""
from __future__ import annotations

import shutil
from datetime import datetime, timedelta, timezone

from .comun import CONFIG, DATOS, MIRADA, SITIO_DATOS, escribir_json, fuentes, leer_json

EDICION = SITIO_DATOS / "edicion.json"
HORAS_VIGENCIA = 48


def cargar_edicion() -> dict:
    return leer_json(EDICION, {"actualizado": None, "noticias": []})


def fuentes_de(grupo: dict) -> list[dict]:
    meta = {f["id"]: f for f in fuentes()}
    salida = []
    for a in grupo["articulos"]:
        f = meta.get(a["fuente"], {})
        salida.append(
            {
                "fuente": a["fuente"],
                "nombre": f.get("nombre", a["fuente"]),
                "ideologia": f.get("ideologia", "sin-linea"),
                "mirada": MIRADA.get(f.get("ideologia", "sin-linea"), "centro"),
                "titulo": a["titulo"],
                "url": a["url"],
            }
        )
    return salida


def fusionar_si_existe(edicion: dict, grupo: dict) -> bool:
    """Si el grupo ya está publicado (comparte algún enlace), solo añade los medios nuevos."""
    urls = {a["url"] for a in grupo["articulos"]}
    for n in edicion["noticias"]:
        if urls & {f["url"] for f in n["fuentes"]}:
            conocidas = {f["url"] for f in n["fuentes"]}
            for f in fuentes_de(grupo):
                if f["url"] not in conocidas and f["fuente"] not in {x["fuente"] for x in n["fuentes"]}:
                    n["fuentes"].append(f)
                    n["cobertura"][f["mirada"]] += 1
            return True
    return False


def guardar_edicion(edicion: dict) -> None:
    ahora = datetime.now(timezone.utc)
    limite = ahora - timedelta(hours=HORAS_VIGENCIA)
    vigentes = [n for n in edicion["noticias"] if datetime.fromisoformat(n["fecha"]) >= limite]
    caducadas = [n for n in edicion["noticias"] if n not in vigentes]
    # Hemeroteca: nada se borra, las noticias caducadas pasan al archivo diario
    for n in caducadas:
        dia = n["fecha"][:10]
        ruta = DATOS / "ediciones" / f"{dia}.json"
        archivo = leer_json(ruta, [])
        if not any(x["id"] == n["id"] for x in archivo):
            archivo.append(n)
            escribir_json(ruta, archivo)
    edicion["noticias"] = vigentes
    edicion["actualizado"] = ahora.isoformat(timespec="seconds")
    escribir_json(EDICION, edicion)


def copiar_estaticos() -> None:
    SITIO_DATOS.mkdir(parents=True, exist_ok=True)
    for nombre in ("fuentes.json", "partidos.json", "categorias.json", "criterios_calidad.json"):
        shutil.copyfile(CONFIG / nombre, SITIO_DATOS / nombre)
    shutil.copyfile(DATOS / "registro.json", SITIO_DATOS / "registro.json")
