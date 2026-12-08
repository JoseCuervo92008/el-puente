"""Genera la edición de muestra (8-12-2026), redactada a mano a partir de fuentes reales."""
import json
from pathlib import Path

EFE = "https://www.infobae.com/espana/agencias/2026/12/08/temas-del-dia-de-efe-espana-del-martes-8-de-diciembre-de-2026-1330-horas/"
PE_NEG = "https://www.politicaelectoral.com/es/espana/eventos/negociacion-pp-vox-gobierno-feijoo-2026"
PE_RES = "https://www.politicaelectoral.com/es/espana/eventos/elecciones-generales-29n-2026"

def f(fuente, nombre, ideologia, titulo, url):
    mir = {"izquierda": "izquierda", "centro-izquierda": "izquierda", "centro-derecha": "derecha", "derecha": "derecha"}.get(ideologia, "centro")
    return {"fuente": fuente, "nombre": nombre, "ideologia": ideologia, "mirada": mir, "titulo": titulo, "url": url}

def efe(titulo):
    return f("efe", "Agencia EFE (vía Infobae)", "sin-linea", titulo, EFE)

def cob(fs):
    c = {"izquierda": 0, "centro": 0, "derecha": 0}
    for x in fs: c[x["mirada"]] += 1
    return c

def P(partido, postura, argumento):
    return {"partido": partido, "postura": postura, "argumento": argumento}

N = []
def noticia(id, hora, **k):
    k.setdefault("visiones", None); k.setdefault("posturas", []); k.setdefault("pruebas", []); k.setdefault("registro", []); k.setdefault("aviso", None); k.setdefault("etiquetas", [])
    k["id"] = id; k["fecha"] = f"2026-12-08T{hora}:00+00:00"; k["cobertura"] = cob(k["fuentes"]); k["imagen"] = None; k["generado_por"] = "manual"
    N.append(k)

noticia("pp-vox-melilla", "10:15",
  titular="PP y Vox pactan ir juntos a la Justicia si la Junta Electoral no anula el resultado de Melilla",
  entradilla="Es el primer acuerdo de los dos partidos tras el 29-N. Mientras, negocian el programa de un Gobierno que sumaría 184 escaños, 186 con UPN.",
  que_ha_pasado=[
    "El 7 de diciembre PP y Vox acordaron impugnar ante la Junta Electoral Central el resultado de Melilla y promover una comisión de investigación sobre el censo.",
    "Este martes anunciaron que, si la Junta no anula el resultado, recurrirán de forma coordinada a los tribunales.",
    "Feijóo y Abascal se reunieron el 2 de diciembre y encargaron a equipos reducidos negociar el programa de gobierno. Vox insiste: «Primero el programa, después el Gobierno».",
    "Las Cortes se constituyen el 23 de diciembre. La investidura de Feijóo se espera entre el 4 y el 11 de enero, sin fecha oficial."],
  por_que_importa="Define quién gobernará España los próximos cuatro años y con qué programa. Impugnar un resultado electoral es un paso poco habitual que pone a prueba a la administración electoral.",
  categoria="politica", etiquetas=["pp", "vox", "feijóo", "abascal", "melilla", "junta electoral central", "investidura"],
  impacto=9, impacto_motivo="Formación del Gobierno de España y cuestionamiento de un resultado electoral.", ambito="nacional",
  visiones={
    "izquierda": "Ve en la impugnación de Melilla un intento de sembrar dudas sobre el sistema electoral y teme que el precio del pacto con Vox sea un programa de recortes de derechos. Pide que el PP aclare qué cederá.",
    "centro": "Pedir la revisión de un resultado es legal y la Junta Electoral Central está para eso; lo relevante será si aportan pruebas concretas. Lo que importa al ciudadano es el programa pactado y su coste, que aún no se conoce.",
    "derecha": "Defiende que revisar posibles irregularidades refuerza la limpieza electoral, más aún en una plaza con antecedentes de fraude en el voto por correo. Celebra que PP y Vox negocien primero el programa para dar estabilidad."},
  posturas=[
    P("pp", "a favor", "Defiende la impugnación como garantía de limpieza electoral y prioriza cerrar un programa que permita investir a Feijóo en enero."),
    P("vox", "a favor", "Respalda la impugnación y condiciona su apoyo a pactar antes el programa de gobierno."),
    P("psoe", "en contra", "Probablemente la considere una maniobra para deslegitimar el resultado y criticará la dependencia del PP respecto de Vox."),
    P("sumar", "en contra", "Previsiblemente denuncie el acuerdo como el inicio de un gobierno con Vox y alerte sobre retrocesos sociales."),
    P("podemos", "en contra", "Previsiblemente lo presente como prueba de un gobierno de la extrema derecha y pida movilización social.")],
  pruebas=[{"tipo": "oficial", "descripcion": "Resultados oficiales por circunscripción (Ministerio del Interior).", "url": "https://infoelectoral.interior.gob.es"},
           {"tipo": "prensa", "descripcion": "Seguimiento de la negociación PP-Vox y calendario de investidura.", "url": PE_NEG}],
  registro=[{"id": "hito-elecciones-29n-2026", "actualizacion": "PP y Vox impugnarán el resultado de Melilla y, si no prospera, irán juntos a los tribunales."}],
  fuentes=[efe("PP y Vox irán de forma \"coordinada\" a la Justicia si la JEC no anula resultados en Melilla"),
           f("politicaelectoral", "Política Electoral", "sin-linea", "Negociación PP-Vox tras el 29-N: Gobierno e investidura de Feijóo", PE_NEG),
           f("estrelladigital", "Estrella Digital", "centro", "Día de la Constitución 2026: Feijóo llega como próximo presidente y Vox vuelve al Congreso tras el 29-N", "https://www.estrelladigital.es/espana/dia-constitucion-2026-congreso-horario-sanchez-funciones-feijoo-vox-socios/20261206054500454692.html")],
  aviso="Hechos confirmados por fuentes centristas y de agencia; esta edición de muestra aún no incluye medios de izquierda ni de derecha sobre este tema.")

