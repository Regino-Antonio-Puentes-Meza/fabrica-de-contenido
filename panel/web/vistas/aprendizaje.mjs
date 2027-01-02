// Aprendizaje (plan de trabajo, F3): lo que la fábrica aprende de cada vídeo para que el siguiente cueste menos y tarde menos. Arriba se elige el estilo, «3D animado»
// o «3D realista» (y 2D, si hay algo suyo), y todo lo de abajo es solo de ese: si de verdad ahorra, las lecciones (con el paso del vídeo en el que ayudan, que
// también es un filtro), las piezas para reutilizar, lo que se pide al motor y, en el animado, de qué está hecho el decorado. Todo se puede eliminar, de una en una o
// varias a la vez. Los datos, de /api/aprendizaje (herramientas/aprendizaje.py); las escenas de Blender, en aprendizaje_realista.mjs.
import { html, vista, useState, useEffect, useDatos, llano } from "./base.mjs";
import { Ico, coma, min, usd, plural, dia, Fichas, Busca, usePagina, Paginas, useElegidas, Elegir, Marca, Elegidas, Medidor, Quitar, DeCerca } from "./aprendizaje_comun.mjs";
import { Realista } from "./aprendizaje_realista.mjs";

const ESTILOS = { "3d": ["3D animado", "Los muñecos y su mundo de dibujos", "cubo"], realista: ["3D realista", "Personas casi de verdad, en Blender", "camara"], "2d": ["2D", "Los dibujos de siempre", "pluma"] };
const PASOS = [[1, "Historia", "libro"], [2, "Guion", "pluma"], [3, "Voz", "mic"], [4, "Planos", "film"], [5, "Escena", "cubo"], [6, "Sonido", "musica"], [7, "Crítica", "ojo"], [8, "Máster", "check"]];
const ESTADO = { propuesta: "Por decidir", activa: "Activas", retirada: "Retiradas", caducada: "Caducadas" };
const UNA = { propuesta: "Por decidir", activa: "Activa", retirada: "Retirada", caducada: "Caducada" };
const MOTIVO = { "la aprobó el dueño": "la activaste tú", "la retiró el dueño": "la retiraste tú", "vuelta a proponer por el dueño": "la volviste a proponer tú" };
const VOCES = { narrador: "con narrador", dialogo: "con diálogo", dialogo_narrador: "con diálogo y narrador" };
const TIPO = { plato: ["Plató", "Platós", "cubo"], acto: ["Acto", "Actos", "film"], reparto: ["Reparto", "Repartos", "usuario"] };
const MEDIDAS = [
  { k: "minutos", t: "Tiempo por vídeo", f: min, menos: true, mas: "más", pie: "Minutos de trabajo del director, sin contar el render." },
  { k: "api_usd", t: "Gasto de Claude", f: usd, menos: true, mas: "más", pie: "A precio de API: sirve para comparar unos vídeos con otros, no es lo que pagas con tu plan." },
  { k: "nota", t: "Nota de la crítica", f: (x) => (x == null ? "—" : coma(x)), menos: false, pie: "La media de las notas que le pone el crítico, de 0 a 10." },
];
const sirve = (x, estilo) => (Array.isArray(x.para) ? !x.para.length || x.para.includes(estilo) : !x.para || x.para === estilo);      // sin estilo dicho, a todos

// ---- ¿ahorra?

/** Las marcas del eje: números redondos, y como mucho cinco. */
function marcas(k, tope) {
  if (k === "nota") return [0, 5, 10];
  const pasos = k === "minutos" ? [5, 10, 15, 30, 60, 120, 240, 480, 960] : [0.25, 0.5, 1, 2, 5, 10, 20, 50, 100, 200], p = pasos.find((x) => tope / x <= 4) || tope / 4;
  return Array.from({ length: Math.max(1, Math.ceil(tope / p)) + 1 }, (_, i) => i * p);
}

