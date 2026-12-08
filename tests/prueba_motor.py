"""Prueba del motor sin red ni IA: lee RSS de ejemplo, agrupa y redacta en modo sin IA.

    python -m tests.prueba_motor
"""
import json
import sys
from pathlib import Path

from pipeline import agrupar, rastreo, redaccion
from pipeline.comun import fuentes

FIX = Path(__file__).parent / "fixtures"


def main():
    meta = {f["id"]: f for f in fuentes()}
    titulares = []
    for xml in FIX.glob("*.xml"):
        titulares += rastreo.parsear_feed(xml.read_bytes(), meta[xml.stem])
    assert len(titulares) == 6, len(titulares)
    grupos = agrupar.agrupar(titulares)
    for g in grupos:
        print(g["relevancia"], g["cobertura"], g["vertical"], [a["fuente"] for a in g["articulos"]])
    smi = grupos[0]
    assert {a["fuente"] for a in smi["articulos"]} == {"elpais", "abc", "eldiario"}, "El SMI debería agrupar 3 medios"
    assert smi["cobertura"] == {"izquierda": 2, "centro": 0, "derecha": 1}
    futbol = [g for g in grupos if "marca" in {a["fuente"] for a in g["articulos"]}][0]
    assert {a["fuente"] for a in futbol["articulos"]} == {"marca", "elpais"}
    n = redaccion.redactar_sin_ia(smi)
    assert n["categoria"] == "economia", n["categoria"]
    print(json.dumps(n, ensure_ascii=False, indent=1)[:600])
    # El esquema que se pide a la IA es válido
    esquema = redaccion.Noticia.model_json_schema()
    assert "visiones" in esquema["properties"]
    print("\nTodo correcto.")


if __name__ == "__main__":
    sys.exit(main())
