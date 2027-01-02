// El motor: `crearCorto({...})` monta platós, reparto y planos, se engancha a `hf-seek` de HyperFrames y pinta el
// instante que se le pida. Todo es función del tiempo: mismo t, mismos píxeles. La referencia de uso es API.md.
import * as THREE from './tres.js';
import '../kit/index.js';
import { Plato } from './plato.js';
import { Actor, prepararFicha, evaluarActor } from './reparto.js';
import { Actor3D } from './personaje3d.js';
import { Muneco3D } from './muneco3d.js';
import { prepararCamara, evaluarCamara, aplicarCamara, PLANOS } from './camara.js';
import { Tuberia } from './post.js';
import { Subtitulos } from './subtitulos.js';
import { Efectos } from './efectos.js';
import { bocaDibujo } from './boca.js';
import { Multitud } from './multitud.js';
import { resolverLuz, mezclarLuz } from './luces.js';
import { limita, semillaDe } from './util.js';
import { UNI } from './materiales.js';

export { Pieza, pieza, medidas } from './ayudas.js';
export { tex, texturaPropia, TEXTURAS } from './pintura.js';
export { registrar, hacer, KIT, FICHAS } from './registro.js';
export { LUCES, NOMBRES_LUZ } from './luces.js';
export { PLANOS } from './camara.js';
export { EXPRESIONES, POSES, SOMBREROS, PELOS, PATRONES, OBJETOS } from './personaje.js';
export { EFECTOS } from './efectos.js';
export { FONDOS } from './cielo.js';
export { DECORADOS } from './decorado.js';
export * as util from './util.js';
export { THREE };

const CABEZA = { '2d': [0.29, 0.78, 0], '3d': [0.29, 0.78, 0.15] };      // de lo alto del cuerpo, en cada estilo: lo que ocupa la cabeza, a qué altura va la boca y cuánto por delante
/** El nombre de un personaje como su etiqueta del guion: «Lucía Pérez» es `lucia_perez` (lo mismo que herramientas/formatos.py). */
const etiqueta = (s) => String(s).normalize('NFD').replace(/[^\x20-\x7e]/g, '').replace(/[^A-Za-z0-9]+/g, '_').replace(/^_+|_+$/g, '').toLowerCase();

const TRANSICIONES = { corte: 0, destello: 4, fundido: 7, barrido: 9 };   // duración en fotogramas

function normalizaPalabras(lista) {
  return lista.map((p, i) => ({
    i: p.i ?? i,
    texto: String(p.texto ?? p.palabra ?? p.word ?? p.text ?? ''),
    ini: +(p.ini ?? p.inicio ?? p.start ?? 0),
    fin: +(p.fin ?? p.end ?? 0),
    ...(p.quien ? { quien: etiqueta(p.quien) } : null),        // quién la dice, en un diálogo
    ...(p.suena ? { suena: p.suena } : null),                  // de cuándo a cuándo suena, si no es de su principio a su final
    ...(p.fonemas && p.fonemas.length ? { fonemas: p.fonemas } : null),
  }));
}

class Corto {
  constructor(def) {
    this.def = def;
    this.raiz = document.querySelector('[data-composition-id]') || document.body;
    this.ancho = def.ancho ?? (+this.raiz.dataset.width || 1080);
    this.alto = def.alto ?? (+this.raiz.dataset.height || 1920);
    this.fps = def.fps ?? 30;
    const durHtml = +this.raiz.dataset.duration || 0;
    this.duracion = def.duracion ?? durHtml;
    if (durHtml && def.duracion && Math.abs(durHtml - def.duracion) > 0.05) console.warn(`[motor] la duración de la historia (${def.duracion} s) no coincide con data-duration del index.html (${durHtml} s): manda el index.html`);
    this.montado = false; this.tiempos = {}; this.pendiente = null; this.errores = [];
    this.idioma = def.idioma || this.raiz.dataset.idioma || '';      // cómo se leen las letras (boca.js); lo pone fabrica.py en index.html
    this.labios = def.labios || 'letras';
    if (!['letras', 'antes'].includes(this.labios)) throw new Error(`labios desconocidos: «${this.labios}» (letras, antes)`);
    this.sinPintar = !!window.__sinPintar;                           // motor/herramientas/labios.mjs: se monta lo justo para medir, sin tarjeta gráfica
    const estilo = 'position:absolute;inset:0;width:100%;height:100%;display:block';
    this.lienzo = document.createElement('canvas'); this.lienzo.width = this.ancho; this.lienzo.height = this.alto; this.lienzo.id = 'corto-3d';
    this.lienzo.setAttribute('style', estilo); this.lienzo.setAttribute('data-layout-allow-overflow', '');
    this.lienzoSub = document.createElement('canvas'); this.lienzoSub.width = this.ancho; this.lienzoSub.height = this.alto; this.lienzoSub.id = 'corto-subtitulos';
    this.lienzoSub.setAttribute('style', estilo + ';pointer-events:none'); this.lienzoSub.setAttribute('data-layout-allow-overflow', '');
    this.raiz.append(this.lienzo, this.lienzoSub);
    window.addEventListener('hf-seek', (e) => { if (this.montado) this.render(e.detail.time); else this.pendiente = e.detail.time; });
    this.listo = this._montar().catch((err) => { this._falla(err); throw err; });
  }

