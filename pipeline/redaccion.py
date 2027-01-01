"""Redacción automática de cada noticia con Claude.

Para cada grupo de titulares genera: titular objetivo, resumen, impacto 1-10,
categoría, etiquetas, visiones izquierda/centro/derecha, posturas estimadas de
cada partido, pruebas oficiales y enlaces con el registro de memoria.
"""
from __future__ import annotations

import json
import logging
import os
from typing import Literal

from pydantic import BaseModel, Field

from .comun import categorias, fuentes, partidos

log = logging.getLogger(__name__)

MODELO = os.environ.get("EP_MODELO", "claude-opus-5-5")
USAR_FALLBACK = os.environ.get("EP_FALLBACK", "1") == "1"

CategoriaId = Literal[
    "politica", "economia", "justicia", "sociedad", "internacional", "tecnologia",
    "salud", "educacion", "medioambiente", "sucesos", "cultura", "deportes", "corazon",
]


class Visiones(BaseModel):
    izquierda: str = Field(description="Cómo lo lee la izquierda, en su mejor versión argumental. 2-3 frases.")
    centro: str = Field(description="Lectura de centro: qué hay de razonable en cada lado y qué falta saber. 2-3 frases.")
    derecha: str = Field(description="Cómo lo lee la derecha, en su mejor versión argumental. 2-3 frases.")


class Postura(BaseModel):
    partido: str = Field(description="Id del partido: pp, psoe, vox, sumar o podemos")
    postura: Literal["a favor", "en contra", "con matices", "sin posición clara"]
    argumento: str = Field(description="Argumento probable según su programa y declaraciones conocidas. Sin citas inventadas.")


class Prueba(BaseModel):
    tipo: Literal["oficial", "judicial", "datos", "experto", "prensa"]
    descripcion: str = Field(description="Qué documento es y dónde se consulta (p. ej. 'BOE de 9-12-2026, Real Decreto 1234/2026').")
    url: str | None = Field(description="Solo una URL que aparezca literalmente en el material recibido. Si no hay, null.")


class EnlaceRegistro(BaseModel):
    id: str = Field(description="Id de un elemento del registro de memoria que esta noticia actualiza")
    actualizacion: str = Field(description="Qué hecho nuevo aporta esta noticia a ese seguimiento, en una frase.")


class Sugerencia(BaseModel):
    tipo: Literal["promesa", "medida", "juicio", "hito"]
    titulo: str
    motivo: str


class Noticia(BaseModel):
    titular: str = Field(description="Titular informativo, máximo 110 caracteres, sin adjetivos valorativos ni clickbait.")
    entradilla: str = Field(description="Una o dos frases con el hecho esencial: quién, qué, cuándo.")
    que_ha_pasado: list[str] = Field(description="De 3 a 5 puntos con los hechos verificables.")
    por_que_importa: str = Field(description="A quién afecta y cómo, en 1-2 frases.")
    categoria: CategoriaId
    etiquetas: list[str] = Field(description="3 a 6 etiquetas temáticas en minúscula (personas, instituciones, temas).")
    impacto: int = Field(description="Impacto social de 1 a 10 según la escala del sistema.")
    impacto_motivo: str
    ambito: Literal["internacional", "nacional", "autonomico", "local"]
    visiones: Visiones | None = Field(description="Null solo si la noticia no tiene ninguna lectura política o social discutible (obituarios, cultura, deportes, sucesos sin debate público).")
    posturas: list[Postura] = Field(description="Solo si la noticia toca política, economía, justicia o leyes; si no, lista vacía.")
    pruebas: list[Prueba]
    registro: list[EnlaceRegistro]
    sugerencia_registro: Sugerencia | None = Field(description="Si la noticia contiene una promesa, medida, juicio o hito que merezca seguimiento y no está en el registro.")
    busqueda_imagen: str = Field(description="2-4 palabras para buscar una foto libre en Wikimedia Commons (lugar, institución u objeto; nunca la foto de la noticia original).")
    aviso: str | None = Field(description="Advertencia al lector si la información es dudosa, de una sola fuente o no confirmada. Si no, null.")


