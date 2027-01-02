// Aprendizaje (plan de trabajo, F3): lo que la fábrica aprende de cada vídeo para que el siguiente cueste menos y tarde
// menos. Las lecciones (aprobar, retirar, volver a proponer), si de verdad ahorra (los primeros vídeos medidos contra los
// últimos), la biblioteca de piezas que pasaron la crítica, lo que los vídeos piden al motor, y los vídeos terminados que
// aún no ha mirado el analista. Todo sale de /api/aprendizaje (herramientas/aprendizaje.py). Abajo, la memoria de las escenas
// de «3D realista»: qué se reutiliza, qué salió bien y qué falta por modelar (/api/generaciones, herramientas/memoria.py).
import { html, vista, useState, useEffect, useDatos } from "./base.mjs";

const ESTADO = {
  propuesta: ["Propuestas", "Las ha sacado el analista de un vídeo y esperan a confirmarse"],
  activa: ["Activas", "Las recibe el director de cada vídeo nuevo al que le valen"],
  retirada: ["Retiradas", "Las retiraste tú, o sus vídeos salieron peor en la crítica"],
  caducada: ["Caducadas", "Nadie las confirmó en 10 vídeos"],
};
const CUANDO = { puerta: (v) => `puerta ${v}`, estilo: (v) => ({ realista: "3D realista" }[v] || v.toUpperCase()), nicho: (v) => v, idioma: (v) => v,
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

const NOTA = { aprobada: "Aprobada", rechazada: "Rechazada", bien: "Medidas bien", mal: "Medidas mal", "en duda": "En duda", "sin medir": "Sin medir" };
const seg = (s) => (s == null ? "—" : s < 90 ? `${Math.round(s)} s` : min(s / 60));

function Escena({ x, opina }) {
  return html`<li class=${"ap-escena " + x.estado}>
    ${x.foto ? html`<img src=${`/api/generaciones/foto/${x.id}?v=${x.foto}`} alt=${"Un fotograma de " + x.nombre} loading="lazy" />` : html`<div class="ap-sinfoto">Sin fotograma todavía</div>`}
    <b>${x.nombre.replace(/_/g, " ")}</b><small class="muted">${x.dice}</small>
    <small class="faint">${NOTA[x.estado] || x.estado} · montada en ${seg(x.segundos)}${x.reutiliza + x.genera ? ` · ${Math.round((100 * x.reutiliza) / (x.reutiliza + x.genera))} % ya estaba hecho` : ""}</small>
    ${x.fallos.length ? html`<small class="err">${x.fallos.join("; ")}</small>` : ""}${x.nota ? html`<small class="muted">«${x.nota}»</small>` : ""}
    <div class="ap-acciones">${x.opinion !== "aprobada" ? html`<button class="btn peq prim" onClick=${() => opina({ accion: "aprobar", id: x.id }, "Aprobada: su gente y su clima se pueden repetir")}>Aprobar</button>` : ""}
      ${x.opinion !== "rechazada" ? html`<button class="btn peq fant" onClick=${() => opina({ accion: "rechazar", id: x.id }, "Rechazada: no se repite igual")}>Rechazar</button>` : ""}</div></li>`;
}

// ---- los objetos que piden las escenas y no existen: los modela Claude cuando alguien lo pide, y entran cuando alguien los aprueba (panel/modelos.py)
const VISTAS = [["frente", "Delante"], ["lado", "Lado"], ["detras", "Detrás"], ["tamano", "Tamaño"]];
const objeto = (x) => x.replace(/_/g, " ");
const metros = (t) => `${t.map((v) => v.toFixed(2).replace(".", ",")).join(" × ")} m`;

/** Uno que falta. Al pulsar «Modelar» se dice lo que gasta y se puede decir cómo se quiere: de ahí sale ya encargado. */
function Falta({ x, no, haz, copia }) {
  const [abierto, ponAbierto] = useState(false);
  const [texto, ponTexto] = useState("");
  const va = (e) => { e.preventDefault(); haz({ accion: "modelar", objeto: x.objeto, texto }); };
  return html`<li><div class="ap-falta"><span><b>${objeto(x.objeto)}</b> <span class="faint">${x.veces} ${x.veces === 1 ? "escena" : "escenas"}</span></span>
      ${x.toca && !abierto ? html`<button class="btn peq prim" disabled=${!!no} title=${no || ""} onClick=${() => ponAbierto(true)}>Modelar</button>` : ""}
      ${x.toca && !no ? "" : html`<button class="btn peq fant" onClick=${() => copia(x)}>Copiar encargo</button>`}</div>
    ${abierto ? html`<form class="ap-pide" onSubmit=${va}>
      <input class="entrada" value=${texto} maxlength="400" placeholder="Cómo lo quieres, si importa: de metal, con asa" aria-label=${`Cómo quieres ${objeto(x.objeto)}`} autocomplete="off" onInput=${(e) => ponTexto(e.target.value)} />
      <button type="submit" class="btn peq prim">Empezar</button>
      <small class="muted">Claude lo modela y repasa sus fotos: de 2 a 6 consultas, que gastan de tu cupo. No entra en la librería hasta que lo apruebes.</small>
      <button type="button" class="btn peq fant" onClick=${() => ponAbierto(false)}>Cancelar</button><button type="button" class="btn peq fant" onClick=${() => copia(x)}>Copiar encargo, para hacerlo a mano</button></form>` : ""}</li>`;
}

/** Uno que se está haciendo, que espera el visto bueno o que no ha salido. */
function Modelo({ x, haz }) {
  const [cual, ponCual] = useState("frente");
  const [texto, ponTexto] = useState("");
  const [ocupado, ponOcupado] = useState(false);
  const va = async (d, dice) => { ponOcupado(true); const ok = await haz({ objeto: x.objeto, ...d }, dice); ponOcupado(false); return ok; };
  const corrige = async (e) => { e.preventDefault(); if (await va({ accion: "corregir", texto })) ponTexto(""); };
  const foto = (f) => `/api/objetos/${x.objeto}/${f}?v=${x.version}`, trabaja = x.estado === "trabajando";
  return html`<li class="ap-modelo">
    <div class="ap-falta"><span><b>${objeto(x.objeto)}</b> ${x.tamano ? html`<span class="faint">${metros(x.tamano)} · ${x.piezas} ${x.piezas === 1 ? "pieza" : "piezas"}</span>` : ""}</span>
      <span class=${"chip peq" + (x.estado === "espera" ? " si" : "")} role="status">${x.estado === "fallo" ? "No ha salido" : x.dice}${trabaja ? "…" : ""}</span></div>
    ${x.version ? html`<img class="ap-vista" src=${foto(cual)} alt=${`${objeto(x.objeto)}, ${VISTAS.find(([k]) => k === cual)[1].toLowerCase()}`} />
      <div class="ap-minis">${VISTAS.map(([k, t]) => html`<button type="button" class=${k === cual ? "si" : ""} aria-pressed=${k === cual} onClick=${() => ponCual(k)}><img src=${foto(k)} alt="" loading="lazy" /><span>${t}</span></button>`)}</div>
      ${cual === "tamano" ? html`<small class="faint">Al lado de ${x.junto_a === "lata" ? "una lata de refresco" : "un maniquí de 1,70 m"}.</small>` : ""}` : ""}
    ${x.estado === "fallo" ? html`<small class="err">${x.dice}</small>` : x.nota && !trabaja ? html`<small class="muted">${x.nota}</small>` : ""}
    ${!trabaja && x.avisos?.length ? html`<small class="err">${x.avisos.join(". ")}</small>` : ""}
    ${trabaja ? "" : x.estado === "espera" ? html`<form class="ap-pide" onSubmit=${corrige}>
        <input class="entrada" value=${texto} maxlength="400" placeholder="Más ancho por arriba; el asa, de alambre" aria-label="Qué cambiarle" autocomplete="off" onInput=${(e) => ponTexto(e.target.value)} />
        <button type="submit" class="btn peq" disabled=${ocupado || !texto.trim()}>Corregir</button></form>
      <div class="ap-acciones"><button class="btn peq prim" disabled=${ocupado} onClick=${() => va({ accion: "aprobar" }, "En la librería: las escenas nuevas ya lo encuentran")}>Aprobar</button>
        <button class="btn peq fant" disabled=${ocupado} onClick=${() => va({ accion: "descartar" }, "Descartado")}>Descartar</button>
        <span class="faint">${x.consultas} ${x.consultas === 1 ? "consulta" : "consultas"} a Claude</span></div>`
      : html`<div class="ap-acciones"><button class="btn peq prim" disabled=${ocupado} onClick=${() => va({ accion: "modelar" })}>Volver a intentarlo</button>
        <button class="btn peq fant" disabled=${ocupado} onClick=${() => va({ accion: "descartar" }, "Descartado")}>Descartar</button></div>`}</li>`;
}

/** Lo que recuerda el 3D realista. Mientras no se haya montado ninguna escena, no ocupa sitio. */
function Realista({ ctx }) {
  const { datos } = useDatos(ctx, "/api/generaciones");
  const [propio, ponD] = useState(null);
  const [todas, ponTodas] = useState(false);
  const d = propio || datos;
  useEffect(() => {                                    // mientras se modela algo, se mira cada 4 s
    if (!d?.modelos?.some((x) => x.estado === "trabajando")) return;
    const t = setTimeout(() => ctx.api("/api/generaciones").then(ponD, () => ponD({ ...d })), 4000);
    return () => clearTimeout(t);
  }, [d]);
  if (!d || !d.resumen.generaciones) return "";
  const r = d.resumen, t = r.tendencia, enTaller = d.modelos.filter((x) => x.estado !== "aprobado"), hechos = d.modelos.filter((x) => x.estado === "aprobado");
  const faltan = d.por_modelar.filter((x) => !enTaller.some((m) => m.objeto === x.objeto));
  const modela = async (cuerpo, dice) => { try { ponD(await ctx.api("/api/objetos", cuerpo)); if (dice) ctx.aviso(dice, "done"); return true; } catch (e) { ctx.aviso(e.message, "err"); return false; } };
  const saca = async (x) => { if (await ctx.pregunta(`¿Quitar «${objeto(x.objeto)}» de la librería?`, "Las escenas nuevas que lo pidan volverán a poner un bulto.", "Quitar", true)) modela({ accion: "quitar", objeto: x.objeto }, "Quitado"); };
  const opina = async (cuerpo, dice) => { try { ponD(await ctx.api("/api/generaciones", cuerpo)); ctx.aviso(dice, "done"); } catch (e) { ctx.aviso(e.message, "err"); } };
  const copia = async (x) => { try { await navigator.clipboard.writeText(x.encargo); ctx.aviso("Encargo copiado", "done"); } catch { ctx.aviso("No se pudo copiar: `python herramientas/memoria.py encargo " + x.objeto + "`", "err"); } };
  return html`<div class="tarjeta pad">
      <div class="titulo-sec"><h2>Escenas de 3D realista</h2><span class="chip peq">${r.tipos.escena.veces} ${r.tipos.escena.veces === 1 ? "escena" : "escenas"}</span></div>
      <p class="muted">Lo que apruebas se vuelve a usar en las escenas que pidan algo parecido; lo que rechazas no se repite.</p>
      <div class="ap-cuentas">
        ${r.reutilizado != null ? html`<div><b>${r.reutilizado} %</b>de lo que piden ya estaba hecho</div>` : ""}
        ${r.ahorrado_s >= 60 ? html`<div><b>${seg(r.ahorrado_s)}</b>de render y montaje ahorrados</div>` : ""}
        ${t.antes_s != null ? html`<div><b>${String(t.antes_s).replace(".", ",")} s → ${String(t.ahora_s).replace(".", ",")} s</b>por cada cosa que pide una escena, al principio y ahora</div>` : ""}
      </div>
      ${d.escenas.length ? html`<ul class="ap-escenas ap-lista">${d.escenas.slice(0, todas ? 24 : 6).map((x) => html`<${Escena} key=${x.id} x=${x} opina=${opina} />`)}</ul>
        ${d.escenas.length > 6 && !todas ? html`<p><button class="btn peq fant" onClick=${() => ponTodas(true)}>Ver ${d.escenas.length - 6} más</button></p>` : ""}` : html`<p class="muted">Aún no hay escenas.</p>`}
    </div>
    <div class="ap-rejilla">
      <div class="tarjeta pad"><div class="titulo-sec"><h2>Objetos por modelar</h2></div>
        ${faltan.length + enTaller.length ? html`<p class="muted">Las escenas los piden y no existen: salen como un bulto. Con ${r.umbral} escenas o más se puede modelar${d.no_modela ? html`. <span class="err">${d.no_modela}</span>` : "."}</p>
          <ul class="ap-lista">${enTaller.map((x) => html`<${Modelo} key=${x.objeto} x=${x} haz=${modela} />`)}
            ${faltan.map((x) => html`<${Falta} key=${"f-" + x.objeto} x=${x} no=${d.no_modela} haz=${modela} copia=${copia} />`)}</ul>`
          : html`<p class="muted">No falta ninguno: todo lo que han pedido las escenas está modelado.</p>`}
        ${hechos.length ? html`<p class="ap-hechos"><span class="faint">Modelados aquí:</span> ${hechos.map((x) => html`<span class="chip peq">${objeto(x.objeto)}<button type="button" aria-label=${`Quitar ${objeto(x.objeto)} de la librería`} onClick=${() => saca(x)}>×</button></span>`)}</p>` : ""}
        ${d.por_aprender?.length ? html`<h3 class="ap-sub">Lo que aún no sabe hacer</h3>
          <p class="muted">Lo piden las indicaciones y sale lo más parecido.</p>
          <ul class="ap-lista">${d.por_aprender.map((x) => html`<li class="ap-falta"><span><b>${x.dice}</b> <span class="faint">${x.que} · ${x.veces} ${x.veces === 1 ? "escena" : "escenas"}</span></span></li>`)}</ul>` : ""}</div>
      <div class="tarjeta pad"><div class="titulo-sec"><h2>Climas y trabajos validados</h2></div>
        ${d.plantillas.length ? html`<ul class="ap-lista">${d.plantillas.map((x) => html`<li class="ap-falta"><span><b>${x.nombre.replace(/_/g, " ")}</b> <span class="faint">${x.escenas} ${x.escenas === 1 ? "escena aprobada" : "escenas aprobadas"} · usado ${x.usada || 0} ${x.usada === 1 ? "vez" : "veces"}</span></span>
            <button class="btn peq fant" onClick=${() => opina({ accion: "olvidar", nombre: x.nombre }, "Olvidado")}>Olvidar</button></li>`)}</ul>`
          : html`<p class="muted">Salen de las escenas que apruebas: su lluvia, su barro y su luz completan las que pidan un clima parecido, y un hoyo o una zanja se repiten con las mismas medidas y el mismo ritmo.</p>`}</div>
    </div>`;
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
    <div class="tarjeta pad">
      <div class="titulo-sec"><h2>De dónde sale cada pieza del decorado 3D</h2></div>
      ${Object.entries(d.origenes_como).map(([k, que]) => { const l = d.origenes.filter((x) => x.como === k); return l.length ? html`<div class="ap-grupo"><div class="mm-cab">${que[0].toUpperCase() + que.slice(1)} · ${l.length}</div>
        ${k === "material" ? html`<details><summary class="muted">Ver cuáles</summary><p class="muted">${l.map((x) => x.dice).join(", ")}</p></details>`
          : html`<ul class="ap-origen">${l.map((x) => html`<li><b>${x.dice}</b>${x.de ? html` <span class="chip peq">de «${x.de}»</span>` : ""} <small class="muted">${x.cambios || x.donde}</small></li>`)}</ul>`}</div>` : ""; })}
    </div>
    <${Realista} ctx=${ctx} />
  </section>`;
}

export const { monta, desmonta } = vista(Aprendizaje);
