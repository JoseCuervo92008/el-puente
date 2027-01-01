"""Prueba de la búsqueda de fotos sin red: simula las respuestas de Wikimedia Commons.

    python -m tests.prueba_imagenes
"""
import sys
from unittest import mock

import requests

from pipeline import imagenes


def respuesta(datos=None, estado=200, cabeceras=None):
    r = requests.Response()
    r.status_code = estado
    r.headers.update(cabeceras or {})
    r.json = lambda: datos
    return r


def foto(indice=1, licencia="CC BY-SA 4.0", ancho=2000):
    return {"index": indice, "imageinfo": [{
        "url": f"https://upload.wikimedia.org/{indice}.jpg", "width": ancho,
        "extmetadata": {"LicenseShortName": {"value": licencia}, "Artist": {"value": "<b>Ana</b>"}},
    }]}


def buscar(*respuestas):
    """Devuelve la foto elegida, las esperas hechas y los parámetros de cada petición."""
    imagenes._ultima = imagenes._esperado = 0.0
    imagenes._agotado = False
    imagenes._sin_fotos.clear()
    with mock.patch.object(imagenes.requests, "get", side_effect=respuestas) as get, \
            mock.patch.object(imagenes.time, "sleep") as dormir:
        n = imagenes.buscar("Clint Eastwood")
    return n, [c.args[0] for c in dormir.call_args_list], [c.kwargs["params"] for c in get.call_args_list]


def main():
    bien = {"query": {"pages": {"1": foto()}}}

    n, _, _ = buscar(respuesta(bien))
    assert n["autor"] == "Ana" and n["licencia"] == "CC BY-SA 4.0"

    # 429: espera lo que pide Commons y reintenta
    n, esperas, _ = buscar(respuesta(estado=429, cabeceras={"Retry-After": "20"}), respuesta(bien))
    assert n and 20 in esperas, esperas

    # Buscador saturado (HTTP 200 con error): se reintenta y, si sigue igual, se usa la categoría
    saturado = respuesta({"error": {"code": "cirrussearch-too-busy-error", "info": "x"}})
    n, _, params = buscar(saturado, respuesta(bien))
    assert n and [p["generator"] for p in params] == ["search", "search"]
    n, _, params = buscar(saturado, saturado, respuesta(bien))
    assert n and params[2]["gcmtitle"] == "Category:Clint Eastwood"

    # Los datos de las fotos llegan en una segunda respuesta
    n, _, params = buscar(
        respuesta({"continue": {"iicontinue": "b", "continue": "||"}, "query": {"pages": {"1": {"index": 1}}}}),
        respuesta(bien),
    )
    assert n and params[1]["iicontinue"] == "b"

    # Se agotan los reintentos sin romper la edición
    n, _, params = buscar(*[respuesta(estado=429) for _ in range(9)])
    assert n is None and len(params) == 8, len(params)

    # Las fotos sin licencia libre o pequeñas se siguen descartando
    paginas = {"1": foto(1, "Fair use"), "2": foto(2, ancho=300)}
    n, _, params = buscar(respuesta({"query": {"pages": paginas}}), respuesta({}))
    assert n is None and len(params) == 2

    # Las noticias anteriores sin foto se completan, primero las más recientes
    noticias = [
        {"fecha": "2026-12-24", "busqueda_imagen": "a", "imagen": None},
        {"fecha": "2026-12-25", "busqueda_imagen": "b", "imagen": None},
        {"fecha": "2026-12-25", "busqueda_imagen": "c", "imagen": {"url": "x"}},
    ]
    imagenes._esperado = 0.0
    imagenes._sin_fotos.clear()
    fallos = iter([None, {"url": "b"}])  # falla en la primera ronda y acierta en la segunda
    with mock.patch.object(imagenes, "buscar", side_effect=lambda q: next(fallos)) as b, \
            mock.patch.object(imagenes.time, "sleep"):
        assert imagenes.completar(noticias, maximo=1) == 1
        assert [c.args[0] for c in b.call_args_list] == ["b", "b"]
        # Con los reintentos agotados no se hacen más peticiones
        imagenes._agotado = True
        assert imagenes.completar(noticias) == 0 and b.call_count == 2
    with mock.patch.object(imagenes.requests, "get") as get:
        assert imagenes.buscar("a") is None and not get.called
    imagenes._agotado = False

    print("Todo correcto.")


if __name__ == "__main__":
    sys.exit(main())
