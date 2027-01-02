"use strict";
/* El panel de la Fábrica de Contenido. Sin compilación: lo que se escribe es lo que se sirve. Las pantallas de siempre están
   aquí; las nuevas, en vistas/ con Preact (ver MODULOS más abajo y vistas/base.mjs). */

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const ico = (n, c = "") => `<svg class="i ${c}" aria-hidden="true"><use href="#i-${n}"/></svg>`;
let MARCA = "Fábrica de Contenido";          // la manda el servidor (nucleo.MARCA)
const logo = () => `<svg viewBox="0 0 32 32" aria-hidden="true"><use href="#i-logo"/></svg>`;

const S = {
  ini: null, videos: [], costes: null, vista: null, filtro: "todos", abierto: null, detalle: null, pestana: "progreso",
  pestanaPedida: null, detTimer: null, es: null, conectado: true, paso: 0, guionSucio: false, cuentasLocales: null, login: null,
  borrador: { ideas: [""], nichos: ["sorpresa"], ids: [1], idioma: null, modelo: null, voz: "", seguido: true, conVoz: true, perfil: "" },
  ideaSeq: 1, pensando: {}, relojIdeas: null,
  ideasHechas: [], textoDe: new Map(), nichoElegido: new Set(), indic: {}, lateralPrimera: true, dir: null,
};
const EJEMPLOS = ["Una historia curiosa de la Segunda Guerra Mundial", "El chaval que se coló en la red de la NASA",
  "El atraco más absurdo de la historia", "Un error de imprenta que hizo millonario a alguien",
  "La jugada que parecía trampa y ganó un mundial", "El invento que nació de una apuesta de bar"];
const CORRIENDO = ["trabajando", "atascado", "voz"];
const bandera = (b, c = "") => (b ? `<img class="bandera ${c}" src="/banderas/${b}.svg" alt="" decoding="async">` : "");
const chipIdioma = (v) => `<span class="chip lang" title="${esc(S.ini?.idiomas?.[v.idioma]?.nombre || "")}">${bandera(v.bandera, "mini")}${esc(v.idioma_txt)}</span>`;
const PARADA = ["detenido", "en_pausa", "interrumpido", "sin_cupo", "atascado", "borrador", "en_cola"];
const NICHO_DEF = { clave: "sorpresa", nombre: "Sorpréndeme", emoji: "🎲" };
const nicho = (k) => (S.ini?.nichos || []).find((n) => n.clave === k) || NICHO_DEF;

/* las herramientas de cada paso, con su logo (panel/web/marcas): nombre, fondo de la baldosa, fichero y si el logo la llena */
const MARCAS = {
  claude: ["Claude", "#f4f3ee", "svg"], cartesia: ["Cartesia", "#309d4b", "svg", 1], threedotjs: ["three.js", "#111", "svg"],
  hyperframes: ["HyperFrames", "#0c1a1e", "svg"],
  vastai: ["Vast.ai", "#000", "png", 1], hostinger: ["Hostinger", "#673de6", "svg"], youtubeshorts: ["Shorts", "#fff", "svg"],
  tiktok: ["TikTok", "#000", "svg"], instagram: ["Reels", "linear-gradient(45deg,#f9ce34,#ee2a7b 55%,#6228d7)", "svg"],
  facebook: ["Facebook", "#1877f2", "svg"],
};
function marca(k, conNombre = true) {
  if (k === "tu") return `<span class="marca-t"><span class="baldosa tu">${ico("usuario")}</span>${conNombre ? "<span>Tú</span>" : ""}</span>`;
  // la biblioteca de sonido viene con la fábrica (sonidos/): no es un servicio de nadie, lleva su propio icono
  if (k === "biblio") return `<span class="marca-t" title="La biblioteca de sonido de la fábrica"><span class="baldosa tu">${ico("musica")}</span>${conNombre ? "<span>Biblioteca</span>" : ""}</span>`;
  const [n, fondo, ext, llena] = MARCAS[k];
  return `<span class="marca-t" title="${n}"><span class="baldosa ${llena ? "llena" : ""}" style="background:${fondo}"><img src="/marcas/${k}.${ext}" alt="${conNombre ? "" : n}" decoding="async"></span>${conNombre ? `<span>${n}</span>` : ""}</span>`;
}

/* ------------------------------------------------------------------ movimiento */
const QUIETO = matchMedia("(prefers-reduced-motion: reduce)");
// la onda al pulsar
document.addEventListener("pointerdown", (e) => {
  const b = e.target.closest(".btn, .modelo, .segm button, .filtros button, .cuenta-op, .nicho-op, .nicho-btn, .genera-idea, .nav a, .pestanas button, .ejemplos button");
  if (!b || b.disabled || QUIETO.matches) return;
  const r = b.getBoundingClientRect(), d = Math.max(r.width, r.height) * 2.2;
  const o = document.createElement("span");
  o.className = "onda";
  o.style.cssText = `width:${d}px;height:${d}px;left:${e.clientX - r.left - d / 2}px;top:${e.clientY - r.top - d / 2}px`;
  b.append(o);
  setTimeout(() => o.remove(), 700);
}, { passive: true });
// la luz que sigue al ratón por las tarjetas
let _luz = 0;
document.addEventListener("pointermove", (e) => {
  if (e.pointerType !== "mouse" || _luz) return;
  const el = e.target.closest(".luz"); if (!el) return;
  _luz = requestAnimationFrame(() => {
    _luz = 0;
    const r = el.getBoundingClientRect();
    el.style.setProperty("--mx", `${e.clientX - r.left}px`); el.style.setProperty("--my", `${e.clientY - r.top}px`);
  });
}, { passive: true });
// la píldora que se desliza hasta la opción elegida (menú, idiomas, filtros, pestañas)
function indicador(cont, sel, clave) {
  if (!cont) return;
  const act = cont.querySelector(sel);
  let ind = cont.querySelector(":scope > .indic");
  const antes = S.indic[clave];
  if (!ind) {
    ind = document.createElement("span"); ind.className = "indic"; cont.prepend(ind);
    if (antes) { ind.style.transition = "none"; Object.assign(ind.style, antes); void ind.offsetWidth; ind.style.transition = ""; }
  }
  if (!act) { ind.style.opacity = "0"; return; }
  const raya = cont.classList.contains("pestanas");
  const pos = { transform: `translate(${act.offsetLeft}px, ${raya ? act.offsetTop + act.offsetHeight - 2 : act.offsetTop}px)`,
    width: act.offsetWidth + "px", height: (raya ? 2 : act.offsetHeight) + "px", opacity: "1" };
  Object.assign(ind.style, pos);
  S.indic[clave] = pos;
}
function indicadores() {
  indicador($(".nav"), "a.activo", "nav");
  indicador($("#filtros"), "button.si", "filtros"); indicador($(".pestanas"), "button.si", "pestanas");
}
// las barras por tramos (las fases de un vídeo, los pasos de la bienvenida) llevan un solo degradado, de punta a punta:
// cada tramo pinta la parte que le toca (su sitio en la barra, en --x, sobre el ancho de toda la barra, --bw)
function continuo(raiz = document) {
  $$(".fasebar, .asistente .pasos", raiz).forEach((bar) => {
    const tramos = [...bar.children].filter((x) => x.tagName === "I");
    if (!tramos.length) return;
    const ini = tramos[0].offsetLeft, fin = tramos[tramos.length - 1].offsetLeft + tramos[tramos.length - 1].offsetWidth;
    if (fin <= ini) return;
    bar.style.setProperty("--bw", `${fin - ini}px`);
    tramos.forEach((t) => t.style.setProperty("--x", `${t.offsetLeft - ini}px`));
  });
}
window.addEventListener("resize", () => requestAnimationFrame(() => { indicadores(); continuo(); mideCabecera(); ajustaLateral(); }));
// las cifras que cambian cuentan hasta su valor
const _nums = new Map();
function animaNumeros(raiz) {
  $$("[data-num]", raiz).forEach((el) => {
    const k = el.dataset.num, v = +el.dataset.v, f = el.dataset.f || "usd";
    const antes = _nums.has(k) ? _nums.get(k) : 0;
    _nums.set(k, v);
    if (QUIETO.matches || antes === v || !isFinite(v)) return;
    const fmt = (x) => (f === "pct" ? pct(x, +el.dataset.d || 0) : f === "int" ? entero(x) : usd(x, el.dataset.d != null ? +el.dataset.d : undefined));
    const t0 = performance.now(), D = 800;
    const paso = (t) => { const p = Math.min(1, (t - t0) / D), e = 1 - Math.pow(1 - p, 3); el.textContent = fmt(antes + (v - antes) * e); if (p < 1 && el.isConnected) requestAnimationFrame(paso); };
    requestAnimationFrame(paso);
  });
}
const num = (k, v, f = "usd", d) => `data-num="${k}" data-v="${v ?? ""}" data-f="${f}"${d != null ? ` data-d="${d}"` : ""}`;
// chispas: cuando sale algo bien
function chispas(el, n = 16) {
  if (QUIETO.matches || !el?.isConnected) return;
  const r = el.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
  const colores = ["var(--acento)", "var(--acento-2)", "#ffd08a", "var(--apoyo)", "var(--fuerte)"];   // los de la marca (app.css :root)
  for (let i = 0; i < n; i++) {
    const s = document.createElement("i");
    s.className = "chispa";
    const a = (Math.PI * 2 * i) / n + Math.random() * 0.4, d = 38 + Math.random() * 46;
    Object.assign(s.style, { left: cx + "px", top: cy + "px", background: colores[i % colores.length] });
    document.body.append(s);
    s.animate([{ transform: "translate(-50%,-50%) scale(1)", opacity: 1 },
      { transform: `translate(calc(-50% + ${Math.cos(a) * d}px), calc(-50% + ${Math.sin(a) * d}px)) scale(.15)`, opacity: 0 }],
    { duration: 620 + Math.random() * 260, easing: "cubic-bezier(.2,.8,.2,1)" }).finished.then(() => s.remove());
  }
}
const ajustaAlto = (ta) => { ta.style.height = "auto"; ta.style.height = Math.min(ta.scrollHeight + 2, 440) + "px"; };
// el texto que llega, como si se escribiera
async function escribe(ta, texto) {
  if (QUIETO.matches) { ta.value = texto; ajustaAlto(ta); return; }
  const trozos = texto.split(/(\s+)/), paso = Math.max(1, Math.ceil(trozos.length / 50));
  ta.value = "";
  for (let i = 0; i < trozos.length; i += paso) {
    ta.value += trozos.slice(i, i + paso).join("");
    ajustaAlto(ta);
    await new Promise((r) => setTimeout(r, 16));
  }
}

/* ------------------------------------------------------------------ API */
class ErrorApi extends Error {}
async function api(ruta, cuerpo) {
  const op = { credentials: "same-origin", headers: {} };
  if (cuerpo !== undefined) {
    op.method = "POST";
    op.headers = { "Content-Type": "application/json", "X-Nocturno": "1" };
    op.body = JSON.stringify(cuerpo);
  }
  let r;
  try { r = await fetch(ruta, op); } catch { throw new ErrorApi("No hay conexión con el panel. ¿Sigue encendido?"); }
  if (r.status === 401 && !/\/api\/(entrar|contrasena)/.test(ruta)) { pintaEntrada(); throw new ErrorApi("Hace falta entrar"); }
  let d = {};
  try { d = await r.json(); } catch { /* sin cuerpo */ }
  if (!r.ok || d.ok === false) { const e = new ErrorApi(d.error || `Error ${r.status}`); e.datos = d; throw e; }
  return d;
}

/* ------------------------------------------------------------------ formatos */
const usd = (n, dec) => {
  if (n == null || isNaN(n)) return "—";
  const d = dec ?? (Math.abs(n) >= 100 ? 0 : Math.abs(n) >= 10 ? 1 : 2);
  return n.toLocaleString("es-ES", { minimumFractionDigits: d, maximumFractionDigits: d }) + " $";
};
const pct = (n, d = 0) => (n == null || isNaN(n) ? "—" : n.toLocaleString("es-ES", { maximumFractionDigits: d }) + " %");
const entero = (n) => Math.round(n ?? 0).toLocaleString("es-ES");
const dec = (n, d = 1) => (+n || 0).toLocaleString("es-ES", { minimumFractionDigits: d, maximumFractionDigits: d });
function dur(min) {
  if (min == null) return "—";
  min = Math.round(min);
  if (min < 1) return "menos de 1 min";
  if (min < 60) return `${min} min`;
  const h = Math.floor(min / 60), m = min % 60;
  return m ? `${h} h ${m} min` : `${h} h`;
}
function hace(ts) {
  if (!ts) return "";
  const s = Date.now() / 1000 - ts;
  if (s < 45) return "ahora mismo";
  if (s < 3600) return `hace ${Math.round(s / 60)} min`;
  if (s < 86400) return `hace ${Math.round(s / 3600)} h`;
  const d = Math.round(s / 86400);
  return d === 1 ? "ayer" : `hace ${d} días`;
}
const haceSeg = (s) => (s == null ? "" : s < 60 ? `hace ${Math.max(1, Math.round(s))} s` : s < 3600 ? `hace ${Math.round(s / 60)} min` : `hace ${Math.round(s / 3600)} h`);
// La hora de 12 con «a. m.» / «p. m.», que es como la dicen Claude y el sistema; el espacio fino que mete el navegador se
// cambia por uno normal para que no parta raro
const hora12 = (d) => d.toLocaleTimeString("es-ES", { hour: "numeric", minute: "2-digit", hour12: true }).replace(/[\u202f\u00a0]/g, " ");
function cuando(ts) {
  if (!ts) return "—";
  const d = new Date(Math.round(ts / 60) * 60000), hoy = new Date();
  const hm = hora12(d), art = d.getHours() % 12 === 1 ? "la" : "las";      // «a la 1:40», «a las 2:15»
  const soloDia = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate());
  const dias = Math.round((soloDia(d) - soloDia(hoy)) / 86400000);
  if (dias === 0) return `hoy a ${art} ${hm}`;
  if (dias === 1) return `mañana a ${art} ${hm}`;
  // el cupo semanal vuelve a cero a varios días vista: dentro de la semana basta el día («el lunes»), y más allá, la fecha
  if (dias > 1 && dias < 7) return `el ${d.toLocaleDateString("es-ES", { weekday: "long" })} a ${art} ${hm}`;
  return `el ${d.toLocaleDateString("es-ES", { day: "numeric", month: "long" })} a ${art} ${hm}`;
}
function falta(ts) {
  let s = ts - Date.now() / 1000;
  if (s <= 0) return "ya";
  const d = Math.floor(s / 86400); s -= d * 86400;
  const h = Math.floor(s / 3600), m = Math.floor((s - h * 3600) / 60);
  return d ? `${d} d ${h} h` : h ? `${h} h ${m} min` : `${Math.max(1, m)} min`;
}
const durCorta = (min) => (min == null ? "" : min < 1 ? "<1 min" : dur(min));
// las horas, siempre en el reloj de quien mira (el servidor manda instantes, no horas ya escritas en su huso)
const hora = (ts) => (ts ? new Date(ts * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "");
// el día de una hora que ya se dice: hoy, mañana, ayer o «3 ene»
function diaDe(ts) {
  const d = new Date(ts * 1000), hoy = new Date(), solo = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate());
  const n = Math.round((solo(d) - solo(hoy)) / 86400000);
  return { "-1": "ayer", 0: "hoy", 1: "mañana" }[n] ?? d.toLocaleDateString("es-ES", { day: "numeric", month: "short" });
}
const horaFin = (min) => new Date(Date.now() + min * 60000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

/* ------------------------------------------------------------------ arranque y puerta */
document.addEventListener("DOMContentLoaded", arranca);
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if ($(".menu-nichos")) return cierraNichos();
  if ($(".menu-idiomas")) return cierraIdiomas();
  if ($(".lupa")) return $(".lupa").remove();
  if ($(".pregunta")) return $(".pregunta").click();
  if (S.abierto) cierraDetalle();
});

async function arranca() {
  // un enlace de alta de antes (?alta=…) sigue abriendo: se quita de la barra, ya no hace falta
  if (new URLSearchParams(location.search).has("alta")) history.replaceState(null, "", location.pathname + location.hash);
  let s;
  try {
    s = await (await fetch("/api/sesion", { credentials: "same-origin" })).json();
  } catch {
    return puerta(`<div class="aviso rojo">${ico("alerta")}<div>El panel no contesta. Comprueba que el servidor está encendido y recarga.</div></div>`);
  }
  if (s.marca) { MARCA = s.marca; document.title = MARCA; }
  if (!s.configurado) return pintaAlta();
  if (!s.dentro) return pintaEntrada();
  await entra();
}

function puerta(contenido) {
  if (S.es) { S.es.close(); S.es = null; }
  clearInterval(S.detTimer);
  $("#raiz").innerHTML = `<div class="puerta"><div class="caja tarjeta"><div class="logo-grande">${logo()}</div>
    <h1>${esc(MARCA)}</h1><p>Vídeos cortos con IA mientras duermes</p>${contenido}</div></div>`;
}

// La primera vez (aún no hay contraseña): entrar por la dirección de siempre lleva aquí, a crearla
function pintaAlta() {
  puerta(`<form id="f" autocomplete="on">
    <div class="campo"><label for="a">Crea tu contraseña</label><input class="entrada" id="a" type="password" minlength="8" autocomplete="new-password" required placeholder="8 caracteres o más"></div>
    <div class="campo"><label for="b">Repítela</label><input class="entrada" id="b" type="password" autocomplete="new-password" required></div>
    <button class="btn prim">Crear y entrar ${ico("flecha")}</button><div class="err" id="e" role="alert"></div></form>`);
  $("#a").focus();
  $("#f").onsubmit = async (ev) => {
    ev.preventDefault();
    if ($("#a").value !== $("#b").value) return ($("#e").textContent = "Las dos contraseñas no coinciden");
    try { await api("/api/alta", { clave: $("#a").value }); await entra(); }
    catch (e) { if (e.message === "La contraseña ya está creada") return arranca(); $("#e").textContent = e.message; }
  };
}

function pintaEntrada() {
  puerta(`<form id="f"><div class="campo"><label for="a">Contraseña</label><input class="entrada" id="a" type="password" autocomplete="current-password" required></div>
    <button class="btn prim">Entrar ${ico("flecha")}</button><div class="err" id="e" role="alert"></div></form>`);
  $("#a").focus();
  $("#f").onsubmit = async (ev) => {
    ev.preventDefault();
    const b = $("#f button"); b.disabled = true;
    try { await api("/api/entrar", { clave: $("#a").value }); await entra(); } catch (e) { $("#e").textContent = e.message; b.disabled = false; }
  };
}

async function entra() {
  S.ini = await api("/api/inicio");
  S.codigo = S.ini.codigo;
  if (S.ini.marca) MARCA = S.ini.marca;
  S.videos = S.ini.videos; S.costes = S.ini.costes;
  const p = S.ini.ajustes.produccion;
  // el perfil (el último con el que se encargó) pone el idioma, su voz y el modelo; lo demás, lo último que se eligió
  const pf = perfilDe(S.borrador.perfil || p.perfil);
  if (pf && !S.borrador.perfil) { Object.assign(S.borrador, { perfil: pf.id, idioma: pf.idioma, modelo: pf.modelo, esfuerzo: pf.esfuerzo, ...repartoDelPerfil(pf), estilo: pf.estilo || "2d", principales: [...(pf.principales || [])] }); nichosDelPerfil(pf); }
  S.borrador.idioma = S.borrador.idioma || p.idioma;
  S.borrador.modelo = S.borrador.modelo || p.modelo;
  S.borrador.esfuerzo = S.borrador.esfuerzo || p.esfuerzo || "high";
  S.borrador.voz = S.borrador.voz || (p.voces || {})[S.borrador.idioma] || "";
  S.borrador.seguido = !p.revisar; S.borrador.conVoz = p.revisar_voz !== false;
  // si el modelo del perfil no entra en el plan de la cuenta (Fable con Pro), el Estudio empieza con el primero que sí
  if (S.borrador.modelo && fueraDelPlan(S.borrador.modelo)) S.borrador.modelo = Object.keys(S.ini.modelos).find((k) => !fueraDelPlan(k)) || S.borrador.modelo;
  if (location.search) history.replaceState(null, "", "/" + location.hash);
  pintaApp();
  conecta();
  S.vista = null;
  ruta();
  window.onhashchange = ruta;
  if (!S.ini.onboarding.hecho) abreBienvenida(0);
  sincronizaEmpuje();
}

async function refresca() {
  try {
    const d = await api("/api/inicio");
    if (d.codigo && S.codigo && d.codigo !== S.codigo) nuevaVersion();
    Object.assign(S.ini, d);
    S.videos = d.videos; S.costes = d.costes;
    alVideos(); alCostes();
  } catch { /* lo intentarán los eventos */ }
}
// El servidor se ha actualizado (fabrica actualizar: el panel se reinicia y los eventos se reconectan) y esta pestaña, o la
// app instalada, sigue con el código de antes. Se recarga sola cuando no molesta: al cambiar de pantalla o con la pestaña
// escondida; nunca a mitad de escribir una idea.
function nuevaVersion() {
  if (S.recargar) return;
  S.recargar = true;
  if (document.hidden) return location.reload();
  document.addEventListener("visibilitychange", () => { if (document.hidden) location.reload(); });
}

