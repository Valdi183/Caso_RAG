"use strict";

// Ejemplos que muestran lo que hace el sistema: gráfico con escala simétrica, devaluación bien
// calculada, premisa falsa corregida, abstención, comparación en el mismo periodo, texto puro.
const EJEMPLOS = [
  "¿Cuál fue la inflación en Argentina en 1989?",
  "¿Por qué la peseta se devaluó un 30 % en 1959?",
  "¿Por qué Italia abandonó el euro en 2012?",
  "Compara la inflación de España y Alemania entre 1973 y 1979.",
  "¿Cuál fue la tasa de paro en Teruel en 1987?",
  "¿Qué medidas de moderación salarial incluyeron los Pactos de la Moncloa?",
  "¿Cómo evolucionó la deuda pública de Grecia entre 2007 y 2015?",
];
const FASES = ["planificar", "recuperar", "responder", "verificar"];
// Colores de las series: variables CSS, para que cambien con el tema sin redibujar.
const COLORES = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => `var(--s${i})`);

const $ = (selector, raiz = document) => raiz.querySelector(selector);
const numero = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 2 });
const corto = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 1 });
// Abreviaturas en español: «mil M» (10^9) y «bill.» (10^12); Intl escribe «B» y se lee como billón inglés.
function compacto(v) {
  const a = Math.abs(v);
  if (a >= 1e12) return `${corto.format(v / 1e12)} bill.`;
  if (a >= 1e9) return `${corto.format(v / 1e9)} mil M`;
  if (a >= 1e6) return `${corto.format(v / 1e6)} M`;
  if (a >= 1e3) return `${corto.format(v / 1e3)} mil`;
  return corto.format(v);
}

function escapar(texto) {
  return String(texto ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function elemento(etiqueta, atributos = {}, contenido = "") {
  const e = document.createElement(etiqueta);
  for (const [clave, valor] of Object.entries(atributos)) e.setAttribute(clave, valor);
  e.innerHTML = contenido;
  return e;
}

// --- Estado del sistema y ejemplos --------------------------------------------------

async function cargarEstado() {
  try {
    const r = await fetch("/api/estado");
    const e = await r.json();
    $("#estado").innerHTML =
      `LLM <b>${escapar(e.modelo)}</b><br>` +
      `<b>${numero.format(e.documentos)}</b> documentos · <b>${numero.format(e.fragmentos)}</b> fragmentos · ` +
      `<b>${numero.format(e.indicadores)}</b> indicadores · <b>${numero.format(e.observaciones)}</b> observaciones`;
  } catch {
    $("#estado").textContent = "No se pudo leer el estado del servidor";
  }
}

function pintarEjemplos() {
  for (const ejemplo of EJEMPLOS) {
    const b = elemento("button", { type: "button" }, escapar(ejemplo));
    b.addEventListener("click", () => { $("#pregunta").value = ejemplo; $("#pregunta").focus(); });
    $("#ejemplos").append(b);
  }
}

// --- Texto de la respuesta: markdown sencillo + citas -------------------------------

function enLinea(texto) {
  return escapar(texto)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\[([DT])(\d+)\]/g, '<button type="button" class="cita $1" data-id="$1$2">$1$2</button>');
}

function markdown(texto) {
  const bloques = texto.trim().split(/\n\s*\n/);
  return bloques.map((bloque) => {
    const lineas = bloque.split("\n").filter((l) => l.trim());
    if (lineas.length && lineas.every((l) => /^\s*([-*•]|\d+[.)])\s+/.test(l))) {
      return "<ul>" + lineas.map((l) => `<li>${enLinea(l.replace(/^\s*([-*•]|\d+[.)])\s+/, ""))}</li>`).join("") + "</ul>";
    }
    return lineas.map((l) => /^\s*([-*•])\s+/.test(l)
      ? `<ul><li>${enLinea(l.replace(/^\s*[-*•]\s+/, ""))}</li></ul>`
      : `<p>${enLinea(l)}</p>`).join("");
  }).join("");
}

// --- Fuentes ------------------------------------------------------------------------