/** Una columna por vídeo, del más antiguo al último, y la raya de cómo eran los primeros. Con el ratón o con las flechas se lee cada uno. */
function Columnas({ filas, m, base }) {
  const [i, pon] = useState(null), xs = filas.filter((f) => f[m.k] != null).slice(-24);
  if (!xs.length) return html`<p class="muted ap-hueco">Ninguno de estos vídeos tiene ${m.k === "nota" ? "nota de la crítica" : "este dato"} todavía.</p>`;
  const ms = marcas(m.k, Math.max(...xs.map((f) => f[m.k]), base || 0)), alto = ms[ms.length - 1], x = xs[i], eje = (v) => (m.k === "api_usd" ? `${String(v).replace(".", ",")} $` : m.k === "nota" || !v ? v : min(v));
  const tecla = (e) => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!d) return; e.preventDefault(); pon(i == null ? (d > 0 ? 0 : xs.length - 1) : Math.max(0, Math.min(xs.length - 1, i + d))); };
  return html`<div class="ap-grafica">
    <div class="ap-plano" tabindex="0" role="group" aria-label=${`${m.t}, ${plural(xs.length, "vídeo", "vídeos")}. Muévete con las flechas.`} onKeyDown=${tecla} onBlur=${() => pon(null)} onMouseLeave=${() => pon(null)}>
      ${ms.map((v) => html`<span class="ap-raya" key=${v} style=${`bottom:${(100 * v) / alto}%`}><i>${eje(v)}</i></span>`)}
      <div class="ap-barras">${xs.map((f, j) => html`<span key=${f.video} class=${"ap-barra" + (j === i ? " si" : "")} onMouseEnter=${() => pon(j)}><i style=${`height:${Math.max(1.5, (100 * f[m.k]) / alto)}%`}></i></span>`)}</div>
      ${base ? html`<span class="ap-ref" style=${`bottom:${(100 * base) / alto}%`}><i>Los primeros: ${m.f(base)}</i></span>` : ""}
      ${x ? html`<div class="ap-globo" role="status" style=${`left:${(100 * (i + 0.5)) / xs.length}%;bottom:${(100 * x[m.k]) / alto}%`} data-lado=${i / xs.length > 0.7 ? "izq" : i / xs.length < 0.3 ? "der" : ""}><b>${m.f(x[m.k])}</b><span>${x.video}</span><span>${dia(x.fecha)}</span></div>` : ""}
    </div>
    <div class="ap-fechas"><span>${dia(xs[0].fecha)}</span>${xs.length > 1 ? html`<span>${dia(xs[xs.length - 1].fecha)}</span>` : ""}</div></div>`;
}

/** Cuánto cambia una medida desde los primeros vídeos, y si eso es bueno. */
function Cambio({ c, m }) {
  if (!c || c.cambio == null) return "";
  const igual = Math.abs(c.cambio) < 1, bien = igual || c.cambio < 0 === m.menos;
  return html`<em class=${igual ? "" : bien ? "baja" : "sube"}>${igual ? "Igual" : `${c.cambio < 0 ? "▼" : "▲"} ${coma(Math.abs(c.cambio), 0)} %`}</em>`;
}

