// Un personaje a partir de una foto: elegirla, ver al lado lo que sale, corregirlo con palabras y decidir si se guarda. Se abre encima de
// la pantalla Personajes o del Estudio (`abre`). Las fotos viven solo en esta ventana: aquí se achican y se vuelven a escribir, que es como
// pierden sus metadatos (también el sitio donde se hicieron), se mandan para que Claude lea los rasgos (panel/desde_foto.py, que no las
// guarda) y al cerrarla se olvidan. Para compararlas otra vez con el retrato se vuelven a mandar desde aquí.
import { html, render, useState, useEffect, useRef } from "./base.mjs";
import { Cara, Corrige, Si, VozNuevo, idiomaDeAhora } from "./personajes.mjs";

const MAX = 4, LADO = 1280, PESO = 1_190_000;          // cuántas, y lo que admite desde_foto.py: 900 KB, que en base64 son estas letras
const EDAD = { nino: "niño", joven: "joven", adulto: "edad adulta", mayor: "persona mayor" };

/** Una foto del disco, girada como toca, achicada y vuelta a escribir en JPEG. Lo que no sea una imagen no pasa de aquí. */
async function achica(fichero) {
  const url = URL.createObjectURL(fichero), img = new Image();
  try {
    img.src = url;
    await img.decode();
    const w = img.naturalWidth, h = img.naturalHeight, lienzo = document.createElement("canvas"), g = lienzo.getContext("2d");
    let sale = "";
    for (const [lado, calidad] of [[LADO, 0.88], [LADO, 0.72], [960, 0.7]]) {
      const k = Math.min(1, lado / Math.max(w, h));
      lienzo.width = Math.round(w * k); lienzo.height = Math.round(h * k);
      g.fillStyle = "#fff"; g.fillRect(0, 0, lienzo.width, lienzo.height);
      g.drawImage(img, 0, 0, lienzo.width, lienzo.height);
      sale = lienzo.toDataURL("image/jpeg", calidad);
      if (sale.length < PESO) break;
    }
    return sale;
  } catch { throw new Error("Esa imagen no se puede abrir: guárdala como JPG o PNG y prueba otra vez"); } finally { URL.revokeObjectURL(url); }
}

const ico = (i) => html`<svg class="i" aria-hidden="true"><use href=${"#i-" + i} /></svg>`;

/** Lo primero: las fotos y el permiso. */
function Elige({ fotos, ponFotos, permiso, ponPermiso, sexo, ponSexo, lee, ocupado, falla }) {
  const [encima, ponEncima] = useState(false);
  const entrada = useRef();
  const anade = async (lista) => {
    const caben = [...lista].filter((f) => !f.type || f.type.startsWith("image/")).slice(0, MAX - fotos.length);
    try { const nuevas = []; for (const f of caben) nuevas.push(await achica(f)); ponFotos([...fotos, ...nuevas]); falla(caben.length ? "" : "Eso no es una imagen"); } catch (e) { falla(e.message); }
    if (entrada.current) entrada.current.value = "";
  };
  return html`<div class="pf-elige">
    <div class=${"pf-zona" + (encima ? " encima" : "") + (fotos.length ? " con" : "")} onDragOver=${(e) => { e.preventDefault(); ponEncima(true); }} onDragLeave=${() => ponEncima(false)}
      onDrop=${(e) => { e.preventDefault(); ponEncima(false); if (!ocupado) anade(e.dataTransfer.files); }}>
      ${fotos.map((f, i) => html`<span class="pf-mini" key=${f.slice(-60)}><img src=${f} alt=${`Foto ${i + 1}`} />
        <button type="button" class="mv-ic" aria-label=${`Quitar la foto ${i + 1}`} disabled=${ocupado} onClick=${() => ponFotos(fotos.filter((_, j) => j !== i))}>✕</button></span>`)}
      ${fotos.length < MAX ? html`<label class="pf-mas">${ico("camara")}<b>${fotos.length ? "Otra" : "Elegir fotos"}</b>${fotos.length ? "" : html`<small>o suéltalas aquí</small>`}
        <input ref=${entrada} type="file" accept="image/jpeg,image/png,image/webp" multiple disabled=${ocupado} onChange=${(e) => anade(e.target.files)} /></label>` : ""}
    </div>
    <p class="faint pf-nota">De 1 a ${MAX} fotos de la misma persona. La mejor, de frente, con luz y la cara despejada; una de perfil ayuda con la nariz y el mentón.</p>
    <div class="pf-fila"><span>Es</span><div class="segm acento" role="radiogroup" aria-label="Si es hombre o mujer">${[["", "Lo que se vea"], ["mujer", "Mujer"], ["hombre", "Hombre"]].map(([k, t]) => html`
      <button type="button" role="radio" aria-checked=${sexo === k} class=${sexo === k ? "si" : ""} disabled=${ocupado} onClick=${() => ponSexo(k)}>${t}</button>`)}</div></div>
    <label class="pj-guardar pf-permiso"><${Si} si=${permiso} pon=${ponPermiso} nombre="Tengo permiso para usar estas fotos" />
      <span class="nom"><b>Tengo permiso para usar estas fotos</b><small>Es una persona mayor de edad y no es alguien conocido por el público.</small></span></label>
    <p class="pf-aviso">${ico("escudo")}<span>Se envían a Claude (Anthropic), con tu cuenta, para leer los rasgos. Esta fábrica no las guarda: ni en el disco, ni en la ficha, ni en los registros. Al cerrar esta ventana se olvidan.</span></p>
    <div class="pj-fila fin"><button type="button" class="btn prim" disabled=${ocupado || !fotos.length || !permiso} onClick=${lee}>${ocupado ? html`<span class="giro"></span> Mirando la cara…` : "Crear el personaje"}</button></div>
    ${ocupado ? html`<p class="faint pf-nota" role="status">Claude suele tardar alrededor de un minuto.</p>` : ""}
  </div>`;
}

