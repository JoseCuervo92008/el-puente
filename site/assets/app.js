/* El Puente — lógica de la web (sin dependencias ni rastreadores). */
"use strict";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const cargar = (f) => fetch(`data/${f}`, { cache: "no-cache" }).then((r) => r.json());

/* ---------- Preferencias: cookie propia + localStorage, sin registro ---------- */
const CLAVE = "ep_prefs";
const PREFS_DEFECTO = { mirada: "centro", cats: {}, tiempo: "10", ciegos: false };

function leerPrefs() {
  let p = null;
  try {
    const m = document.cookie.match(/(?:^|; )ep_prefs=([^;]*)/);
    if (m) p = JSON.parse(decodeURIComponent(m[1]));
  } catch {}
  if (!p) { try { p = JSON.parse(localStorage.getItem(CLAVE)); } catch {} }
  return { ...PREFS_DEFECTO, ...(p || {}) };
}
function guardarPrefs(p) {
  const v = encodeURIComponent(JSON.stringify(p));
  try { document.cookie = `${CLAVE}=${v}; max-age=${60 * 60 * 24 * 365}; path=/; SameSite=Lax${location.protocol === "https:" ? "; Secure" : ""}`; } catch {}
  try { localStorage.setItem(CLAVE, JSON.stringify(p)); } catch {}
}

const NOMBRE_MIRADA = { izquierda: "Izquierda", centro: "Centro", derecha: "Derecha", todas: "Las tres" };
const AYUDA_MIRADA = {
  izquierda: "Verás primero cómo lo lee la izquierda. Las otras dos visiones siguen a un clic.",
  centro: "Verás primero la lectura de centro. Las visiones de izquierda y derecha siguen a un clic.",
  derecha: "Verás primero cómo lo lee la derecha. Las otras dos visiones siguen a un clic.",
  todas: "Verás las tres visiones a la vez, sin priorizar ninguna.",
};
const NUM_POR_TIEMPO = { 3: 5, 10: 12, todo: 999 };

function fechaLarga(d = new Date()) {
  return d.toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
}
function haceCuanto(iso) {
  if (!iso) return "";
  const min = Math.round((Date.now() - new Date(iso)) / 60000);
  if (min < 1) return "ahora mismo";
  if (min < 60) return `hace ${min} min`;
  const h = Math.round(min / 60);
  if (h < 24) return `hace ${h} h`;
  return new Date(iso).toLocaleDateString("es-ES", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

function fechaPublicacion(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d)) return "";
  const txt = d.toLocaleString("es-ES", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "Europe/Madrid" });
  return `<time class="publicada" datetime="${esc(iso)}" title="Publicada ${haceCuanto(iso)}">${esc(txt)}</time>`;
}