function Ahorra({ d, estilo }) {
  const t = d.tendencias[estilo] || {}, ms = Object.keys(t).sort((a, b) => t[b].videos - t[a].videos);
  const [modelo, ponModelo] = useState(""), [k, ponK] = useState("minutos");
  const cual = ms.includes(modelo) ? modelo : ms[0], x = t[cual], m = MEDIDAS.find((y) => y.k === k);
  if (!x) return html`<div class="tarjeta pad ap-ahorra"><h2>Aún no hay ningún vídeo medido en ${ESTILOS[estilo][0]}</h2>
    <p class="muted">Cuando termines el primero, aquí verás cuánto tarda y cuánto gasta. Con seis, si los últimos salen mejor que los primeros.</p></div>`;
  const filas = d.metricas.filter((f) => f.estilo === estilo && f.modelo === cual), ultima = (q) => filas.filter((f) => f[q] != null).slice(-1)[0]?.[q], c = x.minutos?.cambio;
  return html`<div class="tarjeta pad ap-ahorra">
    <div class="titulo-sec"><h2>${c == null ? "Todavía son pocos vídeos para comparar" : Math.abs(c) < 1 ? "Los vídeos tardan lo mismo que los primeros" : `Cada vídeo tarda un ${coma(Math.abs(c), 0)} % ${c < 0 ? "menos" : "más"} que los primeros`}</h2>
      ${ms.length > 1 ? html`<${Fichas} de="Modelo" va=${cual} pon=${ponModelo} l=${ms.map((y) => [y, d.modelos[y] || y, t[y].videos])} />` : html`<span class="chip">${d.modelos[cual] || cual}</span>`}</div>
    <div class="ap-dos"><div class="ap-medidas" role="group" aria-label="Qué se mira">${MEDIDAS.map((y) => html`<button type="button" key=${y.k} class=${"ap-medida" + (y.k === k ? " si" : "")} aria-pressed=${y.k === k} onClick=${() => ponK(y.k)}>
      <small>${y.t}</small><b>${y.f(x[y.k]?.ahora ?? ultima(y.k))}</b><span><${Cambio} c=${x[y.k]} m=${y} />${x[y.k] ? ` antes, ${y.f(x[y.k].base)}` : x.videos < 6 ? `Faltan ${6 - x.videos} para comparar` : ultima(y.k) == null ? "Sin notas" : ""}</span></button>`)}</div>
    <${Columnas} filas=${filas} m=${m} base=${x[k]?.base} /></div>
    <details class="ap-datos"><summary>Ver los datos en una tabla</summary><div><table class="tabla"><thead><tr><th>Vídeo</th><th>Día</th>${MEDIDAS.map((y) => html`<th class="der" key=${y.k}>${y.t}</th>`)}</tr></thead>
      <tbody>${[...filas].reverse().map((f) => html`<tr key=${f.video}><td><a href=${"#/v/" + f.video}>${f.video}</a></td><td>${dia(f.fecha)}</td>${MEDIDAS.map((y) => html`<td class="der num" key=${y.k}>${y.f(f[y.k])}</td>`)}</tr>`)}</tbody></table></div></details>
    <small class="faint">${m.pie}${x[k] ? " Se comparan los cinco primeros vídeos con los cinco últimos." : ""}</small></div>`;
}

/** Los vídeos terminados que aún no ha mirado nadie, y quién activa las lecciones mientras son pocos. Cuando no hay nada de eso, no ocupa sitio. */
function Analista({ d, estilo, analiza }) {
  const sin = d.sin_analizar.filter((n) => d.estilos[n] === estilo), p = usePagina(sin, 4);
  if (!sin.length && !d.manual && !d.ultimo) return "";
  return html`<div class="ap-analista">
    ${d.manual ? html`<div class="tarjeta pad"><h2>De momento, las lecciones las activas tú</h2><div class="ap-va"><${Medidor} va=${d.analizados} de=${d.manual_hasta} dice="Vídeos analizados" /><b>${d.analizados} de ${d.manual_hasta} vídeos</b></div>
        <p class="muted">Así ves qué propone el analista. Con ${d.manual_hasta} vídeos analizados, contando todos los estilos, se activarán solas las que confirmen ${d.confirma}.</p></div>` : ""}
    ${sin.length || d.ultimo ? html`<div class="tarjeta pad">${sin.length ? html`<h2>${plural(sin.length, "vídeo sin analizar", "vídeos sin analizar")}</h2><ul class="ap-sin">${p.trozo.map((n) => html`<li key=${n}><a href=${"#/v/" + n}>${n}</a>
        ${d.analizando === n ? html`<span class="muted"><span class="giro"></span> Analizando</span>` : html`<button type="button" class="btn peq" disabled=${!!d.analizando} onClick=${() => analiza(n)}>Analizar</button>`}</li>`)}</ul>
        <${Paginas} p=${p} de="los vídeos sin analizar" corta />
        <small class="muted">De uno en uno. Cada análisis gasta un poco de tu cupo de Claude.</small>` : html`<h2>El último análisis</h2>`}
    ${d.ultimo ? html`<small class=${d.ultimo.ok ? "muted" : "err"}>${d.ultimo.video}: ${d.ultimo.dice || (d.ultimo.ok ? "analizado" : "no salió")}</small>` : ""}</div>` : ""}</div>`;
}

// ---- las lecciones