function pintarFuentes(tarjeta, fuentes) {
  const lista = $(".lista-fuentes", tarjeta);
  lista.innerHTML = "";
  if (!fuentes.length) {
    lista.append(elemento("li", { class: "vacio" }, "Sin fuentes: la respuesta es una abstención."));
    return;
  }
  for (const { id, tipo, fuente: f } of fuentes) {
    let html = `<button type="button" class="cita ${id[0]}" data-id="${id}">${id}</button> `;
    if (tipo === "texto") {
      html += `<b>${escapar(f.referencia)}</b><br><span class="meta">${escapar(f.ubicacion)}</span>`;
    } else if (f.url) {
      html += `<b>${escapar(f.titulo)}</b> (${escapar(f.periodos)})<br>` +
              `<span class="meta">${escapar(f.institucion)}${f.conjunto ? " · " + escapar(f.conjunto) : ""} · ${escapar(f.unidad)}` +
              `<br>Descargado el ${escapar((f.fecha_descarga || "").slice(0, 10))}</span>`;
    } else {
      html += `<b>${escapar(f.titulo)}</b><br><span class="meta">${escapar(f.institucion)}</span>`;
    }
    if (f.url) html += `<br><a href="${escapar(f.url)}" target="_blank" rel="noopener">${escapar(f.url)}</a>`;
    lista.append(elemento("li", { "data-id": id }, html));
  }
}

function activarCitas(tarjeta) {
  tarjeta.addEventListener("click", (evento) => {
    const cita = evento.target.closest(".cita");
    if (!cita) return;
    const destino = $(`.lista-fuentes li[data-id="${cita.dataset.id}"]`, tarjeta);
    if (!destino) return;
    tarjeta.querySelectorAll(".resaltada").forEach((e) => e.classList.remove("resaltada"));
    destino.classList.add("resaltada");
    destino.scrollIntoView({ behavior: "smooth", block: "nearest" });
  });
}

// --- Gráficos (SVG propio, con los valores de la SQLite) ----------------------------

function periodoANumero(p) {
  const m = String(p).match(/^(-?\d+)(?:-?Q(\d))?/);
  return m ? Number(m[1]) + (m[2] ? (Number(m[2]) - 1) / 4 : 0) : NaN;
}

function marcas(min, max, cuantas = 5) {
  if (min === max) { min -= 1; max += 1; }
  const paso0 = (max - min) / cuantas;
  const potencia = 10 ** Math.floor(Math.log10(paso0));
  const paso = [1, 2, 2.5, 5, 10].map((f) => f * potencia).find((p) => p >= paso0);
  const resultado = [];
  for (let v = Math.ceil(min / paso) * paso; v <= max + paso * 1e-9; v += paso) resultado.push(Number(v.toPrecision(12)));
  return resultado;
}

function marcasLog(t0, t1) {
  // Marcas 1-2-5 por potencia de 10 dentro de [10^t0, 10^t1]; solo potencias de 10 si son muchas.
  const todas = [];
  for (let k = Math.floor(t0); k <= Math.ceil(t1); k++) {
    for (const f of [1, 2, 5]) {
      const v = f * 10 ** k;
      if (Math.log10(v) >= t0 && Math.log10(v) <= t1) todas.push(Number(v.toPrecision(12)));
    }
  }
  return todas.length > 8 ? todas.filter((v) => Number.isInteger(Math.log10(v))) : todas;
}

function marcasSymlog(t0, t1) {
  // Escala simétrica: 0, ±1, ±10, ±100… (t = signo · log10(1 + |v|)).
  const todas = [0];
  for (let k = 0; k <= Math.ceil(Math.max(Math.abs(t0), Math.abs(t1))); k++) todas.push(10 ** k, -(10 ** k));
  const dentro = todas.filter((v) => { const tv = Math.sign(v) * Math.log10(1 + Math.abs(v)); return tv >= t0 && tv <= t1; });
  // Con un rango amplio, ±1 queda pegado al 0 y las etiquetas se pisan.
  // La línea del 0 ya marca dónde empiezan los negativos.
  return dentro.filter((v) => t1 - t0 < 3 || Math.abs(v) !== 1).sort((a, b) => a - b);
}

