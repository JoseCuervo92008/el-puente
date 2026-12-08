"""Agrupa titulares de distintos medios que hablan del mismo hecho."""
from __future__ import annotations

import hashlib

from .comun import MIRADA, fuentes, tokens


def _similitud(a: dict, b: dict) -> float:
    ta, tb = a["_tt"], b["_tt"]
    if not ta or not tb:
        return 0.0
    comunes = len(ta & tb)
    solape = comunes / min(len(ta), len(tb))
    if comunes >= 3 and solape >= 0.45:
        return solape
    # Titulares distintos pero entradillas parecidas
    xa, xb = a["_tx"], b["_tx"]
    union = len(xa | xb) or 1
    jac = len(xa & xb) / union
    return jac if jac >= 0.28 and comunes >= 2 else 0.0


def agrupar(titulares: list[dict]) -> list[dict]:
    meta = {f["id"]: f for f in fuentes()}
    for t in titulares:
        t["_tt"] = tokens(t["titulo"])
        t["_tx"] = tokens(t["titulo"] + " " + " ".join(t.get("entradilla", "").split()[:30]))
    # Los medios con mejor nota abren grupo primero
    titulares = sorted(titulares, key=lambda t: -meta.get(t["fuente"], {}).get("nota", 5))
    grupos: list[list[dict]] = []
    for t in titulares:
        mejor, mejor_sim = None, 0.0
        for g in grupos:
            sim = max(_similitud(t, otro) for otro in g[:6])
            if sim > mejor_sim:
                mejor, mejor_sim = g, sim
        if mejor is not None:
            mejor.append(t)
        else:
            grupos.append([t])

    resultado = []
    for g in grupos:
        # Un artículo por medio (el primero) para no inflar la cobertura
        por_medio: dict[str, dict] = {}
        for t in g:
            por_medio.setdefault(t["fuente"], t)
        articulos = list(por_medio.values())
        cobertura = {"izquierda": 0, "centro": 0, "derecha": 0}
        tipos: set[str] = set()
        notas = []
        for a in articulos:
            f = meta.get(a["fuente"], {})
            cobertura[MIRADA.get(f.get("ideologia", "sin-linea"), "centro")] += 1
            tipos.update(f.get("tipo", []))
            notas.append(f.get("nota", 5))
        n = len(articulos)
        diversidad = sum(1 for v in cobertura.values() if v)
        relevancia = n + 1.5 * (diversidad - 1) + 0.2 * (sum(notas) / n)
        clave = "|".join(sorted(a["url"] for a in articulos))
        resultado.append(
            {
                "id": hashlib.sha1(clave.encode()).hexdigest()[:10],
                "articulos": [{k: v for k, v in a.items() if not k.startswith("_")} for a in articulos],
                "cobertura": cobertura,
                "vertical": "deportes" if "deportes" in tipos and n == sum(1 for a in articulos if "deportes" in meta.get(a["fuente"], {}).get("tipo", [])) else (
                    "corazon" if "corazon" in tipos and all("corazon" in meta.get(a["fuente"], {}).get("tipo", []) for a in articulos) else None
                ),
                "relevancia": round(relevancia, 2),
            }
        )
    resultado.sort(key=lambda g: -g["relevancia"])
    return resultado


def seleccionar(grupos: list[dict], maximo: int = 30, cupo_vertical: int = 3) -> list[dict]:
    """Elige los grupos a redactar: los más relevantes más un cupo de deportes y corazón."""
    generales = [g for g in grupos if g["vertical"] is None]
    elegidos = generales[: maximo - 2 * cupo_vertical]
    for v in ("deportes", "corazon"):
        elegidos += [g for g in grupos if g["vertical"] == v][:cupo_vertical]
    return elegidos