/* ---------- Portada ---------- */
async function iniciarPortada() {
  const [edicion, categorias, partidos] = await Promise.all([cargar("edicion.json"), cargar("categorias.json"), cargar("partidos.json")]);
  const cats = Object.fromEntries(categorias.categorias.map((c) => [c.id, c]));
  const parts = Object.fromEntries(partidos.partidos.map((p) => [p.id, p]));
  let prefs = leerPrefs();

  // Recuadro 1: mirada
  $$("#mirada button").forEach((b) => b.addEventListener("click", () => { prefs.mirada = b.dataset.v; aplicar(); }));
  $("#ciegos").addEventListener("change", (e) => { prefs.ciegos = e.target.checked; aplicar(); });
  // Recuadro 2: prioridades
  $("#categorias").innerHTML = categorias.categorias.map((c) =>
    `<button class="chip" data-c="${c.id}" title="Clic: prioridad · otro clic: ocultar · otro: normal">${c.icono} ${esc(c.nombre)}</button>`).join("");
  $$("#categorias .chip").forEach((b) => b.addEventListener("click", () => {
    const orden = ["normal", "prioridad", "oculto"];
    const act = prefs.cats[b.dataset.c] || "normal";
    prefs.cats[b.dataset.c] = orden[(orden.indexOf(act) + 1) % 3];
    aplicar();
  }));
  $$("#tiempo button").forEach((b) => b.addEventListener("click", () => { prefs.tiempo = b.dataset.t; aplicar(); }));
  $("#restablecer").addEventListener("click", () => { prefs = { ...PREFS_DEFECTO, cats: {} }; aplicar(); });

  $("#actualizado").textContent = edicion.actualizado ? `Actualizado ${haceCuanto(edicion.actualizado)}` : "";
  if (edicion.demo) $("#demo").hidden = false;

  function puntuar(n) {
    const estado = prefs.cats[n.categoria] || "normal";
    if (estado === "oculto") return -1;
    const base = cats[n.categoria]?.peso_base ?? 0.8;
    const total = Object.values(n.cobertura).reduce((a, b) => a + b, 0) || 1;
    const lado = prefs.mirada === "todas" ? 0 : (n.cobertura[prefs.mirada] || 0) / total;
    const horas = (Date.now() - new Date(n.fecha)) / 36e5;
    const frescura = Math.max(0.5, 1 - horas / 96);
    return n.impacto * base * (estado === "prioridad" ? 1.8 : 1) * (1 + 0.15 * lado) * frescura + Math.min(total, 8) * 0.1;
  }
  // Punto ciego: lo cuenta un lado del espectro y el otro apenas lo menciona
  const ladoCiego = (n) => {
    const { izquierda: i = 0, derecha: d = 0 } = n.cobertura;
    if (i === 0 && d >= 2) return "izquierda";
    if (d === 0 && i >= 2) return "derecha";
    return null;
  };
  const esCiego = (n) => {
    const lado = ladoCiego(n);
    if (!lado) return false;
    return prefs.mirada === "centro" || prefs.mirada === "todas" || prefs.mirada === lado;
  };
  const textoCiego = (n) => {
    const lado = ladoCiego(n);
    return prefs.mirada === lado ? "Punto ciego: tus medios apenas lo cuentan" : `Punto ciego de la ${lado}: sus medios apenas lo cuentan`;
  };

  function aplicar() {
    guardarPrefs(prefs);
    $$("#mirada button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.v === prefs.mirada));
    $("#ayuda-mirada").textContent = AYUDA_MIRADA[prefs.mirada];
    $("#ciegos").checked = prefs.ciegos;
    $$("#categorias .chip").forEach((b) => (b.dataset.estado = prefs.cats[b.dataset.c] || "normal"));
    $$("#tiempo button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.t === prefs.tiempo));
    pintar();
  }

  function pintar() {
    const prioritaria = (n) => prefs.cats[n.categoria] === "prioridad";
    let lista = edicion.noticias.map((n) => ({ n, p: puntuar(n), prio: prioritaria(n) })).filter((x) => x.p >= 0);
    if (prefs.ciegos) lista = lista.filter((x) => esCiego(x.n));
    // Los temas marcados con ★ van siempre delante; dentro de cada grupo manda la puntuación.
    lista.sort((a, b) => (b.prio - a.prio) || (b.p - a.p));
    const limite = NUM_POR_TIEMPO[prefs.tiempo] ?? 12;
    const visibles = lista.slice(0, limite).map((x) => x.n);
    const priorizados = Object.keys(prefs.cats).filter((c) => prefs.cats[c] === "prioridad").map((c) => cats[c]?.nombre || c);
    $("#recuento").textContent = `${visibles.length} de ${edicion.noticias.length} noticias · lectura aprox. ${Math.max(1, Math.round(visibles.length * 0.6))} min` +
      (priorizados.length ? ` · primero: ${priorizados.join(", ")}` : "");
    if (!visibles.length) {
      $("#noticias").innerHTML = `<p class="vacio">${prefs.ciegos ? "Hoy no hay puntos ciegos: izquierda y derecha están contando las mismas noticias." : "No hay noticias con estos filtros."}</p>`;
      return;
    }
    $("#noticias").innerHTML = visibles.map((n, i) => tarjeta(n, i === 0)).join("") ;
  }

  // Versión simplificada: cada tarjeta muestra foto, tema, impacto, titular, fecha y cobertura.
  // «Detalles» despliega el resumen (entradilla, visión, punto ciego) y desde ahí
  // «Análisis completo» abre la ficha entera.
  const desplegadas = new Set();
  function cambiarTarjeta(id, abrirla) {
    if (abrirla) desplegadas.add(id); else desplegadas.delete(id);
    const n = edicion.noticias.find((x) => x.id === id);
    const vieja = $(`#noticias .tarjeta[data-id="${CSS.escape(id)}"]`);
    if (!n || !vieja) return;
    const plantilla = document.createElement("template");
    plantilla.innerHTML = tarjeta(n, vieja.classList.contains("portada")).trim();
    const nueva = plantilla.content.firstElementChild;
    vieja.replaceWith(nueva);
    // Deja el foco en el botón que ocupa ahora ese sitio (navegación con teclado).
    nueva.querySelector(abrirla ? "[data-abrir]" : "[data-desplegar]")?.focus({ preventScroll: true });
  }
  $("#noticias").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.abrir) abrir(b.dataset.abrir);
    else if (b.dataset.desplegar) cambiarTarjeta(b.dataset.desplegar, true);
    else if (b.dataset.plegar) cambiarTarjeta(b.dataset.plegar, false);
  });

  function foto(n) {
    const c = cats[n.categoria] || { icono: "📰" };
    if (n.imagen?.url) {
      return `<div class="foto"><img src="${esc(n.imagen.url)}" alt="" loading="lazy">
        <span class="credito">Foto: ${esc(n.imagen.autor)} · <a href="${esc(n.imagen.origen)}" target="_blank" rel="noopener">${esc(n.imagen.licencia)}</a></span></div>`;
    }
    const tono = { politica: "#dfe9f3", economia: "#e3f2e8", justicia: "#efe8dc", deportes: "#e6f4ea", corazon: "#fbe4ec", sucesos: "#f6e3e1", tecnologia: "#e5e7f7", internacional: "#e2eef3", sociedad: "#f1ece2", educacion: "#efe9f6", medioambiente: "#e4f1e2", salud: "#e0f0f1", cultura: "#f5e9df" }[n.categoria] || "#eceae4";
    return `<div class="foto" style="background:${tono}"><span class="ilustracion" aria-hidden="true">${c.icono}</span></div>`;
  }

  function medidorImpacto(v) {
    return `<span class="impacto ${v >= 8 ? "alto" : ""}" title="Impacto social ${v}/10">Impacto ${v}/10
      <span class="puntos">${Array.from({ length: 10 }, (_, i) => `<i class="${i < v ? "on" : ""}"></i>`).join("")}</span></span>`;
  }

  function barraCobertura(c) {
    const t = (c.izquierda || 0) + (c.centro || 0) + (c.derecha || 0) || 1;
    return `<div class="cobertura">Cobertura: ${c.izquierda} izq. · ${c.centro} centro · ${c.derecha} der.
      <div class="barra-cob" aria-hidden="true"><span class="i" style="width:${(c.izquierda / t) * 100}%"></span><span class="c" style="width:${(c.centro / t) * 100}%"></span><span class="d" style="width:${(c.derecha / t) * 100}%"></span></div></div>`;
  }

  function tarjeta(n, portada) {
    const c = cats[n.categoria] || { nombre: n.categoria };
    const v = prefs.mirada !== "todas" && n.visiones ? n.visiones[prefs.mirada] : null;
    const abierta = desplegadas.has(n.id);
    return `<article class="tarjeta ${portada ? "portada" : ""} ${abierta ? "abierta" : "plegada"}" data-id="${esc(n.id)}">
      ${foto(n)}
      <div class="cuerpo">
        <div class="meta"><span>${esc(c.nombre)}</span>${medidorImpacto(n.impacto)}</div>
        <h2 class="titular">${esc(n.titular)}</h2>
        <div class="detalles" id="det-${esc(n.id)}" ${abierta ? "" : "hidden"}>
          <p class="entradilla">${esc(n.entradilla)}</p>
          ${v ? `<p class="vision-corta ${prefs.mirada}"><b>Visión ${NOMBRE_MIRADA[prefs.mirada].toLowerCase()}</b>${esc(v)}</p>` : ""}
        </div>
        ${fechaPublicacion(n.fecha)}
        ${barraCobertura(n.cobertura)}
        ${abierta && esCiego(n) ? `<span class="ciego">${textoCiego(n)}</span>` : ""}
        <div class="acciones">
          ${abierta
            ? `<button class="boton" data-abrir="${esc(n.id)}">Análisis completo →</button>
               <button class="boton-texto" data-plegar="${esc(n.id)}" aria-controls="det-${esc(n.id)}" aria-expanded="true">Ocultar</button>`
            : `<button class="boton" data-desplegar="${esc(n.id)}" aria-controls="det-${esc(n.id)}" aria-expanded="false">Detalles ↓</button>`}
        </div>
      </div></article>`;
  }

  function abrir(id) {
    const n = edicion.noticias.find((x) => x.id === id);
    if (!n) return;
    const d = $("#detalle");
    const orden = prefs.mirada === "todas" ? ["izquierda", "centro", "derecha"] : [prefs.mirada, ...["izquierda", "centro", "derecha"].filter((x) => x !== prefs.mirada)];
    $("#detalle-contenido").innerHTML = `
      <button class="cerrar" aria-label="Cerrar" onclick="this.closest('dialog').close()">×</button>
      ${foto(n)}
      <div class="contenido">
        <div class="meta"><span>${esc(cats[n.categoria]?.nombre || n.categoria)} · ${esc(n.ambito || "")}</span>${medidorImpacto(n.impacto)}</div>
        <h2 class="titular">${esc(n.titular)}</h2>
        <p class="entradilla">${esc(n.entradilla)}</p>
        ${n.etiquetas?.length ? `<div class="etiquetas">${n.etiquetas.map((e) => `<span>#${esc(e)}</span>`).join("")}</div>` : ""}
        ${n.aviso ? `<p class="aviso seccion">⚠️ ${esc(n.aviso)}</p>` : ""}
        ${n.que_ha_pasado?.length ? `<div class="seccion"><h3>Qué ha pasado</h3><ul>${n.que_ha_pasado.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>` : ""}
        ${n.por_que_importa ? `<div class="seccion"><h3>Por qué importa</h3><p>${esc(n.por_que_importa)}</p><p class="nota-ia">Impacto ${n.impacto}/10: ${esc(n.impacto_motivo || "")}</p></div>` : ""}
        ${n.visiones ? `<div class="seccion"><h3>Tres miradas</h3>
          <div class="pestanas" role="tablist">${orden.map((o, i) => `<button role="tab" data-v="${o}" aria-selected="${i === 0}">${NOMBRE_MIRADA[o]}</button>`).join("")}</div>
          <p class="panel-vision" id="panel-vision">${esc(n.visiones[orden[0]])}</p></div>` : ""}
        ${n.posturas?.length ? `<div class="seccion"><h3>Posición de los partidos</h3><div class="partidos">${n.posturas.map((p) => {
          const pa = parts[p.partido] || { nombre: p.partido, color: "#888" };
          return `<div class="partido" style="--c:${pa.color}"><header><strong>${esc(pa.nombre)}</strong><span class="postura ${p.postura.replace(/ /g, "-")}">${esc(p.postura)}</span></header>${esc(p.argumento)}</div>`;
        }).join("")}</div>
        <p class="nota-ia">Posiciones estimadas automáticamente a partir del programa y el historial público de cada partido. No son declaraciones oficiales. Los partidos pueden enviarnos su postura para sustituirlas.</p></div>` : ""}
        ${n.pruebas?.length ? `<div class="seccion"><h3>Pruebas y documentos</h3>${n.pruebas.map((p) => `<div class="prueba"><span class="nivel ${p.tipo}">${esc(p.tipo)}</span><span>${p.url ? `<a href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.descripcion)}</a>` : esc(p.descripcion)}</span></div>`).join("")}</div>` : ""}
        ${n.registro?.length ? `<div class="seccion"><h3>En la memoria de El Puente</h3>${n.registro.map((r) => `<p>🔗 <a href="memoria.html#${esc(r.id)}">${esc(r.actualizacion)}</a></p>`).join("")}</div>` : ""}
        <div class="seccion"><h3>Cómo lo cuentan los medios (${n.fuentes.length})</h3>
          ${n.fuentes.map((f) => `<div class="fuente"><span class="punto ${f.mirada}" title="${esc(f.ideologia)}"></span><span><b>${esc(f.nombre)}:</b> <a href="${esc(f.url)}" target="_blank" rel="noopener">${esc(f.titulo)}</a></span></div>`).join("")}
          ${fechaPublicacion(n.fecha)}
          ${barraCobertura(n.cobertura)}
        </div>
        <p class="nota-ia">Redactado por ${n.generado_por === "manual" ? "la redacción" : "el sistema automático de El Puente"} el ${new Date(n.fecha).toLocaleString("es-ES")}.</p>
      </div>`;
    $$("#detalle .pestanas button").forEach((b) => b.addEventListener("click", () => {
      $$("#detalle .pestanas button").forEach((x) => x.setAttribute("aria-selected", x === b));
      $("#panel-vision").textContent = n.visiones[b.dataset.v];
    }));
    try { history.replaceState(null, "", `#n-${id}`); } catch {}
    d.showModal();
    d.scrollTop = 0;
  }
  $("#detalle").addEventListener("close", () => { try { history.replaceState(null, "", location.pathname); } catch {} });
  $("#detalle").addEventListener("click", (e) => { if (e.target.id === "detalle") e.target.close(); });

  aplicar();
  const m = location.hash.match(/^#n-(.+)$/);
  if (m) abrir(m[1]);
}