noticia("resultado-cera", "09:30",
  titular="El voto exterior deja el resultado del 29-N en 132 escaños del PP, 117 del PSOE y 52 de Vox",
  entradilla="El escrutinio general pasó un escaño de A Coruña del BNG al PSOE. La participación provisional fue del 79,52 %.",
  que_ha_pasado=[
    "PP: 132 escaños (32,5 %). PSOE: 117 (28,9 %). Vox: 52 (16,1 %), su mejor resultado.",
    "ERC 11, Sumar/Frente Amplio 10, EH Bildu 7, Junts 5, Adelante Andalucía 4, PNV 3, Compromís 3, BNG 2, Coalición Canaria 2, UPN 2.",
    "Se Acabó La Fiesta superó los 460.000 votos sin obtener escaño.",
    "Pedro Sánchez dimitió como secretario general del PSOE el 30 de noviembre y sigue como presidente en funciones."],
  por_que_importa="Con estos números, PP y Vox tienen mayoría absoluta (176) sin necesitar a ningún otro partido.",
  categoria="politica", etiquetas=["elecciones generales", "29-n", "escrutinio", "congreso"],
  impacto=8, impacto_motivo="Fija la composición definitiva del Congreso para toda la legislatura.", ambito="nacional",
  visiones={
    "izquierda": "Subraya que el PSOE resiste por encima de los 115 escaños pese al desgaste y que la suma de izquierdas cae por la división de su espacio político.",
    "centro": "El reparto deja una mayoría clara y evita bloqueos; la duda es cuánto pesará Vox en un Gobierno que dependerá de sus 52 diputados.",
    "derecha": "Lee el resultado como un mandato claro de cambio tras siete años de Sánchez y una mayoría que no depende de partidos independentistas."},
  posturas=[
    P("pp", "a favor", "Reivindica la victoria y un mandato para gobernar con estabilidad."),
    P("vox", "a favor", "Destaca su mejor resultado histórico como aval para influir en el programa."),
    P("psoe", "con matices", "Acepta el resultado y se prepara para liderar la oposición tras la salida de Sánchez de la secretaría general."),
    P("sumar", "con matices", "Reconoce la derrota del bloque progresista y probablemente abra un debate sobre la unidad de la izquierda."),
    P("podemos", "sin posición clara", "No hay datos publicados sobre su resultado en las fuentes consultadas.")],
  pruebas=[{"tipo": "oficial", "descripcion": "Escrutinio oficial del Ministerio del Interior.", "url": "https://infoelectoral.interior.gob.es"},
           {"tipo": "prensa", "descripcion": "Tabla de resultados por partido.", "url": PE_RES}],
  registro=[{"id": "hito-elecciones-29n-2026", "actualizacion": "Resultado tras el voto exterior: PP 132, PSOE 117, Vox 52."}],
  fuentes=[f("democrata", "Demócrata", "centro", "El nuevo resultado del 29N tras el voto CERA: 132 escaños del PP, 117 del PSOE y 52 de Vox", "https://www.democrata.es/elecciones-generales-espana/nuevo-resultado-elecciones-29n-voto-cera/"),
           f("politicaelectoral", "Política Electoral", "sin-linea", "Resultados de las elecciones generales del 29-N de 2026", PE_RES),
           f("mapaelectoral", "Mapa Electoral", "sin-linea", "Resultados elecciones generales 2026 (29N): votos y escaños", "https://mapaelectoral.es/elecciones/resultados-elecciones-generales-2026/")])