/** La foto y el retrato, juntos. */
function Lado({ ctx, fotos, x, r }) {
  const [cual, ponCual] = useState(0);
  const pie = !r.puede ? `${r.por_que}: se ve un dibujo con sus colores` : r.ultimo && !r.ultimo.ok && !r.haciendo ? `No se pudo hacer el retrato: ${r.ultimo.dice}`
    : x.foto_al_dia ? "Así sale en 3D realista" : r.espera ? "Blender está con otro vídeo: el retrato pasa entre dos fotogramas" : "Blender lo está pintando: de uno a tres minutos";
  const haciendo = r.puede && !x.foto_al_dia && r.haciendo;
  return html`<div class="pf-par">
    <figure><span class="pf-grande"><img src=${fotos[cual]} alt="La foto" /></span>
      <figcaption>${fotos.length > 1 ? html`<span class="pf-minis" role="radiogroup" aria-label="Qué foto se ve">${fotos.map((f, i) => html`<button type="button" role="radio" aria-checked=${i === cual} aria-label=${`Foto ${i + 1}`}
        class=${i === cual ? "si" : ""} onClick=${() => ponCual(i)}><img src=${f} alt="" /></button>`)}</span>` : "La foto"}</figcaption></figure>
    <figure><span class=${"pf-grande" + (haciendo ? " haciendo" : "")}><${Cara} ctx=${ctx} x=${x} grande=${true} />${haciendo ? html`<span class="giro"></span>` : ""}</span><figcaption role="status">${pie}</figcaption></figure>
  </div>`;
}

