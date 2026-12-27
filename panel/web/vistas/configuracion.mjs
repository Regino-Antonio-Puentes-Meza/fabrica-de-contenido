// Configuración: los perfiles de canal. Lo que se puede tocar y su ayuda vienen del servidor (GET /api/config/esquema, que
// sale de panel/esquema.py): esta pantalla no conoce los campos, los pinta. Un campo nuevo en el esquema sale aquí solo;
// solo los que necesitan un control propio (la forma del vídeo, las plataformas, la voz, los turnos) tienen el suyo.
//
// Los cambios no se guardan solos: se guardan con «Guardar» y el servidor los comprueba enteros (si algo no vale, dice qué
// y dónde, y no guarda nada). Lo que está a medio cambiar se queda en este módulo mientras la página siga abierta: se puede
// ir a otra pestaña y volver sin perderlo.
import { html, vista, useState, useEffect, useRef } from "./base.mjs";

const LOGOS = { youtube: "youtubeshorts.svg", tiktok: "tiktok.svg", instagram: "instagram.svg", facebook: "facebook.svg" };
const borradores = new Map();            // id del perfil → lo que se está cambiando y aún no se ha guardado
let ultimo = "principal";

const toma = (d, ruta) => ruta.split(".").reduce((x, k) => (x && typeof x === "object" ? x[k] : undefined), d);
function pon(d, ruta, v) {
  const copia = structuredClone(d), partes = ruta.split(".");
  let x = copia;
  for (const k of partes.slice(0, -1)) { if (typeof x[k] !== "object" || x[k] === null) x[k] = {}; x = x[k]; }
  x[partes.at(-1)] = v;
  return copia;
}
const igual = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const visible = (campo, p) => !campo.si || Object.entries(campo.si).every(([r, v]) => {
  const actual = toma(p, r);
  return Array.isArray(actual) ? actual.includes(v) : actual === v;
});
const fecha = (s) => { const [d, h] = s.split(" "); const f = new Date(d + "T" + h); return f.toLocaleDateString("es", { weekday: "long", day: "numeric", month: "long" }) + ", " + h; };