function dibujarGrafico(grafico) {
  const W = 640, H = 250, I = 62, D = 14, A = 12, B = 30;
  const series = grafico.series.map((s) => ({
    ...s, puntos: s.valores.map(([p, v]) => [periodoANumero(p), v, p]).filter(([x]) => !Number.isNaN(x)),
  })).filter((s) => s.puntos.length >= 2);
  if (!series.length) return null;
  const xs = series.flatMap((s) => s.puntos.map((p) => p[0]));
  const ys = series.flatMap((s) => s.puntos.map((p) => p[1]));
  let [x0, x1] = [Math.min(...xs), Math.max(...xs)];
  // Escala logarítmica si una serie es decenas de veces la otra (EE. UU. frente a China):
  // en lineal la menor queda aplastada contra el eje y no se ve ni su evolución ni la distancia.
  const log = ys.every((v) => v > 0) && Math.max(...ys) / Math.min(...ys) >= 20;
  // Con negativos no cabe el logaritmo: si hay valores extremos (hiperinflación de miles de %
  // junto a años de deflación) se usa la escala simétrica, que conserva el signo y el cero.
  const absolutos = ys.map(Math.abs).sort((a, b) => a - b);
  const mediana = absolutos[Math.floor(absolutos.length / 2)] || 1;
  const symlog = !log && ys.some((v) => v < 0) && absolutos[absolutos.length - 1] >= 100 &&
    absolutos[absolutos.length - 1] / Math.max(mediana, 1) >= 20;
  const t = log ? Math.log10 : symlog ? (v) => Math.sign(v) * Math.log10(1 + Math.abs(v)) : (v) => v;
  let [y0, y1] = [t(Math.min(...ys)), t(Math.max(...ys))];
  // Incluir el cero si no aplasta la serie, y siempre en los % del PIB: con el eje empezando en
  // 130, dos puntos de diferencia entre fuentes de deuda parecen enormes.
  const desdeCero = y0 > 0 && (y0 < 0.35 * y1 || String(grafico.unidad).includes("% del PIB"));
  if (!log && !symlog && desdeCero) y0 = 0;
  const margen = (y1 - y0) * 0.06 || 1;
  y0 -= y0 === 0 && !log && !symlog ? 0 : margen; y1 += margen;
  if (x0 === x1) { x0 -= 1; x1 += 1; }
  const X = (x) => I + (x - x0) / (x1 - x0) * (W - I - D);
  const Y = (y) => A + (1 - (t(y) - y0) / (y1 - y0)) * (H - A - B);
  const formato = (v) => Math.abs(v) >= 1e5 ? compacto(v) : numero.format(v);

  let svg = "";
  for (const v of (log ? marcasLog(y0, y1) : symlog ? marcasSymlog(y0, y1) : marcas(y0, y1))) {
    svg += `<line class="rejilla" x1="${I}" x2="${W - D}" y1="${Y(v)}" y2="${Y(v)}"/>` +
           `<text x="${I - 6}" y="${Y(v) + 4}" text-anchor="end">${formato(v)}</text>`;
  }
  if (!log && y0 < 0 && y1 > 0) svg += `<line class="eje" x1="${I}" x2="${W - D}" y1="${Y(0)}" y2="${Y(0)}"/>`;
  for (const v of marcas(x0, x1, 6).filter((v) => Number.isInteger(v))) {
    svg += `<text x="${X(v)}" y="${H - 10}" text-anchor="middle">${v}</text>`;
  }
  svg += `<line class="eje" x1="${I}" x2="${W - D}" y1="${H - B}" y2="${H - B}"/>`;
  series.forEach((s, i) => {
    const color = COLORES[i % COLORES.length];
    const ruta = s.puntos.map(([x, y]) => `${X(x).toFixed(1)},${Y(y).toFixed(1)}`).join(" ");
    svg += `<polyline points="${ruta}" fill="none" style="stroke:${color}" stroke-width="2" stroke-linejoin="round"/>`;
    const radio = s.puntos.length > 60 ? 1.5 : 2.5;
    for (const [x, y, p] of s.puntos) {
      svg += `<circle cx="${X(x).toFixed(1)}" cy="${Y(y).toFixed(1)}" r="${radio}" style="fill:${color}">` +
             "</circle>";
    }
  });

  const caja = elemento("div", { class: "grafico" });
  caja.append(elemento("h4", {}, `${escapar(grafico.unidad)}${log ? " · escala logarítmica" : symlog ? " · escala logarítmica simétrica (conserva el signo)" : ""} · datos de la base (pasa el ratón por el gráfico)`));
  svg += `<line class="guia" x1="0" x2="0" y1="${A}" y2="${H - B}" visibility="hidden"/>` +
         `<rect class="captura" x="${I}" y="${A}" width="${W - I - D}" height="${H - A - B}" fill="transparent"/>`;
  const lienzo = elemento("div", { class: "lienzo" }, `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${escapar(grafico.unidad)}">${svg}</svg>`);
  activarGuia(lienzo, series, { W, x0, x1, X });
  caja.append(lienzo);
  const leyenda = elemento("div", { class: "leyenda" });
  series.forEach((s, i) => {
    const etiqueta = elemento("span", {}, `[${escapar(s.id)}] ${escapar(s.nombre)}`);
    etiqueta.style.setProperty("--color", COLORES[i % COLORES.length]);
    leyenda.append(etiqueta);
  });
  caja.append(leyenda);
  return caja;
}

