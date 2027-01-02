// Personajes: la galería de los principales (Key, Regi, los muñecos de la casa y los que se guarden) y la pregunta de cada uno nuevo:
// «¿Guardar como personaje principal?». Las personas salen de /api/principales (herramientas/principales.py) y su retrato lo hace
// Blender si este servidor lo tiene; los muñecos, de /api/munecos (herramientas/munecos.py), y su foto la hace el navegador del servidor. Sin
// ella, se ve un dibujo con sus colores (ctx.retrato, de app.js). La ficha de un muñeco está en munecos.mjs, y los que se hacen desde una foto
// tienen su ventana (foto.mjs): las dos usan varias piezas de aquí.
import { html, vista, useState, useEffect, useDatos, GENERO, nombreVoz, Oir } from "./base.mjs";
import { Cercano, FichaMuneco } from "./munecos.mjs";

const ORIGEN = { imagen: "de una imagen", escena: "de una escena", indicaciones: "de una descripción", serie: "de la fábrica" };
const palabras = (s) => String(s || "").replace(/_/g, " ");
export const Cara = ({ ctx, x, grande }) => html`<span class=${"pj-cara" + (grande ? " grande" : "")} dangerouslySetInnerHTML=${{ __html: ctx.retrato(x) }}></span>`;
export const Si = ({ si, pon, nombre }) => html`<span class="interruptor"><input type="checkbox" checked=${si} aria-label=${nombre} onChange=${(e) => pon(e.target.checked)} /><span></span></span>`;

// ---- la voz: una por idioma, porque la de un acento no vale para todos
const LETRA = { mujer: "F", hombre: "M", neutra: "N" };                  // el género de una voz, como lo guarda la ficha y como lo enseña el Estudio
export const idiomaDeAhora = (ctx) => { const S = ctx.estado(); return S.borrador?.idioma || S.ini?.ajustes?.produccion?.idioma || "es-ES"; };
export const nombreIdioma = (ctx, k) => { const i = ctx.estado().ini?.idiomas?.[k]; return i ? `${i.idioma}${i.acento ? ` · ${i.acento}` : ""}` : k; };
const deOtroSexo = (sexo, letra) => (sexo === "mujer" && letra === "M") || (sexo === "hombre" && letra === "F");
const suId = (x) => (x.tipo === "muneco" ? x.id : undefined);          // un muñeco se oye con su tono y su velocidad
/** Las voces que le irían en un idioma, de /api/voces/propone (o /api/munecos/voces); y todas las demás de ese idioma, por género. */
function useVoces(ctx, x, idioma) {
  const { datos, error, cargando } = useDatos(ctx, `/api/${x.tipo === "muneco" ? "munecos/voces" : "voces/propone"}?id=${encodeURIComponent(x.id)}&idioma=${encodeURIComponent(idioma)}`);
  const ini = ctx.estado().ini || {}, info = ini.voces_info?.[idioma] || {}, ya = new Set((datos?.propuestas || []).map((v) => v.nombre));
  const otras = [["F", "Femeninas"], ["M", "Masculinas"], ["N", "Neutras"]].map(([g, t]) => [t, (ini.voces?.[idioma] || []).filter((v) => info[v]?.g === g && !ya.has(v))]).filter(([, l]) => l.length);
  return { cargando, error, propuestas: datos?.propuestas || [], aviso: datos?.aviso || "", otras, letra: (v) => LETRA[(datos?.propuestas || []).find((p) => p.nombre === v)?.genero] || info[v]?.g || "?" };
}
/** Darle una voz de otro género es posible, pero a propósito. */
const confirmaVoz = (ctx, x, voz, letra) => !deOtroSexo(x.sexo, letra) || ctx.pregunta(`¿Que ${x.nombre || x.nombre_sugerido} hable con voz ${GENERO[letra]}?`,
  `«${nombreVoz(voz)}» es una voz ${GENERO[letra]}. Si la eliges se respeta, en todos sus vídeos.`, "Usar esa voz");

