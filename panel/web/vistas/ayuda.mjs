// Ayuda: las páginas de panel/ayuda/ (las sirve panel/ayuda.py ya en HTML, con lo citado de la biblia, del motor y del
// esquema de Configuración dentro). La ruta es #/ayuda/<página>/<ancla>: así un «?» de cualquier pantalla puede llevar al
// sitio exacto (#/ayuda/configuracion/campo-canal-nicho).
import { html, vista, useState, useEffect, useRef } from "./base.mjs";

const ruta = () => { const [, , pagina, ancla] = location.hash.replace(/^#\/?/, "#/").split("/"); return { pagina: pagina || "empezar", ancla: ancla || "" }; };

function Ayuda({ ctx }) {
  const [donde, ponDonde] = useState(ruta());
  const [indice, ponIndice] = useState([]);
  const [pag, ponPag] = useState(null);
  const [error, ponError] = useState("");
  const [q, ponQ] = useState("");
  const [res, ponRes] = useState([]);
  const cuerpo = useRef(null), t = useRef(0);

  useEffect(() => {
    ctx.api("/api/ayuda").then((d) => ponIndice(d.paginas), (e) => ponError(e.message));
    const cambia = () => { if (location.hash.startsWith("#/ayuda")) ponDonde(ruta()); };
    addEventListener("hashchange", cambia);
    return () => removeEventListener("hashchange", cambia);
  }, []);
  useEffect(() => {
    if (pag?.id === donde.pagina) return;
    ponPag(null); ponError("");
    ctx.api("/api/ayuda/" + donde.pagina).then(ponPag, (e) => ponError(e.message));
  }, [donde.pagina]);
  useEffect(() => {                                    // al sitio pedido, o arriba
    if (!pag) return;
    const el = donde.ancla && cuerpo.current?.querySelector("#" + CSS.escape(donde.ancla));
    if (el) { el.scrollIntoView({ block: "start" }); el.classList.add("resalta"); setTimeout(() => el.classList.remove("resalta"), 1800); }
    else window.scrollTo({ top: 0 });
  }, [pag, donde.ancla]);
  const busca = (v) => {
    ponQ(v); clearTimeout(t.current);
    if (v.trim().length < 2) { ponRes([]); return; }
    t.current = setTimeout(() => ctx.api("/api/ayuda?q=" + encodeURIComponent(v.trim())).then((d) => ponRes(d.resultados), () => ponRes([])), 250);
  };
  // los enlaces del texto a otras secciones de la misma página (#ancla) van por la ruta de la ayuda
  const clic = (e) => {
    const a = e.target.closest("a"); if (!a) return;
    const h = a.getAttribute("href") || "";
    if (h.startsWith("#") && !h.startsWith("#/")) { e.preventDefault(); location.hash = `#/ayuda/${donde.pagina}/${h.slice(1)}`; }
  };

  return html`<section class="ayuda">
    <aside class="ayuda-indice tarjeta pad">
      <div class="busca">${""}<input class="entrada" type="search" placeholder="Busca en la ayuda" value=${q} onInput=${(e) => busca(e.target.value)} aria-label="Buscar en la ayuda" /></div>
      ${q.trim().length >= 2 ? html`<div class="ayuda-res">${res.length ? res.map((r) => html`<a href=${`#/ayuda/${r.id}/${r.ancla}`} onClick=${() => ponQ("")}>
          <b>${r.seccion}</b><small>${r.titulo}</small><span>${r.trozo}</span></a>`) : html`<p class="muted">Nada con «${q}».</p>`}</div>`
        : html`<nav>${indice.map((p) => html`<a href=${"#/ayuda/" + p.id} class=${p.id === donde.pagina ? "si" : ""}>${p.titulo}</a>
            ${p.id === donde.pagina && pag?.secciones?.length ? html`<div class="ayuda-sec">${pag.secciones.map((s) => html`<a href=${`#/ayuda/${p.id}/${s.id}`}>${s.titulo}</a>`)}</div>` : ""}`)}</nav>`}
    </aside>
    <article class="ayuda-texto tarjeta pad" ref=${cuerpo} onClick=${clic}>
      ${error ? html`<p class="muted">${error}</p>` : !pag ? html`<p class="muted">Cargando…</p>`
        : html`<div dangerouslySetInnerHTML=${{ __html: pag.html }}></div>`}
    </article>
  </section>`;
}

export const { monta, desmonta } = vista(Ayuda);