/** Los ocho pasos de un vídeo con cuántas lecciones hay de cada uno: se ve dónde aprende más la fábrica, y pulsando uno se queda con las suyas. */
function Pasos({ l, va, pon }) {
  const n = (p) => l.filter((x) => (x.cuando?.puerta || 0) === p).length, tope = Math.max(1, ...PASOS.map(([p]) => n(p)), n(0));
  return html`<div class="ap-pasos" role="group" aria-label="Filtrar por el paso del vídeo">${[...PASOS, ...(n(0) ? [[0, "Todo el vídeo", "capas"]] : [])].map(([p, t, i]) => html`<button type="button" key=${p} class=${"ap-paso" + (va === p ? " si" : "") + (n(p) ? "" : " vacio")}
    aria-pressed=${va === p} disabled=${!n(p) && va !== p} aria-label=${`${t}: ${plural(n(p), "lección", "lecciones")}`} onClick=${() => pon(va === p ? null : p)}>
    <span class="ap-col"><b>${n(p) || ""}</b><i style=${`height:${n(p) ? 8 + (38 * n(p)) / tope : 2}px`}></i></span><${Ico} n=${i} /><span>${t}</span></button>`)}</div>`;
}

function Leccion({ x, d, e, decide, elimina, ocupado }) {
  const c = x.cuando || {}, paso = PASOS.find(([p]) => p === c.puerta), ambito = [x.para ? "" : "Todos los estilos", c.nicho, c.idioma, VOCES[c.modo_voces] || c.modo_voces, c.contenido].filter(Boolean);
  const porque = MOTIVO[x.motivo] || (/^confirmada en/.test(x.motivo || "") ? "se activó sola" : x.motivo), sola = x.estado === "propuesta" && !d.manual && x.veces < d.confirma;
  return html`<li class=${`ap-leccion ${x.estado}` + (e.tiene(x.id) ? " elegida" : "")}>
    <div class=${"ap-cab" + (e.eligiendo ? " marcable" : "")}><span class="ap-de"><${Ico} n=${paso ? paso[2] : "capas"} />${paso ? paso[1] : "Todo el vídeo"}</span><span class=${"chip peq ap-estado " + x.estado}>${UNA[x.estado]}</span>
      ${e.eligiendo ? "" : html`<${Quitar} dice="Eliminar la lección" ocupado=${ocupado} haz=${() => elimina([x.id])} />`}</div>
    <p>${x.texto}</p>${x.evidencia ? html`<small class="muted">${x.evidencia}</small>` : ""}
    <div class="ap-meta">${ambito.map((t) => html`<span class="chip peq" key=${t}>${t}</span>`)}<span class="faint" title=${(x.videos || []).join(", ")}>${x.veces === 1 ? "Salió en 1 vídeo" : `Confirmada en ${x.veces} vídeos`}${porque ? `; ${porque}` : ""}</span></div>
    ${e.eligiendo ? "" : html`<div class="ap-acciones">
      ${x.estado === "propuesta" ? html`<button type="button" class="btn peq prim" disabled=${ocupado} onClick=${() => decide([x.id], "aprobar")}>Activar</button>` : ""}
      ${["propuesta", "activa"].includes(x.estado) ? html`<button type="button" class="btn peq" disabled=${ocupado} onClick=${() => decide([x.id], "retirar")}>Retirar</button>` : html`<button type="button" class="btn peq" disabled=${ocupado} onClick=${() => decide([x.id], "proponer")}>Volver a proponer</button>`}
      ${sola ? html`<small class="faint">Se activa sola si otro vídeo la confirma</small>` : ""}</div>`}
    <${Marca} e=${e} id=${x.id} dice=${x.texto} /></li>`;
}