/** Elegir su voz en un idioma: las que mejor le van, con el porqué, y las demás del catálogo. */
export function EligeVoz({ ctx, x, idioma, ocupado, pon, cierra }) {
  const v = useVoces(ctx, x, idioma);
  const elige = async (voz) => { if (voz && await confirmaVoz(ctx, x, voz, v.letra(voz))) pon(voz, deOtroSexo(x.sexo, v.letra(voz))); };
  if (v.cargando) return html`<p class="faint">Buscando voces…</p>`;
  return html`<div class="pj-elige">
    ${v.propuestas.length ? html`<ul>${v.propuestas.map((p) => html`<li key=${p.id}><${Oir} idioma=${idioma} voz=${p.nombre} de=${suId(x)} /><span class="nom"><b>${nombreVoz(p.nombre)}</b><small title=${p.ficha}>${p.motivo}</small></span>
      <button type="button" class="btn peq" disabled=${ocupado} onClick=${() => elige(p.nombre)}>Elegir</button></li>`)}</ul>` : html`<p class="muted">${v.error || v.aviso || "No hay ninguna voz para él en ese idioma."}</p>`}
    <div class="pj-fila">${v.otras.length ? html`<select class="entrada" aria-label="Otra voz del catálogo" disabled=${ocupado} value="" onChange=${(e) => { elige(e.target.value); e.target.value = ""; }}>
        <option value="">Otra voz del catálogo…</option>${v.otras.map(([t, l]) => html`<optgroup label=${t}>${l.map((n) => html`<option value=${n}>${nombreVoz(n)}</option>`)}</optgroup>`)}</select>` : ""}
      <button type="button" class="btn peq fant" onClick=${cierra}>Cerrar</button></div></div>`;
}

/** Sus voces: la de cada idioma, oírla, confirmarla, cambiarla o darle la de otro. No tocan su cara ni su cuerpo. */
function SusVoces({ ctx, x, corre, ocupado }) {
  const ahora = idiomaDeAhora(ctx), [eligiendo, ponEligiendo] = useState("");
  const pon = async (idioma, voz, a_proposito = false) => { if (await corre({ accion: "voz", id: x.id, idioma, voz, a_proposito })) ponEligiendo(""); };
  const suyas = Object.keys(x.voces || {}), idiomas = Object.keys(ctx.estado().ini?.idiomas || {});
  const lista = suyas.includes(ahora) ? suyas : [ahora, ...suyas];                // el idioma con el que se trabaja, siempre a la vista
  return html`<div class="pj-bloque"><div class="mm-cab">Voz<span>con la que habla en los diálogos, una por idioma</span></div>
    <ul class="pj-voces">${lista.map((i) => { const v = x.voces?.[i], letra = LETRA[v?.genero];
      return html`<li key=${i}><div class="pj-voz"><span class="nom"><b>${v ? nombreVoz(v.nombre) : "Sin voz todavía"}</b>
          <small>${nombreIdioma(ctx, i)}${v ? `${letra ? ` · ${GENERO[letra]}` : ""}${v.por === "elegida" ? "" : " · propuesta de la fábrica"}` : " · se le busca una en su primer diálogo"}</small></span>
        <${Oir} idioma=${i} voz=${v?.nombre} />
        ${v && v.por !== "elegida" ? html`<button type="button" class="btn peq prim" disabled=${ocupado} onClick=${() => pon(i, v.id, true)}>Confirmar</button>` : ""}
        <button type="button" class="btn peq" aria-expanded=${eligiendo === i} onClick=${() => ponEligiendo(eligiendo === i ? "" : i)}>${v ? "Cambiar" : "Elegir"}</button>
        ${v ? html`<button type="button" class="mv-ic" aria-label=${`Quitar su voz en ${nombreIdioma(ctx, i)}`} title="Quitar" disabled=${ocupado} onClick=${() => pon(i, "")}>✕</button>` : ""}</div>
        ${v && deOtroSexo(x.sexo, letra) ? html`<small class="pj-ojo">Es una voz ${GENERO[letra]}: se eligió así.</small>` : ""}
        ${eligiendo === i ? html`<${EligeVoz} ctx=${ctx} x=${x} idioma=${i} ocupado=${ocupado} pon=${(voz, aposta) => pon(i, voz, aposta)} cierra=${() => ponEligiendo("")} />` : ""}</li>`; })}
      ${eligiendo && !lista.includes(eligiendo) ? html`<li key=${eligiendo}><div class="pj-voz"><span class="nom"><b>Sin voz todavía</b><small>${nombreIdioma(ctx, eligiendo)}</small></span></div>
        <${EligeVoz} ctx=${ctx} x=${x} idioma=${eligiendo} ocupado=${ocupado} pon=${(voz, aposta) => pon(eligiendo, voz, aposta)} cierra=${() => ponEligiendo("")} /></li>` : ""}</ul>
    <div class="pj-fila"><select class="entrada" aria-label="Darle una voz en otro idioma" value="" onChange=${(e) => { ponEligiendo(e.target.value); e.target.value = ""; }}>
      <option value="">Darle voz en otro idioma…</option>${idiomas.filter((i) => !lista.includes(i)).map((i) => html`<option value=${i}>${nombreIdioma(ctx, i)}</option>`)}</select></div></div>`;
}

