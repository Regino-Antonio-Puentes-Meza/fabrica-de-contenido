// La mitad de «Aprendizaje» que es solo del «3D realista»: la memoria de las escenas que se montan en Blender (/api/generaciones, herramientas/memoria.py). Cuánto se
// reutiliza, la galería de escenas para aprobar, rechazar o eliminar, los objetos que faltan por modelar y los climas y trabajos que ya valen.
import { html, useState, useEffect, useDatos, llano } from "./base.mjs";
import { Ico, coma, seg, plural, dia, Fichas, Busca, usePagina, Paginas, useElegidas, Elegir, Marca, Elegidas, Medidor, Quitar, DeCerca } from "./aprendizaje_comun.mjs";

const NOTA = { aprobada: "Aprobada", rechazada: "Rechazada", bien: "Salió bien", mal: "Con fallos", "en duda": "En duda", "sin medir": "Sin medir" };
const llana = (x) => x.replace(/_/g, " ");
const metros = (t) => `${t.map((v) => coma(v, 2)).join(" × ")} m`;
const fotoDe = (x) => (x.foto ? `/api/generaciones/foto/${x.id}?v=${x.foto}` : "");
const reusa = (x) => (x.reutiliza + x.genera ? Math.round((100 * x.reutiliza) / (x.reutiliza + x.genera)) : null);

// ---- las escenas

const FILTRO = { "": () => true, decidir: (x) => !x.opinion && !x.de_memoria, fallos: (x) => x.fallos.length > 0, aprobada: (x) => x.estado === "aprobada", rechazada: (x) => x.estado === "rechazada" };
const ORDEN = { nuevas: ["Las más nuevas", () => 0], lentas: ["Las que más tardaron", (a, b) => (b.segundos || 0) - (a.segundos || 0)], reusan: ["Las que más reutilizan", (a, b) => (reusa(b) || 0) - (reusa(a) || 0)] };

function DeEscena({ x, opina, elimina, ocupado, cierra }) {
  const [nota, ponNota] = useState(x.nota || ""), r = reusa(x);
  return html`<${DeCerca} titulo=${llana(x.nombre)} foto=${fotoDe(x)} icono="camara" cierra=${cierra}>
    <p class="muted">${x.dice}</p>${x.fallos.length ? html`<div class="ap-fallos"><${Ico} n="alerta" /><ul>${x.fallos.map((f) => html`<li key=${f}>${f}</li>`)}</ul></div>` : ""}
    <dl class="mp-fijo"><dt>Estado</dt><dd>${NOTA[x.estado] || x.estado}</dd><dt>Montada</dt><dd>${dia(x.cuando)}, en ${seg(x.segundos)}</dd>${r != null ? html`<dt>Ya estaba hecho</dt><dd>${r} %</dd>` : ""}${x.hecho.length ? html`<dt>Hubo que hacer</dt><dd>${x.hecho.map(llana).join(", ")}</dd>` : ""}</dl>
    <label class="pj-campo"><span>Nota <em>por qué vale o qué está mal</em></span><textarea class="entrada" rows="2" maxlength="300" value=${nota} onInput=${(e) => ponNota(e.target.value)}></textarea></label>
    <div class="es-acciones"><button type="button" class="btn prim" disabled=${ocupado} onClick=${async () => { if (await opina([x.id], true, nota)) cierra(); }}>${x.opinion === "aprobada" ? "Guardar la nota" : "Aprobar"}</button>
      <button type="button" class="btn" disabled=${ocupado} onClick=${async () => { if (await opina([x.id], false, nota)) cierra(); }}>Rechazar</button>
      <button type="button" class="btn peligro" disabled=${ocupado} onClick=${async () => { if (await elimina([x.id], fotoDe(x))) cierra(); }}>Eliminar</button></div><//>`;
}