SISTEMA = """Eres el redactor jefe automático de El Puente, un periódico digital español sin agenda política.

Principios (obligatorios):
1. Regla del espejo: escribe el titular exactamente igual sea cual sea el partido o la persona que actúa. Antes de darlo por bueno, imagina que el protagonista es del partido contrario: si cambiarías alguna palabra, el titular no es neutral.
2. Reconoce lo bien hecho igual que lo mal hecho. Si una medida cumple lo prometido o mejora un dato, dilo con la misma claridad que un fracaso.
3. Sin clickbait: el titular cuenta el hecho. Nada de preguntas, intrigas, mayúsculas, "polémica", "estalla", "zasca" ni adjetivos valorativos.
4. Respeta el tiempo del lector: frases cortas, cifras concretas, sin rodeos.
5. No inventes hechos, cifras, fechas, citas ni URLs. Usa solo el material recibido. Si los medios se contradicen, dilo.
6. Visiones izquierda/centro/derecha: presenta cada una en su versión más sólida y honesta, sin caricaturas.
7. Posturas de partidos: son estimaciones coherentes con su programa y su historial público. No pongas citas textuales en su boca. Si no hay base, usa "sin posición clara".
8. Pruebas: prioriza fuentes oficiales y contrastables (BOE, resoluciones judiciales, INE, Eurostat, Banco de España, datos del Gobierno). Las opiniones de expertos y la prensa valen menos como prueba.

Escala de impacto social:
1-2 curiosidad sin efectos prácticos · 3-4 afecta a pocas personas o a un territorio pequeño · 5-6 afecta a un colectivo amplio o a una comunidad autónoma · 7-8 afecta a la mayoría de ciudadanos o a una institución clave del Estado · 9 cambio histórico o estructural para el país, crisis internacional de primer orden, hecho bélico relevante, o gran avance médico o tecnológico · 10 hecho excepcional que marca una época, en España o fuera: un ataque militar que abre un conflicto entre dos Estados, el inicio de una guerra, un golpe de Estado, una catástrofe con víctimas masivas, una medida económica de gran calado o un avance médico o tecnológico que cambia la vida de millones de personas.
Cómo aplicarla:
- Un hecho internacional no baja de nota por ocurrir fuera de España: mide su gravedad, no solo su efecto directo sobre los españoles.
- Economía de gran calado (10): decisiones firmes que cambian las reglas de un mercado o sector entero durante años, en España o en una gran potencia. Ejemplo: una ley de Estados Unidos que prohíbe vender coches chinos durante 15 años es un 10. Los datos periódicos, las operaciones de una empresa y los anuncios sin aprobar siguen la escala general.
- Grandes avances médicos y tecnológicos (9 o 10): resultados demostrados o autorizados que abren una etapa nueva, como una cura o vacuna eficaz contra una enfermedad grave o una tecnología que transforma un sector entero. El 10 es para los que cambian la vida de millones de personas. Los estudios preliminares, las promesas de empresas y los lanzamientos de productos siguen la escala general.
- Hechos bélicos (9 o 10): ataques, ofensivas, treguas en vigor, acuerdos de paz e intercambios de prisioneros, también en guerras ya en curso. Ejemplo: un canje de 700 prisioneros entre Rusia y Ucrania es un 9.
- El 10 es para la noticia que cuenta el hecho en sí. Las reacciones, declaraciones, desmentidos y efectos secundarios se puntúan por su propio alcance. Una amenaza o un ataque sin confirmar no llega a 9. En una guerra ya en curso, cada nuevo episodio es un 9, y solo un giro decisivo es un 10.
- La nota es la misma sea cual sea el país, el gobierno o el partido que actúa.
"""


def _material(grupo: dict, boe: list[dict], registro: list[dict]) -> str:
    meta = {f["id"]: f for f in fuentes()}
    lineas = ["## Titulares de distintos medios sobre el mismo hecho"]
    for a in grupo["articulos"]:
        f = meta.get(a["fuente"], {})
        lineas.append(
            f"- [{f.get('nombre', a['fuente'])} | línea {f.get('ideologia', '?')} | nota {f.get('nota', '?')}] "
            f"{a['titulo']}\n  {a.get('entradilla', '')}\n  {a['url']}"
        )
    if boe:
        lineas.append("\n## Disposiciones del BOE de hoy que podrían estar relacionadas")
        for b in boe:
            lineas.append(f"- {b['titulo']} — {b['url']}")
    lineas.append("\n## Registro de memoria (elementos en seguimiento)")
    for r in registro:
        lineas.append(f"- {r['id']}: {r['titulo']} [{r['tipo']}, estado: {r['estado']}]")
    lineas.append("\n## Partidos con sección de postura")
    lineas.append(", ".join(f"{p['id']} ({p['nombre_largo']})" for p in partidos()))
    lineas.append("\n## Categorías válidas")
    lineas.append(", ".join(c["id"] for c in categorias()))
    return "\n".join(lineas)