/** Con qué voz se guarda uno nuevo: la que mejor le va, u otra. `pon` recibe la voz («» si se deja la primera) y si es de otro género a propósito. */
export function VozNuevo({ ctx, x, voz, pon }) {
  const idioma = idiomaDeAhora(ctx), v = useVoces(ctx, x, idioma), primera = v.propuestas[0]?.nombre;
  if (v.cargando || !primera) return html`<small class="faint">${v.cargando ? "Buscándole una voz…" : `Sin voz por ahora: ${v.error || v.aviso || "se le busca una en su primer diálogo"}`}</small>`;
  const cambia = async (e) => { const n = e.target.value, l = v.letra(n); if (await confirmaVoz(ctx, x, n, l)) pon(n, deOtroSexo(x.sexo, l)); else e.target.value = voz || primera; };
  return html`<div class="pj-fila pj-suvoz"><${Oir} idioma=${idioma} voz=${voz || primera} de=${suId(x)} />
    <select class="entrada" aria-label=${`Su voz en ${nombreIdioma(ctx, idioma)}`} value=${voz || primera} onChange=${cambia}>
      <optgroup label="Las que mejor le van">${v.propuestas.map((p) => html`<option value=${p.nombre} title=${p.motivo}>${nombreVoz(p.nombre)}</option>`)}</optgroup>
      ${v.otras.map(([t, l]) => html`<optgroup label=${t}>${l.map((n) => html`<option value=${n}>${nombreVoz(n)}</option>`)}</optgroup>`)}</select>
    <small class="faint">Su voz en ${nombreIdioma(ctx, idioma)}</small></div>`;
}

/** Cambiarle algo a uno que todavía no se ha guardado, con palabras, y deshacerlo. */
export function Corrige({ x, ocupado, corrige, deshace }) {
  const [texto, ponTexto] = useState("");
  const ya = async (e) => { e.preventDefault(); if (await corrige(texto)) ponTexto(""); };
  return html`<form class="pj-fila" onSubmit=${ya}><input class="entrada" value=${texto} maxlength="300" placeholder=${x.tipo === "muneco" ? (x.liso ? "el pelo más corto y azul; con gafas; un jersey verde" : "las orejas más largas; los ojos verdes; sin pañuelo") : "la nariz un poco más ancha; sin gafas"} aria-label="Qué corregirle" autocomplete="off" onInput=${(e) => ponTexto(e.target.value)} />
    <button type="submit" class="btn peq" disabled=${ocupado || !texto.trim()}>Corregir</button>
    ${x.se_puede_deshacer ? html`<button type="button" class="btn peq fant" disabled=${ocupado} onClick=${deshace}>Deshacer</button>` : ""}</form>`;
}