function Escenas({ d, opina, elimina, ocupado }) {
  const [que, ponQue] = useState(""), [orden, ponOrden] = useState("nuevas"), [busca, ponBusca] = useState(""), [abierta, ponAbierta] = useState("");
  const q = llano(busca.trim()), deTexto = d.escenas.filter((x) => !q || llano(`${llana(x.nombre)} ${x.dice} ${x.nota || ""} ${x.fallos.join(" ")}`).includes(q));
  const salen = deTexto.filter(FILTRO[que]).sort(ORDEN[orden][1]), p = usePagina(salen, [10, 8], `${que}/${orden}/${q}`), e = useElegidas(salen.map((x) => x.id), p.trozo.map((x) => x.id)), x = d.escenas.find((y) => y.id === abierta), cuantas = (k) => deTexto.filter(FILTRO[k]).length;
  return html`<section class="ap-bloque"><div class="titulo-sec"><h2>Escenas</h2><${Elegir} e=${e} hay=${salen.length} /></div>
    <p class="muted">Lo que apruebas se vuelve a usar en las escenas que pidan algo parecido. Lo que rechazas no se repite. Lo que eliminas se olvida.</p>
    <div class="ap-filtros"><${Busca} va=${busca} pon=${ponBusca} pista="Buscar: playa, lluvia, tren" />
      <${Fichas} de="Filtrar por estado" va=${que} pon=${ponQue} l=${[["", "Todas"], ["decidir", "Por decidir"], ["fallos", "Con fallos"], ["aprobada", "Aprobadas"], ["rechazada", "Rechazadas"]].map(([k, t]) => [k, t, cuantas(k)])} />
      <select class="entrada ap-orden" aria-label="Ordenar" value=${orden} onChange=${(ev) => ponOrden(ev.target.value)}>${Object.entries(ORDEN).map(([k, [t]]) => html`<option key=${k} value=${k}>${t}</option>`)}</select></div>
    ${salen.length ? html`<ul class="ap-escenas" ref=${p.lista}>${p.trozo.map((y) => html`<li key=${y.id} class=${`ap-escena ${y.estado.replace(" ", "-")}` + (e.tiene(y.id) ? " elegida" : "")}>
        <button type="button" class="ap-abre" onClick=${() => ponAbierta(y.id)}><span class="ap-foto">${y.foto ? html`<img src=${fotoDe(y)} alt="" loading="lazy" />` : html`<${Ico} n="camara" />`}<span class=${"ap-sello " + y.estado.replace(" ", "-")}>${NOTA[y.estado] || y.estado}</span></span>
          <b>${llana(y.nombre)}</b><small class="muted">${y.dice}</small>${y.fallos.length ? html`<small class="err">${y.fallos[0]}${y.fallos.length > 1 ? `, y ${y.fallos.length - 1} más` : ""}</small>` : ""}</button>
        ${e.eligiendo ? "" : html`<${Quitar} dice=${`Eliminar ${llana(y.nombre)}`} ocupado=${ocupado} haz=${() => elimina([y.id], fotoDe(y))} />`}
        ${y.opinion || e.eligiendo ? "" : html`<div class="ap-acciones"><button type="button" class="btn peq prim" disabled=${ocupado} onClick=${() => opina([y.id], true)}>Aprobar</button><button type="button" class="btn peq" disabled=${ocupado} onClick=${() => opina([y.id], false)}>Rechazar</button></div>`}
        <${Marca} e=${e} id=${y.id} dice=${llana(y.nombre)} /></li>`)}</ul>
        <${Paginas} p=${p} de="las escenas" />`
      : html`<p class="ap-hueco muted">Ninguna con esos filtros. <button type="button" class="btn peq" onClick=${() => { ponQue(""); ponBusca(""); }}>Quitar los filtros</button></p>`}
    <${Elegidas} e=${e} ocupado=${ocupado} haz=${[["Aprobar", "prim", (ids) => opina(ids, true)], ["Rechazar", "", (ids) => opina(ids, false)], ["Eliminar", "peligro", (ids) => elimina(ids)]]} />
    ${x ? html`<${DeEscena} key=${x.id} x=${x} opina=${opina} elimina=${elimina} ocupado=${ocupado} cierra=${() => ponAbierta("")} />` : ""}</section>`;
}

// ---- los objetos que piden las escenas y no existen: los modela Claude cuando alguien lo pide, y entran cuando alguien los aprueba (panel/modelos.py)
const VISTAS = [["frente", "Delante"], ["lado", "Lado"], ["detras", "Detrás"], ["tamano", "Tamaño"]];