function DesdeFoto({ ctx, para, cierra }) {
  const [fotos, ponFotos] = useState([]);
  const [permiso, ponPermiso] = useState(false);
  const [sexo, ponSexo] = useState("");
  const [d, ponD] = useState(null);                    // la galería, como la deja la última acción
  const [id, ponId] = useState("");
  const [pasa, ponPasa] = useState("");                // lo que se está haciendo
  const [dice, ponDice] = useState({ texto: "", mal: false });
  const [si, ponSi] = useState(true);
  const [nombre, ponNombre] = useState(null);
  const [voz, ponVoz] = useState({ voz: "", a_proposito: false });
  const vivo = useRef(true), caja = useRef();
  const x = d?.nuevos.find((n) => n.id === id);
  useEffect(() => { caja.current?.focus(); return () => { vivo.current = false; }; }, []);
  useEffect(() => {                                    // mientras Blender retrata, se mira cada 3 s
    if (!d?.retratos.haciendo) return undefined;
    const t = setTimeout(async () => { let n = null; try { n = await ctx.api("/api/principales"); } catch { /* a la próxima */ } if (vivo.current) ponD(n || { ...d }); }, 3000);
    return () => clearTimeout(t);
  }, [d]);
  const pide = async (que, ruta, cuerpo) => {
    ponPasa(que); ponDice({ texto: "", mal: false });
    try {
      const r = await ctx.api(ruta, cuerpo);
      if (vivo.current) { ponD(r); ponDice({ texto: [r.dice, ...(r.avisos || [])].join(". "), mal: false }); }
      return r;
    } catch (e) { if (vivo.current) ponDice({ texto: e.message, mal: true }); return null; } finally { if (vivo.current) ponPasa(""); }
  };
  const foto = (mas) => ({ fotos, permiso: true, modelo: ctx.estado().borrador?.modelo || "", ...mas });
  const lee = async () => { const r = await pide("lee", "/api/principales/desde-foto", foto({ sexo })); if (r && vivo.current) ponId(r.id); };
  const haz = (que, cuerpo) => pide(que, "/api/principales", { id, ...cuerpo });
  const nom = nombre ?? x?.nombre_sugerido ?? "", ocupado = !!pasa;
  const guarda = async () => {
    if (!si) return cierra(id);
    const r = await haz("guarda", { accion: "guarda", nombre: nom, idioma: idiomaDeAhora(ctx), ...voz });
    if (!r) return undefined;
    ctx.aviso(r.dice, "done"); r.avisos.slice(0, 2).forEach((a) => ctx.aviso(a, "info"));
    return cierra(r.principales.find((p) => p.nombre === nom.trim().replace(/\s+/g, " "))?.id || "");
  };
  const descarta = async () => { if (await haz("descarta", { accion: "descarta" })) cierra(""); };
  const donde = useRef();
  useEffect(() => { if (dice.texto) donde.current?.scrollIntoView({ block: "nearest" }); }, [dice]);      // en un móvil, el motivo de un «no» cae debajo del botón
  const aviso = dice.texto ? html`<p ref=${donde} class=${"pf-resultado" + (dice.mal ? " err" : "")} role=${dice.mal ? "alert" : "status"}>${dice.texto}</p>` : "";
  return html`<div class="tarjeta pad pf" role="dialog" aria-modal="true" aria-labelledby="pfTitulo" tabindex="-1" ref=${caja}
      onKeyDown=${(e) => { if (e.key === "Escape" && !ocupado) cierra(x ? id : ""); }}>
    <div class="titulo-sec"><h2 id="pfTitulo">Un personaje desde una foto</h2><button type="button" class="btn peq fant" onClick=${() => cierra(x ? id : "")}>Cerrar</button></div>
    ${!x ? html`<p class="muted pf-intro">Sale un personaje semirrealista que se parece a esa persona, no una copia. Después lo corriges y decides si se guarda.</p>
        <${Elige} fotos=${fotos} ponFotos=${ponFotos} permiso=${permiso} ponPermiso=${ponPermiso} sexo=${sexo} ponSexo=${ponSexo} lee=${lee} ocupado=${ocupado} falla=${(t) => ponDice({ texto: t, mal: true })} />${aviso}`
      : html`<${Lado} ctx=${ctx} fotos=${fotos} x=${x} r=${d.retratos} />
        <p class="pf-dice">${x.descripcion}${x.descripcion ? " " : ""}<span class="faint">${[x.sexo, EDAD[x.edad]].filter(Boolean).join(", ")}</span></p>${aviso}
        <div class="pj-bloque"><div class="mm-cab">Corregirlo<span>con tus palabras: cara, piel, ojos, pelo, cuerpo o ropa</span></div>
          <${Corrige} x=${x} ocupado=${ocupado} corrige=${(texto) => haz("corrige", { accion: "corrige", texto })} deshace=${() => haz("deshace", { accion: "deshace" })} />
          ${d.retratos.puede ? html`<div class="pj-fila"><button type="button" class="btn peq" disabled=${ocupado || !x.foto_al_dia} onClick=${() => pide("compara", "/api/principales/desde-foto", foto({ id }))}>
              ${pasa === "compara" ? html`<span class="giro"></span> Comparando…` : "Compararlo otra vez con la foto"}</button><small class="faint">Claude busca lo que no se parece y lo corrige</small></div>` : ""}</div>
        <div class="pj-bloque"><label class="pj-guardar"><${Si} si=${si} pon=${ponSi} nombre="¿Guardar como personaje principal?" />
            <span class="nom"><b>¿Guardar como personaje principal?</b><small>${si ? "Queda en la galería, siempre con la misma cara y la misma voz" : para === "estudio" ? "Sale en este vídeo, y lo puedes decidir después" : "Se queda en «Nuevos, por decidir»"}</small></span></label>
          ${si ? html`<${VozNuevo} ctx=${ctx} x=${x} voz=${voz.voz} pon=${(v, aposta) => ponVoz({ voz: v, a_proposito: aposta })} />
            <input class="entrada" value=${nom} maxlength="40" aria-label="Su nombre" placeholder="Su nombre" autocomplete="off" spellcheck="false" onInput=${(e) => ponNombre(e.target.value)} />` : ""}
          <div class="pj-fila fin"><button type="button" class="btn peq fant" disabled=${ocupado} onClick=${descarta}>Descartarlo</button>
            <button type="button" class="btn peq prim" disabled=${ocupado || (si && !nom.trim())} onClick=${guarda}>${si ? "Guardar en la galería" : para === "estudio" ? "Usarlo en este vídeo" : "Decidir después"}</button></div></div>`}
  </div>`;
}

/** Abre la ventana. `para`: «estudio» o nada; `alAcabar` recibe el id del personaje («» si no hay ninguno). */
export function abre(ctx, { para = "", alAcabar } = {}) {
  const capa = document.createElement("div"), vuelve = document.activeElement, antes = document.body.style.overflow;
  capa.className = "bienvenida pregunta";
  document.body.append(capa);
  document.body.style.overflow = "hidden";
  const cierra = (id) => { render(null, capa); capa.remove(); document.body.style.overflow = antes; vuelve?.focus?.(); alAcabar?.(id); };
  render(html`<${DesdeFoto} ctx=${ctx} para=${para} cierra=${cierra} />`, capa);
}