/* ------------------------------------------------------------------ los personajes, en pequeño */
// Mientras uno no tiene retrato (lo hace Blender), un busto con su piel, su pelo y su ropa. `c`: colores() de principales.py
function busto(c = {}) {
  const hex = (x, d) => (/^#[0-9a-f]{6}$/i.test(x || "") ? x : d);
  const piel = hex(c.piel, "#c9a083"), pelo = hex(c.pelo, "#3a2a22"), ropa = hex(c.ropa, "#5b6b82"), p = c.peinado;
  const detras = p === "largo" ? `<path d="M15 47c-3-20 2-36 17-36s20 16 17 36c-6 4-28 4-34 0z" fill="${pelo}"/>`
    : p === "rizado" ? `<g fill="${pelo}"><circle cx="20" cy="22" r="9"/><circle cx="32" cy="16" r="10"/><circle cx="44" cy="22" r="9"/><circle cx="17" cy="33" r="8"/><circle cx="47" cy="33" r="8"/><circle cx="19" cy="43" r="7"/><circle cx="45" cy="43" r="7"/></g>`
    : p === "coleta" ? `<path d="M43 20c9 3 10 17 5 26-4-2-7-12-7-20z" fill="${pelo}"/>` : "";
  const encima = p === "calvo" ? "" : `<path d="M20.5 30c-1-13 4-18 11.5-18s12.5 5 11.5 18c-2-6-5-9-8-10-4 2-11 2-15 10z" fill="${pelo}"/>`;
  return `<svg viewBox="0 0 64 64" aria-hidden="true">${detras}<path d="M8 64c1-11 10-15 24-15s23 4 24 15z" fill="${ropa}"/><path d="M27 40h10v9c-2 4-8 4-10 0z" fill="${piel}"/>
    <ellipse cx="32" cy="31" rx="11" ry="13.5" fill="${piel}"/>${encima}${c.gafas ? `<g fill="none" stroke="#1c1e27" stroke-width="1.6"><rect x="22.5" y="29" width="8" height="6" rx="2"/><rect x="33.5" y="29" width="8" height="6" rx="2"/><path d="M30.5 31h3"/></g>` : ""}</svg>`;
}
// Y un muñeco (herramientas/munecos.py) al que aún no se le ha hecho la foto: su cabeza de trapo, con sus orejas, su cresta y el color de sus ojos
function deTrapo(c = {}) {
  const hex = (x, d) => (/^#[0-9a-f]{6}$/i.test(x || "") ? x : d);
  const uno = hex(c.piel, "#8a7fb5"), dos = hex(c.pelo, uno), claro = hex(c.claro, "#f2e6d4"), iris = hex(c.iris, "#f2a22b"), ropa = hex(c.ropa, dos), o = c.orejas;
  const orejas = o === "punta" ? `<path d="M15 28 17 7l13 10zM49 28 47 7 34 17z" fill="${uno}"/>`
    : o === "largas" ? `<path d="M20 23C12 15 13 3 18 2c6 1 9 9 9 17zM44 23c8-8 7-20 2-21-6 1-9 9-9 17z" fill="${uno}"/>`
    : o === "redondas" ? `<g fill="${uno}"><circle cx="18" cy="19" r="7.5"/><circle cx="46" cy="19" r="7.5"/></g>`
    : ["caidas", "dispares", "viento"].includes(o) ? `<path d="M18 20C7 19 5 34 9 42c6 1 10-6 11-14zM46 20c11-1 13 14 9 22-6 1-10-6-11-14z" fill="${dos}"/>` : "";
  const plumas = ["abanico", "penacho"].includes(c.copete) ? `<path d="M27 19C20 13 20 6 23 4c5 3 7 9 7 14zM32 18c-2-8 0-14 2-16 4 5 4 11 2 16zM37 19c2-7 6-11 9-11 1 5-2 10-6 13z" fill="${ropa}"/>` : "";
  const boca = ["gancho", "ancho"].includes(c.muneco) ? `<path d="M25 40c3-4 11-4 14 0-2 6-12 6-14 0z" fill="${ropa}"/>` : `<ellipse cx="32" cy="42" rx="8.5" ry="5.6" fill="${claro}"/><path d="M29 39.6h6l-3 3z" fill="${dos}"/>`;
  return `<svg viewBox="0 0 64 64" aria-hidden="true">${orejas}${plumas}<path d="M11 64c1-10 9-14 21-14s20 4 21 14z" fill="${uno}"/><ellipse cx="32" cy="63" rx="9" ry="8" fill="${claro}"/><ellipse cx="32" cy="34" rx="18.5" ry="17" fill="${uno}"/>
    <path d="M32 17.5v8" stroke="${claro}" stroke-width="1.2" stroke-dasharray="2 1.6"/><g fill="#fffaf0"><circle cx="25" cy="32" r="6"/><circle cx="39" cy="32" r="6"/></g><g fill="${iris}"><circle cx="25.4" cy="32.3" r="3.8"/><circle cx="38.6" cy="32.3" r="3.8"/></g>
    <g fill="#1c1e27"><circle cx="25.6" cy="32.4" r="2"/><circle cx="38.4" cy="32.4" r="2"/></g>${boca}</svg>`;
}
const retrato = (x) => (x?.foto ? `<img src="/api/${x.tipo === "muneco" ? "munecos" : "principales"}/foto/${encodeURIComponent(x.id)}?v=${+x.foto}" alt="" loading="lazy">` : x?.tipo === "muneco" && !x.colores?.persona ? deTrapo(x.colores) : busto(x?.colores));
// con qué acento habla un personaje en un idioma: quien es de otro país suena a su tierra en todos los vídeos (munecos.acento_de)
const acentoDe = (x, i) => (x?.acentos || []).find((a) => a.split("-")[0] === String(i).split("-")[0]) || i;

/* ------------------------------------------------------------------ vistas en módulos (Preact) */
// Las vistas nuevas no se escriben aquí: cada una es un fichero de vistas/ hecho con Preact (vistas/base.mjs dice cómo) y
// una línea en MODULOS: «ruta: { titulo, icono (del sprite de index.html), modulo (vistas/<modulo>.mjs) }». Sale en la
// navegación antes de Ajustes, se carga la primera vez que se entra y se desmonta al irse a otra pestaña.
const MODULOS = {
  configuracion: { titulo: "Configuración", icono: "capas", modulo: "configuracion" },
  personajes: { titulo: "Personajes", icono: "usuario", modulo: "personajes", movil: false },
  escenarios: { titulo: "Escenarios", icono: "cubo", modulo: "escenarios", movil: false },
  aprendizaje: { titulo: "Aprendizaje", icono: "chispa", modulo: "aprendizaje", movil: false },
  ayuda: { titulo: "Ayuda", icono: "libro", modulo: "ayuda", movil: false },    // en el móvil no cabe: se llega desde Ajustes
};
const OYENTES = new Set();
const CONTEXTO = {
  api, tostada, esc,
  pregunta,                                                       // el cuadro de «¿seguro?» de siempre (titulo, texto, si, peligro, foto) → Promise<bool>
  usaEscenario,                                                   // lo deja elegido en el Estudio y va allí
  aviso: (texto, tono = "info") => tostada(esc(texto), tono),     // un texto cualquiera (tostada() recibe HTML)
  refresca,                                                    // vuelve a pedir /api/inicio (los perfiles del Estudio, por ejemplo)
  estado: () => S,
  retrato,                                                     // el retrato de un personaje, o su dibujo si aún no lo tiene (HTML)
  alCambiar: (fn) => { OYENTES.add(fn); return () => OYENTES.delete(fn); },
};
let montado = null;                                   // { m, el }: la vista en módulo que está en pantalla
function avisaModulos(que) {
  OYENTES.forEach((fn) => { try { fn(que); } catch (e) { console.error(e); } });
}
function desmontaModulo() {
  if (!montado) return;
  try { montado.m.desmonta?.(montado.el); } catch (e) { console.error(e); }
  montado = null;
}
async function montaModulo(vista) {
  const el = $("#vista");
  el.className = "app ancho modulo";
  el.innerHTML = `<section><p class="nota">Cargando…</p></section>`;
  let m;
  try { m = await import(`/vistas/${MODULOS[vista].modulo}.mjs`); } catch (e) {
    console.error(e);
    if (S.vista === vista) el.innerHTML = `<section><p class="nota">No se ha podido cargar esta pantalla. Recarga la página.</p></section>`;
    return;
  }
  if (S.vista !== vista) return;                      // se fue a otra pestaña mientras cargaba
  el.innerHTML = "";
  montado = { m, el };
  m.monta(el, CONTEXTO);
}

/* ------------------------------------------------------------------ claro u oscuro (tema.js) */
// el botón de la barra de arriba va pasando por las tres: lo que diga el dispositivo, claro y oscuro
const SIGUIENTE_TEMA = { sistema: "claro", claro: "oscuro", oscuro: "sistema" };
function pintaTema() {
  const b = $("#temaBtn"); if (!b || !window.TEMA) return;
  const p = TEMA.pref(), txt = { sistema: "Como el dispositivo", claro: "Modo claro", oscuro: "Modo oscuro" }[p];
  b.innerHTML = ico({ sistema: "sistema", claro: "sol", oscuro: "luna" }[p]);
  b.title = `${txt} · cambiar a ${{ sistema: "claro", claro: "oscuro", oscuro: "como el dispositivo" }[p]}`;
  b.setAttribute("aria-label", `Apariencia: ${txt.toLowerCase()}. Cambiar`);
}
document.addEventListener("fabrica:tema", pintaTema);

/* ------------------------------------------------------------------ esqueleto y rutas */
function pintaApp() {
  const enlaces = [["", "inicio", "Estudio"], ["videos", "film", "Tus vídeos"], ["gasto", "grafica", "Gasto"],
    ...Object.entries(MODULOS).map(([r, m]) => [r, m.icono, m.titulo, m.movil === false]), ["ajustes", "ajustes", "Ajustes"]];
  $("#raiz").innerHTML = `
    <header class="top">
      <a class="marca" href="#/"><span class="logo">${logo()}</span><span><b>${esc(MARCA)}</b><small>${esc(S.ini.lema)}</small></span></a>
      <nav class="nav">${enlaces.map(([r, i, t]) => `<a href="#/${r}" data-r="${r}" title="${t}" aria-label="${t}">${ico(i)}<span class="nav-txt">${t}</span></a>`).join("")}</nav>
      <div class="der"><button type="button" class="tema-btn" id="temaBtn"></button><span class="pulso" id="pulso"></span><span class="mini-cupo" id="miniCupo" title="Tu uso de Claude esta semana"></span></div>
    </header>
    <main id="vista"></main>
    <nav class="nav-movil">${enlaces.filter((x) => !x[3]).map(([r, i, t]) => `<a href="#/${r}" data-r="${r}">${ico(i)}${t}</a>`).join("")}</nav>
    <div id="capaDetalle"></div><div id="capaBienvenida"></div>`;
  $("#miniCupo").onclick = () => (location.hash = "#/gasto");
  $("#temaBtn").onclick = () => TEMA.pon(SIGUIENTE_TEMA[TEMA.pref()] || "sistema");
  pintaTema();
  pintaTop();
  mideCabecera();
}
// lo que mide la cabecera, a una variable de CSS: las vistas que llenan la ventana (el Estudio, Gasto) descuentan justo eso
function mideCabecera() {
  const t = $(".top"); if (!t) return;
  document.documentElement.style.setProperty("--alto-top", Math.ceil(t.getBoundingClientRect().height) + "px");
}

function ruta() {
  if (S.recargar) return location.reload();          // hay código nuevo: la pantalla a la que se va ya sale con él
  const [r, arg] = location.hash.replace(/^#\/?/, "").split("/");
  // la ficha de un vídeo se abre encima de la pestaña en la que se estuviera (y al cerrarla se vuelve a ella)
  const vista = r === "gasto" ? "gasto" : r === "ajustes" ? "ajustes" : r === "videos" ? "videos" : r === "v" ? (S.vista || "estudio")
    : Object.hasOwn(MODULOS, r) ? r : "estudio";
  $$(".nav a, .nav-movil a").forEach((a) => a.classList.toggle("activo", a.dataset.r === (vista === "estudio" ? "" : vista)));
  indicador($(".nav"), "a.activo", "nav");
  if (S.vista !== vista) {
    const antes = S.vista;
    S.vista = vista;
    const pinta = () => {
      if (S.vista !== vista) return;
      desmontaModulo();
      if (MODULOS[vista]) montaModulo(vista);
      else if (vista === "estudio") vistaEstudio(); else if (vista === "videos") vistaVideos(); else if (vista === "gasto") vistaGasto(); else vistaAjustes();
      window.scrollTo({ top: 0 });
    };
    if (antes && document.startViewTransition && !QUIETO.matches) document.startViewTransition(pinta); else pinta();
  }
  if (r === "v" && arg) abreDetalle(decodeURIComponent(arg)); else if (S.abierto) cierraDetalle(false);
}

function pintaTop() {
  const p = $("#pulso"); if (!p) return;
  const corr = S.videos.filter((v) => CORRIENDO.includes(v.estado)).length;
  const rev = S.videos.filter((v) => ["revision", "permiso"].includes(v.estado)).length;
  const cola = S.videos.filter((v) => v.estado === "en_cola").length;
  // el texto, aparte: en una pantalla mediana se queda el punto y el texto va en su `title`
  const [punto, txt] = !S.conectado ? ["rojo", "Sin conexión con el panel"]
    : corr ? ["vivo", `${corr} ${corr === 1 ? "vídeo trabajando" : "vídeos trabajando"}${cola ? ` · ${cola} en cola` : ""}`]
    : rev ? ["amar", `${rev} para revisar`] : ["", "Todo en calma"];
  p.innerHTML = `<span class="punto ${punto}"></span><span class="pulso-txt">${esc(txt)}</span>`;
  p.title = txt;
  const c = S.costes?.claude;
  const m = $("#miniCupo");
  const mv = modeloVisto(), bm = (c?.barras || []).find((b) => b.clave === S.ini.modelos[mv]?.cupo);
  m.innerHTML = bm ? `<span>${esc(S.ini.modelos[mv].nombre)}</span><span class="mb"><i style="width:${Math.min(100, bm.pct)}%"></i></span><b class="num">${pct(bm.pct)}</b><span class="faint">esta semana</span>`
    : `${ico("info")}<span>${c?.sin_cuenta ? "Conecta Claude" : "Uso de Claude"}</span>`;
  m.title = bm ? `Tu uso semanal de Claude con ${S.ini.modelos[mv].nombre}` : "Tu uso de Claude";
  const n = corr + rev;
  document.title = n ? `(${n}) ${MARCA}` : MARCA;
}

/* ------------------------------------------------------------------ eventos en vivo */
function conecta() {
  if (S.es) S.es.close();
  const es = new EventSource("/api/eventos");
  S.es = es;
  es.addEventListener("videos", (e) => { S.videos = JSON.parse(e.data); alVideos(); avisaModulos("videos"); });
  es.addEventListener("costes", (e) => { S.costes = JSON.parse(e.data); alCostes(); avisaModulos("costes"); });
  es.addEventListener("aviso", (e) => {
    const a = JSON.parse(e.data);
    const v = S.videos.find((x) => x.nombre === a.video);
    tostada(`<b>${esc(v ? recorta(v.titulo, 60) : a.video)}</b><br>${esc(a.texto)}`, a.tono, () => (location.hash = "#/v/" + a.video));
    notifica(v ? v.titulo : MARCA, a.texto, a.tono);
  });
  es.onopen = () => { if (!S.conectado) { S.conectado = true; pintaTop(); refresca(); } };
  es.onerror = () => { S.conectado = false; pintaTop(); };
}
function alVideos() {
  pintaTop();
  if (S.vista === "estudio" || S.vista === "videos") { pintaLista(); pintaFiltros(); pintaAvisos(); }
  if (S.vista === "gasto") pintaTablaGasto();
}
function alCostes() {
  pintaTop();
  if (S.vista === "estudio") { pintaLateral(); pintaAvisos(); actualizaModelos(); }
  if (S.vista === "gasto") vistaGasto(true);
}
// el modelo cuyo uso se enseña arriba y en «Te da para»: el elegido para el próximo vídeo (o el que se mire un momento)
const modeloVisto = () => (S.modeloVisto && S.ini.modelos[S.modeloVisto] ? S.modeloVisto : (S.ini.modelos[S.borrador.modelo] ? S.borrador.modelo : Object.keys(S.ini.modelos)[0]));
const recorta = (t, n) => (t && t.length > n ? t.slice(0, n - 1) + "…" : t || "");

/* ------------------------------------------------------------------ estudio */
function vistaEstudio() {
  $("#vista").className = "app estudio";
  $("#vista").innerHTML = `<section>
      <div class="avisos" id="avisos"></div>
      <div class="tarjeta compositor entra" id="comp"></div>
      <a class="te-da-movil" id="teDaMovil" href="#/gasto"></a>
      <div class="barra-lista" id="barraMarcha" hidden><h2>En marcha</h2><span class="n-marcha num" id="nMarcha"></span><a class="ver-todos" id="verTodos" href="#/videos"></a></div>
      <div class="lista" id="lista"></div>
    </section>
    <aside class="lateral" id="lateral"></aside>`;
  S.lateralPrimera = true; S.listaPrimera = true;
  pintaCompositor(); pintaAvisos(); pintaLista(); pintaLateral();
  S.listaPrimera = false;
  document.fonts?.ready.then(() => { mideCabecera(); ajustaLateral(); });      // con la letra ya cargada, las medidas buenas
  if (S.enfocaIdea) { S.enfocaIdea = false; setTimeout(() => $("textarea[data-i='0']")?.focus(), 80); }   // se viene de «Nuevo vídeo»
}
// todos los vídeos, en cuadrícula: los hechos y los que se están haciendo
function vistaVideos() {
  $("#vista").className = "app ancho videos";
  $("#vista").innerHTML = `<section>
      <div class="barra-lista"><h1 class="grande">Tus vídeos</h1><div class="filtros" id="filtros" role="tablist"></div><a class="btn prim peq nuevo-video" href="#/">${ico("mas")}Nuevo vídeo</a></div>
      <div class="lista" id="lista"></div>
    </section>`;
  S.listaPrimera = true;
  pintaFiltros(); pintaLista();
  S.listaPrimera = false;
  $(".nuevo-video").onclick = () => { S.enfocaIdea = true; };          // al Estudio, con el cursor ya en la caja de la idea
}

// lo que falta por conectar; con `b`, el encargo del Estudio, solo lo que le hace falta a ese: un «3D realista» que se pinta en este ordenador no alquila nada
function faltan(b) {
  const o = S.ini.onboarding, solo = b?.estilo === "realista" && perfilActivo()?.pintar !== "maquinas";
  return [!o.claude && "Claude", !o.cartesia && "Cartesia", !o.vast && !solo && "Vast.ai"].filter(Boolean);
}

// un perfil de canal por su id (o el primero, el principal): lo que el Estudio sabe de él (servidor.resumen_perfil)
const perfilDe = (id) => (S.ini.perfiles || []).find((x) => x.id === id) || (S.ini.perfiles || [])[0] || null;
// el nicho con el que empieza la idea i: las categorías del perfil, por turnos (como hace la programación); sin ninguna,
// Sorpréndeme. Antes salía siempre Sorpréndeme aunque el perfil tuviera Finanzas e Historia
function nichoInicial(i, pf = perfilDe(S.borrador.perfil)) {
  const c = (pf?.categorias || []).filter((k) => (S.ini.nichos || []).some((n) => n.clave === k));
  return c.length ? c[i % c.length] : "sorpresa";
}
// las ideas aún vacías toman el nicho del perfil; las que ya tienen texto o un nicho elegido a mano se quedan como están
const nichosDelPerfil = (pf) => { const b = S.borrador; b.nichos = b.ideas.map((t, i) => (String(t).trim() || S.nichoElegido.has(b.ids?.[i]) ? b.nichos[i] || "sorpresa" : nichoInicial(i, pf))); };
function eligePerfil(id) {
  const pf = perfilDe(id); if (!pf) return;
  Object.assign(S.borrador, { perfil: pf.id, idioma: pf.idioma, modelo: fueraDelPlan(pf.modelo) ? S.borrador.modelo : pf.modelo, esfuerzo: pf.esfuerzo || S.borrador.esfuerzo,
    ...repartoDelPerfil(pf), estilo: pf.estilo || "2d", principales: [...(pf.principales || [])], guardar: {} });
  nichosDelPerfil(pf);
  recuerda({ perfil: pf.id });
  pintaCompositor(); pintaLateral(); pintaTop();
}

// revisar el guion: solo el texto (la voz se graba al aprobarlo) o el texto con su voz
const htmlRevQue = () => [["texto", "Solo texto", "Escribe el guion y se para. No gasta en la voz: se graba cuando lo apruebes"], ["voz", "Texto y voz", "Escribe el guion, graba la voz y se para, para que lo oigas"]]
  .map(([k, t, que]) => { const si = (k === "voz") === S.borrador.conVoz; return `<button type="button" role="radio" data-rev="${k}" class="${si ? "si" : ""}" aria-checked="${si}" title="${que}">${t}</button>`; }).join("");
function pintaCompositor() {
  const b = S.borrador, I = S.ini;
  // cada idea lleva un número propio que no cambia aunque se añadan o se quiten otras: por él se sabe cuál está pensando
  if (!b.ids || b.ids.length !== b.ideas.length) b.ids = b.ideas.map(() => ++S.ideaSeq);
  $("#comp").innerHTML = `
    <div class="comp-cab"><h2>¿Qué vídeo hacemos hoy?</h2>
      <div class="sel-pop" id="selPerfil"><button type="button" class="idioma-btn sel-btn" id="perfilBtn" aria-haspopup="dialog" aria-expanded="false" title="El perfil del canal: lo que lleva el vídeo de partida">${htmlBtnPerfil()}</button></div></div>
    <div class="ideas" id="ideas">${b.ideas.map(htmlIdea).join("")}</div>
    <div class="comp-barra">
      <div class="sel-idioma" id="selIdioma"><button type="button" class="idioma-btn" id="idiomaBtn" aria-haspopup="listbox" aria-expanded="false" title="Idioma del vídeo">${htmlIdiomaBtn(b.idioma)}</button></div>
      <div class="sel-pop" id="selVoz"><button type="button" class="idioma-btn sel-btn" id="vozBtn" aria-haspopup="dialog" aria-expanded="false" title="Voz del narrador, o una por personaje">${htmlBtnVoz()}</button></div>
      <div class="sel-pop" id="selModelo"><button type="button" class="idioma-btn sel-btn" id="modeloBtn" aria-haspopup="menu" aria-expanded="false" title="Modelo de Claude y nivel de razonamiento">${htmlBtnModelo()}</button></div>
      <div class="segm acento estilo-segm" id="selEstilo" role="radiogroup" aria-label="Estilo de imagen">${htmlEstilo()}</div>
      <div class="sel-pop" id="selPersonajes"><button type="button" class="idioma-btn sel-btn" id="personajesBtn" aria-haspopup="dialog" aria-expanded="false" title="Personajes principales que salen en el vídeo">${htmlBtnPersonajes()}</button></div>
      <div class="sel-pop" id="selEscenarios" ${b.estilo === "3d" ? "" : "hidden"}><button type="button" class="idioma-btn sel-btn" id="escenariosBtn" aria-haspopup="dialog" aria-expanded="false" title="Escenarios guardados donde pasa el vídeo">${htmlBtnEscenarios()}</button></div>
      <label class="rev-chip" title="Para leer y cambiar el guion antes de hacer el vídeo"><span class="interruptor"><input type="checkbox" id="revisar" ${b.seguido ? "" : "checked"}><span></span></span><span>Revisar guion</span></label>
      <div class="segm acento rev-que" id="revQue" role="radiogroup" aria-label="Qué se prepara para revisar" ${b.seguido ? "hidden" : ""}>${htmlRevQue()}</div>
      <span class="chip peq" id="formaChip" hidden></span>
      <button class="btn fant peq" id="otraIdea">${ico("mas")}Otra idea</button>
      <span class="estim" id="estim"></span>
      <button class="btn prim" id="generar">${ico("chispa")}<span id="txtGenerar">Generar vídeo</span></button>
    </div>
    <div class="err" id="errComp" role="alert"></div>`;
  const comp = $("#comp");
  $("#selEstilo").onclick = (e) => {
    const t = e.target.closest("button[data-estilo]"); if (!t || t.disabled) return;
    ponEstilo(t.dataset.estilo);
  };
  $("#revQue").onclick = (e) => {
    const t = e.target.closest("button[data-rev]"); if (!t) return;
    b.conVoz = t.dataset.rev === "voz"; recuerda({ revisar_voz: b.conVoz }); $("#revQue").innerHTML = htmlRevQue(); $(`#revQue [data-rev="${t.dataset.rev}"]`).focus(); actualizaEstimacion();
  };
  const repinta = () => { $("#ideas").innerHTML = b.ideas.map(htmlIdea).join(""); $$("#ideas textarea").forEach(ajustaAlto); actualizaEstimacion(); };
  comp.oninput = (e) => {
    const t = e.target;
    if (t.matches("textarea[data-i]")) { b.ideas[+t.dataset.i] = t.value; ajustaAlto(t); $("#pista" + t.dataset.i).innerHTML = pistaIdea(t.value); actualizaEstimacion(); }
  };
  comp.onchange = (e) => {
    if (e.target.id === "revisar") { b.seguido = !e.target.checked; $("#revQue").hidden = b.seguido; recuerda({ revisar: e.target.checked }); actualizaEstimacion(); pintaSelectores(); }
  };
  comp.onclick = (e) => {
    const t = e.target.closest("button"); if (!t) return;
    if (t.dataset.nicho != null) { $(".menu-nichos", t.closest(".campo-idea")) ? cierraNichos() : abreNichos(+t.dataset.nicho, t); }
    else if (t.dataset.nop) eligeNicho(+t.dataset.ni, t.dataset.nop);
    else if (t.dataset.genidea != null) generaIdea(+t.dataset.genidea);
    else if (t.id === "otraIdea") { b.ideas.push(""); b.nichos.push(nichoInicial(b.ideas.length - 1)); b.ids.push(++S.ideaSeq); repinta(); $(`textarea[data-i="${b.ideas.length - 1}"]`).focus(); }
    else if (t.dataset.q) { const q = +t.dataset.q; delete S.pensando[b.ids[q]]; b.ideas.splice(q, 1); b.nichos.splice(q, 1); b.ids.splice(q, 1); repinta(); }
    else if (t.id === "idiomaBtn") { $(".menu-idiomas") ? cierraIdiomas() : abreIdiomas(); }
    else if (t.dataset.idi) eligeIdioma(t.dataset.idi);
    else if (t.id === "modeloBtn") abreMenu("modelo");
    else if (t.id === "vozBtn") abreMenu("voz");
    else if (t.id === "perfilBtn") abreMenu("perfil");
    else if (t.id === "personajesBtn") abreMenu("personajes");
    else if (t.id === "escenariosBtn") abreMenu("escenarios");
    else if (t.dataset.a3d != null) ponEstilo("3d");
    else if (t.id === "generar") generar();
  };
  $$("#ideas textarea").forEach(ajustaAlto);
  actualizaEstimacion(); pintaSelectores();
}
// se guarda lo que se elige, para la próxima vez
let _recuerda = null, _pendiente = {};
function recuerda(cambios) {
  const p = S.ini.ajustes.produccion;
  Object.entries(cambios).forEach(([k, v]) => { if (v && typeof v === "object") { p[k] = { ...(p[k] || {}), ...v }; _pendiente[k] = { ...(_pendiente[k] || {}), ...v }; } else { p[k] = v; _pendiente[k] = v; } });
  clearTimeout(_recuerda);
  _recuerda = setTimeout(async () => { const c = _pendiente; _pendiente = {}; try { const r = await api("/api/ajustes", { cambios: { produccion: c } }); S.ini.ajustes = r.ajustes; } catch { /* la próxima vez */ } }, 500);
}

function htmlIdea(t, i) {
  const ph = i === 0 ? `Ej.: ${EJEMPLOS[Math.floor(Date.now() / 86400000) % EJEMPLOS.length]}` : "Otra idea o enlace…";
  const n = nicho(S.borrador.nichos[i] || "sorpresa");
  const id = S.borrador.ids?.[i], p = S.pensando[id];           // si esta idea se está pensando, se pinta pensando
  return `<div class="idea" data-idx="${i}" data-id="${id}"><div class="campo-idea ${p ? "pensando" : ""}">
      <textarea class="entrada" data-i="${i}" rows="3" aria-label="Idea ${i + 1}" placeholder="${esc(ph)}" ${p ? "readonly" : ""}>${esc(t)}</textarea>
      <div class="velo-idea" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
      <div class="barra-idea">
        <button type="button" class="nicho-btn" data-nicho="${i}" aria-haspopup="listbox" aria-expanded="false" title="Nicho"><span class="em">${n.emoji}</span><span class="nom">${esc(n.nombre)}</span>${ico("abajo")}</button>
        <button type="button" class="genera-idea" data-genidea="${i}" title="Si has escrito algo, la idea sale de ahí; si no, de la categoría" ${p ? "disabled" : ""}>${p ? htmlPensando(p) : `${ico("chispa")}<span>Generar idea</span>`}</button>
      </div></div>
    ${S.borrador.ideas.length > 1 ? `<button class="btn fant peq quita" data-q="${i}" aria-label="Quitar esta idea">${ico("x")}</button>` : ""}
    <div class="pista" id="pista${i}">${pistaIdea(t)}</div></div>`;
}

/* el idioma: todos los acentos, con su bandera y un buscador */
function htmlIdiomaBtn(k) {
  const i = S.ini.idiomas[k] || {};
  return `${bandera(i.bandera)}<span class="nom"><em class="et">Idioma</em><b>${esc(i.idioma || k)}${i.acento ? ` · ${esc(i.acento)}` : ""}</b></span>${ico("abajo")}`;
}
const sinTildes = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
function abreIdiomas() {
  cierraNichos();
  const cont = $("#selIdioma"); if (!cont) return;
  const m = document.createElement("div");
  m.className = "menu-idiomas";
  m.innerHTML = `<div class="busca">${ico("lupa")}<input id="buscaIdioma" type="search" placeholder="Busca un idioma o un país" autocomplete="off" spellcheck="false" aria-label="Buscar idioma"></div>
    <div class="lista-idiomas" id="listaIdiomas" role="listbox"></div>`;
  cont.append(m);
  $("#idiomaBtn").setAttribute("aria-expanded", "true");
  pintaIdiomas("");
  const inp = $("#buscaIdioma");
  inp.oninput = () => pintaIdiomas(inp.value);
  inp.onkeydown = (e) => {
    const ops = $$(".idioma-op", m);
    if (e.key === "Enter") { e.preventDefault(); (ops.find((o) => o.classList.contains("foco")) || ops[0])?.click(); }
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      const i = ops.findIndex((o) => o.classList.contains("foco")), j = Math.max(0, Math.min(ops.length - 1, i + (e.key === "ArrowDown" ? 1 : -1)));
      ops.forEach((o, k) => o.classList.toggle("foco", k === j)); ops[j]?.scrollIntoView({ block: "nearest" });
    }
  };
  if (matchMedia("(pointer: fine)").matches) inp.focus();
  $(".idioma-op.si", m)?.scrollIntoView({ block: "center" });
}
function pintaIdiomas(q) {
  const b = S.borrador, f = sinTildes(q).trim(), grupos = new Map();
  Object.entries(S.ini.idiomas).forEach(([k, i]) => {
    if (f && ![i.idioma, i.nativo, i.acento, k].some((x) => sinTildes(x).includes(f))) return;
    if (!grupos.has(i.idioma)) grupos.set(i.idioma, { nativo: i.nativo, acentos: [] });
    grupos.get(i.idioma).acentos.push([k, i]);
  });
  let n = 0;
  $("#listaIdiomas").innerHTML = [...grupos].map(([idioma, g]) => `<div class="grupo-idioma"><div class="cab-idioma"><b>${esc(idioma)}</b>${g.nativo !== idioma ? `<span>${esc(g.nativo)}</span>` : ""}</div>
    ${g.acentos.map(([k, i]) => `<button type="button" class="idioma-op ${b.idioma === k ? "si" : ""}" data-idi="${k}" role="option" aria-selected="${b.idioma === k}" style="--k:${Math.min(n++, 14)}">
      ${bandera(i.bandera)}<span>${esc(i.acento)}</span>${b.idioma === k ? ico("check") : ""}</button>`).join("")}</div>`).join("")
    || `<p class="faint" style="padding:14px;margin:0;font-size:13px">Ningún idioma con «${esc(q)}».</p>`;
}
function cierraIdiomas() { $$(".menu-idiomas").forEach((m) => m.remove()); $("#idiomaBtn")?.setAttribute("aria-expanded", "false"); }
document.addEventListener("click", (e) => { if (!e.target.closest(".menu-idiomas, #idiomaBtn")) cierraIdiomas(); });
function eligeIdioma(k) {
  const b = S.borrador;
  const pf = perfilDe(b.perfil);
  // las voces del perfil, si es su acento; si no, hablan los mismos sin voz elegida (las que había eran de otro acento)
  const nombres = nombresPersonajes(b).filter(Boolean);
  b.idioma = k;
  Object.assign(b, pf && pf.idioma === k ? repartoDelPerfil(pf) : { voz: "", nombres: {}, sinVoz: nombres });
  cierraIdiomas();
  const bt = $("#idiomaBtn"); if (!bt) return;
  bt.innerHTML = htmlIdiomaBtn(k);
  bt.animate([{ transform: "scale(.94)" }, { transform: "scale(1.04)" }, { transform: "none" }], { duration: 340, easing: "cubic-bezier(.3,1.4,.5,1)" });
  cierraMenus(); pintaSelectores();      // también el perfil, que cuenta los cambios
}

/* el nicho y el generador de ideas */
function abreNichos(i, btn) {
  cierraNichos();
  const sel = S.borrador.nichos[i] || "sorpresa";
  const m = document.createElement("div");
  m.className = "menu-nichos"; m.setAttribute("role", "listbox");
  const delPerfil = new Set(perfilDe(S.borrador.perfil)?.categorias || []);
  m.innerHTML = [NICHO_DEF, ...(S.ini.nichos || [])].map((n, k) => `<button type="button" class="nicho-op ${n.clave === sel ? "si" : ""} ${delPerfil.has(n.clave) ? "del-perfil" : ""}" data-nop="${n.clave}" data-ni="${i}"
    role="option" aria-selected="${n.clave === sel}" style="--k:${k}" ${delPerfil.has(n.clave) ? 'title="Una de las categorías del perfil"' : ""}><span class="em">${n.emoji}</span>${esc(n.nombre)}${delPerfil.has(n.clave) ? `<i class="np-perfil" aria-label="del perfil"></i>` : ""}</button>`).join("")
    + (delPerfil.size ? `<p class="np-leyenda"><i class="np-perfil" aria-hidden="true"></i>Las categorías de tu perfil</p>` : "");
  btn.closest(".campo-idea").append(m);
  btn.setAttribute("aria-expanded", "true");
}
function cierraNichos() {
  $$(".menu-nichos").forEach((m) => { $(".nicho-btn", m.closest(".campo-idea"))?.setAttribute("aria-expanded", "false"); m.remove(); });
}
document.addEventListener("click", (e) => { if (!e.target.closest(".menu-nichos, .nicho-btn")) cierraNichos(); });
function eligeNicho(i, clave) {
  S.borrador.nichos[i] = clave;
  S.nichoElegido.add(S.borrador.ids[i]);
  cierraNichos();
  const b = $(`[data-nicho="${i}"]`), n = nicho(clave); if (!b) return;
  $(".em", b).textContent = n.emoji; $(".nom", b).textContent = n.nombre;
  b.animate([{ transform: "scale(.9)" }, { transform: "scale(1.06)" }, { transform: "none" }], { duration: 320, easing: "cubic-bezier(.3,1.4,.5,1)" });
  $(`[data-genidea="${i}"]`)?.focus();
}
// Generar una idea. El estado («pensando») va con la idea y no con lo que hay pintado: se pueden pedir varias a la vez, y
// añadir o quitar otras ideas mientras tanto no corta ninguna ni la deja a medias.
const htmlPensando = (p) => { const s = Math.round((Date.now() - p.t0) / 1000); return `<span class="giro"></span><span>Pensando…${s >= 1 ? ` ${s} s` : ""}</span>`; };
function pintaPensando(id) {
  const campo = $(`.idea[data-id="${id}"] .campo-idea`); if (!campo) return;
  const p = S.pensando[id], btn = $("[data-genidea]", campo);
  campo.classList.toggle("pensando", !!p);
  $("textarea", campo).readOnly = !!p;
  btn.disabled = !!p;
  btn.innerHTML = p ? htmlPensando(p) : `${ico("chispa")}<span>Generar idea</span>`;
}
function relojIdeas() {
  if (S.relojIdeas) return;
  S.relojIdeas = setInterval(() => {
    const ids = Object.keys(S.pensando);
    if (!ids.length) { clearInterval(S.relojIdeas); S.relojIdeas = null; return; }
    ids.forEach(pintaPensando);
  }, 1000);
}
async function generaIdea(i) {
  const b = S.borrador, id = b.ids[i];
  if (id == null || S.pensando[id]) return;
  if (faltan().includes("Claude")) return tostada("Conecta Claude primero", "warn", () => abreBienvenida(1));
  cierraNichos();
  const antes = b.ideas[i] || "";
  // lo escrito es el punto de partida. Si lo que hay es una idea del generador sin tocar, se parte de lo que se escribió para
  // ella (o de nada, si salió de la categoría): así, volver a pulsar da otra idea y no la misma
  const escrito = antes.trim(), texto = S.textoDe.has(escrito) ? S.textoDe.get(escrito) : escrito;
  S.pensando[id] = { t0: Date.now() };
  pintaPensando(id);
  relojIdeas();
  try {
    // que no repita ni las de antes ni las que ya hay escritas en las otras cajas
    const evitar = [...S.ideasHechas, ...b.ideas.filter((x, k) => k !== i && x.trim()).map((x) => x.slice(0, 140))];
    const r = await api("/api/idea", { nicho: b.nichos[i] || "sorpresa", idioma: b.idioma, modelo: b.modelo, evitar, texto });
    S.textoDe.set(r.idea.trim(), texto);
    if (!S.pensando[id]) return;                       // esa idea se quitó (o se lanzó el vídeo) mientras pensaba
    delete S.pensando[id];
    S.ideasHechas.push(r.idea.slice(0, 140));
    const k = b.ids.indexOf(id);
    if (k < 0) return;
    b.ideas[k] = r.idea;
    pintaPensando(id);
    const campo = $(`.idea[data-id="${id}"] .campo-idea`);
    if (campo) {
      await escribe($("textarea", campo), r.idea);
      const pista = $("#pista" + b.ids.indexOf(id)); if (pista) pista.innerHTML = pistaIdea(r.idea);
      chispas($("[data-genidea]", campo));
    }
    actualizaEstimacion();
    if (antes.trim() && antes.trim() !== r.idea) {
      tostada("Idea nueva · <u>deshacer</u>", "done", () => {
        const j = b.ids.indexOf(id); if (j < 0) return;
        b.ideas[j] = antes;
        const t = $(`.idea[data-id="${id}"] textarea`); if (t) { t.value = antes; ajustaAlto(t); }
        actualizaEstimacion();
      });
    }
  } catch (e) {
    if (!S.pensando[id]) return;
    delete S.pensando[id];
    pintaPensando(id);
    $(`.idea[data-id="${id}"] .campo-idea`)?.animate([{ transform: "none" }, { transform: "translateX(-7px)" }, { transform: "translateX(6px)" }, { transform: "translateX(-3px)" }, { transform: "none" }], { duration: 420 });
    tostada(esc(e.message), "err");
  }
}
// los muñecos que nombra una idea, con su mayúscula: «Catalejo» es él; «un catalejo», no (como munecos.nombrados)
const nombrados = (t) => munecos().principales.filter((x) => new RegExp(`(?<![\\p{L}\\p{N}_])${x.nombre.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?![\\p{L}\\p{N}_])`, "u").test(t));
function pistaIdea(t) {
  const u = (t.match(/https?:\/\/\S+/) || [])[0];
  if (!u) {
    const l = nombrados(t).map((x) => x.nombre), dos = l.length > 1; if (!l.length) return "";
    const quien = `<b>${esc(dos ? `${l.slice(0, -1).join(", ")} y ${l.at(-1)}` : l[0])}</b>`;
    return S.borrador.estilo === "3d" ? `<span class="muted">${ico("usuario")} ${dos ? "Salen" : "Sale"} ${quien}, con su diseño y su voz de siempre</span>`
      : `<span class="muted">${ico("info")} ${quien} solo ${dos ? "salen" : "sale"} en 3D${S.ini.estilos?.["3d"]?.disponible ? ` <button type="button" class="btn fant peq" data-a3d>Pasar a 3D</button>` : ""}</span>`;
  }
  if (/youtube\.com|youtu\.be|tiktok\.com|instagram\.com|facebook\.com|fb\.watch/i.test(u)) return `<span class="err">${ico("alerta")} Los vídeos no sirven de fuente: pega un artículo o la transcripción.</span>`;
  let d = "";
  try { d = new URL(u).hostname.replace("www.", ""); } catch { /* sin dominio */ }
  return `<span class="muted">${ico("enlace")} Leerá <b>${esc(d)}</b></span>`;
}
// lo que gasta un vídeo con ese modelo y ese nivel de esfuerzo: la mediana de los que se hicieron así, o la estimación de la casa
const tipicoDe = (k, e) => { const t = S.costes?.tipico?.[k]; return t ? { ...t, ...(t.esfuerzo?.[e || "high"] || {}) } : t; };
function ayudaEsfuerzo(e, k) {
  const x = S.ini.esfuerzos?.[e || "high"]; if (!x) return "";
  const medido = S.costes?.tipico?.[k]?.esfuerzo?.[e]?.medido;
  return e === "high" ? x.lema : `${x.lema} · ≈ ${Math.round(x.factor * 100)} % de lo que gasta alto${medido ? ` (medido en ${medido} ${medido === 1 ? "vídeo" : "vídeos"})` : " (estimado)"}`;
}
function textoGasto(k) {
  const m = S.ini.modelos[k], t = tipicoDe(k, S.borrador.esfuerzo), cap = S.costes?.claude?.capacidad?.[k];
  if (!t) return "";
  if (t.video == null) return `≈ ${usd(t.usd)} por vídeo`;
  if (t.video > 100) return `≈ ${usd(t.usd)} · no cabe en tu plan`;
  const capTxt = cap == null ? "" : cap === 0 ? " · no cabe ahora" : ` · caben ${cap}`;
  return `≈ ${usd(t.usd)} · ${pct(t.video, t.video < 10 ? 1 : 0)} ${m.cupo === "fable" ? "de Fable" : "semanal"}${capTxt}`;
}
// un modelo que no entra en el plan de la cuenta conectada (Fable con Pro: nucleo.modelo_en_plan); sin plan conocido, entra
const fueraDelPlan = (k) => { const pl = S.ini.claude?.plan; return !!(pl?.detectado && (S.ini.modelos[k]?.no_en_planes || []).includes(pl.clave)); };
function actualizaModelos() { actualizaEstimacion(); pintaSelectores(); }
const claveQuien = (n) => sinTildes(n).replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");      // «Lucía» es `lucia`, como su etiqueta en el guion
const nombreVoz = (v) => String(v || "").replace(/(^|[-\s])(\p{L})/gu, (m, a, b) => a.replace("-", " ") + b.toUpperCase());
/* ------------------------------------------------------------------ selectores del compositor: modelo + razonamiento, y voces */
// Menús como el del idioma: un botón de dos líneas que dice lo elegido, y al pulsarlo, una lista. El modelo se agrupa por familia
// (lo más reciente arriba, como en Claude) y lleva debajo el nivel de razonamiento; las voces se filtran por género y por nombre,
// y las elegidas se ven y se ordenan dentro de su propio menú.
const NIVEL = { low: 1, medium: 2, high: 3 };
const GENERO = { F: "femenina", M: "masculina", N: "neutra" };
const vozElegidas = (b) => String(b.voz || "").split(",").filter(Boolean);
// Quién habla: un narrador, un diálogo o un diálogo con narrador (la 1.ª voz es el narrador). Los nombres de los personajes van
// por voz ({voz: nombre}), para que sigan a su voz al reordenar o quitar; los que no llevan ninguna elegida van en `sinVoz` (se les
// busca al grabar, según quién sea cada uno: herramientas/voces.py). Al encargar van en el orden de las voces, y estos detrás.
const MAX_PERSONAJES = 6;
const modoVoces = (b) => b.modoVoces || "narrador";
const vocesPersonajes = (b) => { const l = vozElegidas(b), m = modoVoces(b); return m === "dialogo_narrador" ? l.slice(1) : m === "dialogo" ? l : []; };
const nombresPersonajes = (b) => [...vocesPersonajes(b).map((v) => String((b.nombres || {})[v] || "").trim()), ...(modoVoces(b) === "narrador" ? [] : b.sinVoz || [])];
function repartoDelPerfil(pf) {                // sus nombres, una lista en el orden de sus voces, como los guarda el Estudio
  const b = { voz: pf.voz, modoVoces: pf.modo_voces || "narrador", nombres: {}, sinVoz: [] }, vs = vocesPersonajes(b), l = pf.personajes || [];
  vs.forEach((v, i) => { if (l[i]) b.nombres[v] = l[i]; });
  b.sinVoz = l.slice(vs.length).filter(Boolean);
  return b;
}
// los que hablan en un diálogo sin una voz elegida aquí: los personajes principales de este vídeo, con la suya (`voz`, si ya la tienen en
// este idioma), y los nombrados en `sinVoz`
function hablanSinElegir(b) {
  if (modoVoces(b) === "narrador") return [];
  const con = new Set(vocesPersonajes(b).map((v) => claveQuien((b.nombres || {})[v])).filter(Boolean)), sin = b.sinVoz || [];
  const suya = (x) => x?.voces?.[acentoDe(x, b.idioma)]?.nombre || "", todos = todosPj().filter((x) => valeEn(x, b.estilo));
  const fijos = elegidos(b).map(personaje).filter((x) => !con.has(claveQuien(nombreDe(x))) && !sin.some((n) => claveQuien(n) === claveQuien(nombreDe(x))));
  return [...fijos.map((x) => ({ x, nombre: nombreDe(x), voz: suya(x) })),
    ...sin.map((n, i) => { const x = todos.find((y) => claveQuien(y.nombre) === claveQuien(n)); return { x, nombre: n, voz: suya(x), quita: i }; })];
}
// Oír una voz: la muestra que da Cartesia, que no gasta. Vale para cualquier botón con `data-oir` (la voz) y `data-oir-idi` (su idioma), también
// los de las vistas de Preact (`Oir`, en vistas/base.mjs). Suena una cada vez, y pulsar la que suena la para. Con `data-oir-de` (el id de un
// muñeco) suena como él: con su tono y su velocidad, o con los de `data-oir-vel` y `data-oir-tono`, para probar otros antes de cambiárselos.
const OIR = { audio: null, clave: "", estado: "" };
const claveOir = (b) => { const d = b.dataset; return [d.oirIdi, d.oir, d.oirDe, d.oirVel, d.oirTono].map((x) => x || "").join("|"); };
const htmlOir = (idioma, voz, x) => (voz ? `<button type="button" class="mv-ic oir" data-oir="${esc(voz)}" data-oir-idi="${esc(idioma)}" ${x?.tipo === "muneco" ? `data-oir-de="${esc(x.id)}"` : ""} aria-label="Oír a ${esc(nombreVoz(voz))}" title="Oír una muestra (no gasta)">${ico("play")}${ico("stop")}</button>` : "");
function marcaOir(estado = OIR.estado) {
  OIR.estado = estado;
  $$("[data-oir]").forEach((b) => { const si = !!estado && claveOir(b) === OIR.clave; b.classList.toggle("carga", si && estado === "carga"); b.classList.toggle("suena", si && estado === "suena"); });
}
const callaOir = () => { OIR.audio?.pause(); OIR.clave = ""; marcaOir(""); };
async function oyeVoz(boton) {
  const clave = claveOir(boton), a = (OIR.audio ||= new Audio());
  if (OIR.clave === clave) return callaOir();
  if (!S.ini?.claves?.CARTESIA_API_KEY?.puesta) return tostada("Falta la clave de Cartesia: ponla en Ajustes", "warn");
  const d = boton.dataset, ruta = (d.oirDe ? "/api/munecos/muestra?" : "/api/voces/muestra?") + new URLSearchParams({ idioma: d.oirIdi, voz: d.oir, ...(d.oirDe ? { id: d.oirDe, velocidad: d.oirVel || "", tono: d.oirTono || "" } : {}) });
  OIR.clave = clave; marcaOir("carga");
  a.onended = callaOir;
  a.src = ruta;
  try { await a.play(); if (OIR.clave === clave) marcaOir("suena"); }
  catch {
    if (OIR.clave !== clave) return;                    // mientras cargaba se pulsó otra
    callaOir();
    try { await api(ruta); tostada("Este navegador no puede tocar esa muestra", "warn"); } catch (e) { tostada(esc(e.message), "warn"); }      // por qué no la hay
  }
}
document.addEventListener("click", (e) => { const b = e.target.closest?.("[data-oir]"); if (b) oyeVoz(b); });
const familiaModelo = (m) => String(m.nombre || "").split(" ")[0];
const metroRazon = (e) => `<span class="razon" aria-hidden="true">${[1, 2, 3].map((i) => `<i class="${i <= (NIVEL[e] || 3) ? "on" : ""}"></i>`).join("")}</span>`;
function htmlBtnModelo() {
  const b = S.borrador, m = S.ini.modelos[b.modelo] || {}, e = S.ini.esfuerzos?.[b.esfuerzo || "high"] || {};
  return `${ico("rayo")}<span class="nom"><em class="et">Modelo y razonamiento</em><b>${esc(m.nombre || "Modelo")} · ${esc((e.nombre || "").toLowerCase())}</b></span>${metroRazon(b.esfuerzo)}${ico("abajo")}`;
}
function htmlBtnVoz() {
  const b = S.borrador, primera = (S.ini.voces?.[b.idioma] || [])[0], m = modoVoces(b);
  // la etiqueta dice quién habla (el modo) y el valor, con qué voces (o quién, si lleva la suya): así cabe en el botón sin cortarse
  const l = [...vozElegidas(b).map(nombreVoz), ...hablanSinElegir(b).map((x) => x.nombre)], n = l.length;
  const valor = n > 2 ? `${l[0]}, ${l[1]} +${n - 2}` : n ? l.join(", ") : m !== "narrador" ? "Voces automáticas" : primera ? `Automática · ${nombreVoz(primera)}` : "Automática";
  const et = m === "dialogo" ? `Diálogo${n ? ` · ${n} ${n === 1 ? "voz" : "voces"}` : ""}` : m === "dialogo_narrador" ? `Diálogo con narrador${n ? ` · ${n}` : ""}` : "Voz del narrador";
  return `${ico("mic")}<span class="nom"><em class="et">${esc(et)}</em><b>${esc(valor)}</b></span>${ico("abajo")}`;
}
// el estilo de la imagen; al pasar por encima, lo que han tardado los vídeos hechos con cada uno, o por qué aquí no se puede elegir
function htmlEstilo() {
  const e = S.borrador.estilo || "2d";
  return Object.entries(S.ini.estilos || {}).map(([k, x]) => `<button type="button" role="radio" aria-checked="${e === k}" data-estilo="${esc(k)}"
    class="${e === k ? "si" : ""}" ${x.disponible ? "" : "disabled"} title="${esc(x.lema + (x.disponible ? "" : `. ${x.falta || "Pronto: llega más adelante"}`) + (x.medido ? `. De media, ${dur(x.medido.minutos)} (${x.medido.videos} hechos)` : ""))}">${esc(x.nombre)}${x.disponible ? "" : `<small>${x.falta ? "Aquí no" : "Pronto"}</small>`}</button>`).join("");
}
// ---- los escenarios guardados de este vídeo (herramientas/escenarios_guardados.py): solo en 3D. Sin ninguno, el director monta los suyos, como siempre
const MAX_ESCENARIOS = 4;                             // escenarios.MAX_POR_VIDEO
const sitios = () => S.ini.escenarios || [];
const sitiosDe = (b) => (b.estilo === "3d" ? (b.escenarios || []).filter((id) => sitios().some((x) => x.id === id)) : []);
// en un vídeo, todos del mismo material (escenarios_guardados._casan): el que ya está elegido y no casa con este
const noCasa = (b, x) => sitiosDe(b).map((id) => sitios().find((y) => y.id === id)).find((y) => y.decorado_nombre !== x.decorado_nombre);
const fotoSitio = (x, v = "general") => { const c = x.fotos?.[v] ? [v, x.fotos[v]] : x.provisional ? ["banco", x.provisional] : null;
  return c ? `<img src="/api/escenarios/foto/${esc(x.id)}/${c[0]}?v=${+c[1]}" alt="" loading="lazy">` : `<span class="es-hueco">Sin foto</span>`; };
function htmlBtnEscenarios() {
  const l = sitiosDe(S.borrador).map((id) => sitios().find((x) => x.id === id));
  return `${l.length ? `<span class="es-mini">${fotoSitio(l[0])}</span>` : ico("cubo")}<span class="nom"><em class="et">Escenarios</em><b>${esc(l.length ? l[0].nombre + (l.length > 1 ? ` +${l.length - 1}` : "") : "Ninguno: según la idea")}</b></span>${ico("abajo")}`;
}
// al tocar uno se ve grande, con sus luces; elegirlo es otro botón: que nadie lo ponga sin haberlo visto
function htmlMenuEscenarios() {
  const sel = sitiosDe(S.borrador), x = sitios().find((y) => y.id === S.sitioVisto), si = x && sel.includes(x.id), otro = x && !si && noCasa(S.borrador, x), vistas = x ? ["general", "cerca", "tarde", "noche"].filter((v) => x.fotos?.[v]) : [];
  return `<div class="mv-cab"><b>Escenarios</b><span class="faint">${sel.length ? `${sel.length} en este vídeo` : "opcional: sin ninguno, se montan según la idea"}</span>${sel.length ? `<button type="button" class="btn fant peq" data-es-limpiar>Quitar todos</button>` : ""}</div>
    ${x ? `<div class="es-vistazo"><div class="es-grande">${fotoSitio(x, vistas.includes(S.sitioVista) ? S.sitioVista : "general")}</div><div class="es-datos">
      <span class="nom"><b>${esc(x.nombre)}</b><small class="muted">${otro ? `Es de otro material que «${esc(otro.nombre)}», y en un vídeo van todos del mismo.` : esc(x.nota || x.decorado_nombre)}</small></span>
      ${vistas.length > 1 ? `<div class="segm acento" role="group" aria-label="Otra vista">${vistas.map((v) => `<button type="button" data-es-v="${v}" class="${(S.sitioVista || "general") === v ? "si" : ""}" aria-pressed="${(S.sitioVista || "general") === v}">${{ general: "General", cerca: "De cerca", tarde: "Atardecer", noche: "Noche" }[v]}</button>`).join("")}</div>` : ""}
      <button type="button" class="btn peq ${si ? "" : "prim"}" data-es-pon="${esc(x.id)}" ${otro || !si && sel.length >= MAX_ESCENARIOS ? "disabled" : ""}>${si ? "Quitarlo" : "Usar en este vídeo"}</button></div></div>` : ""}
    ${sitios().length ? `<div class="es-lista">${sitios().map((y) => `<button type="button" class="es-op ${sel.includes(y.id) ? "si" : ""} ${x?.id === y.id ? "vista" : ""}" data-es="${esc(y.id)}" aria-pressed="${sel.includes(y.id)}"><span class="es-foto">${fotoSitio(y)}</span><b>${esc(y.nombre)}</b>${sel.includes(y.id) ? ico("check") : ""}</button>`).join("")}</div>`
      : `<p class="muted mv-vacio">Todavía no hay ningún escenario guardado.</p>`}
    <a class="mp-config" href="#/escenarios">${ico("cubo")}La galería: guardar, cambiar o eliminar</a>`;
}
function ponSitio(id) {
  const b = S.borrador, l = sitiosDe(b);
  b.escenarios = l.includes(id) ? l.filter((x) => x !== id) : [...l, id].slice(0, MAX_ESCENARIOS);
}
// desde la galería: queda elegido, con el vídeo en 3D, y se vuelve al Estudio
async function usaEscenario(x) {
  const b = S.borrador, cambia = b.estilo !== "3d", fuera = cambia ? elegidos(b).filter((id) => !valeEn(personaje(id), "3d")) : [];
  if (!sitios().some((y) => y.id === x.id)) await refresca();
  b.estilo = "3d";
  const quita = noCasa(b, x);
  if (quita) b.escenarios = [];
  if (!sitiosDe(b).includes(x.id)) ponSitio(x.id);
  location.hash = "#/";
  tostada(`«${esc(x.nombre)}» va en el vídeo nuevo${cambia ? ", que pasa a 3D" : ""}${quita ? ". Los que había eran de otro material: se han quitado" : ""}${fuera.length ? ". Repasa los personajes" : ""}`, "done");
}

// ---- los personajes principales de este vídeo: los de la galería, y los nuevos con su pregunta «¿Guardar como personaje principal?»
const MAX_PRINCIPALES = 6;
// Los muñecos de la casa van aparte (`munecos`): solo existen en 3D, así que en otro estilo no cuentan aunque estén elegidos
const galeria = () => S.ini.personajes || { principales: [], nuevos: [] };
const munecos = () => galeria().munecos || { principales: [], nuevos: [] };
const todosPj = () => [...galeria().principales, ...galeria().nuevos, ...munecos().principales, ...munecos().nuevos];
const personaje = (id) => todosPj().find((x) => x.id === id);
const valeEn = (x, estilo) => !!x && (!x.solo || x.solo === (estilo || "2d"));
const nombreDe = (x) => S.borrador.guardar?.[x?.id]?.nombre || x?.nombre || x?.nombre_sugerido || "";
const elegidos = (b) => (b.principales || []).filter((id) => valeEn(personaje(id), b.estilo));      // uno que se borró de la galería deja de estar elegido
function ponEstilo(k) {
  const b = S.borrador, antes = elegidos(b);
  b.estilo = k; $("#selEstilo").innerHTML = htmlEstilo(); pintaSelectores(); actualizaEstimacion();
  b.ideas.forEach((t, i) => { const p = $("#pista" + i); if (p) p.innerHTML = pistaIdea(t); });
  const fuera = antes.filter((id) => !elegidos(b).includes(id)).map((id) => nombreDe(personaje(id)));
  if (fuera.length) tostada(`${esc(fuera.join(" y "))} solo ${fuera.length > 1 ? "salen" : "sale"} en 3D: en este estilo no ${fuera.length > 1 ? "van" : "va"}`, "info");
}
function htmlBtnPersonajes() {
  const l = elegidos(S.borrador).map(personaje), n = l.map(nombreDe);
  return `${l.length ? `<span class="pj-monton">${l.slice(0, 3).map((x) => `<span class="pj-cara">${retrato(x)}</span>`).join("")}</span>` : ico("usuario")}
    <span class="nom"><em class="et">Personajes principales</em><b>${esc(n.length ? (n.length > 2 ? `${n[0]}, ${n[1]} +${n.length - 2}` : n.join(", ")) : "Ninguno: según la idea")}</b></span>${ico("abajo")}`;
}
function htmlMenuPersonajes() {
  const b = S.borrador, g = galeria(), t = munecos(), sel = elegidos(b), lleno = sel.length >= MAX_PRINCIPALES;
  const hay3d = S.ini.estilos?.["3d"]?.disponible, quien = S.pjQue || (b.estilo === "3d" ? "muneco" : "persona");
  const ficha = (x, nuevo) => { const si = sel.includes(x.id), no = !si && (lleno || (x.solo && !hay3d));
    return `<button type="button" class="pj-op ${si ? "si" : ""}" aria-pressed="${si}" data-pj="${esc(x.id)}" ${no ? "disabled" : ""} title="${esc(x.tipo === "muneco" ? `${x.especie}. ${x.caracter || x.descripcion || ""}` : x.descripcion || "")}">
      <span class="pj-cara">${retrato(x)}</span><b>${esc(nuevo ? x.nombre_sugerido : x.nombre)}</b>${si ? ico("check") : ""}</button>`; };
  // de cada nuevo que se elige: la pregunta y, si es que sí, su nombre
  const pregunta1 = (x) => { const q = b.guardar?.[x.id] || {};
    return `<div class="pj-pregunta"><label class="pj-guardar"><span class="interruptor"><input type="checkbox" data-pjg="${esc(x.id)}" ${q.si ? "checked" : ""}><span></span></span>
        <span class="nom"><b>¿Guardar como personaje principal?</b><small>${q.si ? (x.tipo === "muneco" ? "Queda en la galería, con su diseño y su voz fijos" : "Queda en la galería, igual para siempre") : `Sin marcar, «${esc(x.nombre_sugerido)}» solo sale en este vídeo`}</small></span></label>
      ${q.si ? `<input class="entrada" data-pjn="${esc(x.id)}" value="${esc(q.nombre ?? x.nombre_sugerido)}" maxlength="40" placeholder="Su nombre" aria-label="Nombre del personaje" autocomplete="off" spellcheck="false">` : ""}</div>`; };
  const preguntas = (l) => l.filter((x) => sel.includes(x.id)).map(pregunta1).join("");
  return `<div class="mv-cab"><b>Personajes</b><span class="faint">${sel.length ? `${sel.length} en este vídeo` : "opcional: sin ninguno, salen de la idea"}</span>${sel.length ? `<button type="button" class="btn fant peq" data-pj-limpiar>Quitar todos</button>` : ""}</div>
    <div class="pj-menu">
      ${g.principales.length ? `<div class="mm-cab">Principales<span>siempre con la misma cara, piel y pelo</span></div><div class="pj-lista">${g.principales.map((x) => ficha(x)).join("")}</div>`
        : `<p class="muted mv-vacio">Todavía no hay ningún personaje guardado.</p>`}
      ${g.nuevos.length ? `<div class="mm-cab">Nuevos<span>sin decidir todavía</span></div><div class="pj-lista">${g.nuevos.map((x) => ficha(x, true)).join("")}</div>${preguntas(g.nuevos)}` : ""}
      ${t.principales.length ? `<div class="mm-cab">Muñecos<span>${b.estilo === "3d" ? "siempre con el mismo cuerpo y la misma voz" : "solo en 3D: al elegir uno, el vídeo pasa a ese estilo"}</span></div><div class="pj-lista">${t.principales.map((x) => ficha(x)).join("")}</div>` : ""}
      ${t.nuevos.length ? `<div class="mm-cab">Muñecos nuevos<span>sin decidir todavía</span></div><div class="pj-lista">${t.nuevos.map((x) => ficha(x, true)).join("")}</div>${preguntas(t.nuevos)}` : ""}
      ${sel.length && b.estilo === "realista" ? `<p class="faint pj-nota">En 3D realista salen ellos mismos: con su cara, su piel y su pelo.</p>` : ""}
      <div class="mm-cab">Crear otro<span>${quien === "muneco" ? "un animal, una persona o un robot, para el 3D" : "vale para cualquier estilo"}</span></div>
      <div class="segm acento pj-que" role="radiogroup" aria-label="Qué se crea">${[["persona", "Persona"], ["muneco", "Muñeco"]].map(([k, n]) => `<button type="button" role="radio" aria-checked="${quien === k}" data-pj-que="${k}" class="${quien === k ? "si" : ""}">${n}</button>`).join("")}</div>
      <form class="pj-crea" id="pjCrea"><input class="entrada" id="pjTexto" maxlength="600" placeholder="${quien === "muneco" ? "Una panadera pelirroja con delantal verde…" : "Mujer mayor, pelo rizado blanco…"}" aria-label="Describe un personaje nuevo" autocomplete="off"><button class="btn peq" type="submit">Crear</button></form>
      <div class="err" id="pjErr" role="alert"></div>
      ${quien === "muneco" ? "" : `<button type="button" class="btn peq pj-foto" data-pj-foto>${ico("camara")}Crear otro desde una foto</button>`}
    </div>
    <a class="mp-config" href="#/personajes">${ico("usuario")}La galería: cambiar, renombrar o eliminar</a>`;
}
const ponGaleria = (d) => { S.ini.personajes = { ...galeria(), principales: d.principales, nuevos: d.nuevos }; };
const ponMunecos = (d) => { S.ini.personajes = { ...galeria(), munecos: { principales: d.principales, nuevos: d.nuevos } }; };
// repinta lo elegido, salvo que se esté escribiendo en el menú: se perdería lo escrito
const repintaPj = () => { if (S.vista === "estudio" && !document.activeElement?.closest?.(".pj-menu input:not([type=checkbox])")) pintaSelectores(); };
// elegir a un muñeco en otro estilo pasa el vídeo a 3D, que es donde existe
function eligePj(id) {
  const b = S.borrador, l = elegidos(b), x = personaje(id);
  if (l.includes(id)) { b.principales = l.filter((y) => y !== id); return pintaSelectores(); }
  const cambia = !valeEn(x, b.estilo);
  b.principales = [...l, id];
  if (!cambia) return pintaSelectores();
  ponEstilo(x.solo); tostada(`${esc(nombreDe(x))} solo existe en 3D: el vídeo pasa a ese estilo`, "info");
}
async function creaPersonaje(ev) {
  ev.preventDefault();
  const i = $("#pjTexto"), boton = $("#pjCrea button"), texto = i.value.trim(); if (!texto) return;
  const deTela = !!$('[data-pj-que="muneco"][aria-checked="true"]');
  boton.disabled = i.readOnly = true; $("#pjErr").textContent = "";
  if (deTela) boton.innerHTML = `<span class="giro"></span>Haciéndolo…`;                  // unos segundos: se modela y se mira que no se parezca a nadie
  try {
    const antes = new Set(todosPj().map((x) => x.id)), r = await api(deTela ? "/api/munecos" : "/api/principales", { accion: "crea", texto });
    (deTela ? ponMunecos : ponGaleria)(r);
    const nuevo = r.nuevos.find((x) => !antes.has(x.id));
    r.avisos.slice(0, 2).forEach((x) => tostada(esc(x), "info"));
    if (nuevo && elegidos(S.borrador).length < MAX_PRINCIPALES && $("#selEstilo")) eligePj(nuevo.id); else repintaPj();
    if (deTela) esperaFotos();
  } catch (e) { const el = $("#pjErr"); if (el) { el.textContent = e.message; boton.textContent = "Crear"; } boton.disabled = i.readOnly = false; }
}
// la foto de un muñeco la hace el navegador del servidor, en segundo plano: se mira hasta que está
async function esperaFotos(vueltas = 15) {
  await new Promise((ok) => setTimeout(ok, 2500));
  const d = await api("/api/munecos").catch(() => null); if (!d) return;
  ponMunecos(d); repintaPj();
  if (d.retratos.haciendo && vueltas > 1) esperaFotos(vueltas - 1);
}
// Uno a partir de una foto: la ventana es de vistas/foto.mjs, la misma que en la pantalla Personajes. El que salga queda elegido para este vídeo
async function fotoPersonaje() {
  cierraMenus();
  const m = await import("/vistas/foto.mjs");
  m.abre(CONTEXTO, { para: "estudio", alAcabar: async (id) => {
    await refresca();
    if (personaje(id) && !elegidos(S.borrador).includes(id) && elegidos(S.borrador).length < MAX_PRINCIPALES) S.borrador.principales = [...elegidos(S.borrador), id];
    if (S.vista === "estudio") pintaSelectores();
  } });
}
// los dos botones y la etiqueta del formato, con lo que hay elegido ahora
function pintaSelectores() {
  const b = S.borrador;
  const mb = $("#modeloBtn"), vb = $("#vozBtn"), pb = $("#perfilBtn"), fc = $("#formaChip"), jb = $("#personajesBtn"), eb = $("#escenariosBtn");
  if (eb) { eb.innerHTML = htmlBtnEscenarios(); $("#selEscenarios").hidden = b.estilo !== "3d"; }
  if (jb) jb.innerHTML = htmlBtnPersonajes();
  if (mb) mb.innerHTML = htmlBtnModelo();
  if (vb) vb.innerHTML = htmlBtnVoz();
  if (pb) pb.innerHTML = htmlBtnPerfil();
  if (fc) {
    const pf = perfilDe(b.perfil), k = pf?.formato?.clave, t = k && k !== "vertical" ? ({ horizontal: "16:9", cuadrado: "1:1", retrato: "4:5", libre: `${pf.formato.ancho}×${pf.formato.alto}` }[k] || "") : "";
    fc.hidden = !t; fc.textContent = t;
  }
  const abierto = $(".menu-pop[data-menu]"); if (abierto) pintaMenu(abierto.dataset.menu);
}
function filaModelo(k, m) {
  const fuera = fueraDelPlan(k), sel = S.borrador.modelo === k;
  const lema = fuera ? `Tu plan ${S.ini.claude.plan.nombre} no lo incluye: solo pagando aparte con créditos de uso` : m.lema;
  return `<button type="button" class="mm-op ${sel ? "si" : ""} ${fuera ? "fuera" : ""}" role="menuitemradio" aria-checked="${sel}" data-mm="${esc(k)}" ${fuera ? "disabled" : ""}>
    <span class="nom"><b>${esc(m.nombre)}${fuera ? ` <em class="mm-no">No entra en tu plan</em>` : m.probar ? ` <em class="mm-probar">A probar</em>` : ""}</b><small>${esc(lema)}</small>${fuera ? "" : `<small class="mm-gasto">${esc(textoGasto(k))}</small>`}</span>${sel ? ico("check") : ""}</button>`;
}
function htmlMenuModelo() {
  const b = S.borrador, I = S.ini, grupos = {};
  Object.entries(I.modelos).forEach(([k, m]) => (grupos[familiaModelo(m)] ||= []).push([k, m]));
  // primero lo que se puede usar y está probado, al final lo que no entra en el plan; entre iguales, Opus antes que Fable
  const peso = (ms) => (ms.every(([k]) => fueraDelPlan(k)) ? 2 : ms.every(([, m]) => m.probar) ? 1 : 0);
  const orden = Object.entries(grupos).sort((x, y) => peso(x[1]) - peso(y[1]) || y[0].localeCompare(x[0]));
  const lista = orden.map(([fam, ms]) => `<div class="mm-grupo"><div class="mm-cab">${esc(fam)}${ms.length > 1 ? `<span>${ms.length} versiones, la más reciente arriba</span>` : ""}</div>
    ${ms.sort((x, y) => y[0].localeCompare(x[0])).map(([k, m]) => filaModelo(k, m)).join("")}</div>`).join("");
  const e = b.esfuerzo || "high";
  // el razonamiento, arriba: es lo que más se cambia y al final del menú pasaba desapercibido
  return `<div class="mm-razon"><div class="mm-cab">Razonamiento<span>cuánto piensa el director en cada paso</span></div>
    <div class="segm acento" role="radiogroup" aria-label="Nivel de razonamiento">${Object.entries(I.esfuerzos || {}).map(([k, x]) => `<button type="button" role="radio" aria-checked="${e === k}" data-me="${k}" class="${e === k ? "si" : ""}">${metroRazon(k)}${esc(x.nombre)}</button>`).join("")}</div>
    <small class="faint">${esc(ayudaEsfuerzo(e, b.modelo))}</small></div>${lista}`;
}
function htmlMenuVoz() {
  const b = S.borrador, sel = vozElegidas(b), info = S.ini.voces_info?.[b.idioma] || {}, vs = S.ini.voces?.[b.idioma] || [];
  const f = S.vozFiltro || "todas", q = sinTildes(S.vozBusca || ""), n = (g) => vs.filter((v) => info[v]?.g === g).length;
  const lista = vs.filter((v) => (f === "todas" || info[v]?.g === f) && (!q || sinTildes(nombreVoz(v)).includes(q)));
  // El distintivo de la izquierda lleva siempre la inicial del género (F, M o N) con su color, para distinguirlas de un
  // vistazo con el filtro en «Todas»; el color es un apoyo, la letra y el texto de debajo lo dicen igual sin él. El número de
  // orden pasa a la derecha, que es lo que cambia al elegirla.
  const fila = (v) => { const k = sel.indexOf(v), g = info[v]?.g || "?";
    return `<div class="mv-fila" role="none"><button type="button" role="option" aria-selected="${k >= 0}" class="mv-op ${k >= 0 ? "si" : ""}" data-mv-v="${esc(v)}">
      <span class="mv-g g-${esc(g.toLowerCase())}" aria-hidden="true">${esc(g === "?" ? "·" : g)}</span>
      <span class="nom"><b>${esc(nombreVoz(v))}</b><small>${esc([GENERO[g], info[v]?.n && "acento nativo"].filter(Boolean).join(" · "))}</small></span>
      ${k >= 0 ? `<b class="mv-ord">${k + 1}</b>` : ""}</button>${htmlOir(b.idioma, v)}</div>`; };
  const filtros = [["todas", "Todas", vs.length], ["F", "Femeninas", n("F")], ["M", "Masculinas", n("M")]];
  const hayF = filtros.find(([k]) => k === f)?.[2];
  if (!hayF && f !== "todas") S.vozFiltro = f = "todas";          // un filtro que se queda sin voces (al cambiar de idioma) vuelve a «todas»
  const m = modoVoces(b), modos = S.ini.modos_voces || {};
  const ayudaModo = { narrador: "Una voz cuenta la historia. Elige una (o ninguna: la de la casa).",
    dialogo: "Los personajes actúan la escena: hablan entre ellos y nadie narra. Las voces que elijas suenan todas; a los demás se les busca una de su sexo, su edad y su acento.",
    dialogo_narrador: "La 1.ª voz es la del narrador; las demás, de los personajes. A quien no le elijas, se le busca una de su sexo, su edad y su acento." }[m];
  const genero = (v) => GENERO[info[v]?.g] || "";
  // en un diálogo, además de las elegidas, quién más habla y con qué voz
  const otros = hablanSinElegir(b).map((q) => `<li>${q.x ? `<span class="pj-cara">${retrato(q.x)}</span>` : `<span class="mv-g g-?" aria-hidden="true">·</span>`}
      <span>${esc(q.nombre)}<small>${q.voz ? esc(`su voz: ${nombreVoz(q.voz)}${genero(q.voz) ? `, ${genero(q.voz)}` : ""}`) : "se le busca una voz al grabar"}</small></span>
      ${htmlOir(b.idioma, q.voz, q.x)}${q.quita == null ? "" : `<button type="button" class="mv-ic" data-mv-sin="${q.quita}" aria-label="Quitar a ${esc(q.nombre)}" title="Quitar">${ico("x")}</button>`}</li>`).join("");
  const mas = m === "narrador" || nombresPersonajes(b).length >= MAX_PERSONAJES ? "" : `<form class="pj-crea" id="mvCrea"><input class="entrada" id="mvNuevo" maxlength="24"
      placeholder="Otro personaje, sin elegirle voz" aria-label="Nombre de otro personaje que habla" autocomplete="off" spellcheck="false"><button class="btn peq" type="submit">Añadir</button></form>`;
  return `<div class="mv-cab"><b>Voces</b><span class="faint">${vs.length} para ${esc(S.ini.idiomas[b.idioma]?.acento || b.idioma)}</span>${sel.length ? `<button type="button" class="btn fant peq" data-mv-limpiar>Quitar todas</button>` : ""}</div>
    <div class="mv-modo"><div class="segm acento" role="radiogroup" aria-label="Quién habla">${Object.entries(modos).map(([k, x]) => `<button type="button" role="radio" aria-checked="${m === k}" data-mvm="${esc(k)}" class="${m === k ? "si" : ""}" title="${esc(x.lema)}">${esc(x.nombre)}</button>`).join("")}</div>
      <small class="faint">${esc(ayudaModo)}</small></div>
    <div class="mv-filtros"><div class="segm acento" role="radiogroup" aria-label="Género">${filtros.map(([k, nom, c]) => `<button type="button" role="radio" aria-checked="${f === k}" data-mv-f="${k}" class="${f === k ? "si" : ""}" ${c ? "" : "disabled"} title="${c ? "" : "Ninguna voz de este acento"}">${nom}<small>${c}</small></button>`).join("")}</div>
      <label class="mv-busca">${ico("lupa")}<input id="mvBusca" type="search" placeholder="Buscar voz" value="${esc(S.vozBusca || "")}" autocomplete="off" spellcheck="false" aria-label="Buscar voz"></label></div>
    <div class="mv-lista" role="listbox" aria-multiselectable="true" aria-label="Voces disponibles">${lista.length ? lista.map(fila).join("")
      : `<p class="muted mv-vacio">${vs.length ? "Ninguna voz con ese filtro." : esc(S.ini.voces_aviso || "Sin voces para este acento: se usará la de la casa.")}</p>`}</div>
    <div class="mv-sel"><div class="mm-cab">${m === "narrador" ? `Elegida<span>la que cuenta</span>` : `Quién habla<span>y con qué voz</span>`}</div>
      ${sel.length || otros ? `<ol class="mv-orden">${sel.map((v, i) => {
        const narra = m === "narrador" || (m === "dialogo_narrador" && !i);
        const rol = narra ? `<em class="mv-rol">Narrador</em>`
          : `<input class="mv-nombre" data-mvn="${esc(v)}" value="${esc((b.nombres || {})[v] || "")}" maxlength="24" placeholder="Nombre (opcional)" aria-label="Nombre del personaje con la voz ${esc(nombreVoz(v))}" autocomplete="off" spellcheck="false">`;
        return `<li><b>${i + 1}</b><span>${esc(nombreVoz(v))}<small>${esc(genero(v))}</small></span>${rol}
        ${i ? `<button type="button" class="mv-ic" data-mv-sube="${i}" aria-label="Subir ${esc(nombreVoz(v))}" title="Subir">↑</button>` : `<span class="mv-ic vacio"></span>`}
        <button type="button" class="mv-ic" data-mv-q="${i}" aria-label="Quitar ${esc(nombreVoz(v))}" title="Quitar">${ico("x")}</button></li>`; }).join("")}${otros}</ol>`
        : `<p class="faint mv-auto">${m === "narrador" ? `Automática: la de la casa${vs[0] ? ` · ${esc(nombreVoz(vs[0]))}` : ""}.` : "Los personajes los pone el director, y a cada uno se le busca la voz que mejor le va."}</p>`}
      ${mas}</div>`;
}
function pintaMenu(cual) {
  const m = $(`.menu-pop[data-menu="${cual}"]`); if (!m) return;
  const enBusca = document.activeElement?.id === "mvBusca", pos = enBusca ? document.activeElement.selectionStart : 0;
  const lista = $(".mv-lista", m)?.scrollTop || 0;
  m.innerHTML = cual === "modelo" ? htmlMenuModelo() : cual === "perfil" ? htmlMenuPerfil() : cual === "personajes" ? htmlMenuPersonajes() : cual === "escenarios" ? htmlMenuEscenarios() : htmlMenuVoz();
  marcaOir();
  if (cual === "personajes") { $("#pjCrea").onsubmit = creaPersonaje; const f = $("[data-pj-foto]"); if (f) f.onclick = () => fotoPersonaje().catch((e) => tostada(esc(e.message), "err")); }
  if ($("#mvCrea", m)) $("#mvCrea", m).onsubmit = (e) => {
    e.preventDefault();
    const b = S.borrador, n = $("#mvNuevo").value.replace(/[,[\]=]/g, " ").replace(/\s+/g, " ").trim(), k = claveQuien(n); if (!k) return;
    if (k === "narrador" || [...nombresPersonajes(b), ...hablanSinElegir(b).map((q) => q.nombre)].some((x) => claveQuien(x) === k)) return tostada(k === "narrador" ? "El narrador se elige arriba" : `${esc(n)} ya habla en este vídeo`, "info");
    (b.sinVoz ||= []).push(n); pintaSelectores(); $("#mvNuevo")?.focus();
  };
  const l = $(".mv-lista", m); if (l) l.scrollTop = lista;
  if (enBusca) { const i = $("#mvBusca"); i?.focus(); i?.setSelectionRange(pos, pos); }
}
function ajustaMenu(m) {
  if (!m.isConnected) return;
  m.classList.remove("arriba"); m.style.maxHeight = "";
  const caja = m.closest(".compositor")?.getBoundingClientRect();
  if (caja && !m.classList.contains("derecha")) {          // el de un botón de la derecha se saldría de la caja, que lo corta: se corre lo justo
    m.style.left = ""; m.style.left = `${Math.min(0, caja.right - 8 - m.parentElement.getBoundingClientRect().left - m.offsetWidth)}px`;
  }
  const r = m.getBoundingClientRect(), btn = m.parentElement.querySelector("button").getBoundingClientRect(), aire = 16;
  const techo = Math.max(aire, ($(".top")?.getBoundingClientRect().bottom || 0) + 8);      // hacia arriba, hasta la barra de la página: por debajo de ella no se ve
  const debajo = innerHeight - btn.bottom - aire - 8, encima = btn.top - techo - 8;
  if (debajo < Math.min(r.height, 260) && encima > debajo) { m.classList.add("arriba"); m.style.maxHeight = encima + "px"; }
  else m.style.maxHeight = Math.max(200, debajo) + "px";
}
// El perfil del canal: de dónde sale lo que lleva el vídeo. Lo que pone y no se cambia aquí (formato, plataformas, tono…) se
// enseña en su menú, y lo que se ha cambiado para este vídeo respecto a él, también, con un botón para volver a lo suyo.
function perfilActivo() { return perfilDe(S.borrador.perfil || S.ini.ajustes?.produccion?.perfil); }
function cambiosDelPerfil() {
  const b = S.borrador, pf = perfilActivo(); if (!pf) return [];
  const idi = (k) => { const i = S.ini.idiomas[k] || {}; return `${i.idioma || k}${i.acento ? ` (${i.acento})` : ""}`; };
  const voces = (v) => String(v || "").split(",").filter(Boolean).map(nombreVoz).join(", ") || "Automática";
  const c = [];
  if (b.idioma !== pf.idioma) c.push(["Idioma", idi(b.idioma), idi(pf.idioma)]);
  const modo = (k) => S.ini.modos_voces?.[k || "narrador"]?.nombre || k;
  if (b.idioma === pf.idioma && modoVoces(b) !== (pf.modo_voces || "narrador")) c.push(["Quién habla", modo(modoVoces(b)), modo(pf.modo_voces)]);
  if (b.idioma === pf.idioma && (b.voz || "") !== (pf.voz || "")) c.push(["Voz", voces(b.voz), voces(pf.voz)]);
  const nom = (l) => l.filter(Boolean).join(", ") || "sin nombres";
  if (b.idioma === pf.idioma && (b.voz || "") === (pf.voz || "") && nom(nombresPersonajes(b)) !== nom(nombresPersonajes(repartoDelPerfil(pf))))
    c.push(["Personajes", nom(nombresPersonajes(b)), nom(nombresPersonajes(repartoDelPerfil(pf)))]);
  const est = (k) => S.ini.estilos?.[k || "2d"]?.nombre || k;
  if ((b.estilo || "2d") !== (pf.estilo || "2d")) c.push(["Estilo", est(b.estilo), est(pf.estilo)]);
  const gente = (l) => l.map((id) => nombreDe(personaje(id))).filter(Boolean).join(", ") || "ninguno fijo", suyos = gente(elegidos({ principales: pf.principales, estilo: pf.estilo }));
  if (gente(elegidos(b)) !== suyos) c.push(["Personajes principales", gente(elegidos(b)), suyos]);
  if (b.modelo !== pf.modelo) c.push(["Modelo", S.ini.modelos[b.modelo]?.nombre || b.modelo, S.ini.modelos[pf.modelo]?.nombre || pf.modelo]);
  if ((b.esfuerzo || "high") !== (pf.esfuerzo || "high")) c.push(["Razonamiento", S.ini.esfuerzos?.[b.esfuerzo || "high"]?.nombre, S.ini.esfuerzos?.[pf.esfuerzo || "high"]?.nombre]);
  return c;
}
function htmlBtnPerfil() {
  const pf = perfilActivo(), n = cambiosDelPerfil().length;
  return `${ico("capas")}<span class="nom"><em class="et">${n ? `Perfil · ${n} ${n === 1 ? "cambio" : "cambios"}` : "Perfil del canal"}</em><b>${esc(pf?.nombre || "Sin perfil")}</b></span>${ico("abajo")}`;
}
function htmlMenuPerfil() {
  const lista = S.ini.perfiles || [], pf = perfilActivo(), cambios = cambiosDelPerfil();
  const elegir = lista.length > 1 ? `<div class="mm-cab">Perfiles<span>el perfil pone lo de partida</span></div>
    ${lista.map((x) => `<button type="button" class="mm-op ${x.id === pf?.id ? "si" : ""}" role="menuitemradio" aria-checked="${x.id === pf?.id}" data-mp="${esc(x.id)}">
      <span class="nom"><b>${esc(x.nombre)}</b><small>${esc((x.fijo || []).find(([q]) => q === "Formato")?.[1] || "")} · ${esc(S.ini.modelos[x.modelo]?.nombre || x.modelo)}</small></span>${x.id === pf?.id ? ico("check") : ""}</button>`).join("")}` : "";
  const fijo = pf ? `<div class="mm-cab">Lo que pone «${esc(pf.nombre)}»<span>no se cambia desde aquí</span></div>
    <dl class="mp-fijo">${(pf.fijo || []).map(([q, v]) => `<dt>${esc(q)}</dt><dd>${esc(v)}</dd>`).join("")}</dl>` : "";
  const cam = cambios.length ? `<div class="mp-cambios"><div class="mm-cab">Cambiado para este vídeo<span>el perfil no cambia</span></div>
      <ul>${cambios.map(([q, ahora, antes]) => `<li><b>${esc(q)}</b><span>${esc(ahora)}</span><small>el perfil: ${esc(antes)}</small></li>`).join("")}</ul>
      <button type="button" class="btn fant peq" data-mp-volver>Volver a lo del perfil</button></div>`
    : `<p class="faint mp-igual">Este vídeo va tal cual dice el perfil.</p>`;
  return `${elegir}${fijo}${cam}<a class="mp-config" href="#/configuracion">${ico("ajustes")}Editar perfiles en Configuración</a>`;
}
const MENU_DE = { modelo: ["#selModelo", "#modeloBtn"], voz: ["#selVoz", "#vozBtn"], perfil: ["#selPerfil", "#perfilBtn"], personajes: ["#selPersonajes", "#personajesBtn"], escenarios: ["#selEscenarios", "#escenariosBtn"] };
// solo los menús del Estudio (los que llevan data-menu): los de las vistas de Preact (Configuración) son de ellas, y
// quitarlos por debajo dejaba su menú cerrado nada más abrirlo
function cierraMenus() { $$(".menu-pop[data-menu]").forEach((m) => m.remove()); $$("#modeloBtn, #vozBtn, #perfilBtn, #personajesBtn, #escenariosBtn").forEach((x) => x.setAttribute("aria-expanded", "false")); }
function abreMenu(cual) {
  const ya = $(`.menu-pop[data-menu="${cual}"]`);
  cierraNichos(); cierraIdiomas(); cierraMenus(); if (ya) return;
  const m = document.createElement("div");
  m.className = "menu-pop " + (["voz", "personajes", "escenarios"].includes(cual) ? "ancho" : cual === "perfil" ? "derecha" : ""); m.dataset.menu = cual; m.setAttribute("role", cual === "modelo" ? "menu" : "dialog");
  m.setAttribute("aria-label", { modelo: "Modelo y razonamiento", voz: "Voces", perfil: "Perfil del canal", personajes: "Personajes principales", escenarios: "Escenarios" }[cual]);
  // la galería cambia fuera de aquí (una escena de Blender deja gente nueva): se vuelve a pedir al abrirla
  if (cual === "personajes") Promise.all([api("/api/principales").then(ponGaleria), api("/api/munecos").then(ponMunecos)]).then(repintaPj, () => {});
  $(MENU_DE[cual][0]).append(m);
  $(MENU_DE[cual][1]).setAttribute("aria-expanded", "true");
  pintaMenu(cual);
  ajustaMenu(m);
  addEventListener("resize", () => ajustaMenu(m), { once: true });
  m.onclick = (e) => {
    const b = S.borrador, t = e.target.closest("button"); if (!t || t.disabled) return;
    const d = t.dataset;
    if (d.mm) { b.modelo = d.mm; S.modeloVisto = null; pintaLateral(); pintaTop(); actualizaEstimacion(); pintaSelectores(); }
    else if (d.me) { b.esfuerzo = d.me; actualizaEstimacion(); pintaSelectores(); }
    else if (d.mvF) { S.vozFiltro = d.mvF; pintaMenu("voz"); }
    else if (d.mvm) { b.modoVoces = d.mvm; if (d.mvm === "narrador") b.voz = vozElegidas(b).slice(0, 1).join(","); actualizaEstimacion(); pintaSelectores(); }
    else if (d.mvV && modoVoces(b) === "narrador") { b.voz = vozElegidas(b)[0] === d.mvV ? "" : d.mvV; actualizaEstimacion(); pintaSelectores(); }   // una sola: la nueva sustituye a la anterior
    else if (d.mvV) { const l = vozElegidas(b); b.voz = (l.includes(d.mvV) ? l.filter((x) => x !== d.mvV) : [...l, d.mvV]).join(","); actualizaEstimacion(); pintaSelectores(); }
    else if (d.mvQ != null) { const l = vozElegidas(b); l.splice(+d.mvQ, 1); b.voz = l.join(","); actualizaEstimacion(); pintaSelectores(); }
    else if (d.mvSube != null) { const l = vozElegidas(b), i = +d.mvSube; [l[i - 1], l[i]] = [l[i], l[i - 1]]; b.voz = l.join(","); pintaSelectores(); }
    else if (d.mvLimpiar != null) { b.voz = ""; actualizaEstimacion(); pintaSelectores(); }
    else if (d.mvSin != null) { b.sinVoz.splice(+d.mvSin, 1); pintaSelectores(); }
    else if (d.mp) eligePerfil(d.mp);                                      // repinta el compositor entero (y cierra el menú)
    else if (d.mpVolver != null) eligePerfil(perfilActivo()?.id);
    else if (d.es) { S.sitioVisto = S.sitioVisto === d.es ? "" : d.es; S.sitioVista = "general"; pintaMenu("escenarios"); }
    else if (d.esV) { S.sitioVista = d.esV; pintaMenu("escenarios"); }
    else if (d.esPon) { ponSitio(d.esPon); pintaSelectores(); }
    else if (d.esLimpiar != null) { b.escenarios = []; pintaSelectores(); }
    else if (d.pj) eligePj(d.pj);
    else if (d.pjQue) { S.pjQue = d.pjQue; pintaSelectores(); $("#pjTexto")?.focus(); }
    else if (d.pjLimpiar != null) { b.principales = []; pintaSelectores(); }
  };
  m.onchange = (e) => {
    const id = e.target.dataset.pjg; if (!id) return;
    const q = ((S.borrador.guardar ||= {})[id] ||= {}); q.si = e.target.checked;
    pintaSelectores(); if (q.si) $(`[data-pjn="${id}"]`)?.select(); else $(`[data-pjg="${id}"]`)?.focus();
  };
  m.oninput = (e) => {
    if (e.target.dataset.pjn) { ((S.borrador.guardar ||= {})[e.target.dataset.pjn] ||= { si: true }).nombre = e.target.value; $("#personajesBtn").innerHTML = htmlBtnPersonajes(); return; }
    if (e.target.id === "mvBusca") { S.vozBusca = e.target.value; pintaMenu("voz"); }
    // un nombre: sin repintar el menú (se perdería lo que se escribe); solo el botón y el aviso del perfil
    else if (e.target.dataset.mvn) { (S.borrador.nombres ||= {})[e.target.dataset.mvn] = e.target.value; const pb = $("#perfilBtn"); if (pb) pb.innerHTML = htmlBtnPerfil(); }
  };
}
let _enMenu = false;
document.addEventListener("click", (e) => { _enMenu = !!e.target.closest(".menu-pop[data-menu], #modeloBtn, #vozBtn, #perfilBtn, #personajesBtn, #escenariosBtn"); }, true);
document.addEventListener("click", () => { if (!_enMenu) cierraMenus(); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && $(".menu-pop[data-menu]")) { const cual = $(".menu-pop[data-menu]").dataset.menu; cierraMenus(); $(MENU_DE[cual]?.[1] || "#vozBtn")?.focus(); } });
function usdPunto(cupo) {
  const b = (S.costes?.claude?.barras || []).find((x) => x.clave === cupo);
  return b?.usd_punto ?? (S.costes?.claude?.plan?.usd_punto || 0) * (cupo === "fable" ? 0.5 : 1);
}
function actualizaEstimacion() {
  const b = S.borrador, el = $("#estim"); if (!el) return;
  const n = b.ideas.filter((x) => x.trim()).length, p = S.ini.ajustes.produccion;
  const t = tipicoDe(b.modelo, b.esfuerzo), cupo = S.ini.modelos[b.modelo]?.cupo;
  let txt = "";
  if (n && t) {
    const pts = (b.seguido ? t.video : t.guion) * n, dol = (b.seguido ? t.usd : t.usd_guion) * n;
    const enCupo = t.video != null ? `≈ ${usd(dol)} (${pct(pts, 1)} ${cupo === "fable" ? "del uso de Fable" : "del uso semanal"})` : `≈ ${usd(dol)}`;
    const fable = cupo === "fable";
    const min = S.ini.tiempos?.[b.modelo]?.[b.seguido ? "video" : b.conVoz ? "guion" : "texto"] ?? (b.seguido ? (fable ? 160 : 60) : (fable ? 25 : 10));
    // «3D realista» lo pinta Blender: a lo que tarda Claude se le suman las horas de tarjeta, que no gastan cupo y van de un vídeo en un vídeo
    const pf = perfilActivo(), [fijo, porS] = S.ini.estilos?.[b.estilo]?.[pf?.pintar === "maquinas" ? "pinta_fuera" : "pinta"] || [0, 0];
    const pinta = b.seguido ? n * (fijo + porS * (pf?.formato?.duracion || 58)) : 0;
    txt = `${enCupo} · ≈ ${dur(min >= 20 ? Math.round((min + pinta) / 5) * 5 : min)}${pinta ? pf?.pintar === "maquinas" ? ", con el pintado en máquinas alquiladas (aparte: pide permiso con el precio)" : ", casi todo pintando en Blender" : ""}`;
    const vez = S.ini.a_la_vez?.[b.modelo]?.n;
    if (vez && n > vez) txt += ` · ${vez} a la vez, el resto en cola`;
    const cap = S.costes?.claude?.capacidad?.[b.modelo];
    if (t.video > 100 || cap === 0) txt += b.seguido || t.video > 100 ? " · ahora no cabe: esperará al cupo" : "";
  }
  el.textContent = txt;
  const varias = b.ideas.length > 1;                // con varias cajas el botón habla en plural, aunque aún estén vacías
  $("#txtGenerar").textContent = b.seguido ? (n > 1 ? `Generar ${n} vídeos` : varias ? "Generar vídeos" : "Generar vídeo")
    : n > 1 ? `Generar ${n} guiones` : (varias ? "Generar guiones" : "Generar guion") + (b.conVoz ? (varias ? " y voces" : " y voz") : "");
  const f = faltan(b), g = $("#generar");
  const yt = b.ideas.some((x) => /youtube\.com|youtu\.be|tiktok\.com|instagram\.com|facebook\.com|fb\.watch/i.test(x));
  g.disabled = !n || f.length > 0 || yt;
  g.title = f.length ? "Falta conectar: " + f.join(", ") : "";
}
async function generar() {
  const b = S.borrador;
  const ideas = b.ideas.map((t, i) => [t.trim(), b.nichos[i]]).filter(([t]) => t).map(([texto, n]) => ({ texto, perfil: b.perfil, idioma: b.idioma, modelo: b.modelo, esfuerzo: b.esfuerzo,
    nicho: n && n !== "sorpresa" ? nicho(n).nombre : "", voz: b.voz, modo_voces: modoVoces(b), personajes: nombresPersonajes(b),
    estilo: b.estilo || "2d", modo: b.seguido ? "todo" : b.conVoz ? "guion" : "texto", principales: elegidos(b), escenarios: sitiosDe(b),
    guardar: Object.fromEntries(elegidos(b).filter((id) => b.guardar?.[id]?.si).map((id) => [id, b.guardar[id].nombre ?? personaje(id).nombre_sugerido])) }));
  const g = $("#generar");
  g.disabled = true; g.innerHTML = `<span class="giro"></span>Creando…`; $("#errComp").textContent = "";
  try {
    const r = await api("/api/videos", { ideas });
    chispas(g, 22);
    b.ideas = [""]; b.nichos = [nichoInicial(0)]; b.ids = [++S.ideaSeq]; S.pensando = {};
    b.principales = [...(perfilActivo()?.principales || [])]; b.guardar = {}; b.escenarios = []; S.sitioVisto = "";
    tostada(r.nombres.length === 1 ? "Vídeo creado" : `${r.nombres.length} vídeos creados`, "run");
    pintaCompositor();
    S.filtro = "todos";
    await refresca();
  } catch (e) {
    $("#errComp").textContent = e.message;
    g.innerHTML = `${ico("chispa")}<span id="txtGenerar"></span>`; actualizaEstimacion();
  }
}

/* avisos fijos (banners) */
function pintaAvisos() {
  const el = $("#avisos"); if (!el) return;
  const a = [], f = faltan(), c = S.costes?.claude, v = S.costes?.vast;
  if (f.length) a.push(["amar", "llave", `Falta conectar <b>${f.join(", ")}</b>.`, `<button class="btn peq" data-acc="conectar">Conectar</button>`]);
  if (c && !c.ok && c.error && !c.sin_cuenta) a.push(["azul", "info", `Uso de Claude sin leer: ${esc(c.error)}.`, ""]);
  // un reinicio ya pasado es una lectura vieja: ese cupo ya volvió a cero
  const lleno = (c?.barras || []).find((b) => (b.clave === "semanal" || b.clave === "fable") && b.pct >= 90
    && (!b.reinicio || b.reinicio * 1000 > Date.now()));
  if (lleno) a.push(["amar", "alerta", `${lleno.clave === "fable" ? "Fable" : "Cupo semanal"} al <b>${pct(lleno.pct)}</b> · vuelve ${cuando(lleno.reinicio)}`, ""]);
  if (v?.aviso) a.push(["rojo", "gpu", `Poco saldo en Vast.ai: <b>${usd(v.saldo)}</b>.`, `<a class="btn peq" href="https://cloud.vast.ai/billing/" target="_blank" rel="noopener">Recargar ${ico("externo")}</a>`]);
  el.innerHTML = a.map(([t, i, txt, acc]) => `<div class="aviso ${t}">${ico(i)}<div>${txt}</div>${acc ? `<div class="acc">${acc}</div>` : ""}</div>`).join("");
  el.onclick = (e) => {
    const b = e.target.closest("[data-acc]"); if (!b) return;
    if (b.dataset.acc === "conectar") abreBienvenida(f[0] === "Claude" ? 1 : f[0] === "Cartesia" ? 2 : 3);
  };
}

/* filtros y lista */
const FILTROS = [
  ["todos", "Todos", () => true],
  ["marcha", "En marcha", (v) => [...CORRIENDO, "en_cola"].includes(v.estado)],
  ["revision", "Para revisar", (v) => ["revision", "permiso"].includes(v.estado)],
  ["terminados", "Terminados", (v) => v.estado === "terminado"],
  ["problemas", "Con problemas", (v) => ["error", "interrumpido", "sin_cupo", "atascado"].includes(v.estado)],
];
function pintaFiltros() {
  const el = $("#filtros"); if (!el) return;
  el.innerHTML = FILTROS.map(([k, t, f]) => {
    const n = S.videos.filter(f).length;
    if (k !== "todos" && k !== S.filtro && !n) return "";
    return `<button role="tab" aria-selected="${S.filtro === k}" class="${S.filtro === k ? "si" : ""}" data-f="${k}">${t}<span class="n">${n}</span></button>`;
  }).join("");
  el.onclick = (e) => { const b = e.target.closest("[data-f]"); if (b) { S.filtro = b.dataset.f; pintaFiltros(); pintaLista(); } };
  indicador(el, "button.si", "filtros");
}

function pintaLista() {
  const el = $("#lista"); if (!el) return;
  // en el Estudio, solo lo que está vivo (haciéndose, en cola, esperando algo de ti); en «Tus vídeos», todos
  const enEstudio = S.vista === "estudio";
  const f = enEstudio ? VIVO : (FILTROS.find((x) => x[0] === S.filtro) || FILTROS[0])[2];
  const vs = S.videos.filter(f);
  if (enEstudio) {
    $("#barraMarcha").hidden = !vs.length;
    $("#nMarcha").textContent = vs.length;
    $("#verTodos").innerHTML = `<span>Ver todos<span class="largo"> tus vídeos</span></span>${ico("flecha")}`;
  }
  if (!vs.length) {
    const h = !S.videos.length ? htmlVacio() : enEstudio ? htmlCalma() : `<div class="vacio" style="grid-column:1/-1">Ningún vídeo en este grupo.</div>`;
    if (el.dataset.vacio !== h) { el.innerHTML = h; el.dataset.vacio = h; }
    el.onclick = (e) => {
      const b = e.target.closest("[data-ej]"); if (!b) return;
      S.borrador.ideas = [b.dataset.ej]; S.borrador.nichos = ["sorpresa"]; S.borrador.ids = [++S.ideaSeq]; S.pensando = {};
      if (S.vista !== "estudio") { S.enfocaIdea = true; location.hash = "#/"; return; }       // la caja de la idea está en el Estudio
      pintaCompositor(); $("textarea[data-i='0']").focus(); $("#comp").scrollIntoView({ behavior: "smooth", block: "nearest" });
    };
    return;
  }
  el.onclick = null;
  delete el.dataset.vacio;
  $$(".vacio, .calma", el).forEach((n) => n.remove());
  const hay = new Map($$(".video", el).map((n) => [n.dataset.n, n]));
  vs.forEach((v, i) => {
    let n = hay.get(v.nombre), nueva = false;
    if (!n) {
      n = document.createElement("article");
      n.dataset.n = v.nombre; n.tabIndex = 0; n.setAttribute("role", "button");
      // con el guion pendiente de revisar, la tarjeta abre directamente «Guion y voz» (como su botón)
      const abre = () => { if (S.videos.find((x) => x.nombre === v.nombre)?.estado === "revision") S.pestanaPedida = "guion"; location.hash = "#/v/" + v.nombre; };
      n.addEventListener("click", (e) => { if (!e.target.closest("button,a")) abre(); });
      n.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target === n) abre(); });
      nueva = true;
    }
    const firma = [v.estado, v.titulo, v.miniatura, (v.acciones || []).join(), v.paso, v.idioma, v.modelo, v.duracion, v.motivo, (v.ayudantes || []).length > 0].join("|");
    if (n.dataset.firma !== firma) {
      const cambio = !nueva && n.dataset.firma && n.dataset.firma.split("|")[0] !== v.estado;
      n.className = `tarjeta video luz ${CORRIENDO.includes(v.estado) && v.estado !== "atascado" ? "run" : v.tono === "review" ? "review" : v.tono === "err" ? "err" : ""}`;
      if (nueva) { n.classList.add("entra"); n.style.setProperty("--i", S.listaPrimera ? Math.min(i, 10) : 0); }
      if (cambio) n.classList.add("destello");
      n.innerHTML = htmlTarjeta(v);
      n.dataset.firma = firma;
      $$("[data-a]", n).forEach((b) => (b.onclick = (e) => { e.stopPropagation(); accion(v.nombre, b.dataset.a, b); }));
    } else actualizaTarjeta(n, v);
    if (el.children[i] !== n) el.insertBefore(n, el.children[i] || null);
    hay.delete(v.nombre);
  });
  hay.forEach((n) => n.remove());
  requestAnimationFrame(() => continuo(el));
}