noticia("traspaso-sanchez", "08:00",
  titular="Sánchez se despide del Congreso y promete un traspaso de poderes ordenado a Feijóo",
  entradilla="El presidente en funciones coincidió con el líder del PP en el acto del Día de la Constitución, el primero tras las elecciones.",
  que_ha_pasado=[
    "En el acto del 6 de diciembre en el Congreso, Sánchez saludó a Feijóo: «Nos vemos uno de estos días».",
    "Sánchez anticipó un traspaso de poderes «ejemplar» y defendió con orgullo su legado.",
    "Vox volvió al acto institucional tras las elecciones."],
  por_que_importa="Un relevo ordenado en el Gobierno es una garantía para el funcionamiento de las instituciones.",
  categoria="politica", etiquetas=["sánchez", "feijóo", "día de la constitución", "traspaso de poderes"],
  impacto=6, impacto_motivo="Relevo en la presidencia del Gobierno.", ambito="nacional",
  visiones={
    "izquierda": "Destaca la normalidad democrática con la que Sánchez asume la derrota y reivindica los logros sociales de sus gobiernos.",
    "centro": "Un traspaso cortés y ordenado es lo esperable en una democracia madura; conviene que el balance del mandato se haga con datos y no con eslóganes de uno u otro lado.",
    "derecha": "Valora el gesto, pero recuerda que el legado incluye la amnistía y los casos de corrupción que han afectado a su entorno y a su partido."},
  posturas=[
    P("psoe", "a favor", "Defiende el legado del Gobierno y un relevo institucional ejemplar."),
    P("pp", "a favor", "Agradece la colaboración institucional y anuncia una auditoría de la gestión en los primeros 100 días."),
    P("vox", "con matices", "Previsiblemente reste valor al gesto y exija responsabilidades por la gestión saliente."),
    P("sumar", "con matices", "Reivindica las medidas sociales del Gobierno de coalición."),
    P("podemos", "sin posición clara", "Sin base suficiente para estimar su postura.")],
  registro=[{"id": "promesa-pp-auditoria-100-dias", "actualizacion": "Arranca el traspaso de poderes; el plazo de la auditoría contará desde la toma de posesión."}],
  fuentes=[f("moncloacom", "Moncloa.com", "centro", "Sánchez se despide del Congreso y anticipa un traspaso de poderes «ejemplar» a Feijóo: las claves del relevo", "https://www.moncloa.com/2026/12/06/traspaso-poderes-sanchez-feijoo-3482055"),
           f("eldiario", "elDiario.es", "izquierda", "Sánchez saluda a Feijóo en el Congreso: \"Nos vemos uno de estos días\"", "https://www.eldiario.es/politica/sanchez-defiende-orgullo-legado-feijoo-encontrar-pais-mejor_1_13720025.html"),
           f("elfolio", "El Folio", "centro", "Constitución: Sánchez y Feijóo se reencuentran tras el 29N", "https://elfolio.es/sanchez-y-feijoo-en-el-dia-de-la-constitucion-2026/")])

