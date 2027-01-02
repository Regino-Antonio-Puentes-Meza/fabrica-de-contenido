// La pantalla «Escenarios»: los platós guardados del estilo 3D (herramientas/escenarios_guardados.py), con su foto. Se filtran por etiqueta y por estilo visual, se ven
// de cerca con otra luz antes de usarlos en un vídeo nuevo, se guardan los de los vídeos ya hechos y se eliminan los que no valen, siempre preguntando.
import { html, vista, render, useState, useEffect, useMemo, useRef, useDatos } from "./base.mjs";

const fecha = (s) => (s ? new Date(s).toLocaleDateString("es-ES", { day: "numeric", month: "short", year: "numeric" }) : "");
const usos = (x) => (x.veces ? `${x.veces === 1 ? "1 vídeo" : `${x.veces} vídeos`} · el último, ${fecha(x.ultimo)}` : "Sin usar todavía");
const llano = (s) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();      // buscar «arbol» encuentra «árbol»
const ruta = (x, v) => (x.fotos[v] ? `/api/escenarios/foto/${x.id}/${v}?v=${x.fotos[v]}` : x.provisional ? `/api/escenarios/foto/${x.id}/banco?v=${x.provisional}` : "");

const Foto = ({ x, v = "general", alt = "" }) => (ruta(x, v) ? html`<img src=${ruta(x, v)} alt=${alt} loading="lazy" />` : html`<span class="es-hueco">Sin foto todavía</span>`);
const Visual = ({ x }) => html`<span class=${"chip peq es-visual " + x.visual} title=${x.visual === "nuevo" ? "Con el material de los personajes nuevos" : "Con el decorado de antes: falta pasarlo al nuevo"}>${x.visual === "nuevo" ? "Estilo nuevo" : "Estilo antiguo"}</span>`;

/** Las etiquetas, para marcar y desmarcar. */
function Etiquetas({ todas, l, pon }) {
  return html`<div class="es-etiquetas" role="group" aria-label="Etiquetas">${Object.entries(todas).map(([k, n]) => html`<button type="button" key=${k} class=${"chip" + (l.includes(k) ? " si" : "")} aria-pressed=${l.includes(k)}
    onClick=${() => pon(l.includes(k) ? l.filter((y) => y !== k) : [...l, k])}>${n}</button>`)}</div>`;
}