function activarGuia(lienzo, series, { W, x0, x1, X }) {
  // Línea vertical en el periodo más cercano al ratón y cuadro con el valor de cada serie en él.
  const svg = $("svg", lienzo), guia = $(".guia", lienzo), captura = $(".captura", lienzo);
  const cuadro = elemento("div", { class: "cuadro-valores" });
  lienzo.append(cuadro);
  const periodos = [...new Set(series.flatMap((s) => s.puntos.map((p) => p[0])))].sort((a, b) => a - b);
  const ocultar = () => { guia.setAttribute("visibility", "hidden"); cuadro.style.display = "none"; };
  captura.addEventListener("mouseleave", ocultar);
  captura.addEventListener("mousemove", (evento) => {
    const caja = svg.getBoundingClientRect();
    const x = x0 + ((evento.clientX - caja.left) / caja.width * W - X(x0)) / (X(x1) - X(x0)) * (x1 - x0);
    const cercano = periodos.reduce((a, b) => Math.abs(b - x) < Math.abs(a - x) ? b : a);
    const filas = series.map((s, i) => {
      const punto = s.puntos.find((p) => p[0] === cercano);
      return punto ? `<div><i style="background:${COLORES[i % COLORES.length]}"></i>[${escapar(s.id)}] ${numero.format(punto[1])}</div>` : "";
    }).join("");
    const etiqueta = series.flatMap((s) => s.puntos).find((p) => p[0] === cercano)[2];
    guia.setAttribute("x1", X(cercano)); guia.setAttribute("x2", X(cercano));
    guia.setAttribute("visibility", "visible");
    cuadro.innerHTML = `<b>${escapar(etiqueta)}</b>${filas}`;
    cuadro.style.display = "block";
    const izquierda = X(cercano) / W * caja.width;
    cuadro.style.left = `${izquierda > caja.width * 0.6 ? izquierda - cuadro.offsetWidth - 10 : izquierda + 10}px`;
  });
}

// --- Métricas y detalles (trazabilidad) ---------------------------------------------

function pintarMetricas(tarjeta, r) {
  const t = r.tiempos;
  const partes = [
    `Tiempo total <b>${numero.format(t.total)} s</b>`,
    `interpretar ${t.planificar ?? "–"} s · recuperar ${t.recuperar ?? "–"} s · redactar ${t.responder ?? "–"} s` +
      (t.verificar != null ? ` · verificar ${t.verificar} s` : ""),
    `tokens <b>${numero.format(r.tokens.entrada)}</b> entrada / <b>${numero.format(r.tokens.salida)}</b> salida`,
  ];
  if (r.coste != null) partes.push(`coste ≈ <b>${numero.format(r.coste * 100)}</b> céntimos de $`);
  partes.push(`modelo ${escapar(r.modelo)}`);
  const sello = selloVerificacion(r);
  if (sello) partes.unshift(sello);
  $(".metricas", tarjeta).innerHTML = partes.map((p) => `<span>${p}</span>`).join("");
  const boton = elemento("button", { type: "button", class: "copiar" }, "Copiar respuesta con fuentes");
  boton.addEventListener("click", () => copiar(boton, textoParaCopiar(r)));
  $(".metricas", tarjeta).append(boton);
}