function Lecciones({ d, estilo, decide, elimina, ocupado }) {
  const [que, ponQue] = useState(""), [paso, ponPaso] = useState(null), [busca, ponBusca] = useState("");
  const suyas = d.lecciones.filter((x) => sirve(x, estilo)), q = llano(busca.trim());
  const deTexto = suyas.filter((x) => !q || llano(`${x.texto} ${x.evidencia || ""} ${Object.values(x.cuando || {}).join(" ")} ${(x.videos || []).join(" ")}`).includes(q));
  const delEstado = deTexto.filter((x) => !que || x.estado === que), salen = delEstado.filter((x) => paso == null || (x.cuando?.puerta || 0) === paso);
  const p = usePagina(salen, [9, 6], `${que}/${paso}/${q}`), e = useElegidas(salen.map((x) => x.id), p.trozo.map((x) => x.id)), cuantas = (k) => deTexto.filter((x) => x.estado === k).length;
  return html`<section class="ap-bloque"><div class="titulo-sec"><h2>Lecciones</h2><${Elegir} e=${e} hay=${salen.length} /></div>
    <p class="muted">Las activas las recibe el director de cada vídeo nuevo.${d.manual ? "" : ` Una se activa sola cuando la confirman ${d.confirma} vídeos, y se retira si los empeora.`} Pulsa un paso para quedarte con las suyas.</p>
    ${suyas.length ? html`<${Pasos} l=${delEstado} va=${paso} pon=${ponPaso} />
      <div class="ap-filtros"><${Busca} va=${busca} pon=${ponBusca} pista="Buscar una lección" />
        <${Fichas} de="Filtrar por estado" va=${que} pon=${ponQue} l=${[["", "Todas", deTexto.length], ...Object.entries(ESTADO).map(([k, t]) => [k, t, cuantas(k)])]} /></div>
      ${salen.length ? html`<ul class="ap-lecciones" ref=${p.lista}>${p.trozo.map((x) => html`<${Leccion} key=${x.id} x=${x} d=${d} e=${e} decide=${decide} elimina=${elimina} ocupado=${ocupado} />`)}</ul>
          <${Paginas} p=${p} de="las lecciones" />`
        : html`<p class="ap-hueco muted">Ninguna con esos filtros. <button type="button" class="btn peq" onClick=${() => { ponQue(""); ponPaso(null); ponBusca(""); }}>Quitar los filtros</button></p>`}
      <${Elegidas} e=${e} ocupado=${ocupado} haz=${[["Activar", "prim", (ids) => decide(ids, "aprobar")], ["Retirar", "", (ids) => decide(ids, "retirar")], ["Eliminar", "peligro", elimina]]} />`
      : html`<p class="ap-hueco muted">Aún no hay ninguna de ${ESTILOS[estilo][0]}. Las saca el analista al terminar cada vídeo: qué hacer distinto, en qué paso y por qué.</p>`}</section>`;
}

// ---- las piezas para reutilizar

const fotoDe = (p) => (p.foto ? `/api/aprendizaje/foto/${p.id}` : "");