// vivo: todo lo que no está ni terminado ni guardado tras detenerlo
const VIVO = (v) => !["terminado", "detenido"].includes(v.estado);
function htmlCalma() {
  const t = S.videos.filter((v) => v.estado === "terminado").length, n = S.videos.length;
  const txt = t ? `${t} ${t === 1 ? "vídeo terminado" : "vídeos terminados"}${n > t ? ` · ${n - t} ${n - t === 1 ? "guardado" : "guardados"}` : ""}` : `${n} ${n === 1 ? "vídeo guardado" : "vídeos guardados"}`;
  return `<a class="calma" href="#/videos" style="grid-column:1/-1">${ico("film")}<span class="calma-txt"><b>Nada en marcha ahora mismo</b><small>${txt}</small></span><span class="btn peq">Ver tus vídeos${ico("flecha")}</span></a>`;
}
function htmlVacio() {
  return `<div class="vacio" style="grid-column:1/-1"><div class="luna">${logo()}</div><h3>Aún no hay vídeos</h3>
    <p style="margin:0">Escribe una idea o prueba una de estas.</p>
    <div class="ejemplos">${EJEMPLOS.slice(0, 4).map((e) => `<button data-ej="${esc(e)}">${esc(e)}</button>`).join("")}</div></div>`;
}
const pildora = (v) => `<span class="estado t-${v.tono}"><span class="punto"></span>${esc(v.estado_txt)}</span>`;
function textoPct(v) {
  if (v.estado === "terminado") return `<span class="vpct">Listo<small>${v.duracion ? Math.round(v.duracion) + " s" : ""}</small></span>`;
  if (v.estado === "borrador" || v.pct == null) return "";
  return `<span class="vpct num" data-c="pct">${Math.floor(v.pct)} %<small>${esc(v.paso_txt || "")}</small></span>`;
}
// una sola barra: el porcentaje del vídeo entero
function htmlBarra(v) {
  if (v.pct == null || v.estado === "borrador") return "";
  const viva = CORRIENDO.includes(v.estado) && v.estado !== "atascado";
  return `<div class="barra1 ${viva ? "viva" : "parada"} ${v.tono === "err" ? "error" : ""}" data-c="barra" aria-hidden="true"><b style="width:${Math.min(100, v.pct).toFixed(1)}%"></b></div>`;
}
const conVoz = (v) => (v.hitos || []).includes(3);
// Los tiempos, siempre a la vista: lo que lleva, lo que falta y a qué hora acaba, con el total debajo. Parado, en cola o por revisar también se dice lo que falta.
function htmlTiempos(v) {
  const m = v.minutos || 0, f = v.falta_min, celda = (et, valor, sub, cls = "") => `<div class="${cls}"><span>${et}</span><b class="num">${valor}</b><small>${sub}</small></div>`;
  const lleva = m >= 1 ? dur(m) : v.empezo ? "< 1 min" : "0 min", desde = v.empezo ? `desde ${diaDe(v.empezo) === "hoy" ? "" : `${diaDe(v.empezo)}, `}${hora12(new Date(v.empezo * 1000))}` : "sin empezar";
  if (v.estado === "terminado") return m >= 1 || v.acabo ? celda("Tardó", m >= 1 ? dur(m) : "—", "de trabajo") + (v.acabo ? celda("Terminó", hora12(new Date(v.acabo * 1000)), diaDe(v.acabo), "fin") : "") : "";
  const total = f != null ? `total ≈ ${dur(m + f)}` : "sin calcular";
  const guion = v.estado !== "revision" && (v.hasta === 2 || v.hasta === 3) ? " · el guion" : "";
  let fin = null, nota = { en_cola: "según la cola", borrador: "al empezar", revision: "cuando lo apruebes", permiso: "con tu permiso", atascado: "sin avances" }[v.estado] || "al reanudar";
  if (f != null && ["trabajando", "voz"].includes(v.estado)) fin = Date.now() / 1000 + f * 60;
  else if (f != null && v.estado === "sin_cupo" && v.espera?.hasta) fin = Math.max(v.espera.hasta, Date.now() / 1000) + f * 60;
  else if (v.estado === "voz") nota = "en un momento";
  return celda("Transcurrido", lleva, desde) + celda("Restante", f != null ? `<i>≈ </i>${dur(f)}` : "—", total)
    + celda("Termina", fin ? `<i>≈ </i>${hora12(new Date(fin * 1000))}` : "—", fin ? diaDe(fin) + guion : nota, fin ? "fin" : "");
}
function lineaAhora(v) {
  if (CORRIENDO.includes(v.estado)) {
    const quieto = v.estado === "atascado" ? `<span class="warn">${haceSeg(v.hace).replace("hace ", "")} sin avances</span>`
      : v.ocupado ? `<span class="faint">lleva ${haceSeg(v.hace).replace("hace ", "")}</span>` : "";
    return `<span class="giro"></span><span>${esc(v.ahora || v.fase_desc || "Trabajando")}</span>${quieto}`;
  }
  if (v.estado === "en_cola") return `${ico("reloj")}<span>${esc(v.motivo || "En cola")}</span>`;
  if (v.estado === "revision") return `${ico("editar")}<span>${conVoz(v) ? "Revisa el guion y la voz" : "Revisa el guion: la voz aún no se ha grabado"}</span>`;
  if (v.estado === "permiso") return `${ico("moneda")}<span>${v.pendiente ? "Falta pintar el vídeo final" : "Pintarlo"} en máquinas alquiladas: ≈ ${usd(v.presupuesto?.dolares || 0)}</span>`;
  if (v.estado === "terminado") return `${ico("check", "ok")}<span>Listo para publicar</span>`;
  if (v.estado === "detenido") return `${ico("check", "ok")}<span>Lo hecho está guardado</span>`;
  if (v.estado === "sin_cupo") {
    // en espera por un límite de Claude (el de 5 horas, el semanal…): la fábrica dice hasta cuándo, y sigue sola
    if (v.espera?.hasta) return `${ico("reloj")}<span>${v.espera.hora_sabida === false ? "Claude no responde · se prueba" : "En espera de Claude · sigue solo"} ${cuando(v.espera.hasta)}</span>`;
    const b = (S.costes?.claude?.barras || []).find((x) => x.clave === (v.modelo.includes("fable") ? "fable" : "semanal"));
    return `${ico("reloj")}<span>${b?.reinicio ? `Sigue ${cuando(b.reinicio)}` : "Esperando al cupo"}</span>`;
  }
  if (v.estado === "borrador") return `${ico("chispa")}<span>Listo para empezar</span>`;
  return "";
}
// los ayudantes, por lo que hacen: el verificador y los críticos traen su oficio (su descripción suele venir en inglés)
const nombreAyudante = (a) => (a.tipo === "verificador" ? "Verifica los datos" : a.tipo === "critico" ? `Crítico: ${a.desc}` : a.desc);
const htmlAyudantes = (v) => (v.ayudantes || []).slice(0, 6).map((a) => `<span class="ayudante" title="${esc(nombreAyudante(a))}">${esc(recorta(nombreAyudante(a), 34))}</span>`).join("")
  + ((v.ayudantes || []).length > 6 ? `<span class="ayudante">+${v.ayudantes.length - 6}</span>` : "");