/** Uno recién creado: se guarda como principal, con su nombre y su voz, o se queda donde salió. */
function Nuevo({ ctx, x, haz }) {
  const deTela = x.tipo === "muneco";
  const [si, ponSi] = useState(true);
  const [nombre, ponNombre] = useState(x.nombre_sugerido);
  const [voz, ponVoz] = useState({ voz: "", a_proposito: false });
  const [ocupado, ponOcupado] = useState(false);
  const confirma = async () => { ponOcupado(true); if (!(await haz(si ? { accion: "guarda", id: x.id, nombre, idioma: idiomaDeAhora(ctx), ...voz } : { accion: "descarta", id: x.id }))) ponOcupado(false); };
  const cambia = async (d) => { ponOcupado(true); const ok = await haz({ id: x.id, ...d }); ponOcupado(false); return ok; };
  return html`<li class="pj-nuevo">
    <${Cara} ctx=${ctx} x=${x} grande=${true} />
    <div class="pj-datos">
      <p>${x.descripcion || "Sin descripción"}</p>
      ${deTela ? html`<${Cercano} p=${x.parecido} />` : ""}${(deTela && x.avisos || []).map((a) => html`<small class="pj-ojo">${a[0].toUpperCase() + a.slice(1)}.</small>`)}
      <small class="faint">${deTela ? "Un muñeco, para el 3D. " : ""}${ORIGEN[x.origen] ? `Sale ${ORIGEN[x.origen]}` : ""}${x.escenas?.length ? ` · ${x.escenas.map(palabras).join(", ")}` : ""}${x.foto && !x.foto_al_dia ? " · el retrato es de antes de corregirlo" : ""}</small>
      <${Corrige} x=${x} ocupado=${ocupado} corrige=${(texto) => cambia({ accion: "corrige", texto })} deshace=${() => cambia({ accion: "deshace" })} />
      <label class="pj-guardar"><${Si} si=${si} pon=${ponSi} nombre="¿Guardar como personaje principal?" />
        <span class="nom"><b>¿Guardar como personaje principal?</b><small>${si ? `Queda en la galería, ${deTela ? "con su diseño y su voz fijos" : "siempre con la misma cara"}` : "Solo vale para la escena en la que salió"}</small></span></label>
      ${si ? html`<${VozNuevo} ctx=${ctx} x=${x} voz=${voz.voz} pon=${(v, aposta) => ponVoz({ voz: v, a_proposito: aposta })} />` : ""}
      <div class="pj-fila">${si ? html`<input class="entrada" value=${nombre} maxlength="40" aria-label="Su nombre" placeholder="Su nombre" autocomplete="off" spellcheck="false"
          onInput=${(e) => ponNombre(e.target.value)} onKeyDown=${(e) => e.key === "Enter" && nombre.trim() && confirma()} />` : ""}
        <button class=${"btn peq " + (si ? "prim" : "")} disabled=${ocupado || (si && !nombre.trim())} onClick=${confirma}>${si ? "Guardar en la galería" : "No guardarlo"}</button></div>
    </div></li>`;
}

