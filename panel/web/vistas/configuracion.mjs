// Configuración: los perfiles de canal. Lo que se puede tocar y su ayuda vienen del servidor (GET /api/config/esquema, que
// sale de panel/esquema.py): esta pantalla no conoce los campos, los pinta. Un campo nuevo en el esquema sale aquí solo;
// solo los que necesitan un control propio (la forma del vídeo, las plataformas, la voz, los turnos) tienen el suyo.
//
// Los cambios no se guardan solos: se guardan con «Guardar» y el servidor los comprueba enteros (si algo no vale, dice qué
// y dónde, y no guarda nada). Lo que está a medio cambiar se queda en este módulo mientras la página siga abierta: se puede
// ir a otra pestaña y volver sin perderlo.
import { html, vista, useState, useEffect, useRef, GENERO, nombreVoz, Oir } from "./base.mjs";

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

  const campos = esq.campos.filter((c) => c.seccion === seccion && !c.oculto && visible(c, p));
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
// ------------------------------------------------------------------------------------------------ voces y modelo
// Los mismos controles que el Estudio (mismas clases y el mismo aspecto), pero sin menú que se despliega: aquí hay sitio.
const sinTildes = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

// Un botón como los del Estudio (etiqueta + lo elegido) que abre su menú debajo; se cierra al pulsar fuera o con Escape
function Desplegable({ id, icono, et, valor, ancho, contenido }) {
  const [abierto, ponAbierto] = useState(false);
  const caja = useRef(null);
  useEffect(() => {
    if (!abierto) return;
    const fuera = (e) => { if (caja.current && !caja.current.contains(e.target)) ponAbierto(false); };
    const tecla = (e) => { if (e.key === "Escape") { ponAbierto(false); caja.current?.querySelector("button")?.focus(); } };
    document.addEventListener("pointerdown", fuera); document.addEventListener("keydown", tecla);
    return () => { document.removeEventListener("pointerdown", fuera); document.removeEventListener("keydown", tecla); };
  }, [abierto]);
  return html`<div class="sel-pop conf-desp" ref=${caja}>
    <button type="button" id=${id} class="idioma-btn sel-btn" aria-haspopup="dialog" aria-expanded=${abierto} onClick=${() => ponAbierto(!abierto)}>
      <svg class="i" aria-hidden="true"><use href=${"#i-" + icono} /></svg>
      <span class="nom"><em class="et">${et}</em><b>${valor}</b></span>
      <svg class="i" aria-hidden="true"><use href="#i-abajo" /></svg></button>
    ${abierto ? html`<div class=${"menu-pop" + (ancho ? " ancho" : "")} role="dialog" aria-label=${et}>${contenido(() => ponAbierto(false))}</div>` : ""}</div>`;
}

// Quién habla y con qué voces: un narrador (una), un diálogo (una por personaje) o un diálogo con narrador (la 1.ª, el
// narrador). Los nombres de los personajes son opcionales y van en el orden de sus voces (sin el narrador); detrás, los que
// no llevan ninguna elegida: se les busca al grabar, según quién sea cada uno.
const AYUDA_MODO = { narrador: "Una voz cuenta la historia. Elige una (o ninguna: la de la casa).",
  dialogo: "Los personajes actúan la escena: hablan entre ellos y nadie narra. Las voces que elijas suenan todas; a quien no le elijas, se le busca una de su sexo, su edad y su acento, y los personajes principales llevan la suya.",
  dialogo_narrador: "La 1.ª voz es la del narrador; las demás, de los personajes. A quien no le elijas, se le busca una de su sexo, su edad y su acento, y los personajes principales llevan la suya." };