const BOTON = {
  revision: ["abrir:guion", "Revisar guion", "editar", "prim"], permiso: ["abrir:progreso", "Decidir", "moneda", "prim"], terminado: ["abrir:desc", "Ver vídeo", "play", ""],
  borrador: ["generar_guion", "Generar guion y voz", "chispa", "prim"], error: ["reanudar", "Reanudar", "recargar", "prim"],
  interrumpido: ["reanudar", "Reanudar", "recargar", "prim"], en_pausa: ["reanudar", "Seguir", "play", "prim"],
  detenido: ["reanudar", "Reanudar", "play", ""], sin_cupo: ["reanudar", "Reintentar ahora", "recargar", ""],
  atascado: ["reanudar", "Reanudar", "recargar", ""], en_cola: ["quitar_cola", "Sacar de la cola", "x", "fant"],
};
function botonesTarjeta(v) {
  const b = BOTON[v.estado];
  if (!b) return "";
  const bajar = v.estado === "terminado" ? `<a class="btn peq" href="/api/videos/${esc(v.nombre)}/archivo/master?descargar=1" download>${ico("descargar")}Descargar</a>` : "";
  return `<div class="vbotones"><button class="btn peq ${b[3]}" data-a="${b[0]}">${ico(b[2])}${b[1]}</button>${bajar}</div>`;
}
function htmlTarjeta(v) {
  const corr = CORRIENDO.includes(v.estado);
  const mini = v.miniatura ? `<img src="${esc(v.miniatura)}" alt="" loading="lazy" decoding="async">` : `<div class="vacia">${ico(v.estado === "terminado" ? "film" : "chispa")}</div>`;
  const c = v.coste;
  return `<div class="miniatura">${mini}<div class="marco">${v.duracion ? `<span class="duracion">${Math.round(v.duracion)} s</span>` : ""}</div></div>
    <div class="vcuerpo">
      <div class="vcab"><div class="vtitulo">${esc(v.titulo)}</div>${c ? `<div class="vcoste ${c.en_vivo && corr ? "vivo" : ""}" title="Claude ${usd(c.claude)} · Vast ${usd(c.vast, 3)} · Voz ${usd(c.voz, 3)}"><b class="num" data-c="coste">${usd(c.total)}</b><span>coste</span></div>` : ""}</div>
      <div class="vmeta">${chipIdioma(v)}<span class="chip ${v.modelo.includes("fable") ? "fable" : "opus"}">${esc(v.modelo_txt)}${v.esfuerzo && v.esfuerzo !== "high" ? ` · ${esc(v.esfuerzo_txt)}` : ""}</span><span>${hace(v.creado)}</span></div>
      <div class="vestado">${pildora(v)}${textoPct(v)}</div>
      ${htmlBarra(v)}
      <div class="vtiempos" data-c="tiempos">${htmlTiempos(v)}</div>
      <div class="vahora" data-c="ahora">${lineaAhora(v)}</div>
      ${v.ayudantes?.length ? `<div class="ayudantes" data-c="ayud">${htmlAyudantes(v)}</div>` : ""}
      ${v.motivo && !corr && v.estado !== "en_cola" ? `<div class="vmotivo">${esc(v.motivo)}</div>` : ""}
      ${botonesTarjeta(v)}
    </div>`;
}
function actualizaTarjeta(n, v) {
  const p = $('[data-c="pct"]', n); if (p) { const h = `${Math.floor(v.pct)} %<small>${esc(v.paso_txt || "")}</small>`; if (p.innerHTML !== h) p.innerHTML = h; }
  const barra = $('[data-c="barra"] b', n); if (barra && v.pct != null) barra.style.width = Math.min(100, v.pct).toFixed(1) + "%";
  const tp = $('[data-c="tiempos"]', n); if (tp) { const h = htmlTiempos(v); if (tp._h !== h) { tp._h = h; tp.innerHTML = h; } }
  const a = $('[data-c="ahora"]', n); if (a) { const h = lineaAhora(v); if (a.innerHTML !== h) a.innerHTML = h; }
  const ay = $('[data-c="ayud"]', n); if (ay) { const h = htmlAyudantes(v); if (ay.innerHTML !== h) ay.innerHTML = h; }
  const c = $('[data-c="coste"]', n);
  if (c && v.coste) { const t = usd(v.coste.total); if (c.textContent !== t) { c.textContent = t; c.animate([{ color: "#fff", transform: "scale(1.08)" }, { transform: "none" }], { duration: 600 }); } }
}

