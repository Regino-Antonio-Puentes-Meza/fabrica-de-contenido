// Aprendizaje (plan de trabajo, F3): lo que la fábrica aprende de cada vídeo para que el siguiente cueste menos y tarde
// menos. Las lecciones (aprobar, retirar, volver a proponer), si de verdad ahorra (los primeros vídeos medidos contra los
// últimos), la biblioteca de piezas que pasaron la crítica, lo que los vídeos piden al motor, y los vídeos terminados que
// aún no ha mirado el analista. Todo sale de /api/aprendizaje (herramientas/aprendizaje.py).
import { html, vista, useState, useEffect, useDatos } from "./base.mjs";

const ESTADO = {
  propuesta: ["Propuestas", "Las ha sacado el analista de un vídeo y esperan a confirmarse"],
  activa: ["Activas", "Las recibe el director de cada vídeo nuevo al que le valen"],
  retirada: ["Retiradas", "Las retiraste tú, o sus vídeos salieron peor en la crítica"],
  caducada: ["Caducadas", "Nadie las confirmó en 10 vídeos"],
};
const CUANDO = { puerta: (v) => `puerta ${v}`, estilo: (v) => v.toUpperCase(), nicho: (v) => v, idioma: (v) => v,
  modo_voces: (v) => ({ narrador: "narrador", dialogo: "diálogo", dialogo_narrador: "diálogo con narrador" }[v] || v), contenido: (v) => v };
const min = (x) => (x == null ? "—" : x >= 60 ? `${Math.floor(x / 60)} h ${Math.round(x % 60)} min` : `${Math.round(x)} min`);
const usd = (x) => (x == null ? "—" : `${Number(x).toFixed(2).replace(".", ",")} $`);

function Leccion({ x, manual, decide }) {
  const cuando = Object.entries(x.cuando || {}).map(([k, v]) => (CUANDO[k] || String)(v));
  return html`<li class=${"ap-leccion " + x.estado}>
    <p>${x.texto}</p>
    <div class="ap-meta">
      ${cuando.map((c) => html`<span class="chip peq">${c}</span>`)}
      <span class="faint">en ${x.veces} ${x.veces === 1 ? "vídeo" : "vídeos"}${x.motivo ? ` · ${x.motivo}` : ""}</span>
    </div>
    ${x.evidencia ? html`<small class="muted">${x.evidencia}</small>` : ""}
    <div class="ap-acciones">
      ${x.estado === "propuesta" ? html`<button class="btn peq prim" onClick=${() => decide(x.id, "aprobar")}>Activar</button>` : ""}
      ${["propuesta", "activa"].includes(x.estado) ? html`<button class="btn peq fant" onClick=${() => decide(x.id, "retirar")}>Retirar</button>` : ""}
      ${["retirada", "caducada"].includes(x.estado) ? html`<button class="btn peq fant" onClick=${() => decide(x.id, "proponer")}>Volver a proponer</button>` : ""}
      ${x.estado === "propuesta" && !manual && x.veces < 2 ? html`<span class="faint">Se activa sola si otro vídeo la confirma</span>` : ""}
    </div></li>`;
}

// Los minutos de cada vídeo, del más antiguo al último: una sola serie (sin leyenda), con el valor al pasar por encima
function Grafica({ filas }) {
  const xs = filas.slice(-20), alto = 120, ancho = Math.max(1, xs.length) * 26;
  const tope = Math.max(1, ...xs.map((f) => f.minutos || 0));
  if (xs.length < 2) return html`<p class="muted">Con dos vídeos analizados o más, aquí se ve si cada uno tarda menos que el anterior.</p>`;
  return html`<figure class="ap-grafica">
    <svg viewBox=${`0 0 ${ancho} ${alto + 18}`} role="img" aria-label=${`Minutos de agente de los últimos ${xs.length} vídeos`}>
      <line x1="0" x2=${ancho} y1=${alto} y2=${alto} class="eje" />
      ${xs.map((f, i) => {
        const h = Math.max(2, ((f.minutos || 0) / tope) * (alto - 8));
        return html`<g class="barra"><title>${`${f.video}: ${min(f.minutos)} · ${usd(f.api_usd)} de API · ${f.fecha}`}</title>
          <rect x=${i * 26 + 5} y=${alto - h} width="16" height=${h} rx="4" />
          <rect x=${i * 26} y="0" width="26" height=${alto} class="toque" /></g>`;
      })}
      <text x="0" y=${alto + 14} class="eti">${xs[0].fecha?.slice(0, 10)}</text>
      <text x=${ancho} y=${alto + 14} class="eti" text-anchor="end">${xs[xs.length - 1].fecha?.slice(0, 10)}</text>
    </svg>
    <figcaption class="faint">Minutos de agente por vídeo (el más alto, ${min(tope)}). Pasa por encima de una barra para ver el vídeo.</figcaption>
  </figure>`;
}

