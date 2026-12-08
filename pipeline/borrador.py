"""Circuito de aprobación: cada edición llega como borrador (pull request).

    python -m pipeline.borrador cuerpo <fichero_salida>   # resumen con casillas para el PR
    python -m pipeline.borrador descartar                 # quita las noticias desmarcadas (lee PR_BODY)

El editor desmarca en GitHub las noticias que no quiere publicar; un flujo
automático las elimina del borrador. Al aprobar (Merge) se publica el resto.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

from .comun import DATOS, escribir_json, leer_json
from .publicar import EDICION

MARCA = re.compile(r"^- \[( |x|X)\] .*<!-- id:([\w-]+) -->", re.M)


def _publicadas() -> set[str]:
    """Ids de las noticias que ya están en la web (rama main)."""
    try:
        txt = subprocess.run(
            ["git", "show", "origin/main:site/data/edicion.json"], capture_output=True, text=True, check=True
        ).stdout
        return {n["id"] for n in json.loads(txt)["noticias"]}
    except (subprocess.CalledProcessError, json.JSONDecodeError, KeyError):
        return set()


def cuerpo() -> tuple[str, int]:
    edicion = leer_json(EDICION, {"noticias": []})
    ya = _publicadas()
    nuevas = [n for n in edicion["noticias"] if n["id"] not in ya]
    nuevas.sort(key=lambda n: -n["impacto"])
    lineas = [
        "## Noticias pendientes de aprobar",
        "",
        "**Cómo revisar:** desmarca la casilla de cualquier noticia que no quieras publicar (se quita del borrador en un minuto). "
        "Cuando estés conforme, pulsa **Merge pull request** y la web se actualiza sola. "
        "Si cierras este borrador sin aprobarlo, no se publica nada.",
        "",
    ]
    for n in nuevas:
        fuentes = ", ".join(f["nombre"] for f in n.get("fuentes", []))
        lineas.append(f"- [x] **{n['titular']}** · {n['categoria']} · impacto {n['impacto']}/10 <!-- id:{n['id']} -->")
        lineas.append(f"  > {n.get('entradilla', '')}")
        if n.get("visiones"):
            for lado in ("izquierda", "centro", "derecha"):
                lineas.append(f"  > **{lado.capitalize()}:** {n['visiones'][lado]}")
        if n.get("aviso"):
            lineas.append(f"  > ⚠️ {n['aviso']}")
        lineas.append(f"  > _Fuentes ({len(n.get('fuentes', []))}): {fuentes}_")
        lineas.append("")
    if not nuevas:
        lineas.append("_No hay noticias nuevas en este borrador._")
    sugerencias = leer_json(DATOS / "registro_sugerencias.json", [])
    if sugerencias:
        lineas += ["", "## Propuestas para la Memoria (no se publican solas)", ""]
        lineas += [f"- {s['tipo']}: {s['titulo']} — {s['motivo']}" for s in sugerencias[-10:]]
    return "\n".join(lineas), len(nuevas)


def descartar(cuerpo_pr: str) -> int:
    quitar = {m.group(2) for m in MARCA.finditer(cuerpo_pr) if m.group(1) == " "}
    if not quitar:
        return 0
    edicion = leer_json(EDICION, {"noticias": []})
    antes = len(edicion["noticias"])
    edicion["noticias"] = [n for n in edicion["noticias"] if n["id"] not in quitar]
    escribir_json(EDICION, edicion)
    registro = leer_json(DATOS / "registro.json")
    for e in registro["elementos"]:
        e["cronologia"] = [c for c in e.get("cronologia", []) if c.get("noticia") not in quitar]
    escribir_json(DATOS / "registro.json", registro)
    sug = leer_json(DATOS / "registro_sugerencias.json", [])
    if sug:
        escribir_json(DATOS / "registro_sugerencias.json", [s for s in sug if s.get("noticia") not in quitar])
    from .publicar import copiar_estaticos

    copiar_estaticos()
    return antes - len(edicion["noticias"])


def main() -> None:
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    if orden == "cuerpo":
        texto, n = cuerpo()
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write(texto)
        print(n)
    elif orden == "descartar":
        print(descartar(os.environ.get("PR_BODY", "")))
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