/** Uno que falta. Al pulsar «Modelar» se dice lo que gasta y se puede decir cómo se quiere: de ahí sale ya encargado. */
function Falta({ x, no, haz, copia, quita, umbral }) {
  const [abierto, ponAbierto] = useState(false), [texto, ponTexto] = useState("");
  const va = (e) => { e.preventDefault(); haz({ accion: "modelar", objeto: x.objeto, texto }); };
  return html`<li><div class="ap-falta"><span><b>${llana(x.objeto)}</b><small class="muted">${x.toca ? `Lo piden ${plural(x.veces, "escena", "escenas")}` : `${x.veces} de ${umbral} escenas`}</small><${Medidor} va=${x.veces} de=${umbral} dice=${`Escenas que piden ${llana(x.objeto)}`} /></span>
      ${x.toca && !abierto ? html`<button type="button" class="btn peq prim" disabled=${!!no} title=${no || ""} onClick=${() => ponAbierto(true)}>Modelar</button>` : ""}
      ${x.toca && !no ? "" : html`<button type="button" class="btn peq" onClick=${() => copia(x)}>Copiar encargo</button>`}<${Quitar} dice=${`Quitar ${llana(x.objeto)} de la lista`} haz=${() => quita({ accion: "olvidar_falta", objeto: x.objeto })} /></div>
    ${abierto ? html`<form class="ap-pide" onSubmit=${va}>
      <input class="entrada" value=${texto} maxlength="400" placeholder="Cómo lo quieres, si importa: de metal, con asa" aria-label=${`Cómo quieres ${llana(x.objeto)}`} autocomplete="off" onInput=${(e) => ponTexto(e.target.value)} />
      <button type="submit" class="btn peq prim">Empezar</button>
      <small class="muted">Claude lo modela y repasa sus fotos: de 2 a 6 consultas, que gastan de tu cupo. No entra en la librería hasta que lo apruebes.</small>
      <button type="button" class="btn peq fant" onClick=${() => ponAbierto(false)}>Cancelar</button><button type="button" class="btn peq fant" onClick=${() => copia(x)}>Copiar encargo, para hacerlo a mano</button></form>` : ""}</li>`;
}

/** Uno que se está haciendo, que espera el visto bueno o que no ha salido. */
function Modelo({ x, haz }) {
  const [cual, ponCual] = useState("frente"), [texto, ponTexto] = useState(""), [ocupado, ponOcupado] = useState(false);
  const va = async (d, dice) => { ponOcupado(true); const ok = await haz({ objeto: x.objeto, ...d }, dice); ponOcupado(false); return ok; };
  const corrige = async (e) => { e.preventDefault(); if (await va({ accion: "corregir", texto })) ponTexto(""); };
  const foto = (f) => `/api/objetos/${x.objeto}/${f}?v=${x.version}`, trabaja = x.estado === "trabajando";
  return html`<li class="ap-modelo">
    <div class="ap-falta"><span><b>${llana(x.objeto)}</b>${x.tamano ? html`<small class="faint">${metros(x.tamano)}, ${plural(x.piezas, "pieza", "piezas")}</small>` : ""}</span>
      <span class=${"chip peq" + (x.estado === "espera" ? " si" : "")} role="status">${x.estado === "fallo" ? "No ha salido" : x.dice}${trabaja ? "…" : ""}</span></div>
    ${x.version ? html`<img class="ap-vista" src=${foto(cual)} alt=${`${llana(x.objeto)}, ${VISTAS.find(([k]) => k === cual)[1].toLowerCase()}`} />
      <div class="ap-minis">${VISTAS.map(([k, t]) => html`<button type="button" class=${k === cual ? "si" : ""} aria-pressed=${k === cual} onClick=${() => ponCual(k)}><img src=${foto(k)} alt="" loading="lazy" /><span>${t}</span></button>`)}</div>
      ${cual === "tamano" ? html`<small class="faint">Al lado de ${x.junto_a === "lata" ? "una lata de refresco" : "un maniquí de 1,70 m"}.</small>` : ""}` : ""}
    ${x.estado === "fallo" ? html`<small class="err">${x.dice}</small>` : x.nota && !trabaja ? html`<small class="muted">${x.nota}</small>` : ""}
    ${!trabaja && x.avisos?.length ? html`<small class="err">${x.avisos.join(". ")}</small>` : ""}
    ${trabaja ? "" : x.estado === "espera" ? html`<form class="ap-pide" onSubmit=${corrige}>
        <input class="entrada" value=${texto} maxlength="400" placeholder="Más ancho por arriba; el asa, de alambre" aria-label="Qué cambiarle" autocomplete="off" onInput=${(e) => ponTexto(e.target.value)} />
        <button type="submit" class="btn peq" disabled=${ocupado || !texto.trim()}>Corregir</button></form>
      <div class="ap-acciones"><button type="button" class="btn peq prim" disabled=${ocupado} onClick=${() => va({ accion: "aprobar" }, "En la librería: las escenas nuevas ya lo encuentran")}>Aprobar</button>
        <button type="button" class="btn peq fant" disabled=${ocupado} onClick=${() => va({ accion: "descartar" }, "Descartado")}>Descartar</button>
        <span class="faint">${plural(x.consultas, "consulta", "consultas")} a Claude</span></div>`
      : html`<div class="ap-acciones"><button type="button" class="btn peq prim" disabled=${ocupado} onClick=${() => va({ accion: "modelar" })}>Volver a intentarlo</button>
        <button type="button" class="btn peq fant" disabled=${ocupado} onClick=${() => va({ accion: "descartar" }, "Descartado")}>Descartar</button></div>`}</li>`;
}