function selloVerificacion(r) {
  // Resultado de comprobar las cifras contra la evidencia citada (no hay en las abstenciones).
  if (r.abstencion || r.tiempos.verificar == null) return "";
  const problemas = r.avisos.filter((a) => a.startsWith("Verificación:")).length;
  if (r.avisos.some((a) => a.startsWith("La respuesta se ha corregido"))) {
    return `<span class="sello ok">✓ Corregida tras verificar las cifras</span>`;
  }
  return problemas
    ? `<span class="sello aviso">⚠ ${problemas} aviso${problemas > 1 ? "s" : ""} de verificación (ver «Avisos»)</span>`
    : `<span class="sello ok">✓ Cifras verificadas con la evidencia</span>`;
}

function textoParaCopiar(r) {
  const fuentes = r.fuentes.map(({ id, tipo, fuente: f }) => tipo === "texto"
    ? `[${id}] ${f.referencia}, ${f.ubicacion}. ${f.url || ""}`
    : `[${id}] ${f.titulo}${f.periodos ? ` (${f.periodos})` : ""}. ${f.institucion || ""}${f.conjunto ? ", " + f.conjunto : ""}. ${f.url || ""}`);
  return `Pregunta: ${r.pregunta}\n\nRespuesta:\n${r.respuesta.replace(/\*\*/g, "")}` +
         (fuentes.length ? `\n\nFuentes:\n${fuentes.map((l) => l.trim()).join("\n")}` : "");
}

async function copiar(boton, texto) {
  try {
    await navigator.clipboard.writeText(texto);
  } catch {  // sin permiso del portapapeles: método antiguo
    const area = elemento("textarea");
    area.value = texto; document.body.append(area); area.select(); document.execCommand("copy"); area.remove();
  }
  const antes = boton.textContent;
  boton.textContent = "✓ Copiada";
  setTimeout(() => { boton.textContent = antes; }, 1800);
}

function desplegable(titulo, contenido) {
  return `<details><summary>${titulo}</summary>${contenido}</details>`;
}

function pintarDetalles(tarjeta, r) {
  let html = "";
  if (r.avisos.length) {
    html += desplegable(`Avisos (${r.avisos.length})`, `<ul class="avisos">${r.avisos.map((a) => `<li>${escapar(a)}</li>`).join("")}</ul>`);
  }
  html += desplegable("Plan de la consulta (interpretación del LLM)", `<pre>${escapar(JSON.stringify(r.plan, null, 2))}</pre>`);
  html += desplegable(`Evidencia recuperada (${r.evidencias.length} bloques)`,
    r.evidencias.map((e) => `<pre>${escapar(e.texto)}</pre>`).join("") || "<p>Ninguna.</p>");
  const llamadas = Object.entries(r.enviado).map(([nombre, llamada]) =>
    `<h5>Llamada «${nombre}»: instrucciones</h5><pre>${escapar(llamada.instrucciones)}</pre>` +
    `<h5>Llamada «${nombre}»: entrada</h5><pre>${escapar(llamada.entrada)}</pre>`).join("");
  html += desplegable("Lo que se envía al LLM (texto exacto, sin herramientas ni búsqueda web)", llamadas);
  $(".detalles", tarjeta).innerHTML = html;
}

// --- Flujo de una consulta ----------------------------------------------------------

function marcarFase(tarjeta, fase) {
  const indice = FASES.indexOf((fase === "regenerar" || fase === "condensar") ? "responder" : fase);
  tarjeta.querySelectorAll(".fases li").forEach((li, i) => {
    li.classList.toggle("hecha", i < indice || indice === -1);
    li.classList.toggle("activa", i === indice);
  });
}

