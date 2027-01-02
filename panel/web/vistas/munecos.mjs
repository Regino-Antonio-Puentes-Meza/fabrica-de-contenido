// La ficha de un muñeco de la casa en la pantalla Personajes (personajes.mjs): cómo es, su humor, cómo habla, su voz y a qué personaje
// conocido se parece más. Todo sale de /api/munecos (panel/personajes.py, herramientas/munecos.py). Su dibujo está congelado y su voz también:
// aquí se cambian sus textos, y la voz solo diciéndolo. A los de «Semillas» (`liso`), además, la ropa, el calzado y el pelo.
import { html, useState, nombreVoz, Oir } from "./base.mjs";
import { Cara, EligeVoz, idiomaDeAhora, nombreIdioma } from "./personajes.mjs";

const num = (x, d = 2) => String(+(+x).toFixed(d)).replace(".", ",");
const conSigno = (x) => (x > 0 ? "+" : x < 0 ? "−" : "") + num(Math.abs(x), 1);
/** Su manera de hablar, en palabras: a qué velocidad va su voz, cuánto se le sube o se le baja el tono y cuánto calla antes de contestar. */
const manera = (v) => [`velocidad ×${num(v.velocidad)}`, v.tono ? `tono ${conSigno(v.tono)}` : "", v.espera ? `calla ${num(v.espera)} s antes de contestar` : ""].filter(Boolean).join(" · ");

/** Que es nuestro: el personaje conocido al que más se parece, y en qué (herramientas/parecido.py). */
export const Cercano = ({ p }) => (p ? html`<small class="faint">El personaje conocido más cercano es ${p.con}${p.de && p.de !== p.con ? ` (${p.de})` : ""}: coinciden en ${p.cuantos} de 10 rasgos: ${p.en.join(", ")}. Con más de ${p.tope} no entraría en la galería.</small>` : "");

const base = (i) => i.split("-")[0];
/** Con qué acento habla en un idioma: el de su país, si es de alguno (munecos.acento_de). */
const acentoDe = (x, i) => (x.acentos || []).find((a) => base(a) === base(i)) || i;

/** Su voz en un idioma: oírla como suena él y, si hace falta, cambiarla o ajustarla. Antes de guardar se puede oír. */
function UnaVoz({ ctx, x, idioma, v, limites, ocupado, cambia, dePais }) {
  const suyo = (x.acentos || []).find((k) => base(k) === base(idioma)) || "", paises = Object.keys(ctx.estado().ini?.idiomas || {}).filter((k) => base(k) === base(idioma));
  const [abierto, ponAbierto] = useState(false);
  const [a, ponA] = useState({ velocidad: v?.velocidad ?? 1, tono: v?.tono ?? 0, espera: v?.espera ?? 0 });
  const mueve = (k) => (e) => ponA({ ...a, [k]: Number(e.target.value) });
  const sucio = v && ["velocidad", "tono", "espera"].some((k) => a[k] !== v[k]);
  const mando = (k, titulo, valor, paso) => html`<label><span>${titulo}<b class="num">${valor}</b></span><input type="range" min=${limites[k][0]} max=${limites[k][1]} step=${paso} value=${a[k]} onInput=${mueve(k)} /></label>`;
  return html`<li><div class="pj-voz"><span class="nom"><b>${v ? nombreVoz(v.nombre) : "Sin voz todavía"}</b>
      <small>${nombreIdioma(ctx, idioma)}${suyo ? ", en todos los vídeos de ese idioma" : ""} · ${v ? manera(v) : "se le busca una la primera vez que hable, y desde entonces es la suya"}</small></span>
    <${Oir} idioma=${idioma} voz=${v?.nombre} de=${x.id} />
    <button type="button" class="btn peq" aria-expanded=${abierto} onClick=${() => ponAbierto(!abierto)}>${v ? "Cambiar" : "Elegir"}</button></div>
    ${abierto ? html`<div class="pj-elige">
      ${v ? html`<div class="pj-mandos">${mando("velocidad", "Velocidad", `×${num(a.velocidad)}`, 0.01)}${mando("tono", "Tono", `${conSigno(a.tono)} semitonos`, 0.5)}${mando("espera", "Pausa antes de contestar", `${num(a.espera)} s`, 0.05)}</div>
        <div class="pj-fila"><${Oir} idioma=${idioma} voz=${v.nombre} de=${x.id} vel=${a.velocidad} tono=${a.tono} /><small class="faint">Óyelo así antes de cambiarlo: no gasta.</small>
          <button type="button" class="btn peq prim" disabled=${ocupado || !sucio} onClick=${() => cambia({ idioma, ...a })}>Guardar así</button></div>` : ""}
      ${paises.length > 1 ? html`<label class="pj-pais"><span>De dónde es su voz en ${ctx.estado().ini.idiomas[idioma].idioma.toLowerCase()}</span><select class="entrada" disabled=${ocupado} value=${suyo} onChange=${(e) => dePais(idioma, e.target.value)}>
        <option value="">Del acento de cada vídeo</option>${paises.map((k) => html`<option value=${k}>Siempre de ${ctx.estado().ini.idiomas[k].acento}</option>`)}</select></label>` : ""}
      <${EligeVoz} ctx=${ctx} x=${x} idioma=${idioma} ocupado=${ocupado} pon=${(voz) => cambia({ idioma, voz })} cierra=${() => ponAbierto(false)} /></div>` : ""}</li>`;
}

