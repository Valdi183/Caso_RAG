"use strict";

const EJEMPLOS = [
  "¿Qué medidas de moderación salarial incluyeron los Pactos de la Moncloa?",
  "¿Cómo evolucionó la deuda pública de Grecia entre 2007 y 2015?",
  "Tras la crisis de 2008, ¿qué economía recuperó antes su nivel de PIB, Alemania o España?",
  "Viendo la evolución de la deuda pública de Japón desde 1990, ¿cómo es probable que siga evolucionando?",
  "¿Qué se acordó en la conferencia de Bretton Woods?",
  "¿Qué opinaba Keynes sobre la creación del euro?",
];
const FASES = ["planificar", "recuperar", "responder", "verificar"];
const COLORES = ["#1d4e89", "#c2571a", "#0f6b5c", "#8e3b8a", "#b8912f", "#4a6b2f", "#a4262c", "#3d6f9e"];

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
    svg += `<polyline points="${ruta}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round"/>`;
    const radio = s.puntos.length > 60 ? 1.5 : 2.5;
    for (const [x, y, p] of s.puntos) {
      svg += `<circle cx="${X(x).toFixed(1)}" cy="${Y(y).toFixed(1)}" r="${radio}" fill="${color}">` +
             `<title>[${s.id}] ${escapar(s.nombre)}\n${escapar(p)}: ${numero.format(y)}</title></circle>`;
    }
  });

  const caja = elemento("div", { class: "grafico" });
  caja.append(elemento("h4", {}, `${escapar(grafico.unidad)}${log ? " · escala logarítmica" : symlog ? " · escala logarítmica simétrica (conserva el signo)" : ""} · datos de la base (pasa el ratón por los puntos)`));
  caja.append(elemento("div", {}, `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${escapar(grafico.unidad)}">${svg}</svg>`));
  const leyenda = elemento("div", { class: "leyenda" });
  series.forEach((s, i) => {
    const etiqueta = elemento("span", {}, `[${escapar(s.id)}] ${escapar(s.nombre)}`);
    etiqueta.style.setProperty("--color", COLORES[i % COLORES.length]);
    leyenda.append(etiqueta);
  });
  caja.append(leyenda);
  return caja;
}

// --- Métricas y detalles (trazabilidad) ---------------------------------------------

function pintarMetricas(tarjeta, r) {
  const t = r.tiempos;
  const partes = [
    `Tiempo total <b>${numero.format(t.total)} s</b>`,
    `interpretar ${t.planificar ?? "–"} s · recuperar ${t.recuperar ?? "–"} s · redactar ${t.responder ?? "–"} s`,
    `tokens <b>${numero.format(r.tokens.entrada)}</b> entrada / <b>${numero.format(r.tokens.salida)}</b> salida`,
  ];
  if (r.coste != null) partes.push(`coste ≈ <b>${numero.format(r.coste * 100)}</b> céntimos de $`);
  partes.push(`modelo ${escapar(r.modelo)}`);
  $(".metricas", tarjeta).innerHTML = partes.map((p) => `<span>${p}</span>`).join("");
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
  $("#consultas").prepend(tarjeta);
  activarCitas(tarjeta);
  const respuesta = $(".respuesta", tarjeta);
  let texto = "";
  let terminado = false;
  $("#enviar").disabled = true;

  const fuente = new EventSource(`/api/preguntar?q=${encodeURIComponent(pregunta)}`);
  const cerrar = () => { terminado = true; fuente.close(); $("#enviar").disabled = false; };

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
    pintarMetricas(tarjeta, r);
    pintarDetalles(tarjeta, r);
    cerrar();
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

pintarEjemplos();
cargarEstado();
// Enlace directo a una pregunta: /?q=... (útil para preparar la demo)
const inicial = new URLSearchParams(location.search).get("q");
if (inicial) { $("#pregunta").value = inicial; preguntar(inicial); }