/* el lateral: la cuenta, los servicios y los últimos 30 días */
// Cuando el Estudio llena la ventana, el lateral tiene que caber entero: se aprieta por escalones (menos aire, sin los pies
// de cada servicio, sin el resumen de 30 días…) hasta que cabe, sea cual sea el alto de la ventana y lo que traiga dentro.
const ESCALONES = ["aj1", "aj2", "aj3", "aj4", "aj5", "aj6"];
function ajustaLateral() {
  const el = $("#lateral"), caja = $("#vista"); if (!el || !caja) return;
  el.classList.remove(...ESCALONES);
  const cs = getComputedStyle(caja);
  if (cs.overflowY !== "hidden") return;                       // la página se desplaza (móvil, ventana muy baja): nada que apretar
  const hueco = caja.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
  const pide = () => { const hs = [...el.children].filter((c) => c.offsetHeight); return hs.reduce((s, c) => s + c.offsetHeight, 0) + (parseFloat(getComputedStyle(el).rowGap) || 0) * Math.max(0, hs.length - 1); };
  for (const c of ESCALONES) { if (pide() <= hueco) break; el.classList.add(c); }
}
function pintaLateral() {
  const el = $("#lateral"); if (!el) return;
  const e0 = S.lateralPrimera ? "entra" : "";
  el.classList.toggle("primera", S.lateralPrimera);
  el.innerHTML = `<div class="tarjeta pad cuenta luz ${e0}" style="--i:1">${htmlRecursos()}</div><div class="tarjeta pad luz ${e0}" style="--i:2">${htmlSemana()}</div>`;
  animaNumeros(el);
  const tira = $("#teDaMovil");
  if (tira) tira.innerHTML = S.limite ? `${ico("capas")}<span>Te da para <b class="num">${entero(S.limite.vids)}</b> ${S.limite.vids === 1 ? "vídeo más" : "vídeos más"}</span><small>Lo primero que se acaba: ${S.limite.que}</small>${ico("flecha")}` : "";
  if (S.lateralPrimera) { S.lateralPrimera = false; setTimeout(() => el.classList.remove("primera"), 1400); }
  ajustaLateral();
  if (window.ResizeObserver) {
    S.obsLateral ??= new ResizeObserver(() => ajustaLateral());
    S.obsLateral.disconnect();
    [...el.children, $("#vista")].forEach((n) => S.obsLateral.observe(n));
  }
  const alClic = (e) => {
    const b = e.target.closest("[data-acc]"); if (!b) return;
    if (b.dataset.acc === "conectar") abreBienvenida(1);
    if (b.dataset.acc === "refrescar") refrescaCostes(b);
  };
  el.onclick = alClic;
}
async function refrescaCostes(b) {
  if (b) { b.disabled = true; b.innerHTML = `<span class="giro"></span>`; }
  try { await api("/api/costes/actualizar", {}); setTimeout(refresca, 3500); } catch (e) { tostada(e.message, "err"); }
}
function htmlClaude(compacto, sinCapacidad) {
  const c = S.costes?.claude;
  const cab = `<div class="titulo-sec"><h3>${ico("rayo")}Claude ${c?.plan?.precio ? `<span class="chip">${esc(c.plan.nombre)} · ${usd(c.plan.precio, 0)}/mes</span>` : ""}</h3>
    <button class="btn fant peq" data-acc="refrescar" title="Volver a leer el uso">${ico("recargar")}</button></div>`;
  if (!c || c.sin_cuenta) return cab + `<p class="muted" style="margin:0 0 12px">Conecta Claude para empezar.</p><button class="btn prim peq" data-acc="conectar">Conectar Claude</button>`;
  if (!c.barras.length) return cab + `<p class="muted" style="margin:0">${esc(c.error || "Leyendo tu uso…")}</p>`;
  const barras = c.barras.map((b) => {
    const alto = b.pct >= 85;
    const pista = b.fabrica != null
      ? `<i class="fab" style="width:${Math.min(100, b.fabrica)}%"></i><i class="otr" style="width:${Math.min(100 - b.fabrica, b.otros)}%"></i>`
      : `<i class="uno" style="width:${Math.min(100, b.pct)}%"></i>`;
    return `<div class="barra-uso"><div class="cab"><b>${esc(b.nombre)}</b><span class="num" ${num("cl-" + b.clave, b.pct, "pct")}>${pct(b.pct)}</span></div>
      <div class="carril ${alto ? "alto" : ""}">${pista}</div>
      <div class="pie"><span>${b.reinicio ? `Se reinicia ${cuando(b.reinicio)}` : ""}</span><span>${b.usd_usado != null ? `≈ ${usd(b.usd_usado)} usados` : ""}</span></div></div>`;
  }).join("");
  const cap = c.capacidad || {};
  const capHtml = Object.entries(cap).filter(([, n]) => n != null).map(([k, n]) => `<div><b class="num">${n}</b>más con ${esc(S.ini.modelos[k]?.nombre || k)}</div>`).join("");
  const viejo = c.ts && Date.now() / 1000 - c.ts > 1800 ? `<p class="faint" style="font-size:12px;margin:10px 0 0">Última lectura ${hace(c.ts)}${c.error ? ` · ${esc(c.error)}` : ""}</p>` : "";
  return cab + barras + `<div class="leyenda"><span><i style="background:var(--grad)"></i>Fábrica</span><span><i style="background:rgb(var(--azul-rgb) / .7)"></i>Otros usos</span></div>`
    + (capHtml && !sinCapacidad ? `<div class="capacidad">${capHtml}</div>` : "") + viejo
    + (compacto ? "" : `<p class="faint" style="font-size:12.5px;margin:14px 0 0">1 % semanal ≈ ${usd(c.plan.usd_punto)}${(c.barras.find((b) => b.clave === "fable") || {}).usd_punto ? ` · 1 % de Fable ≈ ${usd(c.barras.find((b) => b.clave === "fable").usd_punto)}` : ""}</p>`);
}
// lo que queda de cada servicio, por grupos (Claude: el uso de la semana; la voz; el render), todo con la misma forma: su
// logo, su barra y para cuántos vídeos da; arriba, lo primero que se acaba
const VAST_POR_VIDEO = 0.15;
function htmlRecursos() {
  const c = S.costes?.claude, v = S.costes?.vast || {}, ca = S.costes?.cartesia || {};
  const grupos = [];
  const reparto = (b) => (b.fabrica != null
    ? `<i class="fab" style="width:${Math.min(100, b.fabrica)}%"></i><i class="otr" style="width:${Math.min(100 - b.fabrica, b.otros)}%"></i>`
    : `<i class="uno" style="width:${Math.min(100, b.pct)}%"></i>`);
  // Claude: una fila por ventana de uso (la de 5 horas y las semanales). Cada una dice cuándo vuelve a cero: son ventanas
  // distintas y se reinician a horas distintas (la de 5 horas cuenta desde que empiezas; la semanal cae a una hora fija).
  const claude = [], cincoHoras = [];
  if (!c || c.sin_cuenta) {
    claude.push({ id: "claude", marca: "claude", nombre: "Claude", sub: "Sin conectar", vids: null,
      extra: `<button class="btn prim peq" data-acc="conectar" style="margin-top:10px">Conectar Claude</button>` });
  } else if (!c.barras.length) {
    claude.push({ id: "claude", marca: "claude", nombre: "Claude", sub: esc(c.error || "Leyendo tu uso…"), vids: null });
  } else {
    const mv = modeloVisto(), cupoElegido = S.ini.modelos[mv]?.cupo;
    c.barras.forEach((b) => {
      if (b.clave === "sesion") {          // la ventana corta: sin «vídeos más» (no dice cuántos caben, solo cuánto llevas ahora)
        cincoHoras.push({ id: "cl-sesion", marca: "claude", nombre: esc(b.nombre), ventana: "Vuelve a cero cuando pasan 5 horas desde que empezaste",
          sub: `<b>${pct(b.pct)}</b> usado ahora mismo`, alto: b.pct >= 85, carril: reparto(b), reinicio: b.reinicio, reiniciaTxt: "Vuelve a cero" });
        return;
      }
      // todas las barras de uso, siempre a la vista (antes un botón escondía la que no era del modelo elegido); los «vídeos que
      // caben» son los del modelo elegido si gasta de esa barra, y si no, los del más reciente que sí
      const delCupo = Object.keys(S.ini.modelos).filter((m) => S.ini.modelos[m].cupo === b.clave).sort().reverse();
      const k = cupoElegido === b.clave ? mv : delCupo[0];
      claude.push({ id: "cl-" + b.clave, marca: "claude", nombre: esc(b.nombre), elegido: cupoElegido === b.clave,
        sub: `<b>${pct(b.pct)}</b> usado${k ? ` · ${esc(S.ini.modelos[k].nombre)}` : ""}`,
        vids: k ? c.capacidad?.[k] ?? null : null, alto: b.pct >= 85, claude: true, carril: reparto(b),
        reinicio: b.reinicio, reiniciaTxt: "Se reinicia",
        izq: b.fabrica != null ? `<span class="ley"><i class="fab"></i>Fábrica ${pct(b.fabrica, 1)}</span><span class="ley"><i class="otr"></i>Otros usos ${pct(b.otros, 1)}</span>` : "",
        der: b.usd_usado != null ? `≈ ${usd(b.usd_usado)}` : "" });
    });
    // Una cuenta recién conectada solo trae la ventana de 5 horas: sin esto el grupo del uso semanal se quedaba vacío.
    if (!claude.length) claude.push({ id: "cl-" + cupoElegido, marca: "claude", elegido: true,
      nombre: cupoElegido === "fable" ? "Uso semanal de Fable" : "Uso semanal (todos los modelos)",
      sub: `<b>0 %</b> usado · ${esc(S.ini.modelos[mv].nombre)}`, vids: c.capacidad?.[mv] ?? null, claude: true,
      carril: reparto({ pct: 0 }), izq: "Aún sin uso esta semana", der: "" });
  }
  grupos.push({ titulo: `Claude · límites de uso${c?.plan?.nombre ? ` <span class="chip peq">${esc(c.plan.nombre)}</span>` : ""}`,
    nota: "Cada uno vuelve a cero por su cuenta", filas: [...claude, ...cincoHoras] });
  if (ca.creditos) {
    grupos.push({ titulo: "Voz · últimos 30 días", filas: [{ id: "cartesia", marca: "cartesia", nombre: "Cartesia", sub: `Plan ${esc(ca.nombre || "")}`, vids: ca.videos_restantes,
      alto: ca.pct >= 85, carril: carrilCartesia(ca),
      izq: `${pct(ca.pct, ca.pct < 10 ? 1 : 0)} · ${entero(ca.total_cuenta ?? ca.usados)} de ${entero(ca.creditos)} créditos` }] });
  }
  const maq = (v.maquinas || []).length;
  grupos.push({ titulo: "Render · saldo", filas: [{ id: "vast", marca: "vastai", nombre: "Vast.ai", sub: maq ? `${maq} ${maq === 1 ? "GPU alquilada ahora" : "GPU alquiladas ahora"}` : "GPU por minutos",
    vids: v.saldo != null ? Math.floor(v.saldo / VAST_POR_VIDEO) : null, aviso: v.aviso,
    izq: v.saldo != null ? `<span ${num("vast-saldo", v.saldo)}>${usd(v.saldo)}</span> de saldo` : esc(v.error || "Sin leer"),
    der: `≈ ${usd(VAST_POR_VIDEO)} por vídeo` }] });

  // lo que limita: de Claude cuenta el modelo que más da (se elige al lanzar); del resto, cada uno
  const filas = grupos.flatMap((g) => g.filas);
  const cl = filas.filter((f) => f.claude && f.vids != null);
  const mejorClaude = cl.length ? (cl.find((f) => f.elegido) || cl[0]) : null;
  const cuentan = [mejorClaude, ...filas.filter((f) => !f.claude && f.vids != null)].filter(Boolean);
  const limite = cuentan.length ? cuentan.reduce((a, b) => (b.vids < a.vids ? b : a)) : null;
  if (limite) limite.frena = true;
  S.limite = limite ? { vids: limite.vids, que: limite.claude ? "Claude" : limite.nombre } : null;

  const fila = (f) => `<div class="recurso ${f.frena ? "frena" : ""} ${f.vids === 0 ? "agotado" : ""} ${f.aviso ? "aviso" : ""}">
    <div class="rec-cab">${marca(f.marca, false)}<div class="rec-nom"><b>${f.nombre}</b><span>${f.sub}</span></div>
      ${f.vids === undefined ? "" : `<div class="rec-vid">${f.vids == null ? "<b>—</b>" : `<b class="num" ${num("rec-" + f.id, f.vids, "int")}>${entero(f.vids)}</b>`}<small>${f.vids === 1 ? "vídeo más" : "vídeos más"}</small></div>`}</div>
    ${f.carril ? `<div class="carril ${f.alto ? "alto" : ""}">${f.carril}</div>` : ""}
    ${f.izq || f.der ? `<div class="pie"><span class="izq">${f.izq || ""}</span><span>${f.der || ""}</span></div>` : ""}
    ${f.reinicio ? `<div class="rec-cuando" title="${esc(f.ventana || "")}">${ico("reloj")}<span>${f.reiniciaTxt || "Vuelve a cero"} <b>${cuando(f.reinicio)}</b></span></div>` : ""}${f.extra || ""}</div>`;
  const viejo = c?.ts && Date.now() / 1000 - c.ts > 1800 ? `<p class="faint" style="font-size:12px;margin:10px 0 0">Última lectura de Claude ${hace(c.ts)}${c.error ? ` · ${esc(c.error)}` : ""}</p>` : "";
  return `<div class="titulo-sec"><h3>${ico("capas")}Te da para</h3>
      <button class="btn fant peq" data-acc="refrescar" title="Volver a leer el uso">${ico("recargar")}</button></div>
    ${grupos.map((g) => `<div class="rec-grupo"><div class="rec-tit"><b>${g.titulo}</b>${g.nota ? `<span>${g.nota}</span>` : ""}</div>${g.filas.map(fila).join("")}${g.pie || ""}</div>`).join("")}${viejo}`;
}
function htmlSemana() {
  const t = S.costes?.totales?.mes; if (!t) return "";
  const total = t.total || 0;
  const parte = (x) => (total ? (100 * x) / total : 0);
  return `<div class="titulo-sec"><h3>${ico("moneda")}Últimos 30 días</h3><a href="#/gasto" class="faint" style="font-size:13px">Ver todo</a></div>
    <div class="sem-linea"><b class="num" ${num("mes-total", total)}>${usd(total)}</b><span>${t.videos} ${t.videos === 1 ? "vídeo" : "vídeos"}${t.videos ? ` · ${usd(total / t.videos)} de media` : ""}</span></div>
    <div class="reparto"><i style="width:${parte(t.claude)}%;background:var(--serie-claude)"></i><i style="width:${parte(t.vast)}%;background:var(--serie-vast)"></i><i style="width:${parte(t.voz)}%;background:var(--serie-voz)"></i></div>
    <div class="leyenda"><span><i style="background:var(--serie-claude)"></i>Claude ${usd(t.claude)}</span><span><i style="background:var(--serie-vast)"></i>Vast ${usd(t.vast)}</span><span><i style="background:var(--serie-voz)"></i>Voz ${usd(t.voz)}</span></div>`;
}

/* ------------------------------------------------------------------ acciones */
async function accion(n, a, boton) {
  if (a.startsWith("abrir:")) { S.pestanaPedida = a.split(":")[1]; location.hash = "#/v/" + n; return; }
  if (a === "detener" && !(await pregunta("¿Detener este vídeo?", "Se para al momento y lo hecho queda guardado: al reanudar sigue donde iba.", "Detener", true))) return;
  if (a === "borrar" && !(await pregunta("¿Borrar este vídeo?", "Va a la papelera del panel.", "Borrar", true))) return;
  const antes = boton?.innerHTML;
  if (boton) { boton.disabled = true; boton.innerHTML = `<span class="giro"></span>`; }
  try {
    // un guion aún sin voz, cambiado y sin guardar: se guarda antes de seguir con él
    if (a === "generar_video" && S.abierto === n && S.guionSucio && S.detalle && !S.detalle.archivos.voz && $("#guionTxt")) await guardaTexto(n);
    const r = await api(`/api/videos/${n}/accion`, { accion: a });
    const textos = { generar_guion: "En cola", generar_texto: "En cola", generar_todo: "En cola", generar_video: "¡A por el vídeo!",
      reanudar: "Reanudando", detener: "Detenido: lo hecho está guardado", quitar_cola: "Fuera de la cola", borrar: "Movido a la papelera", duplicar: "Idea duplicada" };
    tostada(textos[a] || "Hecho", a === "detener" || a === "borrar" ? "idle" : "run");
    if (a === "borrar") cierraDetalle();
    if (a === "duplicar" && r.nuevo) location.hash = "#/v/" + r.nuevo;
    await refresca();
    if (S.abierto === n) cargaDetalle(false);
  } catch (e) {
    tostada(e.message, "err");
  } finally {
    if (boton && document.contains(boton)) { boton.disabled = false; boton.innerHTML = antes; }
  }
}

// `foto`: la ruta de una imagen de lo que se pregunta, para ver qué se va a borrar
function pregunta(titulo, texto, si = "Sí", peligro = false, foto = "") {
  return new Promise((res) => {
    const c = document.createElement("div");
    c.className = "bienvenida pregunta";
    c.innerHTML = `<div class="tarjeta pad" role="alertdialog" aria-modal="true" style="max-width:420px;width:100%"><h3 style="margin:0 0 8px;font:900 19px var(--display)">${esc(titulo)}</h3>${foto ? `<img class="pregunta-foto" src="${esc(foto)}" alt="">` : ""}
      <p class="muted" style="margin:0 0 18px">${esc(texto)}</p><div style="display:flex;gap:10px;justify-content:flex-end">
      <button class="btn fant" data-r="0">Cancelar</button><button class="btn ${peligro ? "peligro" : "prim"}" data-r="1">${esc(si)}</button></div></div>`;
    document.body.append(c);
    c.onclick = (e) => { const b = e.target.closest("[data-r]"); if (b || e.target === c) { c.remove(); res(b?.dataset.r === "1"); } };
    $('[data-r="1"]', c).focus();
  });
}

function tostada(html, tono = "info", alPulsar) {
  const t = document.createElement("div");
  const p = { run: "vivo", done: "", review: "amar", warn: "amar", err: "rojo", idle: "" }[tono] ?? "";
  const ms = tono === "err" ? 9000 : 5500;
  t.className = "tostada";
  t.innerHTML = `<span class="punto ${p}" style="${tono === "done" ? "background:var(--blue)" : tono === "review" ? "background:var(--violet)" : ""}"></span><div>${html}</div><i class="tiempo" style="animation-duration:${ms}ms"></i>`;
  const fuera = () => { if (!t.isConnected || t.dataset.sale) return; t.dataset.sale = "1";
    t.animate([{ opacity: 1, transform: "none" }, { opacity: 0, transform: "translateX(28px) scale(.96)" }], { duration: 260, easing: "ease-in" }).finished.then(() => t.remove()); };
  t.onclick = () => { fuera(); alPulsar?.(); };
  $("#tostadas").append(t);
  setTimeout(fuera, ms);
}
function notifica(titulo, texto, tono) {
  if (S.empuje) return;                              // con los avisos al dispositivo activados, la notificación la pone él
  if (localStorage.getItem("nocturno-avisos") !== "1" || !("Notification" in window) || Notification.permission !== "granted") return;
  if (!document.hidden || !["done", "review", "err", "warn"].includes(tono)) return;
  try { new Notification(recorta(titulo, 70), { body: texto, icon: "/logo.svg", tag: titulo }); } catch { /* sin avisos */ }
}

/* ------------------------------------------------------------------ el detalle de un vídeo */
// La ficha se monta una vez por vídeo y después cada trozo se pone solo si ha cambiado: nada parpadea ni se recarga al
// acabar un paso, al cambiar de pestaña o en cada lectura (cada 4 s). Las pestañas están todas montadas: cambiar es enseñar otra.
async function abreDetalle(n) {
  if (S.abierto !== n) { S.pestana = S.pestanaPedida || "progreso"; S.guionSucio = false; S.detHecho = null; }
  else if (S.pestanaPedida) S.pestana = S.pestanaPedida;
  S.pestanaPedida = null;
  S.abierto = n;
  if (!$("#cajon")) {
    $("#capaDetalle").innerHTML = `<div class="velo" id="velo"></div><aside class="cajon" id="cajon" role="dialog" aria-modal="true" aria-labelledby="detTitulo">
      <div class="cab"><button class="btn fant peq" id="cerrar" aria-label="Cerrar">${ico("atras")}</button><h2 id="detTitulo">…</h2><div class="cab-acc" id="detBotones"></div></div>
      <div class="cuerpo" id="detCuerpo"><div class="giro" style="color:var(--amber)"></div></div></aside>`;
    $("#velo").onclick = () => cierraDetalle();
    $("#cerrar").onclick = () => cierraDetalle();
    $("#detBotones").onclick = (e) => { const b = e.target.closest("[data-a]"); if (b && S.detalle) accion(S.detalle.nombre, b.dataset.a, b); };
    document.body.style.overflow = "hidden";
  }
  await cargaDetalle(true);
  clearInterval(S.detTimer);
  S.detTimer = setInterval(() => !document.hidden && cargaDetalle(false), 4000);
}
async function cargaDetalle(primera) {
  const n = S.abierto; if (!n) return;
  try {
    const d = await api(`/api/videos/${n}`);
    if (S.abierto !== n) return;
    S.detalle = d;
    pintaDetalle();
  } catch (e) {
    if (primera && $("#detCuerpo")) $("#detCuerpo").innerHTML = `<div class="aviso rojo" style="grid-column:1/-1">${ico("alerta")}<div>${esc(e.message)}</div></div>`;
  }
}
function cierraDetalle(navega = true) {
  if (!S.abierto) return;
  if (S.guionSucio && navega && !confirm("Tienes cambios en el guion sin guardar. ¿Salir igualmente?")) return;
  S.abierto = null; S.detalle = null; S.guionSucio = false; S.detHecho = null;
  clearInterval(S.detTimer); clearInterval(S.fotoTimer); S.fotoTimer = null;
  $("#capaDetalle").innerHTML = "";
  document.body.style.overflow = "";
  if (navega && location.hash.startsWith("#/v/")) location.hash = "#/" + (S.vista && S.vista !== "estudio" ? S.vista : "");
}
// pone un trozo solo si ha cambiado (lo que no cambia no se toca: ni parpadea, ni pierde el scroll, ni recarga una foto)
function pon(el, html) {
  if (!el || el._html === html) return false;
  el._html = html; el.innerHTML = html;
  return true;
}

function pestanas(d) {
  const p = [["progreso", "Progreso"]];
  if ((d.hitos || []).includes(2) || d.guion) p.push(["guion", conVoz(d) ? "Guion y voz" : "Guion"]);
  if ((d.registro || []).length) p.push(["actividad", "Actividad"]);
  if (d.publicacion?.length || d.descripcion) p.push(["desc", "Publicar"]);
  if (d.informe) p.push(["informe", "Informe"]);
  if (d.estado === "terminado" || d.feedback?.activo || d.feedback?.historial?.length) p.push(["feedback", "Feedback"]);
  return p;
}
function pintaDetalle() {
  const d = S.detalle, cuerpo = $("#detCuerpo"); if (!d || !cuerpo) return;
  $("#detTitulo").textContent = d.titulo;
  if (S.detHecho !== d.nombre) {
    S.detHecho = d.nombre;
    clearInterval(S.fotoTimer); S.fotoTimer = null; S.fotoPrimera = null;
    $("#detBotones")._html = null;
    cuerpo.innerHTML = `<div class="reproductor" id="rep"><div id="repMedio"></div><div class="rep-extra" id="repExtra"></div></div>
      <div class="det-col">
        <div class="det-fijo">
          <div class="resumen-det"><div class="anillo" id="detAnillo"></div><div class="res-txt"><div id="detCab"></div><div id="detAhora"></div></div></div>
          <div id="detAvisos"></div>
          <div id="detTope"></div>
          <div id="detPinta"></div>
          <div class="medidas"><div class="pasos-bar" id="detPasos"></div><div class="coste-det" id="detCoste"></div></div>
        </div>
        <div class="pestanas" id="detPest" role="tablist"></div>
        <div class="paneles" id="detPaneles"></div>
      </div>`;
    $("#detPest").onclick = (e) => { const b = e.target.closest("[data-p]"); if (b && b.dataset.p !== S.pestana) { S.pestana = b.dataset.p; pintaPestanas(); } };
  }
  pintaReproductor(d);
  pintaEstadoGrande(d);
  pintaTope(d);
  pintaDonde(d);
  pintaPasos(d);
  pon($("#detCoste"), htmlCosteDet(d));
  pintaPestanas();
}