noticia("sordo-vox-boe", "10:51",
  titular="Unai Sordo (CCOO) duda de que un Gobierno con Vox lleve al BOE sus propuestas de campaña",
  entradilla="El secretario general de CCOO se refirió desde Bilbao a «las marcianadas que dijo en campaña» Vox.",
  que_ha_pasado=["Sordo cree que las propuestas más polémicas de Vox no llegarán al Boletín Oficial del Estado si entra en el Gobierno.", "Los sindicatos se preparan para negociar con un nuevo Ejecutivo de PP y Vox."],
  por_que_importa="La relación entre el futuro Gobierno y los sindicatos condicionará la reforma laboral, el salario mínimo y las pensiones.",
  categoria="economia", etiquetas=["ccoo", "unai sordo", "vox", "sindicatos"], impacto=4, impacto_motivo="Declaración de un actor social relevante, sin efectos inmediatos.", ambito="nacional",
  visiones={"izquierda": "Los sindicatos serán un contrapeso frente a posibles recortes laborales de un Gobierno con Vox.", "centro": "Hasta conocer el programa pactado, cualquier pronóstico es especulativo; lo útil será comparar después lo prometido con lo publicado en el BOE.", "derecha": "Recuerda que el Gobierno lo eligen las urnas y no los sindicatos, a los que acusa de haber sido complacientes con el Gobierno saliente."},
  fuentes=[efe("Sordo duda de que un gobierno con Vox lleve al BOE \"las marcianadas que dijo en campaña\"")],
  aviso="Una sola fuente (agencia).")

noticia("dgt-puente", "13:22",
  titular="La DGT prevé 7,5 millones de viajes de largo recorrido en el puente de diciembre, un 6 % más que en 2025",
  entradilla="La operación especial termina a las 00:00 de este martes y ya hay retenciones en la vuelta.",
  que_ha_pasado=["La operación especial abarca el puente de la Constitución y la Inmaculada.", "Ya hay complicaciones en las carreteras en el regreso."],
  por_que_importa="Afecta a millones de conductores en el regreso del puente.",
  categoria="sociedad", etiquetas=["dgt", "tráfico", "puente de diciembre"], impacto=3, impacto_motivo="Efecto puntual en la movilidad.", ambito="nacional",
  pruebas=[{"tipo": "oficial", "descripcion": "Estado del tráfico en tiempo real (DGT).", "url": "https://infocar.dgt.es"}],
  fuentes=[efe("DGT: el puente termina a las 00:00 de este martes con 7,5 millones de desplazamientos previstos")])

noticia("maternidad-50", "13:31",
  titular="Los nacimientos de madres de 50 años o más llegaron en 2025 a 311, el máximo en cinco décadas",
  entradilla="El dato refleja el retraso de la maternidad y el peso de la reproducción asistida.",
  que_ha_pasado=["En 2025 nacieron 311 bebés de madres de 50 años o más.", "Es la cifra más alta en cinco décadas."],
  por_que_importa="El retraso de la maternidad está ligado a la baja natalidad, que condiciona las pensiones y el mercado laboral.",
  categoria="sociedad", etiquetas=["natalidad", "maternidad", "ine", "demografía"], impacto=4, impacto_motivo="Indicador de una tendencia demográfica de fondo.", ambito="nacional",
  visiones={"izquierda": "La maternidad tardía es, sobre todo, consecuencia de la precariedad laboral y del precio de la vivienda.", "centro": "Hay causas económicas y también cambios de preferencias; los datos piden políticas de conciliación que funcionen sea cual sea el Gobierno.", "derecha": "Refleja una crisis de natalidad que requiere apoyo decidido a las familias y bajadas de impuestos."},
  pruebas=[{"tipo": "datos", "descripcion": "Estadística de nacimientos (Movimiento Natural de la Población), INE.", "url": "https://www.ine.es"}],
  fuentes=[efe("La maternidad a los 50 años alcanzó en 2025 su máximo en cinco décadas, con 311 nacimientos")])