function Configuracion({ ctx }) {
  const [esq, ponEsq] = useState(null);
  const [datos, ponDatos] = useState(null);             // { perfiles, programacion }
  const [error, ponError] = useState("");
  const [sel, ponSel] = useState(ultimo);
  const [seccion, ponSeccion] = useState("canal");
  const [verArchivados, ponVerArchivados] = useState(false);
  const [, refresca] = useState(0);
  const [errores, ponErrores] = useState({});
  const [guardando, ponGuardando] = useState(false);

  useEffect(() => {
    Promise.all([ctx.api("/api/config/esquema"), ctx.api("/api/perfiles")])
      .then(([e, d]) => { ponEsq(e); ponDatos(d); }, (x) => ponError(x.message));
  }, []);
  useEffect(() => {
    const avisa = (e) => { if ([...borradores.values()].some((b) => b.sucio)) { e.preventDefault(); e.returnValue = ""; } };
    addEventListener("beforeunload", avisa);
    return () => removeEventListener("beforeunload", avisa);
  }, []);

  if (error) return html`<section><h1 class="grande">Configuración</h1><p class="muted">No se ha podido cargar: ${error}</p></section>`;
  if (!esq || !datos) return html`<section><h1 class="grande">Configuración</h1><p class="muted">Cargando…</p></section>`;

  const perfiles = datos.perfiles.filter((p) => verArchivados || !p.archivado || p.id === sel);
  const guardado = datos.perfiles.find((p) => p.id === sel) || datos.perfiles[0];
  const b = borradores.get(guardado.id);
  const p = b ? b.perfil : guardado;
  const sucio = b ? !igual(b.perfil, guardado) : false;

  // cada cambio parte del último borrador, no del de este pintado: dos cambios seguidos antes de repintar no se pisan
  const cambia = (ruta, v) => {
    const actual = borradores.get(guardado.id)?.perfil || guardado;
    const nuevo = pon(actual, ruta, typeof v === "function" ? v(toma(actual, ruta)) : v);
    borradores.set(guardado.id, { perfil: nuevo, sucio: !igual(nuevo, guardado) });
    if (errores[ruta]) { const e = { ...errores }; delete e[ruta]; ponErrores(e); }
    refresca((n) => n + 1);
  };
  const elige = (id) => { ultimo = id; ponSel(id); ponErrores({}); };
  // lo que devuelve el servidor al guardar o crear; el Estudio también lo necesita (su selector de perfil)
  const al_servidor = (r) => { ponDatos({ perfiles: r.perfiles, programacion: r.programacion }); ctx.refresca(); return r.perfil; };

  async function guarda() {
    ponGuardando(true);
    try {
      const r = await ctx.api("/api/perfiles/" + guardado.id, { perfil: p });
      al_servidor(r);
      borradores.delete(guardado.id);
      ponErrores({});
      ctx.aviso("Perfil guardado", "done");
    } catch (e) {
      const er = e.datos?.errores || {};
      ponErrores(er);
      const primero = esq.campos.find((c) => er[c.ruta]);
      if (primero) ponSeccion(primero.seccion);
      ctx.aviso(e.message + (primero ? `: ${primero.titulo.toLowerCase()}` : ""), "err");
    } finally { ponGuardando(false); }
  }
  function descarta() { borradores.delete(guardado.id); ponErrores({}); refresca((n) => n + 1); }
  async function accion(que) {
    try {
      const r = await ctx.api(`/api/perfiles/${guardado.id}/accion`, { accion: que });
      const nuevo = al_servidor(r);
      if (que === "duplicar") elige(nuevo.id);
      ctx.aviso({ duplicar: "Perfil duplicado", archivar: "Perfil archivado", restaurar: "Perfil restaurado" }[que], "done");
    } catch (e) { ctx.aviso(e.message, "err"); }
  }
  async function elimina() {
    if (!(await ctx.pregunta(`¿Eliminar «${guardado.nombre}»?`, "Se borra el perfil y su programación. Los vídeos que ya hizo no se tocan. Si solo quieres dejar de usarlo, mejor archívalo.", "Eliminar", true))) return;
    try {
      const r = await ctx.api(`/api/perfiles/${guardado.id}/accion`, { accion: "eliminar" });
      borradores.delete(guardado.id);
      ponDatos({ perfiles: r.perfiles, programacion: r.programacion }); ctx.refresca();
      elige("principal"); ctx.aviso("Perfil eliminado", "done");
    } catch (e) { ctx.aviso(e.message, "err"); }
  }
  async function crea() {
    const base = structuredClone(datos.perfiles.find((x) => x.id === "principal") || guardado);
    for (const k of ["id", "archivado", "creado", "cambiado"]) delete base[k];
    base.nombre = "Perfil nuevo";
    base.programacion = { ...base.programacion, activa: false };
    try { elige(al_servidor(await ctx.api("/api/perfiles", { perfil: base })).id); ponSeccion("canal"); }
    catch (e) { ctx.aviso(e.message, "err"); }
  }

  const campos = esq.campos.filter((c) => c.seccion === seccion && visible(c, p));
  const conError = new Set(esq.campos.filter((c) => errores[c.ruta]).map((c) => c.seccion));
  return html`<section class="conf">
    <div class="conf-cab">
      <div><h1 class="grande">Configuración</h1><p class="muted">Cada perfil es un canal o una cuenta: lo que elijas aquí es lo que llevan sus vídeos nuevos (los ya encargados no cambian).</p></div>
      <a class="btn fant peq" href="#/ayuda/configuracion">Cómo funciona</a>
    </div>
    <div class="conf-rejilla">
      <aside class="conf-perfiles tarjeta pad">
        <div class="titulo-sec"><h2>Perfiles</h2><button class="btn peq" onClick=${crea}>+ Nuevo</button></div>
        ${perfiles.map((x) => html`<button class=${"conf-perfil" + (x.id === guardado.id ? " si" : "") + (x.archivado ? " archivado" : "")} onClick=${() => elige(x.id)}>
          <b>${borradores.get(x.id)?.sucio ? "● " : ""}${x.nombre}</b>
          <span class="conf-chips">
            <span class="chip peq">${esq.catalogos.formatos[x.formato.clave]?.nombre || x.formato.clave}</span>
            <span class="chip peq">${x.plataformas.activas.length ? x.plataformas.activas.length + " plataformas" : "Sin plataformas"}</span>
            ${x.programacion.activa ? html`<span class="chip peq si">Programado</span>` : ""}
            ${x.archivado ? html`<span class="chip peq">Archivado</span>` : ""}
          </span></button>`)}
        ${datos.perfiles.some((x) => x.archivado) ? html`<label class="conf-archivados"><input type="checkbox" checked=${verArchivados} onChange=${(e) => ponVerArchivados(e.target.checked)} /> Ver los archivados</label>` : ""}
      </aside>
      <div class="conf-editor tarjeta pad">
        <div class="titulo-sec">
          <h2>${p.nombre || "Sin nombre"}${guardado.archivado ? html` <span class="chip peq">Archivado</span>` : ""}</h2>
          <div class="conf-acciones">
            <button class="btn peq fant" onClick=${() => accion("duplicar")}>Duplicar</button>
            ${guardado.id !== "principal" ? html`<button class="btn peq fant" onClick=${() => accion(guardado.archivado ? "restaurar" : "archivar")}>${guardado.archivado ? "Restaurar" : "Archivar"}</button>` : ""}
            ${guardado.id !== "principal" ? html`<button class="btn peq fant peligro" onClick=${elimina}>Eliminar</button>` : ""}
          </div>
        </div>
        <nav class="pestanas" role="tablist">${esq.secciones.map((s) => html`<button role="tab" aria-selected=${s.clave === seccion} class=${(s.clave === seccion ? "si" : "") + (conError.has(s.clave) ? " con-error" : "")} onClick=${() => ponSeccion(s.clave)}>${s.titulo}</button>`)}</nav>
        <p class="muted conf-lema">${esq.secciones.find((s) => s.clave === seccion)?.lema}</p>
        ${seccion === "formato" ? html`<${Forma} p=${p} esq=${esq} cambia=${cambia} />` : ""}
        ${seccion === "plataformas" ? html`<${Plataformas} p=${p} esq=${esq} cambia=${cambia} errores=${errores} />` : ""}
        ${campos.filter((c) => !(seccion === "formato" && c.ruta === "formato.clave") && !(seccion === "plataformas")).map((c) => html`<${Campo} c=${c} p=${p} esq=${esq} ctx=${ctx} cambia=${cambia} error=${errores[c.ruta]} />`)}
        ${seccion === "costes" ? html`<${Globales} ctx=${ctx} />` : ""}
        ${seccion === "programacion" ? html`<${Turnos} p=${p} guardado=${guardado} prog=${datos.programacion[guardado.id]} />` : ""}
        <div class=${"conf-barra" + (sucio ? " sucio" : "")}>
          <span class="muted">${sucio ? "Hay cambios sin guardar" : "Todo guardado"}</span>
          <button class="btn fant" disabled=${!sucio || guardando} onClick=${descarta}>Descartar</button>
          <button class="btn prim" disabled=${!sucio || guardando} onClick=${guarda}>${guardando ? "Guardando…" : "Guardar"}</button>
        </div>
      </div>
    </div>
  </section>`;
}

