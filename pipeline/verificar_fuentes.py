"""Comprueba qué RSS del directorio funcionan y propone los que se descubran.

    python -m pipeline.verificar_fuentes
"""
from __future__ import annotations

import requests

from .comun import USER_AGENT, fuentes
from .rastreo import descubrir_rss, parsear_feed


def main() -> None:
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    ok = mal = 0
    for f in fuentes():
        estado = "FALLA"
        for url in f.get("rss", []):
            try:
                r = s.get(url, timeout=20)
                n = len(parsear_feed(r.content, f)) if r.ok else 0
                if n:
                    estado = f"ok ({n} titulares)"
                    break
            except Exception:
                pass
        if estado == "FALLA":
            mal += 1
            try:
                propuestas = descubrir_rss(f["url"], s)
            except Exception:
                propuestas = []
            print(f"✗ {f['id']:<16} {estado}. Descubiertos: {propuestas[:3] or 'ninguno'}")
        else:
            ok += 1
            print(f"✓ {f['id']:<16} {estado}")
    print(f"\n{ok} fuentes funcionan, {mal} fallan.")


if __name__ == "__main__":
    main()