noticia("pacto-educativo", "09:00",
  titular="El Consejo Escolar del Estado pide un Pacto Educativo con al menos el 5 % de inversión",
  entradilla="El órgano consultivo, en el que está representada toda la comunidad educativa, pide al nuevo Gobierno un acuerdo estable.",
  que_ha_pasado=["El Consejo Escolar del Estado reclama un Pacto Educativo.", "Propone que la inversión en educación sea de al menos el 5 %."],
  por_que_importa="España ha cambiado de ley educativa con casi cada cambio de Gobierno; un pacto daría estabilidad a alumnos y docentes.",
  categoria="educacion", etiquetas=["educación", "pacto educativo", "consejo escolar del estado", "inversión"], impacto=5, impacto_motivo="Afecta a todo el sistema educativo si prospera.", ambito="nacional",
  visiones={"izquierda": "El 5 % es un mínimo para reforzar la escuela pública, reducir ratios y mejorar los salarios docentes.", "centro": "El valor de un pacto está en que sobreviva a los cambios de Gobierno; sin acuerdo entre PP y PSOE no habrá estabilidad.", "derecha": "Apoya un pacto que garantice la libertad de elección de centro, la enseñanza concertada y la evaluación con exámenes comunes."},
  posturas=[
    P("pp", "con matices", "Favorable a un pacto educativo que proteja la concertada; su programa propone conciertos de al menos 6 años y 0-3 gratuito con financiación estatal del 50 %."),
    P("psoe", "a favor", "Defiende elevar la inversión educativa y mantener los principios de la LOMLOE."),
    P("vox", "con matices", "Previsiblemente condicione cualquier pacto a recuperar competencias educativas para el Estado."),
    P("sumar", "a favor", "Pide blindar la inversión en la escuela pública."),
    P("podemos", "a favor", "Reclama más inversión pública y menos fondos para la concertada.")],
  pruebas=[{"tipo": "oficial", "descripcion": "Informes del Consejo Escolar del Estado (Ministerio de Educación).", "url": None}],
  fuentes=[efe("El Consejo Escolar del Estado pide un Pacto Educativo con al menos un 5 % de inversión")],
  aviso="Una sola fuente (agencia). Falta precisar si el 5 % se refiere al PIB.")

noticia("ue-aves-jaulas", "13:19",
  titular="La UE prepara el fin de las jaulas para aves de granja, con más bienestar animal y más costes",
  entradilla="El cambio afectará a productores de huevos y aves de toda Europa, también en España.",
  que_ha_pasado=["La Unión Europea avanza hacia la eliminación de las jaulas en la cría de aves.", "El sector advierte del aumento de costes de producción."],
  por_que_importa="Puede encarecer los huevos y la carne de ave y obliga a reconvertir granjas.",
  categoria="medioambiente", etiquetas=["unión europea", "bienestar animal", "ganadería", "precios"], impacto=5, impacto_motivo="Afecta a un sector entero y al precio de alimentos básicos.", ambito="internacional",
  visiones={"izquierda": "Es un avance ético necesario; pide ayudas para que el coste no recaiga en pequeños productores ni consumidores.", "centro": "El objetivo es razonable; la clave es un calendario realista y ayudas para que las granjas europeas no pierdan frente a importaciones con normas más laxas.", "derecha": "Alerta de más burocracia y costes para el campo y exige que los productos importados cumplan las mismas reglas."},
  fuentes=[efe("La UE se abre a una nueva era de bienestar en aves, marcada por el fin de las jaulas y más costes")])

noticia("exoplanetas-girona", "10:06",
  titular="Un observatorio de Albanyà (Girona) colabora con la NASA en el hallazgo de 22 exoplanetas",
  entradilla="Una instalación española participa en la confirmación de planetas fuera del sistema solar.",
  que_ha_pasado=["El observatorio de Albanyà ha colaborado con la NASA.", "La colaboración ha contribuido al descubrimiento de 22 exoplanetas."],
  por_que_importa="Muestra la capacidad de la ciencia española para participar en grandes proyectos internacionales.",
  categoria="tecnologia", etiquetas=["astronomía", "nasa", "exoplanetas", "girona"], impacto=3, impacto_motivo="Logro científico sin efectos directos en la vida diaria.", ambito="autonomico",
  fuentes=[efe("Un observatorio de Girona colabora con la NASA en el descubrimiento de 22 exoplanetas")])