const MAX_PERSONAJES = 6;
const personajesDe = (sel, modo) => (modo === "dialogo_narrador" ? sel.slice(1) : modo === "dialogo" ? sel : []);
function SelVoces({ id, v, idioma, ctx, cambia, modo = "narrador", nombres = [], cambiaModo, cambiaNombres, esq }) {
  const [filtro, ponFiltro] = useState("todas");
  const [busca, ponBusca] = useState("");
  const [otro, ponOtro] = useState("");
  const ini = ctx.estado().ini || {}, vs = ini.voces?.[idioma] || [], info = ini.voces_info?.[idioma] || {};
  const sel = String(v || "").split(",").filter(Boolean);
  const n = (g) => vs.filter((x) => info[x]?.g === g).length;
  const f = filtro !== "todas" && !n(filtro) ? "todas" : filtro;
  const q = sinTildes(busca);
  const lista = vs.filter((x) => (f === "todas" || info[x]?.g === f) && (!q || sinTildes(nombreVoz(x)).includes(q)));
  // los nombres siguen a su voz al reordenar o quitar: se guardan como lista en el orden de las voces de los personajes
  const porVoz = {};
  personajesDe(sel, modo).forEach((x, i) => { if (nombres[i]) porVoz[x] = nombres[i]; });
  const sinVoz = modo === "narrador" ? [] : nombres.slice(personajesDe(sel, modo).length).filter(Boolean);
  const ponNombres = (l, m = modo, sin = sinVoz) => cambiaNombres?.([...personajesDe(l, m).map((x) => porVoz[x] || ""), ...sin]);
  const pone = (l, m = modo) => { cambia(l.join(",")); ponNombres(l, m, m === "narrador" ? [] : sinVoz); };
  const conmuta = (x) => (modo === "narrador" ? pone(sel[0] === x ? [] : [x]) : pone(sel.includes(x) ? sel.filter((y) => y !== x) : [...sel, x]));
  const sube = (i) => { const l = [...sel]; [l[i - 1], l[i]] = [l[i], l[i - 1]]; pone(l); };
  const ponModo = (m) => { cambiaModo?.(m); pone(m === "narrador" ? sel.slice(0, 1) : sel, m); };
  const ponNombre = (x, t) => { porVoz[x] = t; ponNombres(sel); };
  const anade = () => {
    const n = otro.replace(/[,[\]=]/g, " ").replace(/\s+/g, " ").trim();
    if (n && !nombres.some((y) => sinTildes(y) === sinTildes(n))) ponNombres(sel, modo, [...sinVoz, n]);
    ponOtro("");
  };
  const fuera = sel.filter((x) => !vs.includes(x));                    // elegidas de otro acento: se ven, y se pueden quitar
  const modos = esq?.catalogos?.modos_voces || {};
  return html`<div class="conf-voces" id=${id} role="group" aria-label="Voces">
    ${cambiaModo ? html`<div class="mv-modo"><div class="segm acento" role="radiogroup" aria-label="Quién habla">${Object.entries(modos).map(([k, x]) => html`
      <button type="button" role="radio" aria-checked=${modo === k} class=${modo === k ? "si" : ""} title=${x.lema} onClick=${() => ponModo(k)}>${x.nombre}</button>`)}</div>
      <small class="faint">${AYUDA_MODO[modo]}</small></div>` : ""}
    <div class="mv-filtros">
      <div class="segm acento" role="radiogroup" aria-label="Género">${[["todas", "Todas", vs.length], ["F", "Femeninas", n("F")], ["M", "Masculinas", n("M")]].map(([k, nom, c]) => html`
        <button type="button" role="radio" aria-checked=${f === k} class=${f === k ? "si" : ""} disabled=${!c} onClick=${() => ponFiltro(k)}>${nom}<small>${c}</small></button>`)}</div>
      <label class="mv-busca"><input type="search" placeholder="Buscar voz" value=${busca} autocomplete="off" spellcheck="false" aria-label="Buscar voz" onInput=${(e) => ponBusca(e.target.value)} /></label>
    </div>
    <div class="mv-lista" role="listbox" aria-multiselectable="true" aria-label="Voces disponibles">${lista.length ? lista.map((x) => {
      const k = sel.indexOf(x), g = info[x]?.g || "?";
      return html`<div class="mv-fila" role="none" key=${x}><button type="button" role="option" aria-selected=${k >= 0} class=${"mv-op" + (k >= 0 ? " si" : "")} onClick=${() => conmuta(x)}>
        <span class=${"mv-g g-" + g.toLowerCase()} aria-hidden="true">${g === "?" ? "·" : g}</span>
        <span class="nom"><b>${nombreVoz(x)}</b><small>${[GENERO[g], info[x]?.n && "acento nativo"].filter(Boolean).join(" · ")}</small></span>
        ${k >= 0 ? html`<b class="mv-ord">${k + 1}</b>` : ""}</button><${Oir} idioma=${idioma} voz=${x} /></div>`;
    }) : html`<p class="muted mv-vacio">${vs.length ? "Ninguna voz con ese filtro." : (ini.voces_aviso || "Sin voces para este acento: se usará la de la casa.")}</p>`}</div>
    <div class="mv-sel"><div class="mm-cab">${modo === "narrador" ? "Elegida" : "Quién habla"}<span>${modo === "narrador" ? "la que cuenta" : "y con qué voz"}</span></div>
      ${sel.length || sinVoz.length ? html`<ol class="mv-orden">${sel.map((x, i) => {
        const narra = modo === "narrador" || (modo === "dialogo_narrador" && !i);
        return html`<li><b>${i + 1}</b><span>${nombreVoz(x)}<small>${fuera.includes(x) ? "no es de este acento" : GENERO[info[x]?.g] || ""}</small></span>
          ${narra ? html`<em class="mv-rol">Narrador</em>` : html`<input class="mv-nombre" value=${porVoz[x] || ""} maxlength="24" placeholder="Nombre (opcional)"
            aria-label=${"Nombre del personaje con la voz " + nombreVoz(x)} autocomplete="off" spellcheck="false" onInput=${(e) => ponNombre(x, e.target.value)} />`}
          ${i ? html`<button type="button" class="mv-ic" aria-label=${"Subir " + nombreVoz(x)} title="Subir" onClick=${() => sube(i)}>↑</button>` : html`<span class="mv-ic vacio"></span>`}
          <button type="button" class="mv-ic" aria-label=${"Quitar " + nombreVoz(x)} title="Quitar" onClick=${() => pone(sel.filter((y) => y !== x))}>✕</button></li>`; })}
        ${sinVoz.map((n) => html`<li key=${"sin-" + n}><span class="mv-g g-?" aria-hidden="true">·</span><span>${n}<small>se le busca una voz al grabar</small></span>
          <button type="button" class="mv-ic" aria-label=${"Quitar a " + n} title="Quitar" onClick=${() => ponNombres(sel, modo, sinVoz.filter((y) => y !== n))}>✕</button></li>`)}</ol>`
        : html`<p class="faint mv-auto">${modo === "narrador" ? `Automática: la de la casa${vs[0] ? ` · ${nombreVoz(vs[0])}` : ""}.` : "Los personajes los pone el director, y a cada uno se le busca la voz que mejor le va."}</p>`}
      ${cambiaNombres && modo !== "narrador" && personajesDe(sel, modo).length + sinVoz.length < MAX_PERSONAJES ? html`<div class="pj-crea"><input class="entrada" value=${otro} maxlength="24" placeholder="Otro personaje, sin elegirle voz"
          aria-label="Nombre de otro personaje que habla" autocomplete="off" spellcheck="false" onInput=${(e) => ponOtro(e.target.value)} onKeyDown=${(e) => { if (e.key === "Enter") { e.preventDefault(); anade(); } }} />
        <button type="button" class="btn peq" disabled=${!otro.trim()} onClick=${anade}>Añadir</button></div>` : ""}</div>
  </div>`;
}