// El tope de gasto en máquinas del vídeo no dejó seguir (manos.py lo apunta en tope-vast.json): se sube aquí y sigue solo
function pintaTope(d) {
  const el = $("#detTope"); if (!el) return;
  const t = d.tope_vast_alcanzado;
  const clave = t ? `${t.fecha}|${t.tope}` : "";
  if (el.dataset.clave === clave) return;                 // no se repinta mientras se escribe el tope nuevo
  el.dataset.clave = clave;
  if (!t) { el.innerHTML = ""; return; }
  const sugerido = Math.ceil((t.gastado + t.pide) * 1.25 * 4) / 4;
  el.innerHTML = `<div class="aviso-tope" role="alert">${ico("moneda")}<div><b>Ha llegado a su tope de gasto en máquinas (${t.tope.toFixed(2)} $)</b>
      <span>Lleva unos ${t.gastado.toFixed(2)} $ y lo siguiente podría costar ${t.pide.toFixed(2)} $. Se ha parado ahí, sin gastar más.</span>
      <div class="fila"><div class="con-unidad"><input class="entrada num" id="topeNuevo" type="number" min="${(t.tope + 0.25).toFixed(2)}" max="50" step="0.25" value="${sugerido.toFixed(2)}" aria-label="Tope nuevo"><span>$</span></div>
        <button class="btn prim peq" id="subeTope">Subir el tope y seguir</button></div><div class="err" id="topeErr"></div></div></div>`;
  $("#subeTope").onclick = async () => {
    const b = $("#subeTope"); b.disabled = true; $("#topeErr").textContent = "";
    try { await api(`/api/videos/${encodeURIComponent(d.nombre)}/tope`, { tope: Number($("#topeNuevo").value) }); tostada("Tope subido: el vídeo sigue", "run"); await cargaDetalle(false); }
    catch (e) { $("#topeErr").textContent = e.message; b.disabled = false; }
  };
}

// «3D realista»: dónde se pinta. Aquí es gratis y son horas; en máquinas alquiladas cuesta, y no se alquila ninguna sin que se diga aquí
function pintaDonde(d) {
  const el = $("#detPinta"); if (!el) return;
  const p = d.presupuesto, fuera = p?.donde === "maquinas" && !p.pide;
  const clave = p ? [p.pide, p.donde, p.cual, p.dolares, p.hasta, p.puede, p.permiso].join("|") : "";
  if (el.dataset.clave === clave) return;                 // no se repinta mientras se escribe la cantidad
  el.dataset.clave = clave;
  if (!p) { el.innerHTML = ""; return; }
  const que = p.cual === "previa" ? "la prueba" : "el vídeo final";
  const precio = p.maquinas ? `En ${p.maquinas === 1 ? "una máquina alquilada" : `${p.maquinas} máquinas alquiladas`} (${esc(p.tarjeta)}): ≈&nbsp;${dur(p.minutos)} y ≈&nbsp;${usd(p.dolares)}.` : "";
  const permiso = `<label class="con-unidad" title="Lo más que puede gastar este vídeo en máquinas para pintarlo, contando lo que lleva">Puede gastar hasta<input class="entrada num" id="pintaHasta" type="number" min="0.25" max="50" step="0.25" value="${Number(p.hasta || 1).toFixed(2)}"><span>$</span></label>`;
  const luego = p.luego ? ` El vídeo final serán luego otros ≈&nbsp;${dur(p.luego.minutos)} y ≈&nbsp;${usd(p.luego.dolares)}: si ahora dejas gastar hasta ${usd(p.luego.hasta)}, no vuelvo a preguntar.` : "";
  const boton = (donde, txt, cls) => `<button class="btn peq ${cls}" data-pinta="${donde}">${txt}</button>`;
  el.innerHTML = p.pide
    ? `<div class="aviso-tope" role="alert">${ico("moneda")}<div><b>¿Alquilo máquinas para pintar ${que}?</b>
        <span>${precio} En este equipo es gratis y tarda ≈&nbsp;${dur(p.aqui_s / 60)}.${luego}</span>
        <div class="fila">${permiso}${boton("maquinas", "Alquilar y pintar", "prim")}${boton("aqui", "Pintar en este equipo", "")}</div><div class="err"></div></div></div>`
    : fuera ? `<div class="aviso-pinta">${ico("moneda")}<div><b>Se pinta en máquinas alquiladas</b><span>Puede gastar hasta ${usd(p.permiso)} en este vídeo. Lleva ≈&nbsp;${usd(p.gastado || 0)}.</span>
        <div class="fila">${boton("aqui", "Seguir en este equipo", "")}</div><div class="err"></div></div></div>`
    : `<div class="aviso-pinta">${ico("cubo")}<div><b>Se pinta en este equipo, gratis</b><span>${p.puede ? `${precio} Lo ya pintado vale.` : `Más deprisa sería en máquinas alquiladas: ${esc(p.por_que || "ahora no se puede")}.`}</span>
        ${p.puede ? `<div class="fila">${permiso}${boton("maquinas", "Pintar en máquinas alquiladas", "")}</div>` : ""}<div class="err"></div></div></div>`;
  $$("[data-pinta]", el).forEach((b) => (b.onclick = async () => {
    const donde = b.dataset.pinta, err = $(".err", el), todos = $$("[data-pinta]", el);
    if (donde === "maquinas" && !$("#pintaHasta").checkValidity()) { err.textContent = "Escribe una cantidad entre 0,25 y 50 $."; $("#pintaHasta").focus(); return; }
    todos.forEach((x) => (x.disabled = true)); err.textContent = "";
    try {
      await api(`/api/videos/${encodeURIComponent(d.nombre)}/pintar`, { donde, ...(donde === "maquinas" ? { hasta: Number($("#pintaHasta").value) } : {}) });
      tostada(donde === "maquinas" ? "Se pinta en máquinas alquiladas" : "Se pinta en este equipo", "run"); await cargaDetalle(false);
    } catch (e) { err.textContent = e.message; todos.forEach((x) => (x.disabled = false)); }
  }));
}

/* Los controles del vídeo de la ficha, propios. En el móvil el vídeo mide poco más de cien píxeles de ancho y los del
   navegador no caben: el de ampliar se quedaba fuera y su menú salía cortado (el dueño, 21-11-2026). Aquí siempre hay sitio
   para reproducir, silenciar y ampliar; a pantalla completa se ponen los del navegador, que ahí caben todos. */
function montaVideo(p) {
  const v = $("video", p); if (!v) return;
  const barra = $(".rep-prog", p), relleno = $(".rep-prog i", p), tiempo = $(".rep-tiempo", p), mudo = $('[data-rep="mute"]', p), centro = $(".rep-toca span", p);
  const mmss = (s) => { s = Math.max(0, Math.round(s || 0)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; };
  const pinta = () => {
    const parado = v.paused || v.ended;
    if (p.classList.contains("pausado") !== parado) { p.classList.toggle("pausado", parado); centro.innerHTML = ico(parado ? "play" : "pausa"); }
    const dur = Number.isFinite(v.duration) ? v.duration : 0;
    relleno.style.width = dur ? `${Math.min(100, (v.currentTime / dur) * 100)}%` : "0%";
    tiempo.textContent = dur ? `${mmss(v.currentTime)} / ${mmss(dur)}` : mmss(v.currentTime);
  };
  const sonido = () => {
    const sin = v.muted || !v.volume;
    mudo.innerHTML = ico(sin ? "silencio" : "sonido");
    mudo.setAttribute("aria-label", sin ? "Activar el sonido" : "Silenciar");
  };
  ["play", "pause", "ended", "timeupdate", "loadedmetadata", "durationchange", "seeked"].forEach((e) => v.addEventListener(e, pinta));
  v.addEventListener("volumechange", sonido);
  const busca = (ev) => {
    const r = barra.getBoundingClientRect();
    if (Number.isFinite(v.duration) && r.width) v.currentTime = Math.min(1, Math.max(0, (ev.clientX - r.left) / r.width)) * v.duration;
  };
  barra.addEventListener("pointerdown", (ev) => { try { barra.setPointerCapture(ev.pointerId); } catch { /* sin captura */ } busca(ev); barra.onpointermove = busca; });
  ["pointerup", "pointercancel"].forEach((e) => barra.addEventListener(e, () => { barra.onpointermove = null; }));
  p.addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-rep]"); if (!b) return;
    if (b.dataset.rep === "play") { if (v.paused || v.ended) v.play().catch(() => {}); else v.pause(); }
    else if (b.dataset.rep === "mute") v.muted = !v.muted;
    else if (b.dataset.rep === "full") amplia(v);
  });
  pinta(); sonido();
}
function amplia(v) {
  if (document.fullscreenElement || document.webkitFullscreenElement) return (document.exitFullscreen || document.webkitExitFullscreen).call(document);
  const pide = v.requestFullscreen || v.webkitRequestFullscreen;
  const iphone = () => { if (v.webkitEnterFullscreen) v.webkitEnterFullscreen(); };       // el iPhone solo amplía el vídeo así
  if (!pide) return iphone();
  try { const r = pide.call(v); if (r && r.catch) r.catch(iphone); } catch { iphone(); }
}
["fullscreenchange", "webkitfullscreenchange"].forEach((e) => document.addEventListener(e, () => {
  const el = document.fullscreenElement || document.webkitFullscreenElement;
  $$(".reproductor video").forEach((v) => { v.controls = v === el; });
}));

/* el vídeo o, mientras no lo hay, las últimas fotos que se han sacado de la escena: van pasando solas */
function pintaReproductor(d) {
  const rep = $("#rep"), medio = $("#repMedio"); if (!rep || !medio) return;
  const src = d.archivos.master || d.archivos.previa, fotos = d.fotos || [];
  const corr = CORRIENDO.includes(d.estado);
  const tipo = src ? "video|" + src : fotos.length ? "fotos" : ["vacio", d.estado === "revision", corr].join("|");
  rep.classList.toggle("sin-medio", !src && !fotos.length);
  if (medio.dataset.tipo !== tipo) {
    medio.dataset.tipo = tipo;
    clearInterval(S.fotoTimer); S.fotoTimer = null; S.fotoPrimera = null;
    if (src) {
      medio.innerHTML = `<div class="pantalla con-controles pausado"><video playsinline preload="metadata" ${d.miniatura ? `poster="${esc(d.miniatura)}"` : ""} src="${esc(src)}"></video>
        <button type="button" class="rep-toca" data-rep="play" aria-label="Reproducir o pausar"><span>${ico("play")}</span></button>
        <div class="rep-ctl">
          <div class="rep-prog" data-rep="prog"><i></i></div>
          <div class="rep-fila">
            <button type="button" data-rep="mute" aria-label="Silenciar">${ico("sonido")}</button>
            <span class="rep-tiempo">0:00</span>
            <button type="button" data-rep="full" aria-label="Pantalla completa" title="Pantalla completa">${ico("ampliar")}</button>
          </div>
        </div>
        ${d.archivos.master ? "" : `<span class="rep-tipo">Prueba</span>`}</div>`;
      montaVideo($(".pantalla", medio));
    } else if (fotos.length) {
      medio.innerHTML = `<div class="pantalla pase"><img class="capa" alt=""><img class="capa" alt=""><div class="puntos" aria-hidden="true"></div></div>`;
      S.fotoTimer = setInterval(() => { if (!document.hidden && S.fotos?.length > 1) { S.fotoI = (S.fotoI + 1) % S.fotos.length; muestraFoto(); } }, 3600);
    } else {
      medio.innerHTML = `<div class="pantalla"><div class="vacia"><div>${ico(d.estado === "revision" ? "mic" : "chispa")}<b>${esc(recorta(d.titulo, 90))}</b>
        <span style="font-size:13px" id="repTxt"></span></div></div></div>`;
    }
    // la forma del vídeo, la de su encargo (los de antes, vertical)
    const f = d.encargo?.formato, ancha = f && f.ancho && f.alto && f.ancho >= f.alto;
    $$(".pantalla", medio).forEach((x) => { if (f?.ancho && f?.alto) x.style.aspectRatio = `${f.ancho} / ${f.alto}`; x.classList.toggle("ancha", !!ancha); });
    rep.classList.toggle("ancho", !!ancha);
  }
  // debajo: las descargas (cuando ya hay vídeo), qué son las fotos y las fuentes de la historia
  const pie = src ? `<div class="rep-acc"><a class="btn peq" href="${esc(src)}&descargar=1">${ico("descargar")}${d.archivos.master ? "Descargar MP4" : "Descargar la prueba"}</a>
      ${d.archivos.descripcion ? `<a class="btn fant peq" href="${esc(d.archivos.descripcion)}?descargar=1" title="Títulos, descripción y créditos">${ico("libro")}Descripción</a>` : ""}</div>`
    : fotos.length ? `<span class="rep-pie">${corr ? "Las últimas fotos que ha mirado de la escena" : "La escena, en fotos"}</span>` : "";
  const fuentes = (d.fuentes || []).length ? `<div class="rep-fuentes"><b>Fuentes</b><div class="fuentes">${d.fuentes.map((x) => `<a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer" title="${esc(x.url)}">${ico("externo")}${esc(x.sitio)}</a>`).join("")}</div></div>` : "";
  pon($("#repExtra"), pie + fuentes);
  if (src) return;
  if (!fotos.length) {
    const t = $("#repTxt"), txt = d.estado === "revision" ? (conVoz(d) ? "Guion y voz listos" : "Guion listo") : corr ? "Aquí irán saliendo las fotos de la escena" : "Aquí saldrá el vídeo";
    if (t && t.textContent !== txt) t.textContent = txt;
    return;
  }
  S.fotos = fotos;
  if (fotos[0] !== S.fotoPrimera) { S.fotoPrimera = fotos[0]; S.fotoI = 0; muestraFoto(); }   // una foto nueva: se enseña ya
}
function muestraFoto() {
  const rep = $("#rep"), fotos = S.fotos || []; if (!rep || !fotos.length) return;
  const capas = $$(".capa", rep); if (capas.length < 2) return;
  const i = S.fotoI % fotos.length, url = fotos[i];
  const sale = capas.find((c) => c.classList.contains("si")), entra = capas.find((c) => c !== sale);
  const puntos = $(".puntos", rep);
  if (puntos) puntos.innerHTML = fotos.length > 1 ? fotos.map((_, k) => `<i class="${k === i ? "si" : ""}"></i>`).join("") : "";
  if (sale && sale.getAttribute("src") === url) return;
  const pre = new Image();
  pre.onload = () => { if (!entra.isConnected) return; entra.src = url; entra.classList.add("si"); sale?.classList.remove("si"); };
  pre.src = url;
}

function pintaEstadoGrande(d) {
  const corr = CORRIENDO.includes(d.estado), vivo = corr && d.estado !== "atascado";
  // el anillo: el porcentaje del vídeo entero (se actualiza sin volver a montarlo, para que se mueva suave)
  const an = $("#detAnillo");
  if (an) {
    if (!an.firstChild) {
      an.innerHTML = `<svg viewBox="0 0 64 64" aria-hidden="true"><defs><linearGradient id="gradAnillo" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" style="stop-color:#ffbe3d"/><stop offset=".45" style="stop-color:var(--acento)"/><stop offset="1" style="stop-color:var(--acento-2)"/></linearGradient></defs>
        <circle class="pista" cx="32" cy="32" r="27"/><circle class="arco" cx="32" cy="32" r="27"/></svg><b class="num"></b>`;
    }
    const p = d.estado === "terminado" ? 100 : d.estado === "borrador" || d.pct == null ? 0 : Math.max(0, Math.min(100, d.pct));
    const C = 2 * Math.PI * 27, arco = $(".arco", an);
    arco.style.strokeDasharray = C.toFixed(1); arco.style.strokeDashoffset = (C * (1 - p / 100)).toFixed(1);
    const cls = `anillo a-${d.tono}${vivo ? " vivo" : ""}`;
    if (an.className !== cls) an.className = cls;
    const txt = d.estado === "terminado" ? ico("check") : d.estado === "borrador" ? ico("chispa") : `${Math.floor(p)}<small>%</small>`;
    const b = $("b", an); if (b._h !== txt) { b._h = txt; b.innerHTML = txt; }
  }
  const lleva = d.minutos >= 1 ? `lleva ${dur(d.minutos)}` : "";
  const linea = d.estado === "terminado" ? `<b>Terminado</b>${d.duracion ? ` · ${Math.round(d.duracion)} s` : ""}${d.minutos >= 1 ? ` · hecho en ${dur(d.minutos)}` : ""}`
    : d.estado === "borrador" ? `<b>Sin empezar</b>`
    : d.estado === "revision" ? conVoz(d) ? `<b>Guion y voz listos</b> · revísalos y dale a <b>Generar vídeo</b>` : `<b>Guion listo</b> · revísalo y graba la voz para oírlo, o dale a <b>Generar vídeo</b>`
    : d.estado === "permiso" ? `<b>${d.pendiente ? "Pendiente de render final" : "Todo listo para pintar"}</b> · dime dónde`
    : corr ? `<b>${esc(d.paso_txt || d.estado_txt)}</b>${d.eta_min != null && vivo ? ` · faltan ≈ <b>${dur(d.eta_min)}</b> · acaba a las <b>${horaFin(d.eta_min)}</b>` : ""}${lleva ? ` <span class="faint">· ${lleva}</span>` : ""}`
    : `<b>${esc(d.estado_txt)}</b>${d.paso_txt ? ` · iba por ${esc(d.paso_txt)}` : ""}${lleva ? ` <span class="faint">· ${lleva}</span>` : ""}`;
  pon($("#detCab"), `<div class="fila">${pildora(d)}${chipIdioma(d)}<span class="chip ${d.modelo.includes("fable") ? "fable" : "opus"}">${esc(d.modelo_txt)}${d.esfuerzo && d.esfuerzo !== "high" ? ` · esfuerzo ${esc(d.esfuerzo_txt).toLowerCase()}` : ""}</span><span class="faint creado">Creado ${hace(d.creado)}</span></div>
    <div class="linea">${linea}</div>`);
  pon($("#detAhora"), (corr || d.estado === "en_cola" || d.estado === "sin_cupo" || d.estado === "detenido" ? `<div class="vahora">${lineaAhora({ ...d, eta_min: null })}</div>` : "")
    + (d.ayudantes?.length ? `<div class="ayudantes una">${htmlAyudantes(d)}</div>` : ""));
  pon($("#detAvisos"), d.motivo && !corr && d.estado !== "en_cola" ? `<div class="aviso ${d.tono === "err" ? "rojo" : "amar"}">${ico("alerta")}<div>${esc(d.motivo)}</div></div>` : "");
  pon($("#detBotones"), (d.acciones || []).map((a) => {
    const m = { generar_guion: ["Generar guion y voz", "chispa", "prim"], generar_texto: ["Solo el guion", "pluma", ""], generar_todo: ["Todo seguido", "rayo", ""], generar_video: ["Generar vídeo", "film", "prim"],
      reanudar: [d.estado === "sin_cupo" ? "Reintentar ahora" : "Reanudar", "play", "prim"], detener: ["Detener", "stop", "peligro"], quitar_cola: ["Sacar de la cola", "x", ""],
      borrar: ["Borrar", "papelera", "fant"], duplicar: ["Duplicar", "duplicar", ""] }[a];
    return m ? `<button class="btn peq ${m[2]}" data-a="${a}" title="${m[0]}">${ico(m[1])}<span>${m[0]}</span></button>` : "";
  }).join(""));
}

/* una barra por proceso, una encima de otra: cada una se llena a su ritmo (el sonido va a la vez que la animación) */
const ICONO_PASO = { historia: "pluma", voz: "mic", animacion: "cubo", sonido: "musica", revision: "ojo" };
function pintaPasos(d) {
  const el = $("#detPasos"); if (!el) return;
  const pasos = d.pasos || [];
  const forma = pasos.map((p) => p.clave).join() + "|" + (d.revisa || "");
  if (el.dataset.forma !== forma) {
    el.dataset.forma = forma;
    el.innerHTML = pasos.map((p) => `<div class="paso-fila" data-paso="${p.clave}"><span class="pn">${ico(ICONO_PASO[p.clave] || "rayo")}<b>${esc(p.nombre)}</b></span>
      <span class="pb"><i></i></span><span class="pt num"></span></div>${d.revisa && p.clave === (d.revisa === "texto" ? "historia" : "voz") ? `<div class="paso-rev">${ico("editar")}<span>Aquí revisas el guion</span></div>` : ""}`).join("");
  }
  const vivo = CORRIENDO.includes(d.estado) && d.estado !== "atascado";
  pasos.forEach((p) => {
    const f = $(`[data-paso="${p.clave}"]`, el); if (!f) return;
    const cls = `paso-fila ${p.estado}${p.estado === "en_curso" && vivo ? " viva" : ""}`;
    if (f.className !== cls) f.className = cls;
    $(".pb i", f).style.width = (p.fraccion * 100).toFixed(1) + "%";
    const t = p.estado === "hecha" ? (p.real != null ? durCorta(p.real) : "hecho")
      : p.estado === "en_curso" ? `${Math.round(p.fraccion * 100)} % · ≈ ${dur(p.falta)}` : p.falta != null ? `≈ ${dur(p.falta)}` : "";
    const pt = $(".pt", f); if (pt.textContent !== t) pt.textContent = t;
    f.title = p.desc || "";
  });
  el.classList.toggle("en-revision", d.estado === "revision");
}
function htmlCosteDet(d) {
  const c = d.coste; if (!c) return "";
  const pts = Object.entries(c.puntos || {}).map(([k, p]) => `${pct(p, 1)} ${k === "fable" ? "de Fable" : "semanal"}`).join(" + ") || "—";
  const vast = c.vast_viva ? "GPU alquilada ahora" : c.vast_real ? "cobrado" : c.vast > 0 ? "estimado" : "aún sin usar";
  return `<div class="cifra" title="Lo que ha gastado este vídeo de tu uso semanal de Claude: lo que hagas con Claude en otra parte no se le suma"><span>Claude</span><b class="num">${usd(c.claude)}</b><span>${pts}</span></div>
    <div class="cifra" title="La GPU alquilada para renderizar"><span>Vast.ai</span><b class="num">${usd(c.vast, 3)}</b><span>${vast}</span></div>
    <div class="cifra"><span>Voz</span><b class="num">${usd(c.voz, 3)}</b><span>${entero(c.caracteres)} caracteres</span></div>
    <div class="cifra suma"><span>Total</span><b class="num">${usd(c.total)}</b><span>este vídeo</span></div>`;
}

function pintaPestanas() {
  const d = S.detalle, barra = $("#detPest"), cont = $("#detPaneles"); if (!d || !barra) return;
  const pes = pestanas(d);
  if (!pes.some(([k]) => k === S.pestana)) S.pestana = "progreso";
  const forma = pes.map(([k, t]) => k + t).join() + (d.editable ? "|e" : "");
  if (barra.dataset.forma !== forma) {
    barra.dataset.forma = forma;
    barra.innerHTML = pes.map(([k, t]) => `<button role="tab" data-p="${k}">${t}${k === "guion" && d.editable ? " ✎" : ""}</button>`).join("");
    pes.forEach(([k]) => {
      if ($(`[data-panel="${k}"]`, cont)) return;
      const p = document.createElement("div");
      p.className = "panel"; p.dataset.panel = k; p.setAttribute("role", "tabpanel"); p.hidden = true;
      cont.append(p);
    });
    $$(".panel", cont).forEach((p) => { if (!pes.some(([k]) => k === p.dataset.panel)) p.remove(); });
  }
  $$("button", barra).forEach((b) => { const si = b.dataset.p === S.pestana; b.classList.toggle("si", si); b.setAttribute("aria-selected", si); });
  $$(".panel", cont).forEach((p) => { p.hidden = p.dataset.panel !== S.pestana; });
  indicador(barra, "button.si", "pestanas");
  pintaPanel(S.pestana);
}
function pintaPanel(k) {
  const d = S.detalle, el = $(`#detPaneles [data-panel="${k}"]`); if (!d || !el) return;
  if (k === "progreso") pon(el, htmlProgreso(d));
  else if (k === "actividad") { const arriba = el.scrollTop; if (pon(el, htmlActividad(d))) el.scrollTop = arriba; }
  else if (k === "guion") {
    const vi = d.voz_info || {};
    const firma = [d.editable, d.estado === "voz", d.archivos.voz || "", S.guionSucio ? "" : d.guion, S.guionSucio ? "" : vi.duracion || ""].join("|");
    if (el.dataset.firma !== firma && !(S.guionSucio && el.dataset.firma)) {
      el.dataset.firma = firma;
      el.innerHTML = htmlGuion(d);
      enchufaGuion(d);
    } else actualizaGuion(d);
  } else if (k === "desc" && d.publicacion?.length) {
    // un bloque por plataforma, con lo que se pega en cada una; el botón lleva qué copiar: «plataforma» o «plataforma.título»
    const boton = (que) => `<button class="btn peq" data-publica="${que}">${ico("copiar")}Copiar</button>`;
    if (pon(el, `<div class="publica llena">${d.publicacion.map((p, i) => `<section>
        <div class="sub-cab"><span class="pub-nombre">${marca(p.clave === "youtube" ? "youtubeshorts" : p.clave, false)}<b>${esc(p.nombre)}</b></span>${boton(i)}</div>
        ${p.titulos.map((t, j) => `<div class="pub-titulo"><span>${esc(t)}</span>${boton(`${i}.${j}`)}</div>`).join("")}
        <div class="desc">${esc(p.texto)}</div></section>`).join("")}</div>`)) el.onclick = (e) => {
      const b = e.target.closest("[data-publica]"); if (!b) return;
      const [i, j] = b.dataset.publica.split("."), p = S.detalle.publicacion?.[+i];
      if (p) copia(j === undefined ? p.texto : p.titulos[+j], b);
    };
  } else if (k === "desc") {
    if (pon(el, `<div class="sub-cab"><span class="faint">Títulos, descripción y créditos, para pegar al publicar</span><button class="btn peq" data-copiar="todo">${ico("copiar")}Copiar</button></div>
      <div class="desc llena">${esc(d.descripcion || "")}</div>`)) el.onclick = (e) => { const cp = e.target.closest("[data-copiar]"); if (cp) copia(S.detalle.descripcion, cp); };
  } else if (k === "feedback") pintaFeedback(el, d);
  else if (k === "informe") pon(el, `<div class="md">${md(d.informe)}</div>`);}
// cada paso con sus partes: lo hecho con lo que tardó, lo que hace ahora y lo que falta con lo que suele tardar
function htmlProgreso(d) {
  const vivo = CORRIENDO.includes(d.estado);
  const parte = (x) => `<li class="${x.estado}"><i class="marca-p"></i><span>${esc(x.nombre)}</span>
    <small>${x.estado === "hecha" ? (x.min != null ? durCorta(x.min) : "") : x.estado === "pendiente" ? `≈ ${durCorta(x.esperado)}` : "ahora"}</small></li>`;
  // dos columnas: a la izquierda los pasos cortos (historia, voz, sonido) y a la derecha los largos (animación, revisión)
  const tarjeta = (p) => {
    const ahora = p.estado === "en_curso" && vivo && d.ahora && !p.paralelo;
    return `<section class="paso-det ${p.estado}${p.estado === "en_curso" && vivo ? " viva" : ""}">
      <header><span class="bola">${ico(ICONO_PASO[p.clave] || "rayo")}</span><b>${esc(p.nombre)}</b>
        <span class="t">${p.estado === "hecha" ? `${ico("check")}${p.real != null ? durCorta(p.real) : "hecho"}` : p.estado === "en_curso" ? `${Math.round(p.fraccion * 100)} %` : p.falta != null ? `≈ ${durCorta(p.falta)}` : ""}</span></header>
      <ul class="partes">${p.partes.map(parte).join("")}</ul>
      ${ahora ? `<p class="ahora-p"><span class="giro"></span><span>${esc(d.ahora)}</span></p>` : ""}
      ${d.revisa && p.clave === (d.revisa === "texto" ? "historia" : "voz") ? `<div class="revision">${ico("editar")} Aquí revisas el guion</div>` : ""}</section>`;
  };
  const largos = ["animacion", "revision"], pasos = d.pasos || [];
  return `<div class="pasos-det"><div>${pasos.filter((p) => !largos.includes(p.clave)).map(tarjeta).join("")}</div>
    <div>${pasos.filter((p) => largos.includes(p.clave)).map(tarjeta).join("")}</div></div>`;
}
function htmlActividad(d) {
  const reg = [...(d.registro || [])].reverse();
  return reg.length ? `<ul class="registro">${reg.map((r) => `<li class="${r.tipo === "dice" ? "dice" : ""} ${r.ayudante ? "sub" : ""}"><span class="h">${hora(r.ts)}</span><span>${esc(r.texto)}</span></li>`).join("")}</ul>`
    : `<p class="muted">Todavía no ha hecho nada.</p>`;
}