function preguntar(pregunta) {
  const tarjeta = $("#plantilla-consulta").content.firstElementChild.cloneNode(true);
  $(".titulo-pregunta", tarjeta).textContent = pregunta;
  document.querySelectorAll("#consultas .consulta").forEach((c) => c.classList.add("plegada"));
  $(".titulo-pregunta", tarjeta).addEventListener("click", () => tarjeta.classList.toggle("plegada"));
  $("#consultas").prepend(tarjeta);
  activarCitas(tarjeta);
  const respuesta = $(".respuesta", tarjeta);
  let texto = "";
  let terminado = false;
  $("#enviar").disabled = true;

  const fuente = new EventSource(`/api/preguntar?q=${encodeURIComponent(pregunta)}`);
  const inicio = performance.now();
  const reloj = setInterval(() => {
    $(".metricas", tarjeta).innerHTML = `<span class="cronometro">⏱ ${numero.format(Math.floor((performance.now() - inicio) / 100) / 10)} s</span>`;
  }, 100);
  const cerrar = () => { terminado = true; clearInterval(reloj); fuente.close(); $("#enviar").disabled = false; };

  fuente.addEventListener("fase", (e) => marcarFase(tarjeta, JSON.parse(e.data)));
  fuente.addEventListener("texto", (e) => {
    texto += JSON.parse(e.data);
    respuesta.innerHTML = markdown(texto) + '<span class="cursor"></span>';
  });
  fuente.addEventListener("final", (e) => {
    const r = JSON.parse(e.data);
    marcarFase(tarjeta, "fin");
    respuesta.classList.toggle("abstencion", r.abstencion);
    respuesta.innerHTML = markdown(r.respuesta);
    pintarFuentes(tarjeta, r.fuentes);
    const graficos = $(".graficos", tarjeta);
    r.graficos.slice(0, 4).forEach((g) => { const svg = dibujarGrafico(g); if (svg) graficos.append(svg); });
    cerrar();
    pintarMetricas(tarjeta, r);
    pintarDetalles(tarjeta, r);
    sumarASesion(r.coste);
  });
  fuente.addEventListener("error", (e) => {
    if (terminado) return;
    const mensaje = e.data ? JSON.parse(e.data) : "Se perdió la conexión con el servidor";
    respuesta.innerHTML = `<p class="error">Error: ${escapar(mensaje)}</p>`;
    cerrar();
  });
}

$("#formulario").addEventListener("submit", (evento) => {
  evento.preventDefault();
  const pregunta = $("#pregunta").value.trim();
  if (pregunta.length >= 3 && !$("#enviar").disabled) preguntar(pregunta);
});
$("#pregunta").addEventListener("keydown", (evento) => {
  if (evento.key === "Enter" && !evento.shiftKey) { evento.preventDefault(); $("#formulario").requestSubmit(); }
});

// Consultas y coste de esta sesión del navegador (se conserva al recargar la página).
function sumarASesion(coste) {
  const sesion = JSON.parse(sessionStorage.getItem("sesion") || '{"consultas":0,"coste":0}');
  sesion.consultas += 1;
  sesion.coste += coste || 0;
  sessionStorage.setItem("sesion", JSON.stringify(sesion));
  pintarSesion();
}

function pintarSesion() {
  const sesion = JSON.parse(sessionStorage.getItem("sesion") || '{"consultas":0,"coste":0}');
  $("#sesion").innerHTML = sesion.consultas
    ? `Esta sesión: <b>${sesion.consultas}</b> consulta${sesion.consultas > 1 ? "s" : ""} · coste ≈ <b>${numero.format(sesion.coste * 100)}</b> céntimos de $`
    : "";
}

function pintarBotonTema() {
  const oscuro = document.documentElement.dataset.tema === "oscuro";
  $("#tema").textContent = oscuro ? "☀ Modo claro" : "☾ Modo oscuro";
}
$("#tema").addEventListener("click", () => {
  const tema = document.documentElement.dataset.tema === "oscuro" ? "claro" : "oscuro";
  document.documentElement.dataset.tema = tema;
  localStorage.setItem("tema", tema);
  pintarBotonTema();
});

pintarBotonTema();
pintarSesion();
pintarEjemplos();
cargarEstado();
// Enlace directo a una pregunta: /?q=... (útil para preparar la demo)
const inicial = new URLSearchParams(location.search).get("q");
if (inicial) { $("#pregunta").value = inicial; preguntar(inicial); }