/** Un campo cualquiera del esquema, con su control según su tipo, su ayuda y su error. */
function Campo({ c, p, esq, ctx, cambia, error }) {
  const [ayuda, ponAyuda] = useState(false);
  const v = toma(p, c.ruta);
  const id = "c-" + c.ruta.replace(/\./g, "-");
  const opciones = c.opciones ? Object.entries(esq.catalogos[c.opciones] || {}) : [];
  let ctl;
  if (c.tipo === "texto") ctl = html`<input id=${id} class="entrada" value=${v ?? ""} maxlength=${c.max_largo} onInput=${(e) => cambia(c.ruta, e.target.value)} />`;
  else if (c.tipo === "largo") ctl = html`<textarea id=${id} class="entrada" rows="4" maxlength=${c.max_largo} onInput=${(e) => cambia(c.ruta, e.target.value)}>${v ?? ""}</textarea>`;
  else if (c.tipo === "elige") {
    // un modelo que no entra en el plan de la cuenta conectada (Fable con Pro): se puede guardar (el plan puede cambiar),
    // pero se avisa, y el panel no deja encargar con él mientras tanto
    const plan = c.opciones === "modelos" ? ctx?.estado().ini?.claude?.plan : null;
    const fuera = (k) => !!(plan?.detectado && (esq.catalogos.modelos[k]?.no_en_planes || []).includes(plan.clave));
    ctl = html`<select id=${id} class="entrada" onChange=${(e) => cambia(c.ruta, e.target.value)}>${opciones.map(([k, o]) => html`<option value=${k} selected=${k === v}>${o.nombre}${fuera(k) ? " (no entra en tu plan)" : ""}</option>`)}</select>
      ${fuera(v) ? html`<p class="conf-error">Tu plan ${plan.nombre} de Claude no incluye ${esq.catalogos.modelos[v].nombre}: solo pagando aparte con créditos de uso. Con este modelo, el panel no deja encargar vídeos de este perfil.</p>` : ""}`;
  }
  else if (c.tipo === "voz") {
    const idioma = toma(p, "canal.idioma"), voces = ctx.estado().ini?.voces?.[idioma] || [];
    ctl = html`<select id=${id} class="entrada" onChange=${(e) => cambia(c.ruta, e.target.value)}>
      <option value="" selected=${!v}>La de la casa</option>
      ${voces.map((n) => html`<option value=${n} selected=${n === v}>${n[0].toUpperCase() + n.slice(1)}</option>`)}
      ${v && !voces.includes(v) ? html`<option value=${v} selected>${v} (no es de este acento)</option>` : ""}</select>`;
  } else if (c.tipo === "varios" || c.tipo === "dias") {
    const ops = c.tipo === "dias" ? Object.entries(esq.catalogos.dias) : opciones, lista = v || [];
    ctl = html`<div class="conf-varios" role="group" aria-labelledby=${id}>${ops.map(([k, o]) => html`<label class=${"chip-elige" + (lista.includes(k) ? " si" : "")} title=${o.lema || ""}>
      <input type="checkbox" checked=${lista.includes(k)} onChange=${(e) => { const si = e.target.checked; cambia(c.ruta, (l = []) => (si ? [...l.filter((x) => x !== k), k] : l.filter((x) => x !== k))); }} />${o.nombre}</label>`)}</div>`;
  } else if (c.tipo === "numero") ctl = html`<div class="con-unidad"><input id=${id} class="entrada num" type="number" min=${c.min} max=${c.max} step=${c.unidad === "$" ? 0.25 : c.unidad === "s" ? 0.5 : 1} value=${v}
      onInput=${(e) => e.target.value !== "" && cambia(c.ruta, Number(e.target.value))} />${c.unidad ? html`<span>${c.unidad}</span>` : ""}</div>`;
  else if (c.tipo === "si_no") ctl = html`<label class="interruptor"><input id=${id} type="checkbox" checked=${!!v} onChange=${(e) => cambia(c.ruta, e.target.checked)} /><span></span></label>`;
  else if (c.tipo === "hora") ctl = html`<input id=${id} class="entrada" type="time" value=${v} onInput=${(e) => e.target.value && cambia(c.ruta, e.target.value)} style="width:auto" />`;
  else if (c.tipo === "etiquetas") ctl = html`<${Etiquetas} id=${id} v=${v || []} max=${c.max} cambia=${(x) => cambia(c.ruta, x)} />`;
  else ctl = html`<span class="muted">(${c.tipo})</span>`;
  const ancho = ["largo", "varios", "dias", "etiquetas", "texto"].includes(c.tipo);
  return html`<div class=${"conf-campo" + (ancho ? " ancho" : "") + (error ? " mal" : "")} data-ruta=${c.ruta}>
    <div class="txt"><label for=${id} id=${c.tipo === "varios" || c.tipo === "dias" ? id : undefined}><b>${c.titulo}</b></label>
      <button class="conf-ayuda" aria-expanded=${ayuda} aria-label=${"Qué es: " + c.titulo} onClick=${() => ponAyuda(!ayuda)}>?</button>
      ${ayuda ? html`<p class="muted">${c.ayuda} <a href=${"#/ayuda/configuracion/campo-" + c.ruta.toLowerCase().replace(/[^a-z0-9]+/g, "-")}>Más en la ayuda</a></p>` : ""}</div>
    <div class="ctl">${ctl}${error ? html`<p class="conf-error" role="alert">${error}</p>` : ""}</div>
  </div>`;
}