/** Sus voces, una por idioma. */
function SuVoz({ ctx, x, limites, ocupado, corre }) {
  const ahora = acentoDe(x, idiomaDeAhora(ctx)), [mas, ponMas] = useState([]);
  const suyas = Object.keys(x.voces || {}), lista = [...new Set([ahora, ...suyas.map((i) => acentoDe(x, i)), ...mas])];      // el idioma con el que se trabaja, siempre el primero
  const dePais = async (idioma, pais) => {
    if (await ctx.pregunta(`¿Que ${x.nombre} ${pais ? `sea de ${ctx.estado().ini.idiomas[pais].acento}` : "hable con el acento de cada vídeo"}?`, "Cambia de voz en los vídeos que se creen desde ahora; los de antes se quedan con la suya. Se puede deshacer.", "Cambiarla")) await corre({ accion: "pais", id: x.id, idioma, pais });
  };
  const cambia = async (d) => {
    const v = x.voces?.[d.idioma];
    if (v && !(await ctx.pregunta(`¿Cambiarle la voz a ${x.nombre}?`, "Su voz es parte de él, como su dibujo. Cambia en los vídeos que se creen desde ahora; los de antes se quedan con la suya. Se puede deshacer.", "Cambiarla"))) return;
    await corre({ accion: "voz", id: x.id, a_proposito: true, ...d });
  };
  return html`<div class="pj-bloque"><div class="mm-cab">Su voz<span>fija, como su dibujo: la misma en todos sus vídeos</span></div>
    ${x.suena ? html`<p class="nota">${x.suena}</p>` : ""}
    <ul class="pj-voces">${lista.map((i) => html`<${UnaVoz} key=${i + JSON.stringify(x.voces?.[i] || "")} ctx=${ctx} x=${x} idioma=${i} v=${x.voces?.[i]} limites=${limites} ocupado=${ocupado} cambia=${cambia} dePais=${dePais} />`)}</ul>
    <div class="pj-fila"><select class="entrada" aria-label="Darle una voz en otro idioma" value="" onChange=${(e) => { if (e.target.value) ponMas([...mas, e.target.value]); e.target.value = ""; }}>
      <option value="">Darle voz en otro idioma…</option>${Object.keys(ctx.estado().ini?.idiomas || {}).filter((i) => !lista.includes(acentoDe(x, i))).map((i) => html`<option value=${i}>${nombreIdioma(ctx, i)}</option>`)}</select></div></div>`;
}

/** Su ropa y su pelo. Cada conjunto es una frase, con su foto; el marcado es con el que sale siempre que el guion no diga otra cosa. */
function Vestuario({ x, ocupado, corre }) {
  const [n, ponN] = useState({ nombre: "", ropa: "" });
  const pon = (d) => corre({ accion: "ropa", id: x.id, ...d });
  const anade = async (e) => { e.preventDefault(); if (await pon({ cambios: { [n.nombre]: n.ropa } })) ponN({ nombre: "", ropa: "" }); };
  const uno = (nombre, clave, ropa, foto, si) => html`<div key=${clave} class=${"pj-conjunto" + (si ? " si" : "")}>
    <button type="button" role="radio" aria-checked=${si} disabled=${ocupado} title=${ropa} onClick=${() => !si && pon({ puesto: clave === "-" ? "" : nombre })}>
      ${foto ? html`<img src=${`/api/munecos/foto/${encodeURIComponent(x.id)}/${clave}?v=${foto}`} alt="" loading="lazy" />` : html`<span class="pj-hueco">Sin foto todavía</span>`}<b>${nombre}</b><small>${ropa}</small></button>
    ${clave === "-" ? "" : html`<button type="button" class="mv-ic" aria-label=${"Quitar " + nombre} title="Quitar" disabled=${ocupado} onClick=${() => pon({ cambios: { [nombre]: null } })}>✕</button>`}</div>`;
  return html`<div class="pj-bloque"><div class="mm-cab">Su ropa y su pelo<span>marcado, con lo que sale siempre; en un vídeo se le puede poner otra cosa</span></div>
    <div class="pj-conjuntos" role="radiogroup" aria-label="Con qué sale">${uno("Lo suyo", "-", "Con lo que se le conoce", x.foto, !x.puesto)}${x.vestuario.map((c) => uno(c.nombre, c.clave, c.ropa, c.foto, c.nombre === x.puesto))}</div>
    <form class="pj-fila" onSubmit=${anade}><input class="entrada corto" value=${n.nombre} maxlength="30" placeholder="Playa" aria-label="Nombre del conjunto" autocomplete="off" onInput=${(e) => ponN({ ...n, nombre: e.target.value })} />
      <input class="entrada" value=${n.ropa} maxlength="300" placeholder="camiseta a rayas, pantalón corto y el pelo rosa" aria-label="Qué se pone" autocomplete="off" onInput=${(e) => ponN({ ...n, ropa: e.target.value })} />
      <button type="submit" class="btn peq" disabled=${ocupado || !n.nombre.trim() || !n.ropa.trim()}>${ocupado ? "Un momento…" : "Añadir"}</button></form>
    <small class="faint">Una prenda, un oficio («de bombero»), el tiempo que hace («para la lluvia») o el pelo. La cara, el cuerpo y la voz no cambian.</small></div>`;
}

