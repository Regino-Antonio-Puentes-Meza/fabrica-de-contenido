// Lo que comparten las dos mitades de «Aprendizaje» (aprendizaje.mjs, y aprendizaje_realista.mjs para las escenas de Blender): cómo se dicen los minutos y el
// dinero, los filtros, las páginas, elegir varias cosas a la vez y la ventana con la que se ve una de cerca.
import { html, useState, useEffect, useRef, Capa } from "./base.mjs";

export const Ico = ({ n }) => html`<svg class="i" aria-hidden="true"><use href=${"#i-" + n} /></svg>`;
export const coma = (x, d = 1) => Number(x).toFixed(d).replace(".", ",");
export const min = (x) => (x == null ? "—" : Math.round(x) >= 60 ? `${Math.floor(Math.round(x) / 60)} h${Math.round(x) % 60 ? ` ${Math.round(x) % 60} min` : ""}` : `${Math.round(x)} min`);
export const usd = (x) => (x == null ? "—" : `${coma(x, 2)} $`);
export const seg = (s) => (s == null ? "—" : s < 90 ? `${Math.round(s)} s` : min(s / 60));
export const plural = (n, uno, varios) => `${n} ${n === 1 ? uno : varios}`;
export const dia = (s) => (s ? new Date(String(s).replace(" ", "T")).toLocaleDateString("es-ES", { day: "numeric", month: "short" }) : "");

/** Un filtro: [clave, texto, cuántas hay]. Lo que no tiene ninguna no se puede pulsar. */
export const Fichas = ({ l, va, pon, de }) => html`<div class="es-etiquetas ap-fichas" role="group" aria-label=${de}>${l.map(([k, t, n]) => html`<button type="button" key=${k}
  class=${"chip" + (va === k ? " si" : "")} aria-pressed=${va === k} disabled=${n === 0 && va !== k} onClick=${() => pon(k)}>${t}${n == null ? "" : html` <b>${n}</b>`}</button>`)}</div>`;

export const Busca = ({ va, pon, pista }) => html`<label class="ap-busca"><${Ico} n="lupa" /><input class="entrada" type="search" placeholder=${pista} aria-label=${pista} value=${va} onInput=${(e) => pon(e.target.value)} /></label>`;

/** Una lista larga, por páginas. `cuantas`: las que caben en una; para las que van en columnas, [en pantalla ancha, en el móvil], y se redondea a filas enteras (con
    `ref=${p.lista}` en la lista). `filtro`: lo que está puesto; al cambiar se vuelve a la primera. Se recuerda por dónde iba y no el número de página: así, si
    cambia el ancho o se elimina lo último que quedaba en una, no se pierde el sitio. */
export function usePagina(l, cuantas, filtro = "") {
  const lista = useRef(null), donde = useRef({}), [cols, ponCols] = useState(innerWidth > 720 ? 3 : 1), [, pinta] = useState(0);
  if (donde.current.filtro !== filtro) donde.current = { desde: 0, filtro };
  useEffect(() => {
    const el = lista.current; if (!el) return;
    const o = new ResizeObserver(() => ponCols(getComputedStyle(el).gridTemplateColumns.split(" ").length));
    o.observe(el); return () => o.disconnect();
  }, [!l.length]);
  const por = Array.isArray(cuantas) ? Math.ceil(cuantas[cols > 2 ? 0 : 1] / cols) * cols : cuantas, hay = Math.max(1, Math.ceil(l.length / por));
  const pag = Math.min(hay - 1, Math.floor((donde.current.desde || 0) / por)), el = lista.current;
  return { lista, pag, hay, por, total: l.length, trozo: l.slice(pag * por, (pag + 1) * por), ir: (p) => {
    donde.current.desde = p * por; pinta((n) => n + 1);
    if (el && el.getBoundingClientRect().top < 70) el.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });      // se pulsa abajo y se lee desde arriba
  } };
}

/** Los números que se enseñan: siempre siete como mucho, para que no bailen; 0 es lo que se salta. */
const numeros = (p, n) => (n <= 7 ? Array.from({ length: n }, (_, i) => i + 1) : p <= 4 ? [1, 2, 3, 4, 5, 0, n] : p >= n - 3 ? [1, 0, n - 4, n - 3, n - 2, n - 1, n] : [1, 0, p - 1, p, p + 1, 0, n]);