/** Una lista de palabras (hashtags): se escriben y se añaden con Intro o coma. */
function Etiquetas({ id, v, max, cambia }) {
  const [txt, ponTxt] = useState("");
  const anade = () => {
    const nuevas = txt.split(/[\s,]+/).map((x) => x.replace(/^#+/, "").trim()).filter(Boolean);
    if (nuevas.length) cambia([...new Set([...v, ...nuevas])].slice(0, max || 30));
    ponTxt("");
  };
  return html`<div class="conf-etiquetas">${v.map((x) => html`<span class="chip">#${x}<button aria-label=${"Quitar " + x} onClick=${() => cambia(v.filter((y) => y !== x))}>×</button></span>`)}
    <input id=${id} class="entrada" value=${txt} placeholder=${v.length >= (max || 30) ? "No caben más" : "Escribe y pulsa Intro"} disabled=${v.length >= (max || 30)}
      onInput=${(e) => ponTxt(e.target.value)} onKeyDown=${(e) => { if (e.key === "Enter" || e.key === ",") { e.preventDefault(); anade(); } }} onBlur=${anade} /></div>`;
}

/** La forma del vídeo: una tarjeta por formato, con su proporción dibujada. */
function Forma({ p, esq, cambia }) {
  const f = p.formato, con = p.plataformas.activas.length > 0;
  return html`<div class="conf-formas" role="radiogroup" aria-label="Formato">${Object.entries(esq.catalogos.formatos).map(([k, o]) => {
    const w = o.ancho || f.ancho || 1920, h = o.alto || f.alto || 1080, r = w / h, bloqueado = con && k !== "vertical";
    return html`<button role="radio" aria-checked=${f.clave === k} class=${"conf-forma" + (f.clave === k ? " si" : "") + (bloqueado ? " bloqueado" : "")}
        title=${bloqueado ? "Con plataformas marcadas solo vale vertical: quítalas para elegir otro" : o.lema} onClick=${() => cambia("formato.clave", k)}>
      <span class="caja"><span style=${`aspect-ratio:${r};${r >= 1 ? "width:100%" : "height:100%"}`}></span></span>
      <b>${o.nombre}</b><small>${o.ancho ? `${o.ancho}×${o.alto}` : "a mano"} · ${o.lema}</small></button>`;
  })}</div>
  ${con && f.clave !== "vertical" ? html`<p class="conf-error">Con plataformas marcadas el formato tiene que ser vertical. Quita las plataformas (pestaña Plataformas) o elige vertical.</p>` : ""}`;
}

/** Las plataformas: cuáles, y lo fijo de cada una (sus hashtags y su firma). */
function Plataformas({ p, esq, cambia, errores }) {
  const activas = p.plataformas.activas;
  return html`<div class="conf-plataformas">${Object.entries(esq.catalogos.plataformas).map(([k, o]) => {
    const si = activas.includes(k), sus = esq.campos.filter((c) => c.ruta.startsWith(`plataformas.opciones.${k}.`));
    return html`<div class=${"conf-plat" + (si ? " si" : "")}>
      <label class="conf-plat-cab"><input type="checkbox" checked=${si} onChange=${(e) => { const si = e.target.checked; cambia("plataformas.activas", (l = []) => (si ? [...l.filter((x) => x !== k), k] : l.filter((x) => x !== k))); }} />
        ${LOGOS[k] ? html`<img src=${"/marcas/" + LOGOS[k]} alt="" width="22" height="22" />` : ""}<b>${o.nombre}</b>
        ${o.principal ? html`<span class="chip peq si">Principal</span>` : ""}
        <span class="chip peq">${{ api: "Publicación automática (pronto)", borrador: "Se sube como borrador", manual: "Copiar y pegar" }[o.publicar]}</span></label>
      <p class="muted">${o.lema}</p>
      ${si ? sus.map((c) => html`<${Campo} c=${c} p=${p} esq=${esq} cambia=${cambia} error=${errores[c.ruta]} ctx=${null} />`) : ""}
    </div>`;
  })}
  ${!activas.length ? html`<p class="muted">Sin plataformas, el vídeo es de formato libre: el tamaño y la duración que quieras (pestaña Formato), sin textos para publicar.</p>` : ""}</div>`;
}

/** Lo que vale para todos los perfiles (el tope del cupo de Claude): se guarda al momento, como en Ajustes. */
function Globales({ ctx }) {
  const a = ctx.estado().ini?.ajustes?.produccion || {};
  const [tope, ponTope] = useState(a.tope_cupo ?? 92);
  const t = useRef(0);
  const mueve = (v) => {
    ponTope(v); clearTimeout(t.current);
    t.current = setTimeout(() => ctx.api("/api/ajustes", { cambios: { produccion: { tope_cupo: v } } })
      .then((r) => { const ini = ctx.estado().ini; if (ini) ini.ajustes = r.ajustes; }, (e) => ctx.aviso(e.message, "err")), 300);
  };
  return html`<div class="conf-global"><div class="conf-campo ancho"><div class="txt"><b>Tope del cupo de Claude</b><span class="chip peq">Para todos los perfiles</span>
      <p class="muted">Ningún vídeo empieza (y el que va, espera) si el cupo de su modelo pasa de aquí. Así te queda Claude para lo tuyo.</p></div>
    <div class="ctl"><input type="range" min="40" max="100" step="1" value=${tope} onInput=${(e) => mueve(Number(e.target.value))} aria-label="Tope del cupo de Claude" /> <b class="num">${tope} %</b></div></div></div>`;
}

/** Los turnos de la programación: los próximos y lo que se encargó en los últimos. */
function Turnos({ p, guardado, prog }) {
  if (!p.programacion.activa) return html`<p class="muted">Apagada: este perfil solo hace los vídeos que encargues tú.</p>`;
  const cambiado = !igual(p.programacion, guardado.programacion);
  const hechos = Object.entries(prog?.hechos || {}).reverse();
  return html`<div class="conf-turnos">
    <h3>Próximos turnos ${cambiado ? html`<small class="muted">(al guardar se recalculan)</small>` : ""}</h3>
    ${(prog?.proximos || []).length && guardado.programacion.activa ? html`<ul>${prog.proximos.map((x) => html`<li>${fecha(x)}</li>`)}</ul>` : html`<p class="muted">Guarda para verlos.</p>`}
    ${hechos.length ? html`<h3>Los últimos</h3><ul>${hechos.map(([k, h]) => html`<li>${fecha(k)} · ${h.videos.length ? h.videos.map((n) => html`<a href=${"#/v/" + n}>${n}</a> `) : html`<span class="muted">nada${h.error ? ": " + h.error : ""}</span>`}</li>`)}</ul>` : ""}
  </div>`;
}

export const { monta, desmonta } = vista(Configuracion);