const TEXTOS = [["caracter", "Carácter", "lo lee el director"], ["humor", "Su humor", "cómo hace gracia, distinto del de los demás"], ["nunca", "Lo que nunca haría", ""], ["descripcion", "Cómo es", "lo que se ve"]];
export function FichaMuneco({ ctx, x, haz, limites, cierra }) {
  const [nombre, ponNombre] = useState(x.nombre);
  const [t, ponT] = useState(Object.fromEntries(TEXTOS.map(([k]) => [k, x[k] || ""])));
  const [ocupado, ponOcupado] = useState(false);
  const corre = async (d) => { ponOcupado(true); const ok = await haz(d); ponOcupado(false); return ok; };
  const cambios = Object.fromEntries(Object.entries(t).filter(([k, v]) => v.trim() !== (x[k] || ""))), sucio = nombre.trim() !== x.nombre || Object.keys(cambios).length > 0;
  const guarda = async () => {
    if (nombre.trim() !== x.nombre && !(await corre({ accion: "renombra", id: x.id, nombre }))) return;
    if (Object.keys(cambios).length) await corre({ accion: "edita", id: x.id, cambios });
  };
  const comoVino = async () => { if (await ctx.pregunta(`¿Dejar a ${x.nombre} como vino?`, "Vuelven su nombre, sus textos, su ropa y sus voces de la fábrica. Lo que le hayas cambiado se pierde.", "Dejarlo como vino")) await corre({ accion: "restaura", id: x.id }); };
  const elimina = async () => {
    const txt = x.de_serie ? "Deja de estar en la galería y en los perfiles. Los vídeos ya creados no cambian, y lo puedes recuperar desde esta pantalla."
      : "Deja de estar en la galería y en los perfiles, y no se puede recuperar. Los vídeos ya creados no cambian.";
    if (await ctx.pregunta(`¿Eliminar a ${x.nombre}?`, txt, "Eliminar", true) && await corre({ accion: "elimina", id: x.id })) cierra();
  };
  return html`<div class="tarjeta pad pj-ficha">
    <div class="titulo-sec"><h2>${x.nombre}</h2><button class="btn peq fant" onClick=${cierra}>Cerrar</button></div>
    <div class="pj-ficha-rejilla">
      <div class="pj-ficha-foto"><${Cara} ctx=${ctx} x=${x} grande=${true} />
        <div class="pj-paleta" aria-label="Sus colores">${(x.paleta || []).map((c) => html`<i style=${`background:${c}`} title=${c}></i>`)}</div>
        <small class="faint">${x.liso ? "Su cara y su cuerpo no se tocan; su ropa y su pelo, sí." : "Su dibujo no se toca: sale igual en todos los vídeos."}</small>
        <${Cercano} p=${x.parecido} /></div>
      <div class="pj-ficha-campos">
        <label class="pj-campo"><span>Nombre</span><input class="entrada" value=${nombre} maxlength="40" autocomplete="off" spellcheck="false" onInput=${(e) => ponNombre(e.target.value)} /></label>
        ${TEXTOS.map(([k, titulo, nota]) => html`<label class="pj-campo"><span>${titulo} ${nota ? html`<em>${nota}</em>` : ""}</span><textarea class="entrada" rows="2" maxlength="400" onInput=${(e) => ponT({ ...t, [k]: e.target.value })}>${t[k]}</textarea></label>`)}
        <div class="pj-fila fin"><button class="btn peq prim" disabled=${!sucio || ocupado || !nombre.trim()} onClick=${guarda}>Guardar</button></div>
        ${x.frases?.length ? html`<div class="pj-bloque"><div class="mm-cab">Así habla<span>de ejemplo: el director coge el tono, no las repite</span></div><ul class="pj-frases">${x.frases.map((f) => html`<li>«${f}»</li>`)}</ul></div>` : ""}
        ${x.liso ? html`<${Vestuario} x=${x} ocupado=${ocupado} corre=${corre} />` : ""}
        <${SuVoz} ctx=${ctx} x=${x} limites=${limites} ocupado=${ocupado} corre=${corre} />
        <div class="pj-fila fin">${x.se_puede_deshacer ? html`<button class="btn peq fant" disabled=${ocupado} onClick=${() => corre({ accion: "deshace", id: x.id })}>Deshacer el último cambio</button>` : ""}
          ${x.tocado ? html`<button class="btn peq fant" disabled=${ocupado} onClick=${comoVino}>Dejarlo como vino</button>` : ""}
          <button class="btn peq peligro" disabled=${ocupado} onClick=${elimina}>Eliminar de la galería</button></div>
      </div>
    </div></div>`;
}