function Piezas({ d, estilo, elimina, ocupado }) {
  const [tipo, ponTipo] = useState(""), [busca, ponBusca] = useState(""), [abierta, ponAbierta] = useState("");
  const suyas = d.biblioteca.filter((x) => sirve(x, estilo)), q = llano(busca.trim());
  const deTexto = suyas.filter((x) => !q || llano(`${x.nombre} ${x.video} ${x.nicho || ""} ${x.por_que || ""}`).includes(q)), salen = deTexto.filter((x) => !tipo || x.tipo === tipo);
  const p = usePagina(salen, [12, 8], `${tipo}/${q}`), e = useElegidas(salen.map((x) => x.id), p.trozo.map((x) => x.id)), x = suyas.find((y) => y.id === abierta), tipos = Object.keys(TIPO).filter((k) => suyas.some((y) => y.tipo === k));
  if (!suyas.length && estilo === "realista") return "";      // las suyas son las escenas de arriba
  return html`<section class="ap-bloque"><div class="titulo-sec"><h2>Piezas para reutilizar</h2><${Elegir} e=${e} hay=${salen.length} /></div>
    <p class="muted">Salieron bien en un vídeo. El director de los siguientes las copia en vez de empezar de cero.</p>
    ${suyas.length > 3 || tipos.length > 1 ? html`<div class="ap-filtros"><${Busca} va=${busca} pon=${ponBusca} pista="Buscar una pieza" />
      ${tipos.length > 1 ? html`<${Fichas} de="Filtrar por tipo" va=${tipo} pon=${ponTipo} l=${[["", "Todas", deTexto.length], ...tipos.map((k) => [k, TIPO[k][1], deTexto.filter((y) => y.tipo === k).length])]} />` : ""}</div>` : ""}
    ${salen.length ? html`<ul class="ap-piezas" ref=${p.lista}>${p.trozo.map((y) => html`<li key=${y.id} class=${"ap-pieza" + (e.tiene(y.id) ? " elegida" : "")}>
        <button type="button" class="ap-abre" onClick=${() => ponAbierta(y.id)}><span class="ap-foto">${y.foto ? html`<img src=${fotoDe(y)} alt="" loading="lazy" />` : html`<${Ico} n=${TIPO[y.tipo]?.[2] || "cubo"} />`}</span><b>${y.nombre.replace(/[_-]/g, " ")}</b><small class="muted">${TIPO[y.tipo]?.[0] || y.tipo} de ${y.video}</small></button>
        ${e.eligiendo ? "" : html`<${Quitar} dice=${`Eliminar ${y.nombre}`} ocupado=${ocupado} haz=${() => elimina([y.id], fotoDe(y))} />`}<${Marca} e=${e} id=${y.id} dice=${y.nombre} /></li>`)}</ul><${Paginas} p=${p} de="las piezas" />`
      : html`<p class="ap-hueco muted">${suyas.length ? "Ninguna con ese filtro." : "Todavía no hay ninguna. Entran solas cuando un plató, un acto o un reparto pasa la crítica sin cambios grandes."}</p>`}
    <${Elegidas} e=${e} ocupado=${ocupado} haz=${[["Eliminar", "peligro", (ids) => elimina(ids)]]} />
    ${x ? html`<${DeCerca} titulo=${x.nombre.replace(/[_-]/g, " ")} foto=${fotoDe(x)} icono=${TIPO[x.tipo]?.[2] || "cubo"} cierra=${() => ponAbierta("")}>
      ${x.por_que ? html`<p>${x.por_que}</p>` : ""}<dl class="mp-fijo"><dt>Qué es</dt><dd>${TIPO[x.tipo]?.[0] || x.tipo}</dd><dt>De qué vídeo</dt><dd><a href=${"#/v/" + x.video}>${x.video}</a></dd>${x.nicho ? html`<dt>Tema</dt><dd>${x.nicho}</dd>` : ""}<dt>Guardada</dt><dd>${dia(x.fecha)}</dd></dl>
      <div class="es-acciones"><button type="button" class="btn peq peligro" disabled=${ocupado} onClick=${async () => { if (await elimina([x.id], fotoDe(x))) ponAbierta(""); }}>Eliminar</button></div><//>` : ""}</section>`;
}

// ---- lo que se pide al motor, y de qué está hecho el decorado

function Motor({ d, estilo, elimina, ocupado }) {
  const l = d.motor.filter((x) => sirve(x, estilo)), tope = Math.max(1, ...l.map((x) => x.veces)), p = usePagina(l, 6);
  return html`<div class="tarjeta pad"><h2>Lo que aún no sabe hacer el motor</h2>
    ${l.length ? html`<p class="muted">Lo que han pedido los vídeos, lo más repetido primero.</p><ol class="ap-motor" start=${p.pag * p.por + 1}>${p.trozo.map((x) => html`<li key=${x.id}><span>${x.pide}</span><b class="num">${x.veces}</b><${Quitar} dice="Quitar de la lista" ocupado=${ocupado} haz=${() => elimina([x.id])} /><i style=${`width:${(100 * x.veces) / tope}%`}></i></li>`)}</ol>
        <${Paginas} p=${p} de="lo que aún no sabe hacer el motor" corta />`
      : html`<p class="muted">Nada pendiente. Aquí sale lo que un vídeo necesitó y no se pudo hacer.</p>`}</div>`;
}

const ORIGEN = { desde_cero: ["Hechas desde cero", "cero"], heredada: ["Con la forma del 3D realista", "heredada"], material: ["Con su forma de antes y material nuevo", "antes"] };