/** Lo que se abre encima de todo. Se pinta en el <body>: dentro de la vista quedaría por debajo de la barra de arriba. */
function Capa({ cierra, children }) {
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

/** Un escenario de cerca: sus fotos con cada luz, lo que se sabe de él y lo que se puede hacer. */
function Previa({ ctx, x, d, haz, ocupado, cierra }) {
  const vistas = Object.keys(d.vistas).filter((v) => x.fotos[v]);
  const [v, ponV] = useState("general"), [ed, ponEd] = useState(null);
  const elimina = async () => {
    const txt = `«${x.nombre}». ` + (x.de_serie ? "Viene con la fábrica: deja de salir en la galería y se puede recuperar." : "Se borra para siempre, con sus fotos.")
      + (x.veces ? ` Los vídeos que lo usan (${x.veces}) llevan su copia: no cambian.` : "");
    if (await ctx.pregunta("¿Eliminar esta escena guardada?", txt, "Eliminar", true, ruta(x, "general")) && await haz({ accion: "elimina", id: x.id })) { ctx.aviso(`«${x.nombre}» eliminado`, "done"); cierra(); }
  };
  const migra = async (k) => {
    if (await ctx.pregunta(`¿Pasarlo a «${d.decorados[k]}»?`, "Las piezas siguen siendo las mismas y en el mismo sitio; cambia de qué están hechas. Se le rehacen las fotos. Los vídeos ya creados no cambian.", "Pasarlo")) await haz({ accion: "migra", id: x.id, decorado: k });
  };
  const guarda = async (e) => { e.preventDefault(); if (await haz({ accion: "edita", id: x.id, ...ed })) ponEd(null); };
  return html`<${Capa} cierra=${cierra}><div class="tarjeta es-previa" role="dialog" aria-modal="true" aria-label=${x.nombre}>
    <button type="button" class="es-cierra" aria-label="Cerrar" onClick=${cierra}>✕</button>
    <div class="es-lado"><div class="es-grande"><${Foto} x=${x} v=${v} alt=${`${x.nombre}, ${d.vistas[v].toLowerCase()}`} /></div>
    ${vistas.length > 1 ? html`<div class="es-vistas" role="group" aria-label="Otra vista">${vistas.map((k) => html`<button type="button" key=${k} aria-pressed=${k === v} class=${k === v ? "si" : ""} onClick=${() => ponV(k)}><${Foto} x=${x} v=${k} /><span>${d.vistas[k]}</span></button>`)}</div>` : ""}</div>
    <div class="es-cuerpo">
      ${ed ? html`<form class="es-form" onSubmit=${guarda}>
          <label class="pj-campo"><span>Nombre</span><input class="entrada" value=${ed.nombre} maxlength="60" autocomplete="off" onInput=${(e) => ponEd({ ...ed, nombre: e.target.value })} /></label>
          <${Etiquetas} todas=${d.categorias} l=${ed.categorias} pon=${(categorias) => ponEd({ ...ed, categorias })} />
          <label class="pj-campo"><span>Nota <em>la lee el director</em></span><textarea class="entrada" rows="2" maxlength="300" onInput=${(e) => ponEd({ ...ed, nota: e.target.value })}>${ed.nota}</textarea></label>
          <div class="pj-fila fin"><button type="button" class="btn peq fant" onClick=${() => ponEd(null)}>Cancelar</button><button type="submit" class="btn peq prim" disabled=${ocupado || !ed.nombre.trim()}>Guardar</button></div></form>`
        : html`<div class="titulo-sec"><h2>${x.nombre}</h2><${Visual} x=${x} /></div>
          ${x.nota ? html`<p>${x.nota}</p>` : ""}
          ${x.rechazado ? html`<p class="es-malo"><b>${x.rechazado.por === "revisor" ? `El revisor lo rechazó en «${x.rechazado.video}»` : "Rechazado"}.</b> ${x.rechazado.motivo.replace(/[.\s]*$/, ".")} No se puede usar en ningún vídeo.</p>` : ""}
          <dl class="mp-fijo"><dt>Uso</dt><dd>${usos(x)}</dd><dt>Material</dt><dd>${x.decorado_nombre}</dd><dt>Etiquetas</dt><dd>${x.categorias.map((c) => d.categorias[c]).join(", ")}</dd>
            ${x.piezas_dichas.length ? html`<dt>Piezas</dt><dd>${x.piezas_dichas.slice(0, 8).join(", ")}</dd>` : ""}<dt>De dónde sale</dt><dd>${x.de_serie ? "Viene con la fábrica" : `Del vídeo ${x.origen.video}, el ${fecha(x.creado)}`}</dd></dl>
          <div class="es-acciones">
            ${x.rechazado ? html`<button type="button" class="btn peq" disabled=${ocupado} onClick=${() => haz({ accion: "recupera", id: x.id })}>Recuperarlo: sí vale</button>`
              : html`<button type="button" class="btn prim" onClick=${() => ctx.usaEscenario(x)}>Usar en un vídeo nuevo</button>`}
            ${x.de_serie || x.rechazado ? "" : html`<button type="button" class="btn peq" disabled=${ocupado} onClick=${() => ponEd({ nombre: x.nombre, categorias: x.categorias, nota: x.nota || "" })}>Cambiar nombre y etiquetas</button>
              ${Object.keys(d.decorados).filter((k) => k !== "clasico" && k !== x.decorado).map((k) => html`<button type="button" key=${k} class="btn peq" disabled=${ocupado} onClick=${() => migra(k)}>Pasar a ${d.decorados[k].toLowerCase()}</button>`)}`}
            <button type="button" class="btn peq peligro" disabled=${ocupado} onClick=${elimina}>Eliminar</button></div>`}
    </div></div><//>`;
}

/** Un plató de un vídeo que se puede guardar. */
function Candidato({ c, d, haz, ocupado }) {
  const [n, ponN] = useState(null);
  const guarda = async (e) => { e.preventDefault(); if (await haz({ accion: "guarda", video: c.video, plato: c.plato, ...n })) ponN(null); };
  return html`<li class="es-candidato">${c.foto ? html`<img src=${`/api/escenarios/candidato/${c.video}/${c.plato}`} alt="" loading="lazy" />` : html`<span class="es-hueco">Sin foto</span>`}
    <div><b>${c.plato.replace(/[_-]/g, " ")}</b><small class="muted">${c.titulo}${c.terminado ? "" : " · vídeo sin terminar"}</small>
      ${n ? html`<form class="es-form" onSubmit=${guarda}><input class="entrada" value=${n.nombre} maxlength="60" placeholder="Nombre: La cocina de la abuela" aria-label="Nombre del escenario" autocomplete="off" onInput=${(e) => ponN({ ...n, nombre: e.target.value })} />
          <${Etiquetas} todas=${d.categorias} l=${n.categorias} pon=${(categorias) => ponN({ ...n, categorias })} />
          <div class="pj-fila"><button type="submit" class="btn peq prim" disabled=${ocupado || !n.nombre.trim()}>Guardar</button><button type="button" class="btn peq fant" onClick=${() => ponN(null)}>Cancelar</button></div></form>`
        : html`<button type="button" class="btn peq" onClick=${() => ponN({ nombre: "", categorias: [] })}>Guardar este escenario</button>`}</div></li>`;
}

function Escenarios({ ctx }) {
  const { cargando, datos, error, recarga } = useDatos(ctx, "/api/escenarios", { oir: ["videos"] });
  const [hecho, ponHecho] = useState(null), [ocupado, ponOcupado] = useState(false), [abierto, ponAbierto] = useState("");
  const [cat, ponCat] = useState(""), [visual, ponVisual] = useState(""), [busca, ponBusca] = useState("");
  useEffect(() => ponHecho(null), [datos]);
  const d = hecho || datos;
  useEffect(() => { if (!d?.fotos.haciendo) return; const r = setTimeout(recarga, 3000); return () => clearTimeout(r); }, [d]);      // hasta que estén las fotos
  if (error && !d) return html`<section><p class="nota">${error}</p></section>`;
  if (cargando || !d) return html`<section><p class="nota">Cargando…</p></section>`;
  const haz = async (q) => {
    ponOcupado(true);
    try { ponHecho(await ctx.api("/api/escenarios", q)); ctx.refresca(); return true; } catch (e) { ctx.aviso(e.message, "err"); return false; } finally { ponOcupado(false); }
  };
  const buenos = d.escenarios.filter((x) => !x.rechazado), malos = d.escenarios.filter((x) => x.rechazado), viejos = buenos.filter((x) => x.visual === "antiguo").length;
  const q = llano(busca.trim()), salen = buenos.filter((x) => (!cat || x.categorias.includes(cat)) && (!visual || x.visual === visual) && (!q || llano(`${x.nombre} ${x.nota || ""} ${x.piezas_dichas.join(" ")}`).includes(q)));
  const hayCat = Object.entries(d.categorias).filter(([k]) => buenos.some((x) => x.categorias.includes(k)));
  const carta = (x) => html`<button type="button" key=${x.id} class="es-carta" onClick=${() => ponAbierto(x.id)}>
    <span class="es-foto"><${Foto} x=${x} /></span><b>${x.nombre}</b><small class="muted">${x.rechazado ? x.rechazado.motivo : usos(x)}</small>
    <span class="es-pie">${x.categorias.map((c) => html`<span class="chip peq" key=${c}>${d.categorias[c]}</span>`)}<${Visual} x=${x} /></span></button>`;
  const x = d.escenarios.find((y) => y.id === abierto);
  return html`<section class="es">
    <div class="conf-cab"><div><h1 class="grande">Escenarios</h1>
      <p class="muted">Los sitios que has guardado, listos para otro vídeo en 3D. Si no eliges ninguno, cada vídeo monta los suyos según su historia, como siempre.</p></div>
      <a class="btn fant peq" href="#/ayuda/escenarios">Cómo funciona</a></div>
    ${buenos.length ? html`<div class="es-filtros"><input class="entrada" type="search" placeholder="Buscar: plaza, banco, cocina…" aria-label="Buscar un escenario" value=${busca} onInput=${(e) => ponBusca(e.target.value)} />
      <div class="es-etiquetas" role="group" aria-label="Filtrar por etiqueta"><button type="button" class=${"chip" + (cat ? "" : " si")} aria-pressed=${!cat} onClick=${() => ponCat("")}>Todos</button>
        ${hayCat.map(([k, n]) => html`<button type="button" key=${k} class=${"chip" + (cat === k ? " si" : "")} aria-pressed=${cat === k} onClick=${() => ponCat(cat === k ? "" : k)}>${n}</button>`)}
        ${viejos ? html`<button type="button" class=${"chip" + (visual ? " si" : "")} aria-pressed=${!!visual} onClick=${() => ponVisual(visual ? "" : "antiguo")}>Por pasar al estilo nuevo · ${viejos}</button>` : ""}</div></div>` : ""}
    ${salen.length ? html`<div class="es-galeria">${salen.map(carta)}</div>` : html`<p class="nota">${buenos.length ? "Ninguno con ese filtro." : "Todavía no hay ningún escenario guardado."}</p>`}
    ${d.fotos.haciendo ? html`<p class="muted"><span class="giro"></span> Haciendo fotos…</p>` : ""}
    ${!d.fotos.puede && d.escenarios.some((y) => !Object.keys(y.fotos).length) ? html`<p class="nota">No se pueden hacer las fotos que faltan. ${d.fotos.por_que}.</p>` : d.fotos.ultimo ? html`<p class="nota">${d.fotos.ultimo}</p>` : ""}
    ${malos.length ? html`<h2 class="es-h2">Rechazados</h2><p class="muted">No se pueden usar en ningún vídeo. Ábrelos para eliminarlos o recuperarlos.</p><div class="es-galeria">${malos.map(carta)}</div>` : ""}
    ${d.candidatos.length ? html`<h2 class="es-h2">De tus vídeos, sin guardar</h2><ul class="es-candidatos">${d.candidatos.map((c) => html`<${Candidato} key=${c.video + c.plato} c=${c} d=${d} haz=${haz} ocupado=${ocupado} />`)}</ul>` : ""}
    ${d.quitados.length ? html`<p class="muted es-quitados">Quitados, de los que trae la fábrica: ${d.quitados.map((y) => html`<button type="button" key=${y.id} class="btn peq fant" disabled=${ocupado} onClick=${() => haz({ accion: "recupera", id: y.id })}>Recuperar «${y.nombre}»</button>`)}</p>` : ""}
    ${x ? html`<${Previa} key=${x.id} ctx=${ctx} x=${x} d=${d} haz=${haz} ocupado=${ocupado} cierra=${() => ponAbierto("")} />` : ""}
  </section>`;
}

export const { monta, desmonta } = vista(Escenarios);