  _falla(err) {
    console.error('[motor] ' + (err && err.stack ? err.stack : err));
    const g = this.lienzoSub.getContext('2d');
    g.fillStyle = '#7a0d1a'; g.fillRect(0, 0, this.ancho, this.alto);
    g.fillStyle = '#ffffff'; g.font = '28px monospace'; g.textBaseline = 'top';
    const texto = 'ERROR AL MONTAR EL CORTO\n' + String(err && err.message ? err.message : err);
    let y = 60; for (const linea of texto.split('\n')) for (let i = 0; i < linea.length; i += 58) { g.fillText(linea.slice(i, i + 58), 40, y); y += 38; }
  }

  // -------------------------------------------------------------------------------------------------------------------
  async _montar() {
    const t0 = performance.now();
    const def = this.def;
    // palabras
    let palabras = def.palabras || [];
    if (typeof palabras === 'string') palabras = await (await fetch(palabras)).json();
    this.palabras = normalizaPalabras(palabras);
    if (this.sinPintar) return this._montarParaMedir();
    // tipografía (para subtítulos, carteles y letras de la ropa)
    // con las letras de este guion: así se cargan también los alfabetos que no son el latino (fuentes.css los reparte por letras)
    const letras = 'Añoñí ¿¡' + [...new Set(this.palabras.map((w) => w.texto + w.texto.toUpperCase()).join(''))].join('');
    try { await Promise.race([document.fonts.load('900 72px Nunito', letras), new Promise((r) => setTimeout(r, 4000))]); } catch (e) { /* sin tipografía: sans del sistema */ }
    if (!document.fonts.check('900 72px Nunito')) console.warn('[motor] no está cargada la tipografía Nunito: falta <link rel="stylesheet" href="./motor/fuentes/fuentes.css"> en el index.html');

    // three
    const r = new THREE.WebGLRenderer({ canvas: this.lienzo, antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: true });
    r.setPixelRatio(1); r.setSize(this.ancho, this.alto, false);
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.toneMapping = THREE.NoToneMapping;
    r.debug.checkShaderErrors = true;
    this.renderer = r;
    const gl = r.getContext(), ext = gl.getExtension('WEBGL_debug_renderer_info');
    this.gpu = ext ? String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)) : 'desconocida';
    const software = /swiftshader|llvmpipe|software|basic render/i.test(this.gpu);
    const pedida = new URLSearchParams(location.search).get('calidad') || def.calidad;
    this.calidad = pedida || (software ? 'baja' : 'alta');
    this.camara = new THREE.PerspectiveCamera(40, this.ancho / this.alto, 0.12, 1400);
    // el acabado (plan de trabajo, F4): «pulido» (oclusión ambiental, sombras más suaves, luz de borde y volumen en los
    // personajes; medido el 27-12-2026: un 12 % más por fotograma) o «clasico», el de antes, píxel a píxel. Por defecto,
    // pulido (lo decidido por el dueño: el render no sube más de un 30 %). Un vídeo de antes lleva su copia del motor y no
    // cambia; `acabado: 'clasico'` lo pide a mano
    this.acabado = def.acabado === 'clasico' ? 'clasico' : 'pulido';
    if (def.acabado && !['pulido', 'clasico'].includes(def.acabado)) throw new Error(`acabado desconocido: «${def.acabado}» (clasico, pulido)`);
    UNI.uBorde.value = this.acabado === 'pulido' ? 0.45 : 0;
    UNI.uVolumen.value = this.acabado === 'pulido' ? 1 : 0;
    this.tuberia = new Tuberia(r, this.ancho, this.alto, { calidad: this.calidad, acabado: this.acabado });
    // la línea de tinta es del dibujo: si en el reparto hay muñecos cosidos (muneco3d.js), el mundo va sin ella, como ellos, salvo que la historia la pida
    if (Object.values(def.reparto || {}).some((a) => a && a.muneco)) this.tuberia.tinta.activa = false;
    if (def.tinta) Object.assign(this.tuberia.tinta, def.tinta);

    // platós. De qué está hecho el decorado (decorado.js): el de la historia, el `data-decorado` de index.html o el de siempre; un plató puede traer el suyo
    this.decorado = def.decorado || this.raiz.dataset.decorado || undefined;
    if ([this.decorado, ...Object.values(def.platos || {}).map((p) => p.decorado)].some((d) => d && d !== 'clasico') && !(def.tinta || {}).activa) this.tuberia.tinta.activa = false;      // lo blando no lleva línea
    this.platos = {};
    for (const [nombre, pd] of Object.entries(def.platos || {})) {
      const t1 = performance.now();
      this.platos[nombre] = new Plato(nombre, pd, { calidad: this.calidad, acabado: this.acabado, decorado: this.decorado });
      this.tiempos['plato:' + nombre] = Math.round(performance.now() - t1);
    }
    // reparto
    // el estilo (plan de trabajo, F5): '2d', las tarjetas de siempre, o '3d', personajes 3D (personaje3d.js) con el mismo reparto
    // El de la historia o, si no lo dice, el `data-estilo` de index.html (lo pone fabrica.py con el del encargo)
    this.estilo = def.estilo || this.raiz.dataset.estilo || '2d';
    if (!['2d', '3d'].includes(this.estilo)) throw new Error(`estilo desconocido: «${this.estilo}» (2d, 3d)`);
    this.reparto = {};
    for (const [nombre, ad] of Object.entries(def.reparto || {})) { if (ad.muneco && this.estilo !== '3d') throw new Error(`reparto, «${nombre}»: los muñecos (${ad.muneco}) son del estilo 3D, y esta historia va en ${this.estilo}`); this.reparto[nombre] = ad.muneco ? await Muneco3D.crear(nombre, ad) : this.estilo === '3d' ? new Actor3D(nombre, ad) : new Actor(nombre, ad); }
    // planos
    this._prepararPlanos();
    // subtítulos
    this.subtitulos = new Subtitulos(this.lienzoSub, this.ancho, this.alto, this.palabras, { ...(def.subtitulos === false ? { activo: false } : def.subtitulos || {}) });

    this.montado = true;
    // calentar: compila programas y sube texturas (un fotograma de cada plató)
    const vistos = new Set();
    for (const pl of this.planos) if (!vistos.has(pl.plato)) { vistos.add(pl.plato); this.render(pl.de + 0.001); }
    { const px = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); }   // que la tarjeta termine: el montaje medido es el de verdad
    this.tiempos.montaje = Math.round(performance.now() - t0);
    this.render(this.pendiente ?? window.__hfThreeTime ?? 0);
    console.info(`[motor] montado en ${this.tiempos.montaje} ms · calidad ${this.calidad} · ${this.gpu}`);
    return this;
  }

  /** Lo justo para saber dónde está cada uno y qué hace su boca (`bocas`): sin tarjeta gráfica y sin tipografía. */
  async _montarParaMedir() {
    const def = this.def; this.camara = new THREE.PerspectiveCamera(40, this.ancho / this.alto, 0.12, 1400); this.estilo = def.estilo || this.raiz.dataset.estilo || '2d';
    this.platos = {}; for (const [nombre, pd] of Object.entries(def.platos || {})) this.platos[nombre] = new Plato(nombre, pd, { calidad: 'baja' });
    this.reparto = {}; for (const [nombre, ad] of Object.entries(def.reparto || {})) this.reparto[nombre] = { nombre, semilla: semillaDe(nombre), parpadeo: () => 0, altura: ad.altura ?? 1.7, ...(ad.muneco ? await Muneco3D.medida(nombre, ad) : null) };
    this._prepararPlanos(); this.montado = true; return this;
  }

  /** Convierte un tiempo de la historia a segundos: número, 'p12' (inicio de la palabra 12), 'p12f' (su final), 'p12+0.2', '+0.5' (desde el inicio del plano). */
  tiempo(x, t0 = 0) {
    if (typeof x === 'number') return x;
    if (x && typeof x === 'object') { const w = this._palabra(x.p); return (x.fin ? w.fin : w.ini) + (x.mas || 0); }
    const s = String(x).trim();
    let m = /^p(\d+)(f)?\s*([+-]\s*\d*\.?\d+)?$/i.exec(s);
    if (m) { const w = this._palabra(+m[1]); return (m[2] ? w.fin : w.ini) + (m[3] ? parseFloat(m[3].replace(/\s/g, '')) : 0); }
    m = /^([+-]\s*\d*\.?\d+)$/.exec(s);
    if (m) return t0 + parseFloat(m[1].replace(/\s/g, ''));
    if (!isNaN(parseFloat(s))) return parseFloat(s);
    throw new Error(`no entiendo el tiempo «${x}» (vale: 3.2, 'p12', 'p12f', 'p12+0.2', '+0.5')`);
  }
  _palabra(i) {
    const w = this.palabras[i];
    if (!w) throw new Error(`la historia pide la palabra ${i} y palabras.json tiene ${this.palabras.length}`);
    return w;
  }
  /** ¿Suena alguna palabra en t? (para mover la boca) */
  palabraEn(t) { return this._palabraI(t) >= 0; }
  /** La palabra que suena en t (su índice), o -1. */
  _palabraI(t) {
    const p = this.palabras; let lo = 0, hi = p.length - 1, r = -1;
    while (lo <= hi) { const m = (lo + hi) >> 1; if (p[m].ini <= t + 0.03) { r = m; lo = m + 1; } else hi = m - 1; }
    return r >= 0 && t <= p[r].fin + 0.05 ? r : -1;
  }

  /** Las palabras que mueven la boca de un actor en un plano. En un diálogo cada palabra dice de quién es (`quien`, lo pone voz.py): quien
   *  tiene voz sigue las suyas, y solo las suyas, sin decirle nada más. Los demás, las que diga su `habla`. Con `habla: false`, ninguna. */
  _palabrasDe(nombre, f, pl) {
    if (f._palabras) return f._palabras;
    const suyo = [].concat(f.quien ?? this.def.reparto[nombre].quien ?? nombre).map(etiqueta), mias = this.palabras.filter((w) => w.quien && suyo.includes(w.quien));
    const tramos = f.habla === true ? [[pl.de, pl.a]] : f.habla || [];
    return (f._palabras = f.habla === false ? [] : mias.length ? mias : this.palabras.filter((w) => tramos.some(([a, b]) => w.fin > a + 0.01 && w.ini < b - 0.01)));
  }
  /** La boca de un actor en un instante (boca.js): null, callado; sin definir, la de antes (`labios: 'antes'`). */
  _bocaDe(nombre, f, pl) {
    const p = this.labios === 'letras' ? this._palabrasDe(nombre, f, pl) : null;
    if (!p) return undefined;
    return (t) => { const b = p.length ? bocaDibujo(p, t, this.idioma) : null; return b && b.habla > 0.01 ? b : null; };
  }

  _prepararPlanos() {
    const lista = (this.def.planos || []).map((p) => ({ ...p }));
    if (!lista.length) throw new Error('la historia no tiene planos');
    let previo = 0;
    lista.forEach((p, i) => { p.de = p.de === undefined ? (i === 0 ? 0 : null) : this.tiempo(p.de, previo); if (p.de !== null) previo = p.de; });
    lista.forEach((p, i) => { if (p.de === null) throw new Error(`al plano ${i} le falta «de» (cuándo empieza)`); });
    lista.sort((a, b) => a.de - b.de);
    this.planos = lista.map((p, i) => {
      const sig = lista[i + 1];
      const a = p.a !== undefined ? this.tiempo(p.a, p.de) : sig ? sig.de : this.duracion || p.de + 5;
      const plato = this.platos[p.plato];
      if (!plato) throw new Error(`el plano ${i} pide el plató «${p.plato}» y no existe (hay: ${Object.keys(this.platos).join(', ')})`);
      const T = (x) => this.tiempo(x, p.de);
      const P = (x) => (typeof x === 'string' ? plato._punto(x) : x ? x.slice() : [0, 0, 0]);
      const actores = {};
      for (const [nombre, f] of Object.entries(p.actores || {})) {
        if (!this.reparto[nombre]) throw new Error(`el plano ${i} usa al actor «${nombre}» y no está en el reparto`);
        actores[nombre] = prepararFicha(f, T, P, p.de);
      }
      const tr = typeof p.transicion === 'object' ? p.transicion : { tipo: p.transicion || 'corte' };
      if (!(tr.tipo in TRANSICIONES)) throw new Error(`transición desconocida: «${tr.tipo}» (corte, destello, fundido, barrido)`);
      const camara = prepararCamara(p.camara, T, p.de);
      for (const c of camara) if (c.plano && !PLANOS[c.plano]) throw new Error(`plano de cámara desconocido: «${c.plano}»`);
      let luz = null;
      if (p.luz && typeof p.luz === 'object' && p.luz.de && p.luz.a) luz = { de: resolverLuz(p.luz.de), a: resolverLuz(p.luz.a), desde: T(p.luz.desde ?? p.de), hasta: p.luz.hasta !== undefined ? T(p.luz.hasta) : a };
      else if (p.luz) luz = { fija: resolverLuz(p.luz) };
      const multitudes = (p.multitudes || Object.keys(plato.def.multitudes || {})).slice();
      return {
        ...p, i, de: p.de, a, plato: p.plato, actores, camara, luz, multitudes,
        transicion: { tipo: tr.tipo, dur: (tr.fotogramas ?? TRANSICIONES[tr.tipo]) / this.fps, sentido: tr.sentido === 'izq' ? -1 : 1 },
        sacudidas: (p.sacudidas || []).map((s) => (typeof s === 'object' ? { t: T(s.t), fuerza: s.fuerza ?? 1 } : { t: T(s), fuerza: 1 })),
        efectos: (p.efectos || []).map((e) => ({ ...e, t: T(e.t ?? p.de), dur: e.hasta !== undefined ? T(e.hasta) - T(e.t ?? p.de) : e.dur, en: Array.isArray(e.en) || e.en === undefined ? e.en : (plato.marcas[e.en] ? plato.marcas[e.en] : e.en) })),
      };
    });
    // multitudes: se montan una vez por plató
    this.multitudes = {};
    for (const [np, plato] of Object.entries(this.platos)) for (const [nm, md] of Object.entries(plato.def.multitudes || {})) {
      const m = new Multitud(nm, { ...md, en: plato._punto(md.en), mueve: md.mueve ? { ...md.mueve, desde: this.tiempo(md.mueve.desde ?? 0) } : null });
      this.multitudes[np + '/' + nm] = m; plato.escena.add(m.grupo);
    }
    this.efectos = {};
    for (const [np, plato] of Object.entries(this.platos)) { this.efectos[np] = new Efectos(); plato.escena.add(this.efectos[np].grupo); }
  }

  // -------------------------------------------------------------------------------------------------------------------
  _sujeto(pl, plato, nombre, t) {
    if (Array.isArray(nombre)) return { pos: nombre, altura: 0 };
    if (pl.actores[nombre]) {
      const actor = this.reparto[nombre];
      const e = evaluarActor(pl.actores[nombre], t, { actor, t0: pl.de, t1: pl.a });
      return { pos: e.pos, altura: actor.altura * (e.escala ?? 1) * (1 - 0.3 * e.agachado) * (e.altoK ?? 1), rotZ: e.rotZ, cabe: actor.cabe };
    }
    if (plato.piezas[nombre]) {
      const b = new THREE.Box3().setFromObject(plato.piezas[nombre]);
      return { pos: [(b.min.x + b.max.x) / 2, b.min.y, (b.min.z + b.max.z) / 2], altura: b.max.y - b.min.y, ancho: Math.hypot(b.max.x - b.min.x, b.max.z - b.min.z) };
    }
    if (plato.marcas[nombre]) return { pos: plato.marcas[nombre], altura: 0 };
    throw new Error(`plano ${pl.i}: la cámara apunta a «${nombre}» y no es un actor del plano, ni una pieza con id, ni una marca del plató «${plato.nombre}»`);
  }

  /** La cámara de un plano y el estado de sus actores en un instante, sin pintar nada. */
  _estados(pl, t, sujeto) {
    const plato = this.platos[pl.plato], cam = this.camara, aspecto = this.ancho / this.alto;
    const pose = evaluarCamara(pl.camara, t, sujeto, aspecto);
    aplicarCamara(cam, pose, t, pl.sacudidas, this.fps);
    const estados = {};
    for (const [nombre, f] of Object.entries(pl.actores)) {
      const actor = this.reparto[nombre];
      estados[nombre] = evaluarActor(f, t, { actor, t0: pl.de, t1: pl.a, boca: this._bocaDe(nombre, f, pl), palabraEn: (x) => this.palabraEn(x) });
    }
    // en 3D, hacia dónde mira cada uno en el mundo: lo de frente es la cámara del principio del plano (así una cámara que
    // rodea al personaje le ve los lados); al andar, hacia donde va; con miraA, al otro
    if (this.estilo !== '2d') {
      if (!pl._cam0) pl._cam0 = evaluarCamara(pl.camara, pl.de, sujeto, aspecto).pos;
      for (const [nombre, e] of Object.entries(estados)) {
        const f = pl.actores[nombre], c0 = pl._cam0;
        const frente = Math.atan2(c0[0] - f.en[0], c0[2] - f.en[2]);
        let yaw = frente + (e.giro !== null && e.giro !== undefined ? e.giro : e.lado * 35) * (Math.PI / 180) + (e.espaldas ? Math.PI : 0);
        if (e.miraA) {
          const o = estados[e.miraA] ? estados[e.miraA].pos : this._sujeto(pl, plato, e.miraA, t).pos;
          if (Math.hypot(o[0] - e.pos[0], o[2] - e.pos[2]) > 0.05) {
            // hacia el otro, pero abierto hacia la cámara: de perfil puro se pierde la cara (como mucho 28°, a 90° de ella;
            // de frente o de espaldas, nada; un muñeco, con la cara tan plana, 46)
            const d = Math.atan2(o[0] - e.pos[0], o[2] - e.pos[2]) - frente, s = Math.sin(d);
            yaw = frente + d - (this.reparto[nombre].abre ?? 28) * (Math.PI / 180) * s * Math.abs(s);
          }
        }
        if (e.dirAnda && Math.hypot(e.dirAnda[0], e.dirAnda[1]) > 0.01) {
          const va = Math.atan2(e.dirAnda[0], e.dirAnda[1]);
          let d = va - yaw; d = Math.atan2(Math.sin(d), Math.cos(d));
          yaw += d * Math.min(1, e.anda * 1.2);
        }
        const va2 = e.marcha ? e.marcha.dir : e.dirMira ? Math.atan2(e.dirMira[0], e.dirMira[1]) : null;      // un cuerpo de verdad: gira al salir y al llegar
        if (va2 !== null) {
          const m = e.marcha, d = Math.atan2(Math.sin(va2 - yaw), Math.cos(va2 - yaw)), sv = (x) => { const q = limita(x); return q * q * (3 - 2 * q); };
          e.yaw0 = yaw; e.yawVa = yaw + d; yaw += d * (m ? sv(m.dt / 0.4) * sv((m.dur - m.dt) / 0.4) : 1);
        }
        e.yaw = yaw;
      }
    }
    return { pose, estados };
  }

  /** Las palabras (su `i`) que sigue la boca de cada actor en cada plano; null, callado a propósito (`habla: false`). */
  dichas() {
    return this.planos.map((pl) => Object.fromEntries(Object.entries(pl.actores).map(([n, f]) => [n, f.habla === false ? null : this._palabrasDe(n, f, pl).filter((w) => w.fin > pl.de && w.ini < pl.a).map((w) => w.i)])));
  }

  /** Qué hace cada boca en el instante t, y si se le ve: [{ actor, plano, abre (0..1), giro (grados entre la cara y la cámara), alto (la cabeza,
   *  en píxeles), en (la boca, en píxeles), dentro (del cuadro), oculto }]. Lo lee herramientas/labios.py para comprobar que los labios van con la voz. */
  bocas(t) {
    let i = 0; while (i + 1 < this.planos.length && this.planos[i + 1].de <= t + 1e-6) i++;
    const pl = this.planos[i], plato = this.platos[pl.plato]; plato.restaurar();
    const { estados } = this._estados(pl, t, (n, tt) => this._sujeto(pl, plato, n, tt)), cam = this.camara, r2 = (x) => Math.round(x * 1e3) / 1e3;
    return Object.entries(estados).map(([nombre, e]) => {
      const a = this.reparto[nombre], [cabeza, boca, delante] = a.cabezaMide || CABEZA[this.estilo], h = a.altura * (e.escala ?? 1), y = h * boca * (e.altoK ?? 1) * (1 - 0.3 * e.agachado), rz = e.rotZ || 0, m = cam.matrixWorld.elements;
      const p = new THREE.Vector3(e.pos[0] - Math.sin(rz) * y * m[0], e.pos[1] + e.salto + Math.cos(rz) * y, e.pos[2] - Math.sin(rz) * y * m[2]), d = p.distanceTo(cam.position);      // caído, la cabeza queda a un lado
      const cara = Math.atan2(cam.position.x - p.x, cam.position.z - p.z), va = Math.atan2(Math.sin(cara - e.yaw), Math.cos(cara - e.yaw)), giro = this.estilo === '2d' ? (e.espaldas ? 180 : 0) : Math.abs(va - (a.cuello ? a.cuello(va) : 0)) * (180 / Math.PI);
      if (delante) p.add(new THREE.Vector3(Math.sin(e.yaw), 0, Math.cos(e.yaw)).multiplyScalar(h * delante));
      const alto = (h * cabeza * this.alto) / (2 * Math.tan((cam.fov * Math.PI) / 360) * d), q = p.project(cam);
      return { actor: nombre, plano: i + 1, abre: r2(e.boca), giro: Math.round(giro), alto: Math.round(alto), en: [Math.round(((q.x + 1) / 2) * this.ancho), Math.round(((1 - q.y) / 2) * this.alto)],
        dentro: q.z < 1 && Math.abs(q.x) < 1 && Math.abs(q.y) < 1, oculto: e.visible === false };
    });
  }

  _pintaPlano(pl, t, destino) {
    const plato = this.platos[pl.plato], cam = this.camara, aspecto = this.ancho / this.alto;
    // las piezas con id vuelven a su reposo: la cámara y lo que sigue las ven igual pinte quien pinte este fotograma
    plato.restaurar();
    // luz
    let luz = plato.luz;
    if (pl.luz) luz = pl.luz.fija || mezclarLuz(pl.luz.de, pl.luz.a, limita((t - pl.luz.desde) / Math.max(1e-3, pl.luz.hasta - pl.luz.desde)));
    plato.aplicarLuz(luz);
    const sujeto = (n, tt) => this._sujeto(pl, plato, n, tt), { pose, estados } = this._estados(pl, t, sujeto);
    if (this.acabado === 'pulido') {          // hacia dónde cae el sol en la pantalla: el volumen de los personajes lo sigue
      const der = new THREE.Vector3(1, 0, 0).applyQuaternion(cam.quaternion), arr = new THREE.Vector3(0, 1, 0).applyQuaternion(cam.quaternion);
      UNI.uSolPantalla.value.set(plato.dirSol.dot(der), plato.dirSol.dot(arr));
    }
    // actores
    for (const a of Object.values(this.reparto)) a.grupo.visible = false;
    const derecha = new THREE.Vector3(1, 0, 0).applyQuaternion(cam.quaternion);
    for (const [nombre, e] of Object.entries(estados)) {
      const actor = this.reparto[nombre];
      if (e.miraA && this.estilo === '2d') {
        const o = estados[e.miraA] ? { pos: estados[e.miraA].pos, altura: this.reparto[e.miraA].altura } : this._sujeto(pl, plato, e.miraA, t);
        const d = (o.pos[0] - e.pos[0]) * derecha.x + (o.pos[2] - e.pos[2]) * derecha.z;
        if (Math.abs(d) > 0.05 && Math.abs(e.lado) > 0.99) e.lado = Math.sign(d);
        e.cara = [0.45, limita(((o.pos[1] + o.altura * 0.8) - (e.pos[1] + actor.altura * 0.8)) * -0.35, -0.6, 0.6)];
      }
      if (actor.grupo.parent !== plato.escena) plato.escena.add(actor.grupo);
      actor.actualizar(e, cam, this.alto, plato.dirSol);
    }
    // sombras: una caja fija por plano, alrededor de lo que encuadran sus claves
    if (!pl._sombra) {
      let cx = 0, cy = 0, cz = 0, n = 0; const poses = [];
      for (const c of pl.camara) { const p = evaluarCamara([c], c.t, sujeto, aspecto); poses.push(p); cx += p.mira[0]; cy += p.mira[1]; cz += p.mira[2]; n++; }
      cx /= n; cy /= n; cz /= n; let radio = 7;
      for (const p of poses) { const d = Math.hypot(p.pos[0] - p.mira[0], p.pos[1] - p.mira[1], p.pos[2] - p.mira[2]); radio = Math.max(radio, Math.hypot(p.mira[0] - cx, p.mira[2] - cz) + d * Math.tan((p.fov * Math.PI) / 360) * 2.2 + 3); }
      pl._sombra = { centro: new THREE.Vector3(cx, 0, cz), radio: Math.min(pl.radioSombra ?? radio, 90) };
    }
    plato.preparar(t, cam, pl._sombra.centro, pl._sombra.radio);
    // multitudes y efectos
    for (const [clave, m] of Object.entries(this.multitudes)) if (clave.startsWith(pl.plato + '/')) { m.grupo.visible = pl.multitudes.includes(clave.split('/')[1]); if (m.grupo.visible) m.actualizar(t, cam, plato); }
    this.efectos[pl.plato].actualizar(pl.efectos, t, cam, (nombre, ancla, v) => { const a = this.reparto[nombre]; return a && estados[nombre] ? a.ancla(ancla, v) : null; });
    if (typeof pl.alFotograma === 'function') pl.alFotograma(t - pl.de, { t, plato, piezas: plato.piezas, camara: cam, actores: estados, THREE });
    // foco: cada clave de cámara enfoca a su sujeto (o a `foco`); al moverse la cámara, se pasa de uno a otro
    const _f = new THREE.Vector3(), _adelante = new THREE.Vector3(0, 0, -1).applyQuaternion(cam.quaternion);
    const focoDe = (c) => {
      const objetivo = c.foco ?? pl.foco ?? (typeof c.a === 'string' ? c.a : null);
      const explicito = c.desenfoque ?? pl.desenfoque;
      if (objetivo === null || objetivo === false || explicito === 0) return { dist: 5, px: 0 };
      const px = explicito ?? (c.foco !== undefined || pl.foco !== undefined ? 12 : ({ detalle: 15, primer: 13, medio: 9 }[c.plano] ?? 0));
      if (typeof objetivo === 'number') return { dist: objetivo, px };
      if (typeof objetivo === 'string' && estados[objetivo]) this.reparto[objetivo].ancla('ojos', _f);
      else { const s = this._sujeto(pl, plato, objetivo, t); _f.set(s.pos[0], s.pos[1] + s.altura * 0.6, s.pos[2]); }
      return { dist: Math.max(0.3, _f.sub(cam.position).dot(_adelante)), px };
    };
    let fc = focoDe(pl.camara[pose.i]);
    if (pose.e < 1 && pose.i > 0) { const fa = focoDe(pl.camara[pose.i - 1]); fc = { dist: fa.dist + (fc.dist - fa.dist) * pose.e, px: fa.px + (fc.px - fa.px) * pose.e }; }
    const foco = fc.dist, desenfoque = fc.px;
    this.tuberia.pintar(destino, { escena: plato.escena, camara: cam, foco, desenfoque, grado: { ...luz.grado, ...(this.def.grado || {}), ...(pl.grado || {}) } });
  }

  /** Pinta el instante t (segundos). */
  render(t) {
    if (!this.montado) { this.pendiente = t; return; }
    const t0 = performance.now();
    t = Math.max(0, Math.round(t * 1e6) / 1e6);   // el mismo instante nominal da siempre el mismo número (HyperFrames no siempre lo pasa con los mismos decimales)
    const P = this.planos;
    let i = 0; while (i + 1 < P.length && P[i + 1].de <= t) i++;
    const pl = P[i], sig = P[i + 1];
    let tr = null;
    if (i > 0 && pl.transicion.dur > 0 && t < pl.de + pl.transicion.dur / 2 + 1e-6) tr = { A: P[i - 1], B: pl };
    else if (sig && sig.transicion.dur > 0 && t >= sig.de - sig.transicion.dur / 2 - 1e-6) tr = { A: pl, B: sig };
    let salida = { tipo: 0 };
    if (tr && tr.B.transicion.tipo === 'destello') {
      const f = Math.round((t - tr.B.de) * this.fps);
      salida.destello = { '-2': 0.3, '-1': 0.7, 0: 1, 1: 0.55, 2: 0.2 }[f] ?? 0;
      this._pintaPlano(pl, t, 0);
    } else if (tr) {
      const k = limita((t - (tr.B.de - tr.B.transicion.dur / 2)) / tr.B.transicion.dur);
      this._pintaPlano(tr.A, t, 0); this._pintaPlano(tr.B, t, 1);
      salida = { tipo: tr.B.transicion.tipo === 'fundido' ? 1 : 2, mezcla: k, sentido: tr.B.transicion.sentido };
    } else this._pintaPlano(pl, t, 0);
    this.tuberia.presentar(salida);
    this.subtitulos.pintar(t);
    this.tiempos.fotograma = Math.round((performance.now() - t0) * 10) / 10;
    this.t = t;
  }

  /** Mide el coste medio de pintar n fotogramas repartidos por el vídeo (ms). Fuerza a la GPU a terminar cada uno. */
  medir(n = 20) {
    const gl = this.renderer.getContext(), px = new Uint8Array(4); let total = 0, peor = 0;
    for (let k = 0; k < n; k++) {
      const t = ((k + 0.37) / n) * this.duracion, t0 = performance.now();
      this.render(t); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      const d = performance.now() - t0; total += d; peor = Math.max(peor, d);
    }
    return { media: Math.round((total / n) * 10) / 10, peor: Math.round(peor * 10) / 10, montaje: this.tiempos.montaje, calidad: this.calidad, gpu: this.gpu };
  }
}