function Decorado({ d }) {
  const [va, pon] = useState(""), [busca, ponBusca] = useState(""), de = (k) => d.origenes.filter((x) => x.como === k), total = d.origenes.length, q = llano(busca.trim());
  const l = d.origenes.filter((x) => (va ? x.como === va : !!q) && (!q || llano(x.dice).includes(q))), p = usePagina(l, [12, 8], `${va}/${q}`), nuevas = total - de("material").length;
  return html`<div class="tarjeta pad ap-decorado"><h2>${nuevas} de ${total} piezas del decorado ya tienen forma nueva</h2>
    <div class="ap-tira" role="img" aria-label=${Object.keys(ORIGEN).map((k) => `${ORIGEN[k][0]}: ${de(k).length}`).join("; ")}>${Object.keys(ORIGEN).map((k) => (de(k).length ? html`<i key=${k} class=${ORIGEN[k][1] + (va && va !== k ? " lejos" : "")} style=${`flex-grow:${de(k).length}`}></i>` : ""))}</div>
    <div class="ap-leyenda" role="group" aria-label="Ver cuáles son">${Object.entries(ORIGEN).map(([k, [t, c]]) => html`<button type="button" key=${k} class=${va === k ? "si" : ""} aria-pressed=${va === k} onClick=${() => pon(va === k ? "" : k)}><i class=${c}></i><b class="num">${de(k).length}</b>${t}</button>`)}</div>
    <${Busca} va=${busca} pon=${ponBusca} pista="Buscar una pieza: casa, árbol, farola" />
    ${l.length ? html`<ul class="ap-origen" ref=${p.lista}>${p.trozo.map((x) => html`<li key=${x.pieza + x.donde}><b>${x.dice}</b>${x.como === "material" ? "" : html`<small class="muted">${x.de ? `De «${x.de}»: ` : ""}${x.cambios || x.donde}</small>`}</li>`)}</ul><${Paginas} p=${p} de="las piezas del decorado" corta />` : va || q ? html`<p class="muted">Ninguna se llama así.</p>` : ""}</div>`;
}

// ---- la pantalla

const guardado = { lee: () => { try { return localStorage.getItem("aprendizaje-estilo") || ""; } catch { return ""; } }, pon: (x) => { try { localStorage.setItem("aprendizaje-estilo", x); } catch { /* sin sitio donde guardarlo, se vuelve a elegir */ } } };

