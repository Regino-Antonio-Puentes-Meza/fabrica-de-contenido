#!/usr/bin/env node
// Los subtítulos de un vídeo que no pinta el motor (el «3D realista», que sale de Blender): los mismos grupos de palabras, con la misma
// letra y en el mismo sitio que en los demás estilos, cada uno en su imagen con el fondo transparente.
//
//   node subtitulos.mjs <carpeta>        lee datos.json ({palabras, opciones, ancho, alto}) y escribe grupos.json: [{texto, ini, fin, hasta}…]
//
// En la carpeta va también una copia de `subtitulos.html` (como index.html), de este fichero y del motor (src, vendor, fuentes): es un proyecto de
// HyperFrames con tantos fotogramas como grupos, y `hyperframes render --format png-sequence` saca uno por grupo. Lo hace `herramientas/realista.py`.
const enNavegador = typeof document !== 'undefined';
const { agruparPalabras, Subtitulos } = await import('./motor/src/subtitulos.js');

if (enNavegador) {
  const raiz = document.querySelector('[data-composition-id]'), fps = Number(raiz.dataset.fps || 30);
  window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {};
  window.__hf.buildReady.subtitulos = (async () => {
    const { palabras, opciones, ancho, alto } = await (await fetch('./datos.json')).json(), lienzo = document.createElement('canvas');
    lienzo.width = ancho; lienzo.height = alto; raiz.append(lienzo);
    await document.fonts.load('900 72px Nunito', 'Añoñí ¿¡' + [...new Set(palabras.map((w) => w.texto + w.texto.toUpperCase()).join(''))].join(''));
    const s = new Subtitulos(lienzo, ancho, alto, palabras, opciones), pinta = (t) => { const g = s.grupos[Math.round(t * fps)]; s.pintar(g ? g.ini : -1); };
    window.addEventListener('hf-seek', (e) => pinta(e.detail.time)); pinta(window.__hfThreeTime ?? 0);
  })();
} else {
  const { readFileSync, writeFileSync } = await import('node:fs'), { join } = await import('node:path'), carpeta = process.argv[2] || '.';
  const { palabras, opciones } = JSON.parse(readFileSync(join(carpeta, 'datos.json'), 'utf8'));
  writeFileSync(join(carpeta, 'grupos.json'), JSON.stringify(agruparPalabras(palabras, opciones)));
}