/**
 * Crea el corto. Registra su promesa en `window.__hf.buildReady.corto` y deja `window.__corto` para depurar
 * (`__corto.render(t)`, `__corto.medir()`, `__corto.tiempos`).
 */
export function crearCorto(def) {
  const corto = new Corto(def);
  window.__hf = window.__hf || {};
  window.__hf.buildReady = window.__hf.buildReady || {};
  window.__hf.buildReady.corto = corto.listo.catch(() => corto);
  window.__corto = corto;
  return corto;
}

/**
 * Banco de pruebas de un plató: lo enseña desde tres cámaras (una por segundo: fotos en 0.5, 1.5 y 2.5) con dos
 * figurantes para la escala. El plató puede traer `banco: { centro, camaras: [...], figurantes: [[x,y,z], ...] }`.
 */
export function crearBanco(plato, o = {}) {
  const b = { ...(plato.banco || {}), ...o };
  const centro = b.centro || (plato.marcas && plato.marcas.centro) || [0, 0, 0];
  const fig = b.figurantes || [[centro[0] - 0.8, centro[1], centro[2] + 0.4], [centro[0] + 0.9, centro[1], centro[2]]];
  const amp = b.amplitud ?? 14;
  const camaras = b.camaras || [
    { a: [centro[0], centro[1] + amp * 0.24, centro[2]], alto: amp, apunta: 0, lado: 0, altura: 6, focal: 30 },
    { a: [centro[0], centro[1] + amp * 0.14, centro[2]], alto: amp * 0.6, apunta: 0, lado: 38, altura: 5, focal: 35 },
    { a: 'figurante1', plano: 'medio', lado: -16, focal: 50 },
  ];
  const actores = { figurante1: { en: fig[0], mira: 'der', pose: 'jarras', expresion: 'neutro' }, figurante2: { en: fig[1], mira: 'izq', pose: 'saludar', expresion: 'contento' } };
  return crearCorto({
    duracion: b.duracion ?? camaras.length, subtitulos: false, palabras: [],
    platos: { banco: plato },
    reparto: { figurante1: { ropa: { color: '#d1495b', cinturon: '#5b3a29' } }, figurante2: { cuerpo: 'tunica', ropa: { color: '#2e86ab', patron: 'franjas', color2: '#f6f5ae' }, sombrero: 'gorro' } },
    planos: camaras.map((c, i) => ({ plato: 'banco', de: i, camara: { ...c, empuje: 0 }, actores, desenfoque: c.desenfoque ?? 0 })),
    ...(b.corto || {}),
  });
}