function Aprendizaje({ ctx }) {
  const { cargando, datos, error, recarga } = useDatos(ctx, "/api/aprendizaje", { oir: ["videos"] });
  const [propio, ponD] = useState(null), [ocupado, ponOcupado] = useState(false), [elegido, ponElegido] = useState(guardado.lee);      // `propio`: lo que contesta una acción, hasta que llega una recarga
  useEffect(() => { if (datos) ponD(null); }, [datos]);
  const d = propio || datos;
  useEffect(() => { if (!d?.analizando) return; const t = setTimeout(recarga, 5000); return () => clearTimeout(t); }, [d]);      // mientras el analista trabaja
  if (error && !d) return html`<section><p class="nota">${error}</p></section>`;
  if (cargando || !d) return html`<section><p class="nota">Cargando…</p></section>`;

  const manda = async (cuerpo, dice) => {
    ponOcupado(true);
    try { ponD(await ctx.api("/api/aprendizaje", cuerpo)); ctx.aviso(dice, "done"); return true; } catch (e) { ctx.aviso(e.message, "err"); return false; } finally { ponOcupado(false); }
  };
  const decide = (ids, accion) => manda({ ids, accion }, { aprobar: ids.length > 1 ? `${ids.length} lecciones activadas` : "Lección activada", retirar: ids.length > 1 ? `${ids.length} lecciones retiradas` : "Lección retirada", proponer: "Vuelve a estar por decidir" }[accion]);
  const elimina = (que, uno, varios, txt) => async (ids, foto = "") => await ctx.pregunta(ids.length > 1 ? `¿Eliminar ${ids.length} ${varios}?` : `¿Eliminar ${uno}?`, txt, "Eliminar", true, foto)
    && manda({ accion: "eliminar", que, ids }, ids.length > 1 ? `${ids.length} eliminadas` : "Eliminada");
  const leccion = (ids) => {
    const una = ids.length === 1, general = d.lecciones.some((x) => ids.includes(x.id) && !x.para);
    return elimina("leccion", "esta lección", "lecciones", (!general ? "" : una ? "Vale para todos los estilos, así que desaparece de todos. " : "Las que valen para todos los estilos desaparecen de todos. ")
      + (una ? "Es para siempre: el analista no volverá a proponerla. Si solo quieres que deje de usarse, retírala." : "Es para siempre: el analista no volverá a proponerlas. Si solo quieres que dejen de usarse, retíralas."))(ids);
  };
  const pieza = elimina("pieza", "esta pieza", "piezas", "Se borra para siempre, con su foto. Los vídeos que ya la usaron llevan su copia y no cambian.");
  const motor = elimina("motor", "esto de la lista", "cosas de la lista", "Deja de salir aquí. Si otro vídeo lo necesita, volverá a aparecer.");
  const analiza = async (n) => { try { await ctx.api("/api/aprendizaje", { analizar: n }); ctx.aviso("El analista está mirando el vídeo", "run"); recarga(); } catch (e) { ctx.aviso(e.message, "err"); } };

  const del = (k) => Object.values(d.estilos).filter((x) => x === k).length, hay2d = del("2d") || [...d.lecciones, ...d.biblioteca].some((x) => x.para === "2d"), estilos = ["3d", "realista", ...(hay2d ? ["2d"] : [])];
  const estilo = estilos.includes(elegido) ? elegido : "3d", elige = (k) => { ponElegido(k); guardado.pon(k); };
  const pendientes = (k) => d.lecciones.filter((x) => x.estado === "propuesta" && sirve(x, k)).length + (k === "realista" ? d.escenas.sin_opinar : 0);
  const tecla = (e) => { const i = estilos.indexOf(estilo), j = { ArrowRight: i + 1, ArrowLeft: i - 1 }[e.key]; if (j == null || !estilos[j]) return; e.preventDefault(); elige(estilos[j]); e.currentTarget.children[j].focus(); };
  return html`<section class="ap">
    <header class="ap-titulo"><h1 class="grande">Aprendizaje</h1><p class="muted">Lo que cada vídeo le enseña al siguiente, para que salga mejor, antes y más barato. <a href="#/ayuda/aprendizaje">Cómo funciona</a></p></header>
    <div class="ap-estilos" role="tablist" aria-label="Estilo" onKeyDown=${tecla}>${estilos.map((k) => html`<button type="button" key=${k} role="tab" id=${"ap-t-" + k} aria-controls="ap-panel" aria-selected=${k === estilo} tabindex=${k === estilo ? 0 : -1} class=${"ap-estilo" + (d.portadas[k] ? "" : " lisa")} onClick=${() => elige(k)}>
      ${d.portadas[k] ? html`<img src=${d.portadas[k]} alt="" />` : html`<${Ico} n=${ESTILOS[k][2]} />`}<span class="ap-rotulo"><b>${ESTILOS[k][0]}</b><small>${ESTILOS[k][1]}</small></span>
      ${pendientes(k) ? html`<span class="ap-pend">${pendientes(k)} por decidir</span>` : ""}</button>`)}</div>
    <div id="ap-panel" role="tabpanel" aria-labelledby=${"ap-t-" + estilo} class="ap-panel" key=${estilo}>
      <${Ahorra} d=${d} estilo=${estilo} /><${Analista} d=${d} estilo=${estilo} analiza=${analiza} />
      ${estilo === "realista" ? html`<${Realista} ctx=${ctx} alOpinar=${recarga} />` : ""}
      <${Lecciones} d=${d} estilo=${estilo} decide=${decide} elimina=${leccion} ocupado=${ocupado} />
      <${Piezas} d=${d} estilo=${estilo} elimina=${pieza} ocupado=${ocupado} />
      <div class=${estilo === "3d" ? "ap-rejilla" : ""}>${estilo === "3d" ? html`<${Decorado} d=${d} />` : ""}<${Motor} d=${d} estilo=${estilo} elimina=${motor} ocupado=${ocupado} /></div>
    </div></section>`;
}

export const { monta, desmonta } = vista(Aprendizaje);