/** Los botones de las páginas de una lista (`p`, de usePagina). Con una sola no sale nada. `corta`: solo las flechas, para las listas pequeñas. */
export function Paginas({ p, de, corta }) {
  if (p.hay < 2) return "";
  const a = p.pag * p.por + 1, flecha = (n, t, i) => { const no = n < 0 || n >= p.hay; return html`<button type="button" aria-label=${t} title=${t} aria-disabled=${no} onClick=${() => no || p.ir(n)}><${Ico} n=${i} /></button>`; };
  return html`<nav class=${"ap-paginas" + (corta ? " corta" : "")} aria-label=${`Páginas de ${de}`}>
    <span class="ap-rango" role="status">${a === p.total ? a : `${a} a ${Math.min(p.total, a + p.por - 1)}`} de ${p.total}</span>${flecha(p.pag - 1, "Página anterior", "atras")}
    ${corta ? "" : html`<span class="ap-numeros">${numeros(p.pag + 1, p.hay).map((n, i) => (n ? html`<button type="button" key=${"p" + n} aria-label=${`Página ${n}`} aria-current=${n === p.pag + 1 ? "page" : null} onClick=${() => p.ir(n - 1)}>${n}</button>` : html`<i key=${"s" + i} aria-hidden="true">…</i>`))}</span>`}
    ${flecha(p.pag + 1, "Página siguiente", "flecha")}</nav>`;
}

/** Elegir varias a la vez. `ids`: las que salen con el filtro de ahora, en todas las páginas; una elegida que el filtro esconde deja de estarlo, para no borrar nada sin
    saberlo. `pagina`: las que se ven. Se puede elegir en varias páginas, y la barra dice cuántas quedan fuera de esta. */
export function useElegidas(ids, pagina = ids) {
  const [l, pon] = useState(null);                     // null: no se está eligiendo
  const si = l ? ids.filter((x) => l.includes(x)) : [];
  const marca = ids.length && si.length === ids.length ? ["Ninguna", []] : pagina.every((x) => si.includes(x)) ? [`Las ${ids.length}`, ids] : [pagina.length < ids.length ? "Toda la página" : "Todas", [...new Set([...si, ...pagina])]];
  return { eligiendo: !!l, si, lejos: si.filter((x) => !pagina.includes(x)).length, tiene: (x) => si.includes(x), empieza: () => pon([]), acaba: () => pon(null),
    cambia: (x) => pon(si.includes(x) ? si.filter((y) => y !== x) : [...si, x]), dice: marca[0], marca: () => pon(marca[1]) };
}

export const Elegir = ({ e, hay }) => (hay > 1 && !e.eligiendo ? html`<button type="button" class="btn peq fant ap-elegir" onClick=${e.empieza}><${Ico} n="check" />Elegir varias</button>` : "");

/** Mientras se eligen, pulsar en cualquier sitio de la tarjeta la marca. */
export const Marca = ({ e, id, dice }) => (e.eligiendo ? html`<button type="button" class="ap-marca" aria-pressed=${e.tiene(id)} aria-label=${"Elegir: " + dice} onClick=${() => e.cambia(id)}><span><${Ico} n="check" /></span></button>` : "");

/** La barra de abajo, con lo que se puede hacer con las elegidas. `haz`: [[texto, clase, fn]…]. */
export function Elegidas({ e, haz, ocupado }) {
  if (!e.eligiendo) return "";
  return html`<div class="ap-elegidas" role="toolbar" aria-label="Con las elegidas"><b aria-live="polite">${e.si.length ? plural(e.si.length, "elegida", "elegidas") : "Pulsa las que quieras"}${e.lejos ? html`<small>${e.lejos} en otras páginas</small>` : ""}</b>
    <button type="button" class="btn peq fant" onClick=${e.marca}>${e.dice}</button>
    ${haz.map(([t, c, fn]) => html`<button type="button" key=${t} class=${"btn peq " + c} disabled=${ocupado || !e.si.length} onClick=${async () => { if (await fn(e.si)) e.acaba(); }}>${t}</button>`)}
    <button type="button" class="btn peq fant" onClick=${e.acaba}>Cancelar</button></div>`;
}

/** Un medidor: cuánto va de un total. */
export const Medidor = ({ va, de, dice }) => html`<div class="ap-medidor" role="meter" aria-valuemin="0" aria-valuemax=${de} aria-valuenow=${va} aria-label=${dice}><i style=${`width:${Math.min(100, (100 * va) / Math.max(1, de))}%`}></i></div>`;

export const Quitar = ({ dice, haz, ocupado }) => html`<button type="button" class="ap-quitar" aria-label=${dice} title=${dice} disabled=${ocupado} onClick=${haz}><${Ico} n="papelera" /></button>`;

/** Una foto grande con lo que se sabe de ella al lado. */
export const DeCerca = ({ titulo, foto, icono, cierra, children }) => html`<${Capa} cierra=${cierra}><div class="tarjeta es-previa ap-previa" role="dialog" aria-modal="true" aria-label=${titulo}>
  <button type="button" class="es-cierra" aria-label="Cerrar" onClick=${cierra}>✕</button>
  <div class="ap-grande">${foto ? html`<img src=${foto} alt=${titulo} />` : html`<${Ico} n=${icono} />`}</div>
  <div class="es-cuerpo"><h2>${titulo}</h2>${children}</div></div><//>`;