noticia("huelva-armas", "10:21",
  titular="Intervenidas en Huelva 18 armas de guerra y 118 granadas destinadas a robar droga a otros narcos",
  entradilla="El arsenal estaba pensado para cometer «vuelcos», asaltos a otras bandas para quedarse con su mercancía.",
  que_ha_pasado=["La operación se ha saldado con 18 armas de guerra y 118 granadas intervenidas.", "El narcotráfico en la costa onubense usa cada vez más armamento militar."],
  por_que_importa="El aumento de armas de guerra en el narcotráfico eleva el riesgo para agentes y vecinos.",
  categoria="sucesos", etiquetas=["narcotráfico", "huelva", "armas"], impacto=5, impacto_motivo="Riesgo creciente para la seguridad en una zona amplia.", ambito="autonomico",
  visiones={"izquierda": "Pide atacar el blanqueo de capitales y dar alternativas económicas a las zonas castigadas por el narco.", "centro": "La respuesta necesita más medios para Guardia Civil y Policía y coordinación con Marruecos y Portugal, gobierne quien gobierne.", "derecha": "Exige declarar zona de especial singularidad y más medios y reconocimiento para los agentes."},
  fuentes=[efe("Huelva: intervenidas 18 armas de guerra y 118 granadas para cometer \"vuelcos\"")])

noticia("palma-fiestas", "10:33",
  titular="Desarticulado en Palma un grupo que organizaba fiestas en las que ofrecía droga a menores",
  entradilla="La investigación sigue abierta.",
  que_ha_pasado=["Las fiestas estaban dirigidas a menores de edad.", "En ellas se ofrecían sustancias estupefacientes."],
  por_que_importa="Pone el foco en la protección de menores en el ocio nocturno.",
  categoria="sucesos", etiquetas=["palma", "menores", "drogas"], impacto=4, impacto_motivo="Caso grave pero localizado.", ambito="local",
  fuentes=[efe("Palma: desarticulado un grupo que organizaba fiestas donde ofrecían droga a menores")])

noticia("mino-cambados", "10:35",
  titular="Sito Miñanco comparece en los juzgados de Cambados",
  entradilla="El histórico narcotraficante gallego ha llegado este martes a los juzgados de Cambados (Pontevedra).",
  que_ha_pasado=["Sito Miñanco ya se encuentra en las dependencias judiciales de Cambados."],
  por_que_importa="Es una de las figuras más conocidas del narcotráfico gallego.",
  categoria="justicia", etiquetas=["sito miñanco", "narcotráfico", "galicia"], impacto=3, impacto_motivo="Interés informativo alto, efecto social limitado.", ambito="autonomico",
  fuentes=[efe("Sito Miñanco ya se encuentra en los juzgados de Cambados (Pontevedra)")],
  aviso="Una sola fuente; el motivo de la comparecencia no se ha detallado.")

noticia("renta-consejos", "09:17",
  titular="Diez gestiones para pagar menos en la Renta de 2026 que hay que hacer antes del 31 de diciembre",
  entradilla="Aportaciones a planes de pensiones, donativos o deducciones por vivienda deben hacerse dentro del año fiscal.",
  que_ha_pasado=["Algunas deducciones del IRPF solo se aplican si el gasto se hace antes de fin de año."],
  por_que_importa="Afecta a todos los contribuyentes que presentarán la declaración en primavera de 2027.",
  categoria="economia", etiquetas=["irpf", "renta 2026", "hacienda", "ahorro"], impacto=3, impacto_motivo="Útil para el bolsillo, sin cambios normativos.", ambito="nacional",
  pruebas=[{"tipo": "oficial", "descripcion": "Manual práctico de la Renta (Agencia Tributaria).", "url": "https://sede.agenciatributaria.gob.es"}],
  fuentes=[efe("Diez consejos para ahorrar en la factura de la renta de 2026 antes de que termine el año")])

noticia("coixet", "09:35",
  titular="Isabel Coixet: «Hay inquietud en el cine por lo que viene, pero hay que esperar a ver»",
  entradilla="La directora habla de la incertidumbre del sector cultural ante el cambio de Gobierno.",
  que_ha_pasado=["Entrevista con la agencia EFE en Barcelona."],
  por_que_importa="Las ayudas públicas al cine dependen en buena parte de la política del Gobierno.",
  categoria="cultura", etiquetas=["cine", "isabel coixet"], impacto=2, impacto_motivo="Opinión de una creadora relevante.", ambito="nacional",
  fuentes=[efe("Isabel Coixet: \"Hay inquietud en el cine por lo que viene, pero hay que esperar a ver\"")])

out = Path(__file__).resolve().parent.parent / "site" / "data" / "edicion.json"
json.dump({"actualizado": "2026-12-08T17:30:00+00:00", "demo": True, "noticias": N}, out.open("w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(N), "noticias ->", out)