function Tendencia({ t, modelos }) {
  const filas = Object.entries(t || {});
  if (!filas.length) return html`<p class="muted">Todavía no hay vídeos medidos.</p>`;
  return html`<div class="ap-tendencia">${filas.map(([m, x]) => html`<div class="ap-tend">
    <b>${modelos[m] || m}</b><span class="faint">${x.videos} ${x.videos === 1 ? "vídeo" : "vídeos"}</span>
    ${x.minutos ? html`<div class="ap-cifras">
      ${[["Tiempo", x.minutos, min], ["Coste de API", x.api_usd, usd]].map(([q, c, f]) => html`<div>
        <small class="faint">${q}</small><span>${f(c.base)} → <b>${f(c.ahora)}</b></span>
        ${c.cambio != null ? html`<em class=${c.cambio <= 0 ? "baja" : "sube"}>${c.cambio <= 0 ? "▼" : "▲"} ${Math.abs(c.cambio)} %</em>` : ""}</div>`)}
      </div><small class="faint">Mediana de los 5 primeros vídeos medidos contra la de los 5 últimos.</small>`
      : html`<small class="faint">Faltan ${6 - x.videos} para comparar (la línea base son los 5 primeros).</small>`}</div>`)}</div>`;
}

function Aprendizaje({ ctx }) {
  const { cargando, datos, error, recarga } = useDatos(ctx, "/api/aprendizaje", { oir: ["videos"] });
  // lo último que dijo el servidor: lo que devuelve una acción (activar, retirar) hasta que llega una recarga nueva
  const [propio, ponD] = useState(null);
  useEffect(() => { if (datos) ponD(null); }, [datos]);
  const d = propio || datos;
  useEffect(() => {                                    // mientras el analista trabaja, se mira cada 5 s
    if (!d?.analizando) return;
    const t = setTimeout(recarga, 5000);
    return () => clearTimeout(t);
  }, [d]);
  if (cargando && !d) return html`<section><p class="nota">Cargando…</p></section>`;
  if (error && !d) return html`<section><p class="nota">${error}</p></section>`;
  const decide = async (leccion, accion) => {
    try { ponD(await ctx.api("/api/aprendizaje", { leccion, accion })); ctx.aviso({ aprobar: "Lección activada", retirar: "Lección retirada", proponer: "Vuelve a estar propuesta" }[accion], "done"); }
    catch (e) { ctx.aviso(e.message, "err"); }
  };
  const analiza = async (n) => {
    try { await ctx.api("/api/aprendizaje", { analizar: n }); ctx.aviso("El analista está mirando el vídeo", "run"); recarga(); }
    catch (e) { ctx.aviso(e.message, "err"); }
  };
  const por = (e) => d.lecciones.filter((x) => x.estado === e);
  const faltan = Math.max(0, d.manual_hasta - d.analizados);
  return html`<section class="ap">
    <div class="conf-cab">
      <div><h1 class="grande">Aprendizaje</h1>
        <p class="muted">Al acabar cada vídeo, un analista (Sonnet 5.6, razonamiento bajo) lee su informe, sus medidas y sus críticas, y propone lecciones y piezas para reutilizar. El vídeo siguiente las recibe. Nada de esto pasa por encima de las reglas de la casa.</p></div>
    </div>
    <div class="ap-rejilla">
      <div class="tarjeta pad">
        <div class="titulo-sec"><h2>¿Ahorra?</h2><span class="chip peq">${d.analizados} ${d.analizados === 1 ? "vídeo analizado" : "vídeos analizados"}</span></div>
        <${Tendencia} t=${d.tendencia} modelos=${d.modelos} />
        <${Grafica} filas=${d.metricas} />
      </div>
      <div class="tarjeta pad">
        <div class="titulo-sec"><h2>Cómo se activan</h2></div>
        <p class="muted">${d.manual
          ? `Durante los ${d.manual_hasta} primeros vídeos analizados, las lecciones solo se activan si tú las activas: así ves qué saca el analista antes de dejarle hacerlo solo. Faltan ${faltan}.`
          : `Una lección se activa sola cuando la confirman ${d.confirma} vídeos. Se retira sola si sus vídeos salen peor en la crítica, y caduca si en 10 vídeos nadie la confirma. Puedes retirar cualquiera.`}</p>
        ${d.sin_analizar.length ? html`<div class="ap-sin"><div class="mm-cab">Vídeos terminados sin analizar<span>uno a la vez; gasta un poco de cupo</span></div>
          <ul>${d.sin_analizar.slice(0, 8).map((n) => html`<li><a href=${"#/v/" + n}>${n}</a>
            ${d.analizando === n ? html`<span class="faint">Analizando…</span>` : html`<button class="btn peq fant" disabled=${!!d.analizando} onClick=${() => analiza(n)}>Analizar</button>`}</li>`)}</ul>
          ${d.sin_analizar.length > 8 ? html`<small class="faint">y ${d.sin_analizar.length - 8} más</small>` : ""}</div>` : ""}
        ${d.ultimo ? html`<p class=${"faint ap-ultimo" + (d.ultimo.ok ? "" : " mal")}>Último análisis (${d.ultimo.video}): ${d.ultimo.dice || (d.ultimo.ok ? "hecho" : "falló")}</p>` : ""}
      </div>
    </div>
    <div class="tarjeta pad">
      <div class="titulo-sec"><h2>Lecciones</h2></div>
      ${d.lecciones.length ? Object.entries(ESTADO).map(([e, [t, lema]]) => por(e).length ? html`<div class="ap-grupo">
          <div class="mm-cab">${t} · ${por(e).length}<span>${lema}</span></div>
          <ul class="ap-lista">${por(e).map((x) => html`<${Leccion} x=${x} manual=${d.manual} decide=${decide} />`)}</ul></div>` : "")
        : html`<p class="muted">Aún no hay lecciones. Salen del primer vídeo que termine (o analiza uno de los que ya tienes).</p>`}
    </div>
    <div class="ap-rejilla">
      <div class="tarjeta pad">
        <div class="titulo-sec"><h2>Biblioteca</h2><span class="chip peq">${d.biblioteca.length}</span></div>
        ${d.biblioteca.length ? html`<div class="ap-piezas">${d.biblioteca.map((p) => html`<div class="ap-pieza">
            ${p.foto ? html`<img src=${"/api/aprendizaje/foto/" + p.id} alt=${"El plató " + p.nombre} loading="lazy" />` : html`<div class="ap-sinfoto">${p.tipo}</div>`}
            <b>${p.nombre}</b><small class="faint">${p.tipo} · de ${p.video}${p.nicho ? ` · ${p.nicho}` : ""}</small>
            ${p.por_que ? html`<small class="muted">${p.por_que}</small>` : ""}</div>`)}</div>`
          : html`<p class="muted">Los platós, actos y repartos que pasen la crítica se guardan aquí, y el director los copia en vez de construirlos de cero.</p>`}
      </div>
      <div class="tarjeta pad">
        <div class="titulo-sec"><h2>Lo que piden al motor</h2></div>
        ${d.motor.length ? html`<ol class="ap-motor">${d.motor.map((x) => html`<li><span>${x.pide}</span><b class="chip peq">${x.veces}</b></li>`)}</ol>`
          : html`<p class="muted">Lo que los vídeos necesitan del motor y no sabe hacer: la lista de mejoras para quien lo cambia.</p>`}
      </div>
    </div>
  </section>`;
}

export const { monta, desmonta } = vista(Aprendizaje);