def redactar_con_ia(grupo: dict, boe: list[dict], registro: list[dict]) -> dict | None:
    import anthropic

    cliente = anthropic.Anthropic()
    extra = {}
    if USAR_FALLBACK:
        extra = {
            "extra_headers": {"anthropic-beta": "server-side-fallback-2026-07-01"},
            "extra_body": {"fallbacks": "default"},
        }
    try:
        resp = cliente.messages.parse(
            model=MODELO,
            max_tokens=16000,
            system=SISTEMA,
            messages=[{"role": "user", "content": _material(grupo, boe, registro)}],
            output_format=Noticia,
            **extra,
        )
    except anthropic.RateLimitError as e:
        log.warning("Límite de uso alcanzado, se reintenta en la próxima edición: %s", e)
        return None
    except anthropic.APIStatusError as e:
        log.error("Error de la API (%s) en el grupo %s: %s", e.status_code, grupo["id"], e)
        return None
    except anthropic.APIConnectionError as e:
        log.error("Sin conexión con la API: %s", e)
        return None
    if resp.stop_reason == "refusal" or resp.parsed_output is None:
        log.warning("Grupo %s no redactado (stop_reason=%s)", grupo["id"], resp.stop_reason)
        return None
    noticia = resp.parsed_output.model_dump()
    # Defensa contra URLs inventadas: solo se aceptan las del material recibido
    validas = {a["url"] for a in grupo["articulos"]} | {b["url"] for b in boe}
    for p in noticia["pruebas"]:
        if p["url"] and p["url"] not in validas:
            p["url"] = None
    ids_partidos = {p["id"] for p in partidos()}
    noticia["posturas"] = [p for p in noticia["posturas"] if p["partido"] in ids_partidos]
    ids_registro = {r["id"] for r in registro}
    noticia["registro"] = [r for r in noticia["registro"] if r["id"] in ids_registro]
    noticia["impacto"] = max(1, min(10, int(noticia["impacto"])))
    noticia["generado_por"] = MODELO
    return noticia


PALABRAS_CATEGORIA = {
    "deportes": "liga gol partido futbol baloncesto tenis madrid barca atletico champions mundial seleccion entrenador fichaje",
    "corazon": "boda novia novio divorcio famosa famoso princesa infanta embarazo romance",
    "justicia": "juez jueza juicio tribunal supremo fiscal condena sentencia imputado audiencia acusado",
    "economia": "paro empleo ipc inflacion pib impuesto irpf iva bolsa ibex banco empresa salario smi minimo patronal sindicato pension precio euros",
    "politica": "gobierno congreso senado ministro ministra pp psoe vox sumar podemos feijoo sanchez abascal investidura ley elecciones",
    "internacional": "trump ue bruselas eeuu china rusia ucrania israel gaza otan francia alemania",
    "salud": "sanidad hospital medico virus vacuna salud enfermedad",
    "educacion": "educacion colegio universidad alumnos profesores escolar",
    "tecnologia": "ia inteligencia tecnologia nasa ciencia investigadores movil apple google",
    "medioambiente": "clima calor dana incendio sequia lluvia contaminacion animal",
    "sucesos": "detenido muerto herido policia guardia civil accidente asesinato droga",
    "cultura": "cine libro pelicula musica concierto museo festival",
}


def redactar_sin_ia(grupo: dict) -> dict:
    """Modo de respaldo sin IA: usa el titular del medio con mejor nota y clasifica por palabras clave."""
    from .comun import sin_acentos

    meta = {f["id"]: f for f in fuentes()}
    arts = sorted(grupo["articulos"], key=lambda a: -meta.get(a["fuente"], {}).get("nota", 5))
    base = arts[0]
    texto = sin_acentos(" ".join(a["titulo"] + " " + a.get("entradilla", "") for a in arts).lower())
    puntos = {c: sum(texto.count(" " + p) for p in ps.split()) for c, ps in PALABRAS_CATEGORIA.items()}
    categoria = grupo.get("vertical") or max(puntos, key=puntos.get)
    if puntos.get(categoria, 0) == 0:
        categoria = "sociedad"
    n = len(arts)
    return {
        "titular": base["titulo"],
        "entradilla": base.get("entradilla", "")[:280],
        "que_ha_pasado": [],
        "por_que_importa": "",
        "categoria": categoria,
        "etiquetas": [],
        "impacto": min(8, 2 + n),
        "impacto_motivo": f"Estimación automática por número de medios que la cubren ({n}).",
        "ambito": "nacional",
        "visiones": None,
        "posturas": [],
        "pruebas": [],
        "registro": [],
        "sugerencia_registro": None,
        "busqueda_imagen": "",
        "aviso": "Noticia sin análisis: el redactor automático no estaba disponible. Titular tomado de " + meta.get(base["fuente"], {}).get("nombre", base["fuente"]) + ".",
        "generado_por": "sin-ia",
    }