/* ---------- Memoria ---------- */
const ESTADOS = {
  prometida: "Prometida", "en-tramite": "En trámite", cumplida: "Cumplida", parcial: "Cumplida en parte", incumplida: "Incumplida", abandonada: "Abandonada",
  anunciada: "Anunciada", aprobada: "Aprobada", "en-vigor": "En vigor", derogada: "Derogada", rechazada: "Rechazada",
  instruccion: "Instrucción", "juicio-oral": "Pendiente de juicio", sentencia: "Sentencia", "sentencia-recurrible": "Sentencia recurrible", "sentencia-firme": "Sentencia firme", archivada: "Archivada", absolucion: "Absolución",
  celebrado: "Ocurrido", cumplido: "Cumplido", incumplido: "Incumplido", negativo: "Negativo", terminado: "Terminado", "por-empezar": "Por empezar",
};
const TIPOS = { promesa: "Promesas", medida: "Medidas", juicio: "Juicios", hito: "Hitos" };

async function iniciarMemoria() {
  const reg = await cargar("registro.json");
  const els = reg.elementos;
  const prom = els.filter((e) => e.tipo === "promesa");
  $("#contadores").innerHTML = [
    [prom.length, "promesas en seguimiento"],
    [prom.filter((e) => e.estado === "cumplida").length, "promesas cumplidas"],
    [els.filter((e) => e.tipo === "juicio").length, "juicios en seguimiento"],
    [els.filter((e) => e.tipo === "medida").length, "grandes medidas"],
  ].map(([n, t]) => `<div class="contador"><b>${n}</b><span>${t}</span></div>`).join("");

  $("#mandatos").innerHTML = reg.mandatos.map((m) => `
    <section class="mandato" id="${esc(m.id)}">
      <header style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap"><h3>${esc(m.nombre)}</h3><span class="pill ${m.estado}">${ESTADOS[m.estado] || m.estado}</span></header>
      <p class="actor" style="color:var(--gris);margin:0">${m.inicio ? new Date(m.inicio).toLocaleDateString("es-ES", { dateStyle: "long" }) : ""}${m.fin ? " — " + new Date(m.fin).toLocaleDateString("es-ES", { dateStyle: "long" }) : ""}</p>
      <p>${esc(m.resumen)}</p>
      ${m.balance.length ? `<ul class="balance">${m.balance.map((b) => `<li><span class="pill ${b.valoracion}">${ESTADOS[b.valoracion] || b.valoracion}</span><span>${esc(b.hecho)} ${b.elemento ? `<a href="#${esc(b.elemento)}">Ver seguimiento</a>` : ""}</span></li>`).join("")}</ul>` : ""}
      ${m.pendiente ? `<p class="pendiente">${esc(m.pendiente)}</p>` : ""}
    </section>`).join("");

  let filtro = "todos";
  $$("#filtros button").forEach((b) => b.addEventListener("click", () => { filtro = b.dataset.f; pintar(); }));
  function pintar() {
    $$("#filtros button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.f === filtro));
    const lista = els.filter((e) => filtro === "todos" || e.tipo === filtro);
    $("#elementos").innerHTML = lista.map((e) => `
      <article class="elemento" id="${esc(e.id)}">
        <header><h3>${esc(e.titulo)}</h3><span class="pill ${e.estado}">${ESTADOS[e.estado] || e.estado}</span></header>
        <p class="actor">${esc(TIPOS[e.tipo]?.slice(0, -1) || e.tipo)} · ${esc(e.actor)}${e.plazo ? ` · Plazo: ${esc(e.plazo)}` : ""}</p>
        <p style="margin:0">${esc(e.resumen)}</p>
        ${e.indicador ? `<p class="verificado">Cómo se mide: ${esc(e.indicador)}</p>` : ""}
        <ol class="cronologia">${(e.cronologia || []).map((c) => `<li><time>${esc(c.fecha)}</time>${esc(c.hecho)} ${c.fuente ? `<a href="${esc(c.fuente)}" target="_blank" rel="noopener">fuente</a>` : ""} ${c.automatico ? `<span class="auto">(añadido automáticamente)</span>` : ""}</li>`).join("")}</ol>
        ${(e.pruebas || []).map((p) => `<div class="prueba"><span class="nivel ${p.tipo}">${esc(p.tipo)}</span><span>${p.url ? `<a href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.descripcion)}</a>` : esc(p.descripcion)}</span></div>`).join("")}
        ${e.pendiente ? `<p class="pendiente">Pendiente: ${esc(e.pendiente)}</p>` : ""}
        <p class="verificado">Última verificación: ${esc(e.verificado || "pendiente")}</p>
      </article>`).join("");
    if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
  }
  pintar();
}

/* ---------- Periódicos ---------- */
const POS = { izquierda: 8, "centro-izquierda": 30, centro: 50, "sin-linea": 50, "centro-derecha": 70, derecha: 92 };
const ETQ = { izquierda: "Izquierda", "centro-izquierda": "Centro-izquierda", centro: "Centro", "sin-linea": "Sin línea (agencia/servicio)", "centro-derecha": "Centro-derecha", derecha: "Derecha" };

async function iniciarPeriodicos() {
  const [{ fuentes }, crit] = await Promise.all([cargar("fuentes.json"), cargar("criterios_calidad.json")]);
  $("#criterios").innerHTML = crit.criterios.map((c) => `<li><b>${esc(c.nombre)}</b> (${Math.round(c.peso * 100)} %): ${esc(c.descripcion)}</li>`).join("");
  const tipos = [...new Set(fuentes.flatMap((f) => f.tipo))].sort();
  $("#f-tipo").innerHTML += tipos.map((t) => `<option>${t}</option>`).join("");
  let orden = { k: "nota", d: -1 };
  $$(".tabla-medios th[data-k]").forEach((th) => th.addEventListener("click", () => { orden = { k: th.dataset.k, d: orden.k === th.dataset.k ? -orden.d : -1 }; pintar(); }));
  $$(".selects select, .selects input").forEach((s) => s.addEventListener("input", pintar));
  function pintar() {
    const fi = $("#f-ideo").value, fa = $("#f-ambito").value, ft = $("#f-tipo").value, fq = $("#f-busca").value.toLowerCase();
    const lista = fuentes.filter((f) => (!fi || f.ideologia === fi || f.territorial === fi) && (!fa || f.ambito === fa) && (!ft || f.tipo.includes(ft)) && (!fq || f.nombre.toLowerCase().includes(fq)))
      .sort((a, b) => {
        const va = orden.k === "ideologia" ? POS[a.ideologia] : a[orden.k], vb = orden.k === "ideologia" ? POS[b.ideologia] : b[orden.k];
        return (va > vb ? 1 : va < vb ? -1 : 0) * orden.d;
      });
    $("#total").textContent = `${lista.length} medios`;
    $("#medios").innerHTML = lista.map((f) => `<tr>
      <td><a href="${esc(f.url)}" target="_blank" rel="noopener"><b>${esc(f.nombre)}</b></a>${f.grupo ? `<br><small style="color:var(--gris)">${esc(f.grupo)}</small>` : ""}</td>
      <td><div class="espectro" title="${esc(ETQ[f.ideologia])}"><i style="left:${POS[f.ideologia]}%"></i></div><small>${esc(ETQ[f.ideologia])}${f.territorial !== "estatal" ? ` · ${esc(f.territorial)}` : ""}</small></td>
      <td class="oculto-movil">${esc(f.ambito)}${f.region ? ` · ${esc(f.region)}` : ""}</td>
      <td class="oculto-movil">${f.tipo.map(esc).join(", ")}</td>
      <td><span class="nota-barra" title="${esc(f.motivo_nota || "")}"><span style="width:${f.nota * 8}px"></span>${f.nota}</span></td>
      <td>${f.referencia ? `<span class="ref">✓</span>` : "—"}</td></tr>`).join("");
  }
  pintar();
}

/* ---------- Arranque ---------- */
document.addEventListener("DOMContentLoaded", () => {
  const f = $("#fecha");
  if (f) f.textContent = fechaLarga();
  const pagina = document.body.dataset.pagina;
  ({ portada: iniciarPortada, memoria: iniciarMemoria, periodicos: iniciarPeriodicos }[pagina] || (() => {}))().catch((e) => {
    console.error(e);
    const main = $("main");
    if (main) main.insertAdjacentHTML("afterbegin", `<p class="aviso">No se han podido cargar los datos. Inténtalo de nuevo en unos minutos.</p>`);
  });
});
