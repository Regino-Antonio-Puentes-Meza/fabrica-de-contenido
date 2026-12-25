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
// devuelve la función que deja de oír).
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
