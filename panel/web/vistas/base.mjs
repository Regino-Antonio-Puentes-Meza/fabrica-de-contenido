// Lo común a las vistas hechas con Preact. Una vista nueva es un fichero de esta carpeta (vistas/<nombre>.mjs) que hace
//
//     import { html, vista, useState } from "./base.mjs";
//     function Configuracion({ ctx }) { const [x, ponX] = useState(1); return html`<section>…</section>`; }
//     export const { monta, desmonta } = vista(Configuracion);
//
// y una línea en MODULOS de app.js (ruta, título, icono). app.js la carga cuando se va a su ruta y la desmonta al salir.
// `ctx` es lo que app.js le presta: api() (con la cabecera y la sesión ya puestas), aviso(texto, tono) (una tostada con un
// texto cualquiera; tostada() recibe HTML), refresca() (vuelve a pedir /api/inicio), esc(), estado() (el S de
// app.js, solo para leer) y alCambiar(fn) (llama a fn("videos") o fn("costes") cuando el servidor manda novedades de eso;
// devuelve la función que deja de oír). Para las voces hay aquí un botón de oírlas, `Oir`.
// Las librerías van en ../vendor/ (python panel/librerias.py las cambia de versión): ninguna vista importa de otro sitio.
import { h, render, Fragment } from "../vendor/preact.mjs";
import { useState, useEffect, useMemo, useRef, useCallback, useReducer } from "../vendor/hooks.mjs";
import htm from "../vendor/htm.mjs";

export const html = htm.bind(h);
export { h, render, Fragment, useState, useEffect, useMemo, useRef, useCallback, useReducer };

/** Convierte un componente en lo que app.js sabe montar y desmontar. */
export function vista(Componente) {
  return {
    monta: (el, ctx) => render(html`<${Componente} ctx=${ctx} />`, el),
    desmonta: (el) => render(null, el),
  };
}

// las voces, como las enseña el Estudio
export const GENERO = { F: "femenina", M: "masculina", N: "neutra" };
export const nombreVoz = (v) => String(v || "").replace(/(^|[-\s])(\p{L})/gu, (m, a, b) => a.replace("-", " ") + b.toUpperCase());

/** El botón de oír una voz: la muestra de Cartesia, que no gasta. Lo toca app.js, que oye los `data-oir` de cualquier pantalla. Con `de` (el id de un
 *  muñeco) suena como él, con su tono y su velocidad; y con `vel` y `tono`, como sonaría así. */
export const Oir = ({ idioma, voz, nombre = nombreVoz(voz), de, vel, tono }) => (voz ? html`<button type="button" class="mv-ic oir" data-oir=${voz} data-oir-idi=${idioma} data-oir-de=${de} data-oir-vel=${vel} data-oir-tono=${tono} aria-label=${"Oír a " + nombre}
  title="Oír una muestra (no gasta)">${["play", "stop"].map((i) => html`<svg class="i" aria-hidden="true"><use href=${"#i-" + i} /></svg>`)}</button>` : "");

/** Los datos de una ruta GET del servidor dentro de un componente. Con `oir` (p. ej. ["videos"]) se vuelven a pedir cada
 *  vez que llegan novedades de eso; sin él, solo al montar. Devuelve { cargando, datos, error, recarga }. */
export function useDatos(ctx, ruta, { oir = [] } = {}) {
  const [d, ponD] = useState({ cargando: true, datos: null, error: "" });
  const [vuelta, ponVuelta] = useState(0);
  useEffect(() => {
    let vivo = true;
    ctx.api(ruta).then((datos) => vivo && ponD({ cargando: false, datos, error: "" }),
      (e) => vivo && ponD((a) => ({ ...a, cargando: false, error: e.message })));
    const deja = oir.length ? ctx.alCambiar((que) => oir.includes(que) && ponVuelta((n) => n + 1)) : () => {};
    return () => { vivo = false; deja(); };
  }, [ruta, vuelta]);
  return { ...d, recarga: () => ponVuelta((n) => n + 1) };
}

/** Para buscar: «arbol» encuentra «árbol». */
export const llano = (s) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

/** Lo que se abre encima de todo. Se pinta en el <body>: dentro de la vista quedaría por debajo de la barra de arriba. */
export function Capa({ cierra, children }) {
  const el = useMemo(() => { const c = document.createElement("div"); c.className = "bienvenida es-velo"; return c; }, []), sal = useRef(cierra);
  sal.current = cierra;
  useEffect(() => {
    const vuelve = document.activeElement, antes = document.body.style.overflow;
    // antes que nadie: si está abierta la pregunta de eliminar, Escape es para ella
    const tecla = (e) => { if (e.key === "Escape" && !document.querySelector(".pregunta")) sal.current(); };
    document.body.append(el); document.body.style.overflow = "hidden"; document.addEventListener("keydown", tecla, true);
    el.onclick = (e) => e.target === el && sal.current();
    return () => { render(null, el); el.remove(); document.body.style.overflow = antes; document.removeEventListener("keydown", tecla, true); vuelve?.focus?.(); };
  }, []);
  useEffect(() => { const nueva = !el.firstChild; render(children, el); if (nueva) el.querySelector(".es-cierra")?.focus(); });
  return null;
}