// Modelo: por familias como en Claude (lo que entra en el plan y está probado, arriba; la versión más reciente, primero)
function SelModelo({ id, v, esq, ctx, cambia }) {
  const plan = ctx?.estado().ini?.claude?.plan;
  const mods = esq.catalogos.modelos || {};
  const fuera = (k) => !!(plan?.detectado && (mods[k]?.no_en_planes || []).includes(plan.clave));
  const grupos = {};
  Object.entries(mods).forEach(([k, m]) => (grupos[String(m.nombre).split(" ")[0]] ||= []).push([k, m]));
  const peso = (ms) => (ms.every(([k]) => fuera(k)) ? 2 : ms.every(([, m]) => m.probar) ? 1 : 0);
  const orden = Object.entries(grupos).sort((x, y) => peso(x[1]) - peso(y[1]) || y[0].localeCompare(x[0]));
  return html`<div class="conf-modelos" id=${id} role="radiogroup" aria-label="Modelo">${orden.map(([fam, ms]) => html`
    <div class="mm-grupo"><div class="mm-cab">${fam}${ms.length > 1 ? html`<span>${ms.length} versiones, la más reciente arriba</span>` : ""}</div>
      ${ms.sort((x, y) => y[0].localeCompare(x[0])).map(([k, m]) => html`<button type="button" role="radio" aria-checked=${v === k}
          class=${"mm-op" + (v === k ? " si" : "") + (fuera(k) ? " fuera" : "")} onClick=${() => cambia(k)}>
        <span class="nom"><b>${m.nombre}${fuera(k) ? html` <em class="mm-no">No entra en tu plan</em>` : m.probar ? html` <em class="mm-probar">A probar</em>` : ""}</b>
          <small>${fuera(k) ? `Tu plan ${plan.nombre} no lo incluye: solo pagando aparte con créditos de uso` : m.lema}</small></span>
        ${v === k ? html`<span class="mm-ok" aria-hidden="true">✓</span>` : ""}</button>`)}</div>`)}
    ${fuera(v) ? html`<p class="conf-error">Tu plan ${plan.nombre} de Claude no incluye ${mods[v].nombre}: solo pagando aparte con créditos de uso. Con este modelo, el panel no deja encargar vídeos de este perfil.</p>` : ""}
  </div>`;
}