const PPS = 3.7;
function medidor(texto, tope) {
  const palabras = (texto.trim().match(/\S+/g) || []).length;
  const s = palabras / PPS + 0.35;
  const cls = s > tope + 4 ? "err" : s > tope ? "warn" : "ok";
  const nota = s > tope + 4 ? `Sobran ≈ ${Math.ceil((s - tope) * PPS)} palabras` : s > tope ? "Se acelerará un poco" : "Cabe en 60 s";
  return `<span><b>${palabras}</b> palabras</span><span>≈ <b>${dec(s)} s</b> de vídeo</span><span class="${cls}">${nota}</span>`;
}
// Los que hablan en un guion con personajes, por la etiqueta con la que empieza cada línea ([LUCIA], [LUCIA · risa]), como los lee voz.py: {etiqueta: nombre}
function hablanEn(texto) {
  const r = {};
  for (const linea of String(texto || "").split("\n")) {
    const m = linea.match(/^\s*\[([^[\]]{1,40})\]/); if (!m) continue;
    const p = m[1].trim().split(/\s*[·|:,]\s*/).filter(Boolean);
    if (p.length && !(p.length === 1 && (S.ini.no_verbales || []).includes(p[0].toLowerCase())) && claveQuien(p[0])) r[claveQuien(p[0])] ||= p[0].trim();
  }
  return r;
}
// una fila por personaje: con qué voz habla y por qué, oírla y cambiarla (la que se elige aquí es la pedida para este vídeo)
function htmlReparto(d, texto, elegidas = {}, ocupado = false) {
  const q = hablanEn(texto), rep = d.voz_info?.reparto || {}, info = S.ini.voces_info?.[d.idioma] || {}, todas = S.ini.voces?.[d.idioma] || [];
  // la voz de un muñeco es fija, como su dibujo: aquí se oye, y se cambia en su ficha
  const fijo = (k) => (d.encargo?.estilo === "3d" ? munecos().principales.find((x) => claveQuien(x.nombre) === k) : null);
  const conTildes = Object.fromEntries([...[...galeria().principales, ...munecos().principales].map((x) => x.nombre), ...(d.encargo?.voces?.reparto || []).map((x) => x.personaje)].filter(Boolean).map((n) => [claveQuien(n), n]));
  const nombre = (k) => (k === "narrador" ? "Narrador" : conTildes[k] || nombreVoz(q[k].toLowerCase()));
  const grupos = [["F", "Femeninas"], ["M", "Masculinas"], ["N", "Neutras"], ["?", "Otras"]];
  return Object.keys(q).map((k) => {
    const x = rep[k], v = elegidas[k] || x?.voz || "", ya = !x && d.voz_info?.voces?.[k], m = fijo(k);           // grabado antes de que voz.json dijera cuál y por qué
    if (m) { const suya = x?.voz || m.voces?.[acentoDe(m, d.idioma)]?.nombre || "";
      return `<li><span class="nom"><b>${esc(m.nombre)}</b><small>${suya ? "su voz de siempre, la misma en todos sus vídeos" : "se le busca una al grabar, y desde entonces es la suya"}</small></span>${htmlOir(d.idioma, suya, m)}<span class="gv-fija">${esc(suya ? nombreVoz(suya) : "Automática")}</span></li>`; }
    const ops = grupos.map(([g, t]) => [t, todas.filter((o) => o !== x?.voz && (info[o]?.g || "?") === g)]).filter(([, l]) => l.length)
      .map(([t, l]) => `<optgroup label="${t}">${l.map((o) => `<option value="${esc(o)}" ${o === elegidas[k] ? "selected" : ""}>${esc(nombreVoz(o))}</option>`).join("")}</optgroup>`).join("");
    return `<li><span class="nom"><b>${esc(nombre(k))}</b><small title="${esc(x?.motivo || "")}">${esc(elegidas[k] ? "la eliges tú" : x?.motivo || (ya ? "la que ya tenía en este vídeo" : "se le busca una voz al grabar"))}</small></span>
      ${htmlOir(d.idioma, v)}<select class="entrada" data-gv="${esc(k)}" aria-label="Voz de ${esc(nombre(k))}" ${ocupado ? "disabled" : ""}><option value="">${esc(x ? nombreVoz(x.voz) : ya ? "La de ahora" : "Automática")}</option>${ops}</select></li>`;
  }).join("");
}
const textoGrabar = (d) => (d.archivos.voz ? "Guardar y regrabar voz" : "Guardar y grabar voz");
// guarda el guion escrito a mano (y las voces elegidas) sin grabar nada
async function guardaTexto(n) {
  const t = $("#guionTxt").value, hay = hablanEn(t);
  const voces = Object.fromEntries($$("#gvReparto [data-gv]").filter((s) => s.value && hay[s.dataset.gv]).map((s) => [s.dataset.gv, s.value]));
  await api(`/api/videos/${n}/guion`, { texto: t, grabar: false, ...(Object.keys(hay).length ? { voces } : {}) });
  S.guionSucio = false;
}
function htmlGuion(d) {
  const tope = d.encargo?.duracion_max || 59.5, vi = d.voz_info || {};
  const voces = S.ini.voces?.[d.idioma] || [];
  const ocupado = d.estado === "voz";
  const reparto = htmlReparto(d, d.guion, {}, ocupado);
  const avisos = (vi.avisos || []).map((a) => `<li>${esc(a[0].toUpperCase() + a.slice(1))}</li>`).join("");
  const audio = d.archivos.voz ? `<audio class="audio" id="audioVoz" controls preload="none" src="${esc(d.archivos.voz)}?v=${encodeURIComponent(vi.duracion || "")}"></audio>` : "";
  if (!d.editable) return `<div class="guion-panel">${audio}<div class="desc guion-caja">${esc(d.guion)}</div></div>`;
  return `<div class="guion-panel guion-ed">${audio}
    <textarea class="entrada guion-caja" id="guionTxt" aria-label="Guion" ${ocupado ? "disabled" : ""}>${esc(d.guion)}</textarea>
    <ul class="gv-reparto" id="gvReparto" aria-label="Quién habla y con qué voz" ${reparto ? "" : "hidden"}>${reparto}</ul>${reparto && avisos ? `<ul class="gv-avisos">${avisos}</ul>` : ""}
    <div class="guion-pie"><div class="medidor" id="medidor">${medidor(d.guion, tope)}</div>
      <div class="vbotones">
        <select class="entrada" id="vozSel" aria-label="Voz" ${ocupado ? "disabled" : ""} ${reparto ? "hidden" : ""}><option value="">Voz: ${esc(nombreVoz(vi.voz || voces[0]) || "automática")}</option>${voces.filter((v) => v !== vi.voz).map((v) => `<option value="${esc(v)}">Cambiar a ${esc(nombreVoz(v))}</option>`).join("")}</select>
        ${d.archivos.voz || ocupado ? "" : `<button class="btn" id="guardaTxt" title="Guarda el guion sin grabar la voz: no gasta">${ico("check")}Guardar texto</button>`}
        <button class="btn prim" id="grabar" ${ocupado ? "disabled" : ""} title="≈ ${usd((d.guion || "").length * (S.costes?.cartesia?.precio || 5) / Math.max(1, S.costes?.cartesia?.creditos || 100000), 3)} por toma">${ocupado ? `<span class="giro"></span>Grabando…` : `${ico("mic")}${textoGrabar(d)}`}</button>
      </div></div></div>`;
}
function enchufaGuion(d) {
  const t = $("#guionTxt"); if (!t) return;
  const tope = d.encargo?.duracion_max || 59.5, lista = $("#gvReparto"), elegidas = {};
  let hablan = Object.keys(hablanEn(d.guion)).join();
  const pintaReparto = () => { lista.innerHTML = htmlReparto(d, t.value, elegidas); lista.hidden = !lista.innerHTML; $("#vozSel").hidden = !lista.hidden; marcaOir(); };
  const sucio = () => { S.guionSucio = t.value.trim() !== d.guion.trim() || Object.keys(elegidas).length > 0; };
  t.oninput = () => {
    sucio(); $("#medidor").innerHTML = medidor(t.value, tope);
    const ahora = Object.keys(hablanEn(t.value)).join();                 // alguien nuevo en el guion, o uno que ya no habla
    if (ahora !== hablan) { hablan = ahora; pintaReparto(); }
  };
  lista.onchange = (e) => {
    const k = e.target.dataset.gv; if (!k) return;
    if (e.target.value) elegidas[k] = e.target.value; else delete elegidas[k];
    sucio(); pintaReparto(); $(`[data-gv="${k}"]`, lista)?.focus();
  };
  const gt = $("#guardaTxt");
  if (gt) gt.onclick = async () => {
    gt.disabled = true;
    try { await guardaTexto(d.nombre); tostada("Guion guardado", "done"); await cargaDetalle(false); } catch (e) { tostada(esc(e.message), "err"); }
    if (gt.isConnected) gt.disabled = false;
  };
  $("#grabar").onclick = async () => {
    const b = $("#grabar");
    b.disabled = true; b.innerHTML = `<span class="giro"></span>Grabando…`;
    try {
      const hay = hablanEn(t.value), voces = Object.fromEntries(Object.entries(elegidas).filter(([k]) => hay[k]));
      await api(`/api/videos/${d.nombre}/guion`, { texto: t.value, ...(Object.keys(hay).length ? { voces } : { voz: $("#vozSel").value || null }) });
      S.guionSucio = false;
      tostada("Grabando la voz", "run");
      setTimeout(() => cargaDetalle(false), 1500);
    } catch (e) { tostada(e.message, "err"); b.disabled = false; b.innerHTML = `${ico("mic")}${textoGrabar(d)}`; }
  };
}
function actualizaGuion(d) {
  const a = $("#audioVoz"), vi = d.voz_info || {};
  const nueva = `${d.archivos.voz}?v=${encodeURIComponent(vi.duracion || "")}`;
  if (a && !a.src.endsWith(nueva) && a.paused) a.src = nueva;
}
// Feedback: se cuenta qué cambiar y el vídeo se rehace con eso, aprovechando todo lo que ya está hecho
function pintaFeedback(el, d) {
  const fb = d.feedback || {}, hist = [...(fb.historial || [])].reverse();
  const firma = [fb.activo ? 1 : 0, hist.length, hist[0]?.estado || "", d.estado].join("|");
  if (el.dataset.firma === firma) return;
  el.dataset.firma = firma;
  const txt = { hecho: "aplicado", fallo: "no se pudo aplicar", aplicando: "en ello" };
  el.innerHTML = `<div class="fb-panel">
    ${fb.activo ? `<div class="fb-activo"><span class="giro"></span><div><b>Aplicando tu cambio</b><p>«${esc(recorta(fb.texto || "", 500))}»</p></div></div>`
      : `<textarea class="entrada fb-txt" id="fbTxt" maxlength="1500" aria-label="Qué cambiarías" placeholder="¿Qué cambiarías? Por ejemplo: «en el segundo plano no se ve la tele: acércala», «baja la música del final» o «cambia la última frase por…»"></textarea>
        <div class="fb-pie"><span class="faint">Se aprovecha todo lo que ya está hecho: solo se rehace lo que toca tu cambio.</span>
          <button class="btn prim" id="fbEnviar">${ico("chispa")}Aplicar cambio</button></div>`}
    ${hist.length ? `<div class="fb-hist"><b>Cambios pedidos</b><ul>${hist.map((h) => `<li class="${esc(h.estado || "")}"><span class="h">${cuando(h.ts)}</span><span>${esc(h.texto)}</span><small>${txt[h.estado] || ""}</small></li>`).join("")}</ul></div>` : ""}
  </div>`;
  const b = $("#fbEnviar", el);
  if (b) b.onclick = async () => {
    const t = $("#fbTxt", el).value.trim();
    if (t.length < 8) return tostada("Cuenta un poco más qué quieres cambiar", "warn");
    b.disabled = true; b.innerHTML = `<span class="giro"></span>Enviando…`;
    try { await api(`/api/videos/${d.nombre}/feedback`, { texto: t }); tostada("Aplicando tu cambio", "run"); await refresca(); cargaDetalle(false); }
    catch (e) { tostada(e.message, "err"); b.disabled = false; b.innerHTML = `${ico("chispa")}Aplicar cambio`; }
  };
}
function lupa(src) {
  const l = document.createElement("div");
  l.className = "lupa"; l.innerHTML = `<img src="${esc(src)}" alt="">`;
  l.onclick = () => l.remove();
  document.body.append(l);
}
async function copia(texto, b) {
  try { await navigator.clipboard.writeText(texto); const a = b.innerHTML; b.innerHTML = `${ico("check")}Copiado`; setTimeout(() => (b.innerHTML = a), 1600); }
  catch { tostada("No se pudo copiar (el navegador lo bloquea)", "err"); }
}
function md(t) {
  const lineas = esc(t || "").split(/\r?\n/);
  let html = "", lista = null, tabla = [];
  const inl = (s) => s.replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
    .replace(/(^|[\s(])\*([^*\s][^*]*?)\*/g, "$1<i>$2</i>").replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  const cierra = () => {
    if (lista) { html += `</${lista}>`; lista = null; }
    if (tabla.length) {
      html += "<table>" + tabla.filter((r) => !/^\|?\s*:?-{2,}/.test(r)).map((r, i) => "<tr>" + r.replace(/^\||\|$/g, "").split("|").map((c) => (i === 0 ? `<th>${inl(c.trim())}</th>` : `<td>${inl(c.trim())}</td>`)).join("") + "</tr>").join("") + "</table>";
      tabla = [];
    }
  };
  for (const l of lineas) {
    let m;
    if (/^\s*\|/.test(l)) { if (lista) { html += `</${lista}>`; lista = null; } tabla.push(l.trim()); continue; }
    if (tabla.length) cierra();
    if ((m = l.match(/^(#{1,4})\s+(.*)/))) { cierra(); const n = Math.min(3, m[1].length); html += `<h${n}>${inl(m[2])}</h${n}>`; }
    else if ((m = l.match(/^\s*[-*]\s+(.*)/))) { if (lista !== "ul") { cierra(); html += "<ul>"; lista = "ul"; } html += `<li>${inl(m[1])}</li>`; }
    else if ((m = l.match(/^\s*\d+[.)]\s+(.*)/))) { if (lista !== "ol") { cierra(); html += "<ol>"; lista = "ol"; } html += `<li>${inl(m[1])}</li>`; }
    else if (/^\s+\S/.test(l) && lista) html = html.replace(/<\/li>$/, " " + inl(l.trim()) + "</li>");
    else if (!l.trim()) cierra();
    else { cierra(); html += `<p>${inl(l)}</p>`; }
  }
  cierra();
  return html;
}

/* ------------------------------------------------------------------ gasto */
function vistaGasto(soloRefresco) {
  if (soloRefresco && !$("#gastoTotales")) return;
  const c = S.costes; if (!c) return;
  $("#vista").className = "app ancho gasto";
  const t = c.totales.mes, tt = t.total || 0, p = (v) => (tt ? (100 * v) / tt : 0), e = soloRefresco ? "" : "entra";
  $("#vista").innerHTML = `<section>
    <h1 class="grande">Gasto</h1>
    <div class="gasto-tarjetas" id="gastoTotales">
      <div class="tarjeta pad total luz ${e}" style="--i:0"><div class="titulo-sec"><h3>${ico("moneda")}Últimos 30 días</h3></div>
        <b class="num" ${num("g30", tt)}>${usd(tt)}</b>
        <div class="reparto"><i style="width:${p(t.claude)}%;background:var(--serie-claude)"></i><i style="width:${p(t.vast)}%;background:var(--serie-vast)"></i><i style="width:${p(t.voz)}%;background:var(--serie-voz)"></i></div>
        <div class="leyenda"><span><i style="background:var(--serie-claude)"></i>Claude ${usd(t.claude)}</span><span><i style="background:var(--serie-vast)"></i>Vast ${usd(t.vast)}</span><span><i style="background:var(--serie-voz)"></i>Voz ${usd(t.voz)}</span></div>
        <p class="faint" style="font-size:12.5px;margin:10px 0 0">${t.videos} ${t.videos === 1 ? "vídeo" : "vídeos"} · ${t.terminados} terminados${t.videos ? ` · ${usd(tt / t.videos)} de media` : ""}</p></div>
      <div class="tarjeta pad cuenta luz ${e}" style="--i:1">${htmlClaude(false, true)}</div>
      <div class="tarjeta pad luz ${e}" style="--i:2">${htmlVastGrande()}</div>
      <div class="tarjeta pad luz ${e}" style="--i:3">${htmlCartesiaGrande()}</div>
    </div>
    <div class="gasto-graficas">
      <div class="tarjeta pad luz ${e}" style="--i:4"><div class="titulo-sec"><h2>Gasto por día</h2><span class="faint" style="font-size:12.5px">Últimos 30 días · cada vídeo, el día de su última actividad</span></div><div id="graficaDias"></div></div>
      <div class="tarjeta pad luz ${e}" style="--i:5"><div class="titulo-sec"><h2>Lo que cuesta un vídeo</h2><span class="faint" style="font-size:12.5px">Por modelo y esfuerzo</span></div><div id="graficaModelos"></div></div>
    </div>
    <div class="tarjeta pad gasto-tabla ${e}" style="--i:6"><div class="titulo-sec"><h2>Cada vídeo</h2></div><div class="envoltura-tabla" id="tablaGasto"></div></div>
  </section>`;
  animaNumeros($("#vista"));
  $("#vista").onclick = (e) => { const b = e.target.closest("[data-acc]"); if (b?.dataset.acc === "conectar") abreBienvenida(1); if (b?.dataset.acc === "refrescar") refrescaCostes(b); };
  $("#vista").onchange = async (e) => {
    if (!e.target.matches("[data-plan-car]")) return;
    try { const r = await api("/api/ajustes", { cambios: { cartesia: { plan: e.target.value } } }); S.ini.ajustes = r.ajustes; tostada("Plan de Cartesia cambiado", "idle"); await refresca(); }
    catch (er) { tostada(er.message, "err"); }
  };
  pintaGraficas();
  pintaTablaGasto();
}
/* ------------------------------------------------------------------ las gráficas del gasto */
// Colores de cada gasto: los de ranura 2, 1 y 3 de la paleta validada (CVD ΔE ≥ 18, visión normal ≥ 19 en oscuro; ver
// `--serie-*` en app.css). El azul y el violeta de antes se confundían (ΔE 3). Identidad: Claude naranja, Vast azul, Voz aguamarina.
const SERIES = [["claude", "Claude"], ["vast", "Vast.ai"], ["voz", "Voz"]];
const COLOR_SERIE = { claude: "var(--serie-claude)", vast: "var(--serie-vast)", voz: "var(--serie-voz)" };
const colorSerie = (s) => COLOR_SERIE[s];
const dia0 = (seg) => { const d = new Date(seg * 1000); d.setHours(0, 0, 0, 0); return d; };
const fechaCorta = (d) => d.toLocaleDateString("es-ES", { day: "numeric", month: "short" }).replace(".", "");
// el gasto de cada uno de los últimos `dias` días: cada vídeo cuenta el día de su última actividad
function gastoPorDia(dias = 30) {
  const hoy = dia0(Date.now() / 1000), cubos = [];
  for (let i = dias - 1; i >= 0; i--) { const d = new Date(hoy); d.setDate(hoy.getDate() - i); cubos.push({ d, claude: 0, vast: 0, voz: 0, n: 0 }); }
  for (const v of S.videos) {
    if (!v.coste) continue;
    const k = Math.round((dia0(v.actividad || v.creado || 0) - cubos[0].d) / 86400000);
    if (k < 0 || k >= dias) continue;
    for (const [s] of SERIES) cubos[k][s] += v.coste[s] || 0;
    cubos[k].n++;
  }
  return cubos;
}
// lo que cuesta de media un vídeo según el modelo y el esfuerzo con que se hizo
function gastoPorModelo() {
  const g = new Map();
  for (const v of S.videos) {
    if (!v.coste || !(v.coste.total > 0)) continue;
    const k = `${v.modelo_txt} · ${v.esfuerzo_txt || "Alto"}`, f = g.get(k) || { nombre: k, n: 0, claude: 0, vast: 0, voz: 0 };
    f.n++; for (const [s] of SERIES) f[s] += v.coste[s] || 0;
    g.set(k, f);
  }
  return [...g.values()].map((f) => ({ ...f, claude: f.claude / f.n, vast: f.vast / f.n, voz: f.voz / f.n, total: (f.claude + f.vast + f.voz) / f.n }))
    .sort((a, b) => b.total - a.total);
}
// el techo del eje: 1, 2, 4, 8 o 10 por una potencia de diez, para que sus cuatro marcas salgan en números limpios
const techoEje = (m) => { if (!(m > 0)) return 1; const e = Math.pow(10, Math.floor(Math.log10(m))), f = m / e; return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 4 ? 4 : f <= 8 ? 8 : 10) * e; };
// una columna con la punta de arriba redondeada (4 px) y la base recta
const barraRedonda = (x, y, w, h, r) => { r = Math.min(r, h / 2, w / 2); return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`; };
const leyendaSeries = (tot) => `<div class="leyenda gr-ley">${SERIES.map(([s, n]) => `<span><i style="background:${colorSerie(s)}"></i>${n}${tot ? ` <b class="num">${usd(tot[s])}</b>` : ""}</span>`).join("")}</div>`;

function htmlGraficaDias() {
  const dias = gastoPorDia(30), W = 720, H = 236, mL = 52, mR = 74, mT = 12, mB = 28, pw = W - mL - mR, ph = H - mT - mB, banda = pw / dias.length;
  const total = (d) => d.claude + d.vast + d.voz, suma = dias.reduce((a, d) => a + total(d), 0);
  if (!suma) return `<p class="muted" style="margin:6px 0 0">Aún no hay gasto en los últimos 30 días. Cuando se haga un vídeo, aparece aquí.</p>`;
  const techo = techoEje(Math.max(...dias.map(total))), y = (v) => mT + ph - (v / techo) * ph, bw = Math.min(18, banda - 5);
  const marcas = [0, 1, 2, 3, 4].map((k) => (techo * k) / 4);
  const rejilla = marcas.map((v) => `<line x1="${mL}" x2="${W - mR}" y1="${y(v)}" y2="${y(v)}" class="gr-rej"/><text x="${mL - 8}" y="${y(v) + 4}" text-anchor="end" class="gr-eje">${usd(v)}</text>`).join("");
  const columnas = dias.map((d, i) => {
    const x = mL + banda * i + (banda - bw) / 2, activas = SERIES.filter(([s]) => d[s] > 0);
    let base = mT + ph;
    const segs = activas.map(([s], j) => {
      const h = Math.max(1.5, (d[s] / techo) * ph), ultima = j === activas.length - 1, hueco = ultima ? 0 : 2;   // 2 px de aire entre tramos
      const pieza = ultima ? `<path d="${barraRedonda(x, base - h, bw, h, 4)}" fill="${colorSerie(s)}"/>` : `<rect x="${x}" y="${base - h + hueco}" width="${bw}" height="${Math.max(1, h - hueco)}" fill="${colorSerie(s)}"/>`;
      base -= h; return pieza;
    }).join("");
    const resumen = `${fechaCorta(d.d)}: ${SERIES.map(([s, n]) => `${n} ${usd(d[s])}`).join(", ")}`;
    return `<g class="gr-dia">${segs}<rect class="gr-hit" x="${mL + banda * i}" y="${mT}" width="${banda}" height="${ph}" data-i="${i}" tabindex="0" role="img" aria-label="${esc(resumen)}"/></g>`;
  }).join("");
  const etiquetas = dias.map((d, i) => (i % 5 === 0 || i === dias.length - 1) ? `<text x="${mL + banda * i + banda / 2}" y="${H - 8}" text-anchor="middle" class="gr-eje">${esc(fechaCorta(d.d))}</text>` : "").join("");
  const media = suma / dias.length;
  const mediaLinea = `<line x1="${mL}" x2="${W - mR}" y1="${y(media)}" y2="${y(media)}" class="gr-ref"/><text x="${W - mR + 7}" y="${y(media) - 2}" class="gr-eje">media</text><text x="${W - mR + 7}" y="${y(media) + 11}" class="gr-eje">${usd(media)}/día</text>`;
  const tot = Object.fromEntries(SERIES.map(([s]) => [s, dias.reduce((a, d) => a + d[s], 0)]));
  const tabla = `<details class="ver-tabla"><summary>Ver como tabla</summary><div class="envoltura-tabla"><table class="tabla"><thead><tr><th>Día</th>${SERIES.map(([, n]) => `<th class="der">${n}</th>`).join("")}<th class="der">Total</th></tr></thead>
    <tbody>${dias.filter((d) => total(d) > 0).reverse().map((d) => `<tr><td>${esc(fechaCorta(d.d))}</td>${SERIES.map(([s]) => `<td class="der num">${usd(d[s])}</td>`).join("")}<td class="der num"><b>${usd(total(d))}</b></td></tr>`).join("")}</tbody></table></div></details>`;
  return `${leyendaSeries(tot)}<div class="grafica" id="grDias"><svg viewBox="0 0 ${W} ${H}" role="group" aria-label="Gasto por día de los últimos 30 días, apilado por Claude, Vast.ai y voz">${rejilla}${columnas}${mediaLinea}${etiquetas}</svg><div class="gr-tip" hidden></div></div>${tabla}`;
}
function htmlGraficaModelos() {
  const filas = gastoPorModelo();
  if (!filas.length) return `<p class="muted" style="margin:6px 0 0">Cuando haya vídeos hechos, verás cuánto cuesta de media cada modelo y cada nivel de esfuerzo.</p>`;
  const max = Math.max(...filas.map((f) => f.total));
  const rows = filas.map((f, i) => `<div class="gr-fila" tabindex="0" data-m="${i}" role="img" aria-label="${esc(`${f.nombre}: ${usd(f.total)} de media en ${f.n} vídeos`)}">
      <div class="nom"><b>${esc(f.nombre)}</b><span>${f.n} ${f.n === 1 ? "vídeo" : "vídeos"}</span></div>
      <div class="gr-pista">${SERIES.filter(([s]) => f[s] > 0).map(([s]) => `<i style="width:${(f[s] / max) * 100}%;background:${colorSerie(s)}"></i>`).join("")}</div>
      <b class="num val">${usd(f.total)}</b></div>`).join("");
  return `${leyendaSeries(null)}<div class="grafica" id="grModelos">${rows}<div class="gr-tip" hidden></div></div>
    <p class="faint" style="font-size:12px;margin:10px 0 0">Gasto medio por vídeo, con lo que costó cada parte. Un esfuerzo bajo o medio gasta menos cupo de Claude.</p>`;
}
// el cuadro que sale al pasar por una columna o una fila (o al enfocarla con el teclado): el valor primero, el nombre después
function conTip(cont, datos) {
  const tip = $(".gr-tip", cont); if (!tip) return;
  const pon = (el, x, y) => {
    const d = datos(el); if (!d) return;
    tip.replaceChildren();
    const t = document.createElement("div"); t.className = "t"; t.textContent = d.titulo; tip.append(t);
    for (const [s, n, v] of d.filas) {
      const r = document.createElement("div"), k = document.createElement("i"), nom = document.createElement("span"), val = document.createElement("b");
      r.className = "r"; k.style.background = colorSerie(s); nom.textContent = n; val.textContent = usd(v); val.className = "num"; r.append(k, val, nom); tip.append(r);
    }
    const tt = document.createElement("div"); tt.className = "r tot"; const tv = document.createElement("b"); tv.className = "num"; tv.textContent = usd(d.total); tt.append(tv, document.createTextNode("Total")); tip.append(tt);
    tip.hidden = false;
    const c = cont.getBoundingClientRect(), anchoTip = tip.offsetWidth;
    const aDerecha = x - c.left + 14 + anchoTip <= c.width;           // a la derecha del puntero, y si no cabe, a la izquierda
    tip.style.left = Math.max(0, aDerecha ? x - c.left + 14 : x - c.left - 14 - anchoTip) + "px";
    tip.style.top = Math.max(0, Math.min(c.height - tip.offsetHeight, y - c.top - tip.offsetHeight / 2)) + "px";
  };
  const objetivo = (e) => e.target.closest("[data-i], [data-m]");
  cont.addEventListener("pointermove", (e) => { const el = objetivo(e); if (el) pon(el, e.clientX, e.clientY); else tip.hidden = true; });
  cont.addEventListener("pointerleave", () => { tip.hidden = true; });
  cont.addEventListener("focusin", (e) => { const el = objetivo(e); if (el) { const r = el.getBoundingClientRect(); pon(el, r.left + r.width / 2, r.top + r.height / 2); } });
  cont.addEventListener("focusout", () => { tip.hidden = true; });
}
function pintaGraficas() {
  const a = $("#graficaDias"), b = $("#graficaModelos"); if (!a || !b) return;
  a.innerHTML = htmlGraficaDias(); b.innerHTML = htmlGraficaModelos();
  const dias = gastoPorDia(30), filas = gastoPorModelo();
  const cd = $("#grDias"), cm = $("#grModelos");
  if (cd) conTip(cd, (el) => { const d = dias[+el.dataset.i]; return d && { titulo: fechaCorta(d.d), filas: SERIES.map(([s, n]) => [s, n, d[s]]), total: d.claude + d.vast + d.voz }; });
  if (cm) conTip(cm, (el) => { const f = filas[+el.dataset.m]; return f && { titulo: `${f.nombre} · media de ${f.n} ${f.n === 1 ? "vídeo" : "vídeos"}`, filas: SERIES.map(([s, n]) => [s, n, f[s]]), total: f.total }; });
}
function htmlVastGrande() {
  const v = S.costes.vast || {};
  return `<div class="titulo-sec"><h3>${ico("gpu")}Vast.ai · el render</h3><a class="btn peq" href="https://cloud.vast.ai/billing/" target="_blank" rel="noopener">Recargar ${ico("externo")}</a></div>
    <div class="cifras"><div class="cifra"><span>Saldo</span><b class="num ${v.aviso ? "err" : ""}">${v.saldo != null ? usd(v.saldo) : "—"}</b></div>
    <div class="cifra"><span>Da para</span><b class="num">${v.saldo != null ? "≈ " + entero(v.saldo / 0.15) : "—"}</b><span>vídeos</span></div></div>
    ${(v.maquinas || []).length ? `<p class="ok" style="font-size:13px;margin:12px 0 0">${ico("gpu")} Ahora mismo: ${v.maquinas.map((m) => esc(m.video)).join(", ")}</p>` : ""}
    ${v.ok === false ? `<p class="faint" style="font-size:12.5px;margin:12px 0 0">${esc(v.error || "")}</p>` : ""}
    <p class="faint" style="font-size:12.5px;margin:12px 0 0">${v.real ? "Según sus facturas." : "Estimado."}</p>`;
}
function carrilCartesia(c) {
  const fab = Math.min(100, c.pct_fabrica || 0), tot = Math.min(100, c.pct || 0);
  return `<i class="fab" style="width:${fab}%"></i><i class="otr" style="width:${Math.max(0, tot - fab)}%"></i>`;
}
function htmlCartesiaGrande() {
  const c = S.costes.cartesia || {};
  const total = c.total_cuenta != null;
  const planes = S.ini.planes_cartesia || {};
  // Cartesia no tiene forma de decir qué plan tienes, pero sí cuánto saldo te queda: con eso y lo gastado en el ciclo el
  // panel lo deduce solo. Se puede fijar a mano si no acierta (créditos comprados aparte, un plan nuevo…).
  const auto = `Detectar solo${c.auto && c.detectado ? ` · ${esc(planes[c.detectado]?.nombre || c.detectado)}` : ""}`;
  return `<div class="titulo-sec"><h3>${ico("mic")}Cartesia · la voz</h3><select class="entrada mini" data-plan-car title="Tu plan de Cartesia">
      <option value="auto" ${c.auto ? "selected" : ""}>${auto}</option>${Object.entries(planes)
      .map(([k, p]) => `<option value="${k}" ${!c.auto && c.plan === k ? "selected" : ""}>${esc(p.nombre)} · ${usd(p.precio, 0)}/mes</option>`).join("")}</select></div>
    ${c.auto && !c.detectado ? `<p class="faint" style="font-size:12px;margin:0 0 8px">${c.admin_error || !total ? "Para detectarlo hace falta la clave de administración de Cartesia (Ajustes). Mientras tanto se cuenta el plan Pro."
        : "Tu saldo no se parece a ningún plan conocido (¿créditos comprados aparte?): se cuenta el plan Pro. Elígelo arriba si no es ese."}</p>` : ""}
    ${c.creditos ? `<div class="barra-uso" style="margin-top:0"><div class="cab"><b>${entero(c.creditos)} créditos al mes</b><span class="num">${pct(c.pct, 1)}</span></div>
      <div class="carril">${carrilCartesia(c)}</div><div class="pie"><span>${entero(c.usados)} de tus vídeos${total ? ` · ${entero(c.otros)} de otros usos` : ""}</span><span>Últimos 30 días</span></div></div>
      <div class="leyenda"><span><i style="background:var(--grad)"></i>Fábrica</span>${total ? `<span><i style="background:rgb(var(--azul-rgb) / .7)"></i>Otros usos</span>` : ""}</div>
      <p class="faint" style="font-size:12.5px;margin:12px 0 0">Quedan ≈ ${entero(c.videos_restantes)} voces.
      ${total ? "" : c.admin_error ? `<span class="warn">${esc(c.admin_error)}</span>` : ""}</p>`
      : `<p class="muted">Pon tu plan en <a href="#/ajustes">Ajustes</a>.</p>`}`;
}
function pintaTablaGasto() {
  const el = $("#tablaGasto"); if (!el) return;
  const desde = Date.now() / 1000 - 30 * 86400;
  const vs = [...S.videos].filter((v) => v.coste && (v.actividad || v.creado || 0) >= desde).sort((a, b) => (b.actividad || 0) - (a.actividad || 0));
  el.innerHTML = vs.length ? `<table class="tabla gasto"><thead><tr><th>Vídeo</th><th class="c-x">Estado</th><th class="der c-x">Claude</th><th class="der c-x">Vast</th><th class="der c-x">Voz</th><th class="der">Total</th><th class="der c-x">Trabajo</th></tr></thead>
    <tbody>${vs.map((v) => `<tr data-n="${esc(v.nombre)}" style="cursor:pointer"><td class="c-video"><b>${esc(v.titulo)}</b><span class="faint" style="font-size:12px">${esc(v.modelo_txt)} · ${esc(v.idioma_txt)} · ${hace(v.creado)}</span></td>
      <td class="c-x">${pildora(v)}</td><td class="der num c-x">${usd(v.coste.claude)}<br><span class="faint" style="font-size:11.5px">${Object.entries(v.coste.puntos || {}).map(([k, p]) => `${pct(p, 1)} ${k === "fable" ? "Fable" : "sem."}`).join(" + ")}</span></td>
      <td class="der num c-x">${usd(v.coste.vast, 3)}</td><td class="der num c-x">${usd(v.coste.voz, 3)}</td><td class="der num"><b>${usd(v.coste.total)}</b></td><td class="der num c-x">${dur(v.minutos)}</td></tr>`).join("")}</tbody></table>`
    : `<p class="muted">Nada en los últimos 30 días.</p>`;
  el.onclick = (e) => { const r = e.target.closest("[data-n]"); if (r) location.hash = "#/v/" + r.dataset.n; };
}

/* ------------------------------------------------------------------ ajustes */
function vistaAjustes() {
  const a = S.ini.ajustes, I = S.ini, cl = I.claude || {};
  $("#vista").className = "app ancho ajustes";
  $("#vista").innerHTML = `<section>
    <h1 class="grande" style="margin-bottom:22px">Ajustes</h1>
    <div class="tarjeta pad bloque entra" style="--i:0"><div class="titulo-sec"><h2>Cuentas</h2></div>
      <div class="clave-fila" title="El director de los vídeos"><span class="ico ${cl.conectada ? "si" : ""}">${ico("rayo")}</span>
        <div class="que"><div class="nombre"><b>Claude</b>${cl.conectada && cl.plan?.nombre ? `<span class="chip peq">${esc(cl.plan.nombre)}</span>` : ""}</div>
          <div class="situ ${cl.conectada ? "ok" : "muted"}">${cl.conectada ? `${ico("check")}<span>${esc(cl.correo || cl.nombre)}</span>` : "<span>Sin conectar</span>"}</div></div>
        <button class="btn peq" id="cambiaClaude">${cl.conectada ? "Cambiar" : "Conectar"}</button></div>
      ${Object.entries(I.claves).map(([k, c]) => `<div class="clave-fila" title="${esc(c.para)}"><span class="ico ${c.puesta ? "si" : ""}">${ico(k.includes("VAST") ? "gpu" : k.includes("CARTESIA") ? "mic" : "musica")}</span>
        <div class="que"><div class="nombre"><b>${esc(c.nombre.replace(" (admin)", " admin"))}</b>${c.obligatoria ? "" : `<span class="chip peq">Opcional</span>`}</div>
          <div class="situ ${c.puesta ? "ok" : "muted"}">${c.puesta ? `${ico("check")}<span>Puesta${finalClave(c.final)}</span>` : `<span>${k === "CARTESIA_ADMIN_KEY" ? "El uso de toda la cuenta" : "Sin poner"}</span>`}</div></div>
        <button class="btn peq" data-cambiar="${k}">${c.puesta ? "Cambiar" : "Poner"}</button>
        <div class="form oculto" id="f-${k}"><input class="entrada" type="password" id="in-${k}" autocomplete="off" spellcheck="false" placeholder="Pega aquí la clave"><button class="btn" data-guardar="${k}">Guardar</button></div>
        <div class="pista" id="msg-${k}" style="grid-column:2/4"></div></div>`).join("")}
      <div class="clave-fila" title="La biblioteca de sonido de la fábrica: de ahí elige Claude la música y los efectos"><span class="ico ${I.sonidos ? "si" : ""}">${ico("musica")}</span>
        <div class="que"><div class="nombre"><b>Música y efectos</b><span class="chip peq">Incluida</span></div>
          <div class="situ ${I.sonidos ? "ok" : "err"}">${I.sonidos ? `${ico("check")}<span>${esc(I.sonidos)}</span>` : "<span>Falta la biblioteca: <code>fabrica actualizar</code></span>"}</div></div></div>
    </div>
    <div class="tarjeta pad bloque entra" style="--i:1"><div class="titulo-sec"><h2>Producción</h2></div>
      ${htmlALaVez()}
      <div class="ajuste"><div class="txt"><b>Seguir solo cuando vuelva el cupo</b></div>
        <div class="ctl"><label class="interruptor"><input type="checkbox" data-aj="produccion.reanudar_solo" ${a.produccion.reanudar_solo ? "checked" : ""}><span></span></label></div></div>
      <div class="ajuste"><div class="txt"><b>Idioma, voz, modelo, formato y plataformas</b><span>Van con cada perfil de canal</span></div><div class="ctl"><a class="btn peq" href="#/configuracion">Configuración</a></div></div>
      <div class="ajuste"><div class="txt"><b>Dónde se guardan los vídeos</b><span>Cada vídeo, en su carpeta. No se borran al actualizar.</span></div>
        <div class="ctl"><code class="ruta" title="Para cambiarla, vuelve a lanzar el instalador con NOCTURNO_VIDEOS=/tu/ruta">${esc(I.carpeta_videos || "videos/")}</code></div></div>
      <div class="ajuste"><div class="txt"><b>Saldo bajo en Vast.ai</b><span>Avisa por debajo de</span></div>
        <div class="ctl"><div class="con-unidad"><input class="entrada num" data-aj="vast.aviso_saldo" type="number" min="0" step="0.5" value="${a.vast.aviso_saldo}" aria-label="Saldo mínimo"><span>$</span></div></div></div>
    </div>
    <div class="tarjeta pad bloque entra" style="--i:2"><div class="titulo-sec"><h2>Instala la aplicación</h2></div><div id="movil"></div></div>
    <div class="tarjeta pad bloque entra" style="--i:3"><div class="titulo-sec"><h2>Seguridad</h2></div>
      <form id="fClave" class="rejilla-2" style="align-items:end"><div class="campo"><label>Contraseña actual</label><input class="entrada" type="password" id="cAct" autocomplete="current-password"></div>
        <div class="campo"><label>Nueva (8 o más)</label><input class="entrada" type="password" id="cNue" autocomplete="new-password"></div>
        <div style="display:flex;gap:10px;align-items:center"><button class="btn">Cambiar contraseña</button><span id="cMsg" class="muted" style="font-size:13px"></span></div></form>
      <div style="margin-top:16px"><button class="btn peligro" id="salir">${ico("salir")}Salir</button></div>
    </div>
    <div class="tarjeta pad entra" style="--i:4"><div class="titulo-sec" style="margin:0"><h2>${esc(MARCA)} ${esc(I.version)}</h2><span style="display:flex;gap:8px"><a class="btn peq" href="#/ayuda">${ico("libro")}Ayuda</a><button class="btn peq" id="verBienvenida">Ver bienvenida</button></span></div></div>
  </section>`;
  // tres columnas (cuentas · producción · la app y seguridad): todo a la vista en un monitor; en el móvil, una detrás de otra
  const sec = $("#vista > section"), tj = $$(":scope > .tarjeta", sec);
  if (tj.length === 5) {
    tj[4].classList.add("aj-version");
    const cont = document.createElement("div");
    cont.className = "aj-cols";
    [[tj[0], tj[4]], [tj[1]], [tj[2], tj[3]]].forEach((grupo) => { const col = document.createElement("div"); col.className = "aj-col"; grupo.forEach((x) => col.append(x)); cont.append(col); });
    sec.append(cont);
  }
  pintaMovil();
  enchufaAjustes();
}

// por qué aguanta los que aguanta la VPS, en una línea: «Tu VPS: 2 núcleos y 8 GB · uno por núcleo»
function textoMaquina(m) {
  if (!m) return "Tu VPS";
  const base = `Tu VPS: ${m.nucleos} ${m.nucleos === 1 ? "núcleo" : "núcleos"} y ${m.gb} GB`;
  const por = { nucleos: "uno por núcleo", fotos: "fotos en el procesador: uno cada dos núcleos", memoria: "lo que cabe en la memoria", tope: "8 como mucho" }[m.por];
  return `${base}${por ? ` · ${por}` : ""}`;
}

// Vídeos a la vez: arriba, los que salen de cada modelo; debajo, sus dos límites, lo que aguanta la VPS y lo que deja el
// cupo de Claude hasta su tope, cada número bajo su modelo. Sale el menor de los dos, y ese es el que se enciende.
function celdasALaVez(k, x) {
  // con el cupo casi gastado sale 0, pero uno se lanza igual (y espera si llega al tope): se enseña 1, como arriba
  const m = x.maquina, c = x.cupo == null ? null : Math.max(1, x.cupo), col = k.includes("fable") ? "fable" : "opus";
  const pon = (v, manda, que) => `<span class="lim-n num ${col} ${manda ? "manda" : ""}" data-lim="${que}-${k}">${v == null ? "—" : v}</span>`;
  return { vps: pon(m, c == null || m <= c, "vps"), cupo: pon(c, c != null && c <= m, "cupo") };
}
// los modelos de una misma familia (dos Opus) comparten cupo y máquina: salen una vez, con el más reciente
function modsALaVez() {
  const grupos = new Map();
  Object.entries(S.ini.a_la_vez || {}).forEach(([k, x]) => { const g = S.ini.modelos[k]?.cupo || k; if (!grupos.has(g) || k > grupos.get(g)[0]) grupos.set(g, [k, x]); });
  return [...grupos.values()];
}
function htmlALaVez() {
  const I = S.ini, a = I.ajustes, mods = modsALaVez();
  const celdas = mods.map(([k, x]) => celdasALaVez(k, x));
  return `<div class="a-la-vez-bloque" id="aLaVez">
      <div class="fila cab"><b>Vídeos a la vez</b>${mods.map(([k, x]) => `<span class="chip ${k.includes("fable") ? "fable" : "opus"}" data-lim="n-${k}">${esc(familiaModelo(I.modelos[k] || {}) || k)} · <b class="num">${x.n}</b></span>`).join("")}</div>
      <div class="fila lim" title="Lo que aguanta tu VPS"><span class="que">${textoMaquina(I.maquina)}</span>${celdas.map((c) => c.vps).join("")}</div>
      <div class="fila lim" title="Lo que deja tu cupo de Claude hasta el tope"><span class="que"><b>Tope del cupo de Claude: <span class="sin-corte"><span id="vTope">${a.produccion.tope_cupo}</span> %</span></b>
        <input type="range" min="40" max="100" step="1" data-aj="produccion.tope_cupo" value="${a.produccion.tope_cupo}" aria-label="Tope del cupo de Claude"></span>${celdas.map((c) => c.cupo).join("")}</div>
    </div>`;
}
// al mover el tope cambia lo que deja el cupo: se rehacen los números sin volver a pintar el deslizador (no pierde el foco)
function numerosALaVez() {
  const el = $("#aLaVez"); if (!el) return;
  for (const [k, x] of modsALaVez()) {
    const n = $(`[data-lim="n-${k}"] b`, el); if (n) n.textContent = x.n;
    const c = celdasALaVez(k, x);
    for (const que of ["vps", "cupo"]) {
      const viejo = $(`[data-lim="${que}-${k}"]`, el);
      if (viejo) viejo.outerHTML = c[que];
    }
  }
}

/* ------------------------------------------------------------------ la app instalable y los avisos al dispositivo */
// El panel se puede instalar como una app (Android, iPhone, ordenador) y avisar aunque esté cerrado: el navegador se da de
// alta en el servidor y un servicio en segundo plano (sw.js) enseña la notificación cuando el servidor le da un toque.
const EMPUJE_OK = "serviceWorker" in navigator && "PushManager" in window && "Notification" in window && window.isSecureContext;
if ("serviceWorker" in navigator && window.isSecureContext) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
  // al tocar una notificación con el panel ya abierto, el servicio dice adónde ir
  navigator.serviceWorker.addEventListener("message", (e) => { if (e.data?.ir) location.hash = e.data.ir; });
}
window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); S.instalar = e; pintaMovil(); });
window.addEventListener("appinstalled", () => { S.instalar = null; S.instalada = true; pintaMovil(); tostada("App instalada", "done"); });
const aBytes = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - (s.length % 4)) % 4)), (c) => c.charCodeAt(0));
const aTexto64 = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
function estadoMovil() {
  const ios = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  return { ios, instalada: !!S.instalada || matchMedia("(display-mode: standalone)").matches || navigator.standalone === true,
    seguro: window.isSecureContext, permiso: "Notification" in window ? Notification.permission : "no" };
}
// la suscripción de este navegador al servicio de avisos (la crea si se le pide y no la hay)
async function suscripcion(crea) {
  const reg = await navigator.serviceWorker.ready;
  let sub = await reg.pushManager.getSubscription();
  const clave = S.ini.empuje;
  // una hecha con otra clave (otro panel que estuvo en esta misma dirección) ya no sirve: se rehace
  if (sub && sub.options?.applicationServerKey && aTexto64(sub.options.applicationServerKey) !== clave) { await sub.unsubscribe(); sub = null; }
  if (!sub && crea) sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: aBytes(clave) });
  return sub;
}
// si este dispositivo tiene los avisos encendidos, se le recuerda al servidor (cada vez que se entra)
async function sincronizaEmpuje() {
  S.empuje = false;
  if (EMPUJE_OK && S.ini?.empuje && Notification.permission === "granted" && localStorage.getItem("nocturno-avisos") === "1") {
    try {
      const sub = await suscripcion(true);
      if (sub) { await api("/api/empuje/alta", { endpoint: sub.endpoint, aparato: navigator.userAgent }); S.empuje = true; }
    } catch { /* sin servicio de avisos (navegador sin él, sin red): quedan los avisos con el panel abierto */ }
  }
  pintaMovil();
}
async function cambiaAvisos(t) {
  const m = estadoMovil();
  if (!t.checked) {
    localStorage.setItem("nocturno-avisos", "0");
    try { const sub = EMPUJE_OK && (await suscripcion(false)); if (sub) { await api("/api/empuje/baja", { endpoint: sub.endpoint }); await sub.unsubscribe(); } } catch { /* ya no estaba */ }
    S.empuje = false; pintaMovil();
    return tostada("Avisos apagados", "idle");
  }
  if (!("Notification" in window)) {
    t.checked = false;
    return tostada(m.ios && !m.instalada ? "En iPhone, instala primero la app y enciéndelos desde ella" : "Este navegador no puede avisar", "warn");
  }
  const p = await Notification.requestPermission();
  if (p !== "granted") { t.checked = false; pintaMovil(); return tostada("El navegador no ha dado permiso para avisar", "warn"); }
  localStorage.setItem("nocturno-avisos", "1");
  await sincronizaEmpuje();
  tostada(S.empuje ? "Te avisaré aunque el panel esté cerrado" : "Te avisaré mientras tengas el panel abierto", "done");
}
function pintaMovil() {
  const el = $("#movil"); if (!el) return;
  const m = estadoMovil();
  let inst, boton = "", ok = false;
  const otro = ` · <button type="button" class="enlace" id="comoInstalar">en otro dispositivo</button>`;
  if (m.instalada) { inst = `${ico("check")}<span>Instalada aquí${otro}</span>`; ok = true; }
  else if (!m.seguro) inst = "<span>Solo se puede instalar si el panel va por HTTPS</span>";
  else if (S.instalar) { inst = `<span>Con su icono, como una app más${otro}</span>`; boton = `<button class="btn prim peq" id="instalaApp">${ico("descargar")}Instalar</button>`; }
  else { inst = `<span>${m.ios ? "En Safari: Compartir y «Añadir a pantalla de inicio»" : "En Android, iPhone y ordenador"}</span>`; boton = `<button class="btn peq" id="comoInstalar">Cómo</button>`; }
  const encendidos = S.empuje || (!EMPUJE_OK && m.permiso === "granted" && localStorage.getItem("nocturno-avisos") === "1");
  const av = m.permiso === "denied" ? "Bloqueados: permítelos en los ajustes del navegador"
    : m.ios && !m.instalada ? "En iPhone, instala primero la app y enciéndelos desde ella"
    : m.permiso === "no" ? "Este navegador no puede avisar"
    : S.empuje ? "Encendidos aquí, aunque el panel esté cerrado"
    : encendidos ? "Encendidos mientras tengas el panel abierto" : "Cuando un vídeo acabe o te espere, aunque el panel esté cerrado";
  pon(el, `<div class="ajuste"><div class="txt"><b>Instalar la app</b><span class="situ-movil ${ok ? "ok" : ""}">${inst}</span></div><div class="ctl">${boton}</div></div>
    <div class="ajuste"><div class="txt"><b>Avisos en este dispositivo</b><span>${av}</span></div>
      <div class="ctl">${S.empuje ? `<button class="btn peq" id="pruebaAviso">Probar</button>` : ""}<label class="interruptor"><input type="checkbox" id="avisosNav" ${encendidos ? "checked" : ""}><span></span></label></div></div>`);
}
function comoInstalar() {
  const c = document.createElement("div");
  c.className = "bienvenida pregunta";
  const paso = (i, t, d) => `<li><span class="ico">${ico(i)}</span><div><b>${t}</b><span>${d}</span></div></li>`;
  c.innerHTML = `<div class="tarjeta pad como-instalar" role="dialog" aria-modal="true" aria-label="Cómo instalar la app"><h3>Instalar la app</h3>
    <p class="muted">Abre esta dirección en el dispositivo y sigue su paso. Después entra con tu contraseña y enciende los avisos en Ajustes.</p>
    <div class="direccion"><code>${esc(location.origin)}</code><button class="btn peq" data-copia>${ico("copiar")}Copiar</button></div>
    <ul>${paso("capas", "Android", "En Chrome: menú ⋮ y «Instalar aplicación» (o «Añadir a pantalla de inicio»).")}
      ${paso("capas", "iPhone y iPad", "En Safari: botón Compartir y «Añadir a pantalla de inicio». Los avisos se encienden desde la app ya instalada.")}
      ${paso("capas", "Ordenador", "En Chrome o Edge: el icono de instalar, a la derecha de la barra de direcciones.")}</ul>
    <div class="pie-como"><button class="btn prim" data-cierra>Entendido</button></div></div>`;
  document.body.append(c);
  c.onclick = (e) => {
    const b = e.target.closest("button");
    if (b?.dataset.copia !== undefined) return copia(location.origin, b);
    if (b?.dataset.cierra !== undefined || e.target === c) c.remove();
  };
  $("[data-cierra]", c).focus();
}
let _guardaAjustes = null;
function enchufaAjustes() {
  const v = $("#vista");
  v.oninput = (e) => {
    const t = e.target;
    if (t.dataset.aj === "produccion.tope_cupo") $("#vTope").textContent = t.value;
  };
  v.onchange = async (e) => {
    const t = e.target;
    if (t.id === "avisosNav") return cambiaAvisos(t);
    if (!t.dataset.aj) return;
    const [sec, clave] = t.dataset.aj.split(".");
    let val = t.type === "checkbox" ? t.checked : t.type === "number" || t.type === "range" ? (t.value === "" ? null : +t.value) : t.value;
    const cambios = { [sec]: { [clave]: val } };
    clearTimeout(_guardaAjustes);
    _guardaAjustes = setTimeout(async () => {
      try {
        const r = await api("/api/ajustes", { cambios });
        S.ini.ajustes = r.ajustes;
        if (r.a_la_vez) { S.ini.a_la_vez = r.a_la_vez; numerosALaVez(); }
        tostada("Guardado", "idle");
        if (sec === "claude" || sec === "cartesia") { await refresca(); vistaAjustes(); }
      } catch (er) { tostada(er.message, "err"); }
    }, 250);
  };
  v.onclick = async (e) => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.id === "cambiaClaude") return abreBienvenida(1, true);
    if (b.id === "comoInstalar") return comoInstalar();
    if (b.id === "instalaApp") {
      const pide = S.instalar; if (!pide) return;
      pide.prompt();
      const r = await pide.userChoice.catch(() => null);
      if (r?.outcome === "accepted") { S.instalar = null; S.instalada = true; }
      return pintaMovil();
    }
    if (b.id === "pruebaAviso") {
      try { const sub = await suscripcion(false); await api("/api/empuje/prueba", { endpoint: sub.endpoint }); tostada("Enviado: te llega en unos segundos", "done"); }
      catch (er) { tostada(esc(er.message || "No se pudo enviar"), "err"); }
      return;
    }
    if (b.id === "verBienvenida") return abreBienvenida(0);
    if (b.id === "salir") { await api("/api/salir", {}); return pintaEntrada(); }
    if (b.dataset.cambiar) { $("#f-" + b.dataset.cambiar).classList.toggle("oculto"); $("#in-" + b.dataset.cambiar).focus(); }
    if (b.dataset.guardar) await guardaClave(b.dataset.guardar, () => vistaAjustes());
  };
  $("#fClave").onsubmit = async (e) => {
    e.preventDefault();
    try { await api("/api/contrasena", { actual: $("#cAct").value, nueva: $("#cNue").value }); $("#cMsg").textContent = "Cambiada"; $("#cAct").value = $("#cNue").value = ""; }
    catch (er) { $("#cMsg").textContent = er.message; }
  };
}
async function guardaClave(nombre, despues) {
  const input = $("#in-" + nombre), msg = $("#msg-" + nombre);
  const valor = input.value.trim();
  if (!valor) { msg.innerHTML = `<span class="err">Pega la clave primero</span>`; return false; }
  msg.innerHTML = `<span class="giro" style="width:12px;height:12px"></span> Comprobando…`;
  try {
    const r = await api("/api/claves", { nombre, valor });
    S.ini.claves = r.claves; if (r.onboarding) S.ini.onboarding = r.onboarding;
    msg.innerHTML = `<span class="ok">${ico("check")} ${esc(r.mensaje || "Guardada")}</span>`;
    input.value = "";
    setTimeout(() => { despues?.(); refresca(); }, 900);
    return true;
  } catch (e) { msg.innerHTML = `<span class="err">${ico("alerta")} ${esc(e.message)}</span>`; return false; }
}

/* ------------------------------------------------------------------ bienvenida (primeros pasos) */
// la música y los efectos no piden nada: salen de la biblioteca de sonido que viene con la fábrica (herramientas/sonido.py)
const PASOS = ["inicio", "claude", "cartesia", "vast", "listo"];
function abreBienvenida(paso = 0, soloEse = false) { S.paso = paso; S.soloPaso = soloEse; S.dir = null; pintaBienvenida(); }
function cierraBienvenida() { $("#capaBienvenida").innerHTML = ""; }
function pintaBienvenida() {
  let cap = $("#capaBienvenida .asistente");
  if (!cap) {
    $("#capaBienvenida").innerHTML = `<div class="bienvenida" role="dialog" aria-modal="true" aria-label="Primeros pasos"><div class="tarjeta asistente">
      <div class="pasos">${PASOS.map(() => "<i></i>").join("")}</div>
      <div class="cont" id="pasoCont"></div><div class="pie" id="pasoPie"></div></div></div>`;
    cap = $("#capaBienvenida .asistente");
  }
  requestAnimationFrame(() => { continuo(cap); $$(".pasos i", cap).forEach((x, i) => x.classList.toggle("si", i <= S.paso)); });
  cap.classList.toggle("ancho", PASOS[S.paso] === "inicio");
  const c = $("#pasoCont");
  c.classList.remove("va", "vuelve"); void c.offsetWidth;
  if (S.dir) c.classList.add(S.dir);
  pintaPaso();
}
// cómo trabaja la fábrica: cada paso con las herramientas que usa
const FLUJO = [["chispa", "Idea", ["tu", "claude"]], ["pluma", "Guion", ["claude"]], ["mic", "Voz", ["cartesia"]],
  ["cubo", "Escenas 3D", ["claude", "threedotjs"]], ["musica", "Música", ["claude", "biblio"]], ["gpu", "Render", ["hyperframes", "vastai"]]];
function htmlDiagrama() {
  const nodo = (i, t, herr, k, extra = "") => `<li class="nodo ${extra}" style="--k:${k}"><span class="bola">${ico(i)}</span>
    <div class="txt"><b>${t}</b><span class="herr">${herr}</span></div></li>`;
  return `<div class="diagrama"><ol class="cadena">
      ${FLUJO.map(([i, t, ms], k) => nodo(i, t, ms.map((m) => marca(m)).join(""), k)).join("")}
      ${nodo("play", "Tu vídeo", ["youtubeshorts", "tiktok", "instagram", "facebook"].map((m) => marca(m, false)).join(""), FLUJO.length, "fin")}
    </ol>
    <div class="base">${["localhost", "127.0.0.1", "[::1]"].includes(location.hostname) ? `<span class="base-ico">${ico("inicio")}</span><span>Todo corre en este equipo</span>` : `${marca("hostinger", false)}<span>Todo corre en tu servidor</span>`}</div></div>`;
}
function pie(atras, siguiente, saltar) {
  $("#pasoPie").innerHTML = `${atras ? `<button class="btn fant atras" data-p="atras" aria-label="Atrás">${ico("atras")}<span>Atrás</span></button>` : `<button class="btn fant" data-p="cerrar">Ahora no</button>`}
    <div class="der">${saltar ? `<button class="btn fant" data-p="saltar">${esc(saltar)}</button>` : ""}${siguiente ? `<button class="btn prim" data-p="sig">${esc(siguiente)} ${ico("flecha")}</button>` : ""}</div>`;
  $("#pasoPie").onclick = async (e) => {
    const b = e.target.closest("[data-p]"); if (!b) return;
    const p = b.dataset.p;
    if (p === "cerrar") return cierraBienvenida();
    S.dir = p === "atras" ? "vuelve" : "va";
    if (p === "atras") S.paso--;
    else if (p === "sig" || p === "saltar") {
      if (S.soloPaso) return cierraBienvenida();
      if (PASOS[S.paso] === "listo") {
        await api("/api/ajustes", { cambios: { onboarding: { hecho: true } } }).catch(() => {});
        S.ini.ajustes.onboarding = { hecho: true }; S.ini.onboarding.hecho = true;
        cierraBienvenida(); location.hash = "#/";
        setTimeout(() => $("textarea[data-i='0']")?.focus(), 200);
        return;
      }
      S.paso++;
    }
    pintaBienvenida();
  };
}
const finalClave = (f) => { const cola = String(f || "").replace(/^[.…\s]+/, ""); return cola ? ` · …${esc(cola)}` : ""; };
function bloqueClave(nombre) {
  const k = S.ini.claves[nombre];
  return `<div class="campo bloque">${k.puesta ? `<div class="listo">${ico("check")}<span>Puesta${finalClave(k.final)}</span><button class="btn peq fant" data-cambiar="${nombre}" style="margin-left:auto">Cambiar</button></div>` : ""}
    <div class="${k.puesta ? "oculto" : ""}" id="f-${nombre}" style="display:flex;gap:8px"><input class="entrada" type="password" autocomplete="off" spellcheck="false" placeholder="Clave de ${esc(k.nombre)}" id="in-${nombre}"><button class="btn" data-guardar="${nombre}">Guardar</button></div>
    <div class="pista" id="msg-${nombre}"></div></div>`;
}
function enchufaClaves(el) {
  el.onclick = async (e) => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.cambiar) { $("#f-" + b.dataset.cambiar).classList.remove("oculto"); $("#in-" + b.dataset.cambiar).focus(); }
    if (b.dataset.guardar) { b.disabled = true; await guardaClave(b.dataset.guardar, pintaPaso); b.disabled = false; }
    if (b.dataset.cuenta) await usaCuenta(b.dataset.cuenta);
    if (b.id === "conectarClaude") await empiezaLogin(b);
    if (b.id === "mandaCodigo") await mandaCodigo(b);
  };
}
async function pintaPaso() {
  const el = $("#pasoCont"), p = PASOS[S.paso], I = S.ini;
  const n = (i) => `<div class="paso-num">Paso ${i} de 3</div>`;
  if (p === "inicio") {
    el.innerHTML = `<h2>Bienvenido a la ${esc(MARCA)}</h2><p class="lead">Tú pones la idea. La IA hace el vídeo.</p>${htmlDiagrama()}`;
    pie(false, "Empezar");
  } else if (p === "claude") {
    const c = I.claude || {};
    let cuerpo = "";
    if (c.pc_dueno) {
      if (!S.cuentasLocales) { el.innerHTML = `<div class="giro"></div>`; try { S.cuentasLocales = (await api("/api/claude/cuentas")).cuentas; } catch { S.cuentasLocales = []; } }
      cuerpo = `<p style="margin:0 0 10px;font-weight:650">Elige la cuenta:</p>${S.cuentasLocales.map((x) => `<button class="cuenta-op ${c.carpeta === x.carpeta ? "si" : ""}" data-cuenta="${esc(x.carpeta)}">
        ${ico(c.carpeta === x.carpeta ? "check" : "rayo")}<span class="txt"><b>${esc(x.correo || x.nombre)}</b>${esc(I.planes_claude[x.plan]?.nombre || x.plan)}${x.activa_escritorio ? " · la de esta app: comparte cupo" : ""}</span></button>`).join("") || `<p class="muted">No he encontrado ninguna cuenta con la sesión iniciada en este ordenador.</p>`}
        <p class="faint" style="font-size:12.5px">En este PC se elige una cuenta ya abierta.</p>`;
    } else if (S.login?.enlace) {
      cuerpo = `<ol style="padding-left:18px;margin:0 0 14px;color:var(--muted)"><li>Abre Claude y autoriza.</li><li>Copia el código y pégalo aquí.</li></ol>
        <a class="btn" href="${esc(S.login.enlace)}" target="_blank" rel="noopener">${ico("externo")}Abrir Claude</a>
        <div style="display:flex;gap:8px;margin-top:14px"><input class="entrada" id="codigo" autocomplete="off" spellcheck="false" placeholder="Pega aquí el código"><button class="btn prim" id="mandaCodigo">Conectar</button></div><div class="pista" id="msgLogin"></div>`;
    } else {
      cuerpo = `${c.conectada ? `<div class="listo">${ico("check")}<span>Conectada: <b>${esc(c.correo || c.nombre)}</b> · ${esc(c.plan?.nombre || "")}</span></div>` : ""}
        <button class="btn ${c.conectada ? "" : "prim"}" id="conectarClaude">${ico("rayo")}${c.conectada ? "Conectar otra cuenta" : "Conectar con Claude"}</button><div class="pista" id="msgLogin"></div>`;
    }
    const lim = c.conectada && S.costes?.claude?.barras?.length ? `<div class="bloque" style="margin-top:16px">${htmlClaude(true).replace(/<div class="titulo-sec">[\s\S]*?<\/div>/, "")}</div>` : "";
    el.innerHTML = `${n(1)}<h2>Conecta Claude</h2><p class="lead">El director. Con tu suscripción.</p>
      ${cuerpo}${lim}`;
    enchufaClaves(el);
    pie(true, c.conectada || I.onboarding.claude ? "Siguiente" : null, "Luego");
  } else if (p === "cartesia") {
    el.innerHTML = `${n(2)}<h2>La voz: Cartesia</h2><p class="lead">5 $/mes ≈ 70 voces.</p>
      <ol style="padding-left:18px;margin:0 0 16px;color:var(--muted)"><li><a href="https://play.cartesia.ai/keys" target="_blank" rel="noopener">play.cartesia.ai</a> → plan Pro → <b>API Keys</b>.</li><li>Crea una clave y pégala aquí.</li></ol>
      ${bloqueClave("CARTESIA_API_KEY")}`;
    enchufaClaves(el);
    pie(true, I.onboarding.cartesia ? "Siguiente" : null, "Luego");
  } else if (p === "vast") {
    const v = S.costes?.vast || {};
    el.innerHTML = `${n(3)}<h2>El render: Vast.ai</h2><p class="lead">GPU por minutos: ≈ 0,15 $ por vídeo.</p>
      <ol style="padding-left:18px;margin:0 0 16px;color:var(--muted)"><li><a href="https://cloud.vast.ai/" target="_blank" rel="noopener">vast.ai</a> → <b>Billing</b>: recarga 5 $.</li><li><b>Keys</b>: crea una clave y pégala aquí.</li></ol>
      ${bloqueClave("VAST_API_KEY")}
      ${v.saldo != null ? `<div class="cifras"><div class="cifra"><span>Tu saldo</span><b class="num">${usd(v.saldo)}</b></div><div class="cifra"><span>Da para</span><b class="num">≈ ${entero(v.saldo / 0.15)}</b><span>vídeos</span></div></div>` : ""}`;
    enchufaClaves(el);
    pie(true, I.onboarding.vast ? "Siguiente" : null, "Luego");
  } else {
    const f = faltan();
    el.innerHTML = `<div class="final"><div class="logo-grande">${logo()}</div><h2>${f.length ? "Casi listo" : "Todo listo"}</h2>
      <p class="lead">${f.length ? `Falta <b>${f.join(", ")}</b>.` : "Crea tu primer vídeo."}</p></div>`;
    if (!f.length) setTimeout(() => chispas($(".final .logo-grande"), 20), 250);
    pie(true, f.length ? "Entrar" : "Crear vídeo");
  }
}
async function usaCuenta(carpeta) {
  try {
    const r = await api("/api/claude/usar", { carpeta });
    S.ini.claude = r.claude; S.ini.onboarding = r.onboarding;
    tostada("Cuenta de Claude elegida", "done");
    setTimeout(async () => { await refresca(); if ($("#pasoCont")) pintaPaso(); }, 2500);
    pintaPaso();
  } catch (e) { tostada(e.message, "err"); }
}
async function empiezaLogin(b) {
  b.disabled = true; b.innerHTML = `<span class="giro"></span>Preparando…`;
  try { S.login = await api("/api/claude/login", {}); pintaPaso(); }
  catch (e) { $("#msgLogin").innerHTML = `<span class="err">${esc(e.message)}</span>`; b.disabled = false; b.innerHTML = `${ico("rayo")}Conectar con Claude`; }
}
async function mandaCodigo(b) {
  const codigo = $("#codigo").value.trim();
  if (!codigo) return;
  b.disabled = true; b.innerHTML = `<span class="giro"></span>Comprobando…`;
  try {
    const r = await api("/api/claude/codigo", { codigo });
    S.login = null; S.ini.claude = r.claude; S.ini.onboarding = r.onboarding;
    tostada(`Conectada: ${r.correo || "tu cuenta de Claude"}`, "done");
    setTimeout(refresca, 2500);
    pintaPaso();
  } catch (e) {
    if (e.datos?.enlace) {
      S.login = { ok: true, enlace: e.datos.enlace };
      pintaPaso();
      $("#msgLogin").innerHTML = `<span class="err">${esc(e.message)}</span><span class="muted"> Ese intento ya no sirve: abre otra vez el enlace (es uno nuevo) y pega el código que te dé.</span>`;
      return;
    }
    $("#msgLogin").innerHTML = `<span class="err">${esc(e.message)}</span>`; b.disabled = false; b.textContent = "Conectar";
  }
}