/** Todo lo que se le puede cambiar a uno de la galería. */
function Ficha({ ctx, x, haz, cierra }) {
  const [nombre, ponNombre] = useState(x.nombre);
  const [descripcion, ponDescripcion] = useState(x.descripcion || "");
  const [nota, ponNota] = useState(x.nota || "");
  const [aspecto, ponAspecto] = useState("");
  const [prenda, ponPrenda] = useState({ nombre: "", ropa: "" });
  const [ocupado, ponOcupado] = useState(false);
  const corre = async (d) => { ponOcupado(true); const ok = await haz(d); ponOcupado(false); return ok; };
  const edita = (cambios) => corre({ accion: "edita", id: x.id, cambios });
  const textos = async () => {
    if (nombre.trim() !== x.nombre && !(await corre({ accion: "renombra", id: x.id, nombre }))) return;
    if (descripcion !== (x.descripcion || "") || nota !== (x.nota || "")) await edita({ descripcion, nota });
  };
  const sucio = nombre.trim() !== x.nombre || descripcion !== (x.descripcion || "") || nota !== (x.nota || "");
  const cambiaAspecto = async () => {
    if (!(await ctx.pregunta(`¿Cambiar a ${x.nombre}?`, `«${aspecto.trim()}» cambia al personaje de base, en todos los vídeos nuevos. Se puede deshacer. La ropa de un solo vídeo se pide en su idea.`, "Cambiar"))) return;
    if (await edita({ maestro: aspecto })) ponAspecto("");
  };
  const elimina = async () => {
    const txt = x.de_serie ? "Deja de estar en la galería y en los perfiles. Los vídeos ya creados no cambian, y lo puedes recuperar desde esta pantalla."
      : "Deja de estar en la galería y en los perfiles, y no se puede recuperar. Los vídeos ya creados no cambian.";
    if (await ctx.pregunta(`¿Eliminar a ${x.nombre}?`, txt, "Eliminar", true) && await corre({ accion: "elimina", id: x.id })) cierra();
  };
  const anade = async () => { if (await edita({ vestuario: { [prenda.nombre]: prenda.ropa } })) ponPrenda({ nombre: "", ropa: "" }); };
  const ropas = Object.keys(x.vestuario || {});
  return html`<div class="tarjeta pad pj-ficha">
    <div class="titulo-sec"><h2>${x.nombre}</h2><button class="btn peq fant" onClick=${cierra}>Cerrar</button></div>
    <div class="pj-ficha-rejilla">
      <div class="pj-ficha-foto"><${Cara} ctx=${ctx} x=${x} grande=${true} />${x.foto && !x.foto_al_dia ? html`<small class="faint">El retrato es de antes del último cambio</small>` : ""}</div>
      <div class="pj-ficha-campos">
        <label class="pj-campo"><span>Nombre</span><input class="entrada" value=${nombre} maxlength="40" autocomplete="off" spellcheck="false" onInput=${(e) => ponNombre(e.target.value)} /></label>
        <label class="pj-campo"><span>Cómo es</span><textarea class="entrada" rows="2" maxlength="400" onInput=${(e) => ponDescripcion(e.target.value)}>${descripcion}</textarea></label>
        <label class="pj-campo"><span>Carácter y papel <em>opcional: lo lee el director</em></span><input class="entrada" value=${nota} maxlength="400" placeholder="Curiosa y bromista; hermana de Regi" onInput=${(e) => ponNota(e.target.value)} /></label>
        <div class="pj-fila fin"><button class="btn peq prim" disabled=${!sucio || ocupado || !nombre.trim()} onClick=${textos}>Guardar</button></div>
        <${SusVoces} ctx=${ctx} x=${x} corre=${corre} ocupado=${ocupado} />
        <div class="pj-bloque"><div class="mm-cab">Vestuario<span>lo que lleva si el guion no dice otra cosa, marcado</span></div>
          ${ropas.length ? html`<div class="pj-ropas" role="radiogroup" aria-label="Con qué sale">${ropas.map((n) => html`<span class=${"pj-ropa" + (n === x.ropa ? " si" : "")}>
              <button type="button" role="radio" aria-checked=${n === x.ropa} disabled=${ocupado} onClick=${() => n !== x.ropa && edita({ ropa: n })}>
                <i style=${`background:${/^#[0-9a-f]{6}$/i.test(x.vestuario[n]?.color || "") ? x.vestuario[n].color : "var(--s3)"}`}></i>${palabras(n)}</button>
              <button type="button" class="mv-ic" aria-label=${"Quitar " + palabras(n)} title="Quitar" disabled=${ocupado} onClick=${() => edita({ vestuario: { [n]: null } })}>✕</button></span>`)}</div>`
            : html`<p class="muted">Sin vestuario: sale con la ropa con la que se creó.</p>`}
          <div class="pj-fila"><input class="entrada corto" value=${prenda.nombre} maxlength="30" placeholder="playa" aria-label="Nombre del conjunto" onInput=${(e) => ponPrenda({ ...prenda, nombre: e.target.value })} />
            <input class="entrada" value=${prenda.ropa} maxlength="200" placeholder="camiseta blanca, pantalón corto azul y sandalias" aria-label="Qué ropa es" onInput=${(e) => ponPrenda({ ...prenda, ropa: e.target.value })} />
            <button class="btn peq" disabled=${ocupado || !prenda.nombre.trim() || !prenda.ropa.trim()} onClick=${anade}>Añadir</button></div></div>
        <div class="pj-bloque"><div class="mm-cab">Cambiar cómo es de base<span>cara, cuerpo, piel o pelo, con tus palabras</span></div>
          <div class="pj-fila"><input class="entrada" value=${aspecto} maxlength="300" placeholder="pelo más corto; un poco más alto" aria-label="Qué cambiarle" onInput=${(e) => ponAspecto(e.target.value)} />
            <button class="btn peq" disabled=${ocupado || !aspecto.trim()} onClick=${cambiaAspecto}>Cambiar</button>
            ${x.se_puede_deshacer ? html`<button class="btn peq fant" disabled=${ocupado} onClick=${() => corre({ accion: "deshace", id: x.id })}>Deshacer el último</button>` : ""}</div></div>
        <div class="pj-fila fin"><button class="btn peq peligro" disabled=${ocupado} onClick=${elimina}>Eliminar de la galería</button></div>
      </div>
    </div></div>`;
}

const QUE = {
  persona: { nombre: "Persona", ej: "Mujer de 60 años, piel morena, pelo rizado blanco, gafas y abrigo verde", dice: "Vale para cualquier estilo", si: "Va directo a la galería, con la voz que mejor le va" },
  muneco: { nombre: "Muñeco", ej: "Una panadera pelirroja con delantal verde · Un zorro curioso, naranja y blanco, con un pañuelo verde · Un robot celeste con dos luces", dice: "Un animal, una persona o un robot de dibujos que habla. Solo para el estilo 3D", si: "Va directo a la galería, con su diseño y su voz fijos" },
};
const ACABADOS = [["", "El que le toque", "los animales, de fieltro; la gente, los robots y quien lleva ropa, lisos"], ["fieltro", "Fieltro", "cosido, con lo que lleva puesto fijo; solo animales y criaturas"], ["semillas", "Semillas", "liso y mate: se le puede cambiar la ropa y el pelo"]];
function Crea({ ctx, hace, foto }) {
  const [que, ponQue] = useState("persona");
  const [texto, ponTexto] = useState("");
  const [nombre, ponNombre] = useState("");
  const [estilo, ponEstilo] = useState("");
  const [si, ponSi] = useState(false);
  const [ocupado, ponOcupado] = useState(false);
  const crea = async (e) => {
    e.preventDefault();
    ponOcupado(true);
    if (await hace[que]({ accion: "crea", texto, nombre: si ? nombre : "", principal: si, idioma: idiomaDeAhora(ctx), ...(que === "muneco" ? { estilo } : {}) })) { ponTexto(""); ponNombre(""); ponSi(false); }
    ponOcupado(false);
  };
  return html`<form class="tarjeta pad pj-nuevo-form" onSubmit=${crea}>
    <div class="titulo-sec"><h2>Crear un personaje</h2>${que === "persona" ? html`<button type="button" class="btn peq" onClick=${foto}><svg class="i" aria-hidden="true"><use href="#i-camara" /></svg>Desde una foto</button>` : ""}</div>
    <div class="pj-fila"><div class="segm acento" role="radiogroup" aria-label="Qué se crea">${Object.entries(QUE).map(([k, q]) => html`<button type="button" role="radio" aria-checked=${que === k} class=${que === k ? "si" : ""} disabled=${ocupado} onClick=${() => ponQue(k)}>${q.nombre}</button>`)}</div>
      <small class="faint">${QUE[que].dice}</small></div>
    <label class="pj-campo"><span>Cómo es</span><textarea class="entrada" rows="3" maxlength="600" placeholder=${QUE[que].ej}
      onInput=${(e) => ponTexto(e.target.value)}>${texto}</textarea></label>
    ${que === "muneco" ? html`<div class="pj-fila"><div class="segm" role="radiogroup" aria-label="De qué está hecho">${ACABADOS.map(([k, n]) => html`<button type="button" role="radio" aria-checked=${estilo === k} class=${estilo === k ? "si" : ""} disabled=${ocupado} onClick=${() => ponEstilo(k)}>${n}</button>`)}</div>
      <small class="faint">${ACABADOS.find(([k]) => k === estilo)[2]}</small></div>` : ""}
    <label class="pj-guardar"><${Si} si=${si} pon=${ponSi} nombre="¿Guardar como personaje principal?" />
      <span class="nom"><b>¿Guardar como personaje principal?</b><small>${si ? QUE[que].si : "Lo ves primero y decides después"}</small></span></label>
    ${si ? html`<label class="pj-campo"><span>Nombre <em>si lo dejas vacío, se le pone uno</em></span><input class="entrada" value=${nombre} maxlength="40" autocomplete="off" spellcheck="false" onInput=${(e) => ponNombre(e.target.value)} /></label>` : ""}
    <div class="pj-fila fin"><button class="btn prim peq" type="submit" disabled=${ocupado || !texto.trim()}>${ocupado ? (que === "muneco" ? "Haciéndolo: unos segundos…" : "Creando…") : "Crear"}</button></div>
  </form>`;
}

/** Una de las dos galerías: lo que hay, y `haz`, que manda una acción y se queda con lo que devuelve. Mientras se hacen retratos, se vuelve a mirar. */
function useGaleria(ctx, ruta, cada) {
  const { cargando, datos, error, recarga } = useDatos(ctx, ruta);
  const [propio, ponD] = useState(null);               // lo que devuelve una acción, hasta que llega una recarga nueva
  useEffect(() => { if (datos) ponD(null); }, [datos]);
  const d = propio || datos;
  useEffect(() => {
    if (!d?.retratos.haciendo) return;
    const t = setTimeout(recarga, cada);
    return () => clearTimeout(t);
  }, [d]);
  const haz = async (cuerpo) => {
    try {
      const r = await ctx.api(ruta, cuerpo);
      ponD(r);
      ctx.aviso(r.dice, "done");
      r.avisos.slice(0, 3).forEach((x) => ctx.aviso(x, "info"));
      ctx.refresca();                                  // el Estudio también tiene la galería
      return true;
    } catch (e) { ctx.aviso(e.message, "err"); return false; }
  };
  return { cargando, error, d, recarga, haz };
}

const NADIE = { principales: [], nuevos: [], quitados: [], retratos: {} };
function Personajes({ ctx }) {
  const { cargando, error, d, recarga, haz } = useGaleria(ctx, "/api/principales", 4000);
  const tela = useGaleria(ctx, "/api/munecos", 2500), t = tela.d || NADIE;
  const [abierto, ponAbierto] = useState(null);
  if (cargando && !d) return html`<section><p class="nota">Cargando…</p></section>`;
  if (error && !d) return html`<section><p class="nota">${error}</p></section>`;
  const foto = async () => { (await import("./foto.mjs")).abre(ctx, { alAcabar: () => { recarga(); ctx.refresca(); } }); };
  const uno = d.principales.find((x) => x.id === abierto), muneco = t.principales.find((x) => x.id === abierto), r = d.retratos, esperan = d.nuevos.length + t.nuevos.length;
  const tarjeta = (x) => html`<button type="button" key=${x.id} class=${"pj-tarjeta" + (x.id === abierto ? " si" : "")} aria-expanded=${x.id === abierto}
    onClick=${() => ponAbierto(x.id === abierto ? null : x.id)}><${Cara} ctx=${ctx} x=${x} grande=${true} /><b>${x.nombre}</b><small>${x.tipo === "muneco" ? `${x.especie[0].toUpperCase() + x.especie.slice(1)}. ${x.caracter || x.descripcion || ""}` : x.descripcion || "Sin descripción"}</small></button>`;
  const quitados = [...d.quitados.map((q) => [q, haz]), ...t.quitados.map((q) => [q, tela.haz])];
  return html`<section class="pj">
    <div class="conf-cab"><div><h1 class="grande">Personajes</h1>
      <p class="muted">Los principales son fijos: la misma cara, el mismo cuerpo y la misma voz en todos los vídeos. A las personas y a los muñecos de «Semillas» les pueden cambiar la ropa y el pelo; a los de fieltro, solo lo que hacen y lo que dicen. A los demás personajes los inventa el director en cada vídeo.</p></div>
      <a class="btn fant peq" href="#/ayuda/personajes">Cómo funciona</a></div>
    ${esperan ? html`<div class="tarjeta pad pj-esperan"><div class="titulo-sec"><h2>Nuevos, por decidir</h2><span class="chip peq">${esperan}</span></div>
      <ul class="pj-nuevos">${t.nuevos.map((x) => html`<${Nuevo} key=${x.id} ctx=${ctx} x=${x} haz=${tela.haz} />`)}${d.nuevos.map((x) => html`<${Nuevo} key=${x.id} ctx=${ctx} x=${x} haz=${haz} />`)}</ul></div>` : ""}
    <div class="tarjeta pad"><div class="titulo-sec"><h2>Principales</h2><span class="chip peq">${d.principales.length + t.principales.length}</span></div>
      <div class="mm-cab pj-grupo">Muñecos<span>de fieltro o de «Semillas», con su humor y su voz; solo existen en el estilo 3D</span></div>
      ${t.principales.length ? html`<div class="pj-galeria">${t.principales.map(tarjeta)}</div>` : html`<p class="muted">${tela.error || (tela.cargando ? "Cargando…" : "No queda ninguno. Crea uno, o recupera a los de la fábrica.")}</p>`}
      ${t.retratos.haciendo ? html`<p class="faint pj-retratos"><span class="giro"></span> Se está haciendo su foto</p>`
        : t.retratos.faltan ? html`<p class="faint pj-retratos">${t.retratos.puede ? html`${t.retratos.faltan === 1 ? "Falta una foto" : `Faltan ${t.retratos.faltan} fotos`}. <button class="btn peq" onClick=${() => tela.haz({ accion: "retrata" })}>Hacerlas</button>` : `${t.retratos.por_que}: quien no tiene foto sale dibujado con sus colores.`}</p>` : ""}
      ${t.retratos.ultimo && !t.retratos.ultimo.ok ? html`<p class="ap-ultimo mal">No se pudo hacer la última foto: ${t.retratos.ultimo.dice}</p>` : ""}
      <div class="mm-cab pj-grupo">Personas<span>valen para cualquier estilo</span></div>
      ${d.principales.length ? html`<div class="pj-galeria">${d.principales.map(tarjeta)}</div>` : html`<p class="muted">No queda ninguna. Crea una, o recupera a las de la fábrica.</p>`}
      ${quitados.length ? html`<div class="pj-fila pj-quitados"><span class="faint">Eliminados de la fábrica:</span>${quitados.map(([q, h]) => html`<button class="btn peq fant" onClick=${() => h({ accion: "restaura", id: q.id })}>Recuperar a ${q.nombre}</button>`)}</div>` : ""}
      ${r.haciendo ? html`<p class="faint pj-retratos"><span class="giro"></span> ${r.espera ? "Blender está con otro vídeo: los retratos pasan entre dos fotogramas" : "Blender está haciendo los retratos"}</p>`
        : r.faltan && r.puede ? html`<p class="faint pj-retratos">${r.faltan === 1 ? "Falta un retrato" : `Faltan ${r.faltan} retratos`}. <button class="btn peq" onClick=${() => haz({ accion: "retrata" })}>Hacerlos</button></p>`
        : r.faltan ? html`<p class="faint pj-sin">${r.por_que}: quien no tiene retrato sale dibujado con sus colores. En un ordenador con Blender se hacen con <code>motor/taller/estudio/maestro.py</code>.</p>` : ""}
      ${r.ultimo && !r.ultimo.ok ? html`<p class="ap-ultimo mal">No se pudo hacer el último retrato: ${r.ultimo.dice}</p>` : ""}
    </div>
    ${uno ? html`<${Ficha} key=${uno.id + uno.version + uno.cambiado} ctx=${ctx} x=${uno} haz=${haz} cierra=${() => ponAbierto(null)} />` : ""}
    ${muneco ? html`<${FichaMuneco} key=${muneco.id + muneco.cambiado} ctx=${ctx} x=${muneco} haz=${tela.haz} limites=${t.limites} cierra=${() => ponAbierto(null)} />` : ""}
    <${Crea} ctx=${ctx} hace=${{ persona: haz, muneco: tela.haz }} foto=${foto} />
  </section>`;
}

export const { monta, desmonta } = vista(Personajes);