// Razonamiento: los tres niveles, con su medidor, como en el Estudio
const NIVEL = { low: 1, medium: 2, high: 3 };
function SelEsfuerzo({ id, v, esq, cambia }) {
  const ops = esq.catalogos.esfuerzos || {}, e = v || "high";
  return html`<div class="conf-esfuerzo" id=${id}>
    <div class="segm acento" role="radiogroup" aria-label="Razonamiento">${Object.entries(ops).map(([k, x]) => html`
      <button type="button" role="radio" aria-checked=${e === k} class=${e === k ? "si" : ""} onClick=${() => cambia(k)}>
        <span class="razon" aria-hidden="true">${[1, 2, 3].map((i) => html`<i class=${i <= NIVEL[k] ? "on" : ""}></i>`)}</span>${x.nombre}</button>`)}</div>
    <small class="faint">${ops[e]?.lema || ""}</small></div>`;
}

function Campo({ c, p, esq, ctx, cambia, error }) {
  const [ayuda, ponAyuda] = useState(false);
  const v = toma(p, c.ruta);
  const id = "c-" + c.ruta.replace(/\./g, "-");
  const opciones = c.opciones ? Object.entries(esq.catalogos[c.opciones] || {}) : [];
  let ctl;
  if (c.tipo === "texto") ctl = html`<input id=${id} class="entrada" value=${v ?? ""} maxlength=${c.max_largo} onInput=${(e) => cambia(c.ruta, e.target.value)} />`;
  else if (c.tipo === "largo") ctl = html`<textarea id=${id} class="entrada" rows="4" maxlength=${c.max_largo} onInput=${(e) => cambia(c.ruta, e.target.value)}>${v ?? ""}</textarea>`;
  else if (c.tipo === "elige" && c.opciones === "modelos") {
    const m = esq.catalogos.modelos?.[v];
    ctl = html`<${Desplegable} id=${id} icono="rayo" et="Modelo" valor=${m ? m.nombre : "Elige uno"} contenido=${(cierra) =>
      html`<${SelModelo} v=${v} esq=${esq} ctx=${ctx} cambia=${(x) => { cambia(c.ruta, x); cierra(); }} />`} />`;
  }
  else if (c.tipo === "elige" && c.opciones === "esfuerzos") ctl = html`<${SelEsfuerzo} id=${id} v=${v} esq=${esq} cambia=${(x) => cambia(c.ruta, x)} />`;
  else if (c.tipo === "elige") {
    // un modelo que no entra en el plan de la cuenta conectada (Fable con Pro): se puede guardar (el plan puede cambiar),
    // pero se avisa, y el panel no deja encargar con él mientras tanto
    const plan = c.opciones === "modelos" ? ctx?.estado().ini?.claude?.plan : null;
    const fuera = (k) => !!(plan?.detectado && (esq.catalogos.modelos[k]?.no_en_planes || []).includes(plan.clave));
    ctl = html`<select id=${id} class="entrada" onChange=${(e) => cambia(c.ruta, e.target.value)}>${opciones.map(([k, o]) => html`<option value=${k} selected=${k === v}>${o.nombre}${fuera(k) ? " (no entra en tu plan)" : ""}</option>`)}</select>
      ${fuera(v) ? html`<p class="conf-error">Tu plan ${plan.nombre} de Claude no incluye ${esq.catalogos.modelos[v].nombre}: solo pagando aparte con créditos de uso. Con este modelo, el panel no deja encargar vídeos de este perfil.</p>` : ""}`;
  }
  else if (c.tipo === "voz") {
    const idioma = toma(p, "canal.idioma"), ini = ctx.estado().ini || {}, casa = (ini.voces?.[idioma] || [])[0];
    const sel = String(v || "").split(",").filter(Boolean), modo = toma(p, "canal.modo_voces") || "narrador";
    const l = [...sel.map(nombreVoz), ...(modo === "narrador" ? [] : (toma(p, "canal.personajes") || []).slice(personajesDe(sel, modo).length).filter(Boolean))], n = l.length;
    const valor = n > 2 ? `${l[0]}, ${l[1]} +${n - 2}` : n ? l.join(", ") : modo !== "narrador" ? "Voces automáticas" : `Automática${casa ? ` · ${nombreVoz(casa)}` : ""}`;
    const et = modo === "dialogo" ? `Diálogo${n ? ` · ${n} ${n === 1 ? "voz" : "voces"}` : ""}` : modo === "dialogo_narrador" ? `Diálogo con narrador${n ? ` · ${n}` : ""}`
      : !n ? "Voz por defecto (la de la casa)" : "Voz del narrador";
    ctl = html`<${Desplegable} id=${id} icono="mic" et=${et} valor=${valor} ancho=${true} contenido=${() =>
      html`<${SelVoces} v=${v} idioma=${idioma} ctx=${ctx} esq=${esq} cambia=${(x) => cambia(c.ruta, x)} modo=${modo} nombres=${toma(p, "canal.personajes") || []}
        cambiaModo=${(x) => cambia("canal.modo_voces", x)} cambiaNombres=${(x) => cambia("canal.personajes", x)} />`} />`;
  } else if (c.tipo === "estilo") {
    ctl = html`<div class="conf-estilo" id=${id}><div class="segm acento" role="radiogroup" aria-label=${c.titulo}>${opciones.map(([k, o]) => html`
      <button type="button" role="radio" aria-checked=${v === k} class=${v === k ? "si" : ""} disabled=${!o.disponible} title=${o.falta ? `${o.lema}. ${o.falta}` : o.lema}
        onClick=${() => { cambia(c.ruta, k); if (p.aviso_estilo) cambia("aviso_estilo", ""); }}>${o.nombre}${o.disponible ? "" : html`<small>${o.falta ? "Aquí no" : "Pronto"}</small>`}</button>`)}</div>
      ${p.aviso_estilo ? html`<p class="conf-error">${p.aviso_estilo}. Elige uno y guarda.</p>` : ""}
      <small class="faint">${(esq.catalogos.estilos?.[v] || {}).lema || ""}${(ctx?.estado().ini?.estilos?.[v]?.medido) ? ` · de media, ${Math.round(ctx.estado().ini.estilos[v].medido.minutos)} min por vídeo` : ""}</small></div>`;
  } else if (c.tipo === "principales") {
    // un muñeco solo existe en 3D: con otro estilo se ve, pero no se elige (y el que ya lo estaba no sale, que se dice)
    const lista = v || [], estilo = toma(p, "contenido.estilo") || "2d", fuera = (o) => !!o.solo && o.solo !== estilo, no = opciones.filter(([k, o]) => lista.includes(k) && fuera(o)).map(([, o]) => o.nombre);
    ctl = html`<div class="conf-estilo"><div class="pj-lista" role="group" aria-label=${c.titulo}>${opciones.map(([k, o]) => html`<button type="button" class=${"pj-op" + (lista.includes(k) ? " si" : "")} aria-pressed=${lista.includes(k)} title=${fuera(o) ? "Un muñeco de la casa: solo sale en el estilo 3D" : o.lema || ""} disabled=${fuera(o) && !lista.includes(k)}
        onClick=${() => cambia(c.ruta, (l = []) => (l.includes(k) ? l.filter((x) => x !== k) : [...l, k]))}>
        <span class="pj-cara" dangerouslySetInnerHTML=${{ __html: ctx.retrato({ ...o, id: k }) }}></span><b>${o.nombre}</b>${o.solo ? html`<small class="pj-solo">3D</small>` : ""}${lista.includes(k) ? html`<span class="pj-ok" aria-hidden="true">✓</span>` : ""}</button>`)}
      ${opciones.length ? "" : html`<p class="muted">No hay ninguno: <a href="#/personajes">crea uno en Personajes</a>.</p>`}</div>
      ${opciones.length && !lista.length ? html`<small class="faint">Ninguno: los personajes de cada vídeo salen de su idea</small>` : ""}
      ${no.length ? html`<small class="faint">${no.join(" y ")} solo ${no.length > 1 ? "salen" : "sale"} con el estilo 3D: con el de este perfil, no ${no.length > 1 ? "van" : "va"}</small>` : ""}</div>`;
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
  const ancho = ["largo", "varios", "dias", "etiquetas", "texto", "principales"].includes(c.tipo);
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