/** Una de las listas pequeñas de abajo, de cinco en cinco. */
function PorPaginas({ l, de, fila }) {
  const p = usePagina(l, 5);
  return html`<ul class="ap-lista">${p.trozo.map(fila)}</ul><${Paginas} p=${p} de=${de} corta />`;
}

/** `alOpinar`: avisa a la pantalla, que lleva la cuenta de lo que queda por decidir. */
export function Realista({ ctx, alOpinar }) {
  const { datos } = useDatos(ctx, "/api/generaciones"), [propio, ponD] = useState(null), [ocupado, ponOcupado] = useState(false), d = propio || datos;
  useEffect(() => {                                    // mientras se modela algo, se mira cada 4 s
    if (!d?.modelos?.some((x) => x.estado === "trabajando")) return;
    const t = setTimeout(() => ctx.api("/api/generaciones").then(ponD, () => ponD({ ...d })), 4000);
    return () => clearTimeout(t);
  }, [d]);
  if (!d) return html`<p class="nota">Cargando las escenas…</p>`;
  if (!d.resumen.generaciones) return html`<section class="ap-bloque"><h2>Escenas</h2><p class="ap-hueco muted">Aún no se ha montado ninguna. Cuando hagas un vídeo en 3D realista saldrán aquí con su foto, para que digas cuáles valen y cuáles no.</p></section>`;
  const r = d.resumen, t = r.tendencia, enTaller = d.modelos.filter((x) => x.estado !== "aprobado"), hechos = d.modelos.filter((x) => x.estado === "aprobado"), faltan = d.por_modelar.filter((x) => !enTaller.some((m) => m.objeto === x.objeto));
  const manda = async (ruta, cuerpo, dice) => {
    ponOcupado(true);
    try { ponD(await ctx.api(ruta, cuerpo)); if (dice) ctx.aviso(dice, "done"); return true; } catch (e) { ctx.aviso(e.message, "err"); return false; } finally { ponOcupado(false); }
  };
  const opina = async (ids, bien, nota = "") => await manda("/api/generaciones", { accion: bien ? "aprobar" : "rechazar", ids, nota }, ids.length > 1 ? `${ids.length} escenas ${bien ? "aprobadas" : "rechazadas"}` : bien ? "Aprobada: su gente y su clima se pueden repetir" : "Rechazada: no se repite igual") && (alOpinar(), true);
  const elimina = async (ids, foto = "") => await ctx.pregunta(ids.length > 1 ? `¿Eliminar ${ids.length} escenas?` : "¿Eliminar esta escena?", (ids.length > 1 ? "Se olvidan para siempre, con sus fotos y los climas que enseñaron." : "Se olvida para siempre, con su foto y el clima que enseñó.") + " Los vídeos ya hechos y los ficheros de Blender no se tocan.", "Eliminar", true, foto)
    && await manda("/api/generaciones", { accion: "eliminar", ids }, ids.length > 1 ? `${ids.length} escenas eliminadas` : "Escena eliminada") && (alOpinar(), true);
  const modela = (cuerpo, dice) => manda("/api/objetos", cuerpo, dice), quita = (cuerpo) => manda("/api/generaciones", cuerpo, "Quitado de la lista");
  const saca = async (x) => { if (await ctx.pregunta(`¿Quitar «${llana(x.objeto)}» de la librería?`, "Las escenas nuevas que lo pidan volverán a poner un bulto.", "Quitar", true)) modela({ accion: "quitar", objeto: x.objeto }, "Quitado"); };
  const copia = async (x) => { try { await navigator.clipboard.writeText(x.encargo); ctx.aviso("Encargo copiado", "done"); } catch { ctx.aviso("No se pudo copiar: `python herramientas/memoria.py encargo " + x.objeto + "`", "err"); } };
  return html`<div class="ap-cuentas">
      ${r.reutilizado != null ? html`<div class="tarjeta"><b>${r.reutilizado} %</b><span>de lo que piden las escenas ya estaba hecho</span><${Medidor} va=${r.reutilizado} de=${100} dice="Lo que ya estaba hecho" /></div>` : ""}
      ${r.ahorrado_s >= 60 ? html`<div class="tarjeta"><b>${seg(r.ahorrado_s)}</b><span>de montaje y render que no hubo que repetir</span></div>` : ""}
      ${t.antes_s != null ? html`<div class="tarjeta"><b>${coma(t.ahora_s)} s</b><span>por cada cosa que pide una escena; al principio, ${coma(t.antes_s)} s</span></div>` : ""}
      <div class="tarjeta"><b>${r.tipos.escena.veces}</b><span>${r.tipos.escena.veces === 1 ? "escena montada" : "escenas montadas"}: ${plural(r.tipos.escena.aprobadas, "aprobada", "aprobadas")} y ${plural(r.tipos.escena.rechazadas, "rechazada", "rechazadas")}</span></div></div>
    ${d.escenas.length ? html`<${Escenas} d=${d} opina=${opina} elimina=${elimina} ocupado=${ocupado} />` : ""}
    <div class="ap-rejilla pares">
      <div class="tarjeta pad"><h2>Objetos por modelar</h2>
        ${faltan.length + enTaller.length ? html`<p class="muted">Las escenas los piden y no existen: salen como un bulto. Con ${r.umbral} escenas ya se pueden modelar.${d.no_modela ? html` <span class="err">${d.no_modela}</span>` : ""}</p>
          ${enTaller.length ? html`<ul class="ap-lista">${enTaller.map((x) => html`<${Modelo} key=${x.objeto} x=${x} haz=${modela} />`)}</ul>` : ""}
          <${PorPaginas} l=${faltan} de="los objetos por modelar" fila=${(x) => html`<${Falta} key=${"f-" + x.objeto} x=${x} no=${d.no_modela} haz=${modela} copia=${copia} quita=${quita} umbral=${r.umbral} />`} />`
          : html`<p class="muted">No falta ninguno: todo lo que han pedido las escenas está modelado.</p>`}
        ${hechos.length ? html`<h3>Modelados aquí</h3><p class="ap-hechos">${hechos.map((x) => html`<span class="chip" key=${x.objeto}>${llana(x.objeto)}<button type="button" aria-label=${`Quitar ${llana(x.objeto)} de la librería`} onClick=${() => saca(x)}>×</button></span>`)}</p>` : ""}</div>
      <div class="tarjeta pad"><h2>Climas y trabajos que ya valen</h2>
        ${d.plantillas.length ? html`<p class="muted">Salen de las escenas aprobadas y completan las que piden algo parecido.</p><${PorPaginas} l=${d.plantillas} de="los climas y trabajos" fila=${(x) => html`<li class="ap-falta" key=${x.nombre}><span><b>${llana(x.nombre)}</b><small class="muted">${plural(x.escenas, "escena aprobada", "escenas aprobadas")}, usado ${plural(x.usada || 0, "vez", "veces")}</small></span>
            <${Quitar} dice=${`Olvidar ${llana(x.nombre)}`} ocupado=${ocupado} haz=${() => manda("/api/generaciones", { accion: "olvidar", nombre: x.nombre }, "Olvidado")} /></li>`} />`
          : html`<p class="muted">Todavía ninguno. Salen de las escenas que apruebas: su lluvia, su barro y su luz completan las que pidan un clima parecido.</p>`}
        ${d.por_aprender?.length ? html`<h3>Lo que aún no sabe hacer</h3><p class="muted">Lo piden las indicaciones y sale lo más parecido.</p>
          <${PorPaginas} l=${d.por_aprender} de="lo que aún no sabe hacer" fila=${(x) => html`<li class="ap-falta" key=${x.que + x.nombre}><span><b>${x.dice}</b><small class="muted">${x.que}, en ${plural(x.veces, "escena", "escenas")}</small></span><${Quitar} dice=${`Quitar ${x.dice} de la lista`} ocupado=${ocupado} haz=${() => quita({ accion: "olvidar_por_aprender", que: x.que, nombre: x.nombre })} /></li>`} />` : ""}</div>
    </div>`;
}