/**
 * Vitrina de piezas: enseña una pieza por segundo (fotos en 0.5, 1.5, 2.5...) con un figurante al lado para la escala.
 * `lista`: nombres del kit o `['nombre', { opciones }]`. `o`: { luz: 'dia', suelo: 'hierba', lado: 28, altura: 14 }.
 */
export function crearVitrina(lista, o = {}) {
  const sep = o.separacion ?? 34;
  const entradas = lista.map((e) => (Array.isArray(e) ? e : [e, {}]));
  const plato = {
    luz: o.luz || 'dia', suelo: o.suelo ?? 'hierba', cielo: { nubes: 7 },
    piezas: entradas.map(([n, op = {}], i) => [n, { ...op, en: [i * sep, 0, 0], id: 'v' + i }]),
    marcas: {},
    montar(pl) {
      entradas.forEach((_, i) => { const b = new THREE.Box3().setFromObject(pl.piezas['v' + i]); pl.marcas['f' + i] = [b.max.x + 0.75, 0, Math.min(b.max.z, 1.5) - 0.1]; });
    },
  };
  return crearCorto({
    duracion: entradas.length, subtitulos: false, palabras: [],
    platos: { vitrina: plato },
    reparto: { figurante1: { ropa: { color: '#d1495b', cinturon: '#5b3a29' } } },
    planos: entradas.map((_, i) => ({
      plato: 'vitrina', de: i, desenfoque: 0, radioSombra: 26,
      camara: { a: 'v' + i, plano: 'entero', apunta: 0.5, lado: o.lado ?? 28, altura: o.altura ?? 14, focal: 40, empuje: 0 },
      actores: o.figurante === false ? {} : { figurante1: { en: 'f' + i, mira: 'izq', pose: 'abajo' } },
    })),
  });
}
