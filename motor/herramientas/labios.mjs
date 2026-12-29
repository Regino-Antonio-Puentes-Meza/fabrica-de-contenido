#!/usr/bin/env node
// Qué hace cada boca de una escena, fotograma a fotograma, sin pintarla: para comprobar que los labios van con la voz.
//
//   node herramientas/labios.mjs <escena> <salida.json>
//
// Monta la historia con la copia del motor que lleva el propio vídeo, sin navegador ni tarjeta gráfica, y le pregunta por cada fotograma
// (`Corto.bocas`, motor/src/motor.js). Lo lanza `herramientas/labios.py`, que lo compara con el sonido. Sale con 3 si el motor de ese vídeo
// es de antes y no lo sabe decir.
import { readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const escena = resolve(process.argv[2] || '.'), salida = process.argv[3];
if (!salida) { console.error('uso: node labios.mjs <escena> <salida.json>'); process.exit(2); }

// ---- lo que el motor espera del navegador: una página con su raíz, y lienzos que aceptan cualquier trazo y no pintan nada
const nada = () => undefined;
const trazo = () => new Proxy({ canvas: null }, {
  get: (o, k) => k in o ? o[k]
    : k === 'measureText' ? (s) => ({ width: String(s).length * 10, actualBoundingBoxAscent: 8, actualBoundingBoxDescent: 2 })
    : k === 'getImageData' || k === 'createImageData' ? (x, y, w, h) => ({ width: w || x, height: h || y, data: new Uint8ClampedArray(4 * (w || x || 1) * (h || y || 1)) })
    : /^create/.test(String(k)) ? () => ({ addColorStop: nada, setTransform: nada }) : nada,
  set: (o, k, v) => { o[k] = v; return true; },
});
const elemento = () => ({ width: 300, height: 150, style: {}, dataset: {}, setAttribute: nada, append: nada, appendChild: nada, remove: nada, addEventListener: nada, removeEventListener: nada, getContext: trazo, toDataURL: () => 'data:,' });
const pagina = readFileSync(join(escena, 'index.html'), 'utf8'), etiqueta = (pagina.match(/<[^>]*data-composition-id[^>]*>/) || [''])[0], raiz = elemento();
for (const [, k, v] of etiqueta.matchAll(/data-([\w-]+)="([^"]*)"/g)) raiz.dataset[k.replace(/-(\w)/g, (_, c) => c.toUpperCase())] = v;
const ventana = { __sinPintar: true, addEventListener: nada, removeEventListener: nada, devicePixelRatio: 1 };
const pon = (k, v) => Object.defineProperty(globalThis, k, { value: v, configurable: true, writable: true });
pon('window', ventana); pon('location', { search: '', href: 'http://localhost/' });
pon('document', { body: raiz, documentElement: elemento(), querySelector: () => raiz, getElementById: () => raiz, createElement: elemento, createElementNS: elemento, addEventListener: nada, fonts: { load: async () => [], check: () => true, ready: Promise.resolve() } });
pon('Image', class { }); pon('fetch', async (u) => {              // los ficheros, del disco; y solo los de la escena
  const f = resolve(escena, String(u)); if (!f.startsWith(escena)) return { ok: false, status: 404 };
  let b; try { b = readFileSync(f); } catch { return { ok: false, status: 404 }; }
  return { ok: true, status: 200, json: async () => JSON.parse(b.toString('utf8')), text: async () => b.toString('utf8'), arrayBuffer: async () => b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) };
});
const aviso = console.warn; console.warn = console.info = nada;

await import(pathToFileURL(join(escena, 'historia.js')));
const corto = ventana.__corto;
if (!corto) { console.error('la historia no llama a crearCorto'); process.exit(1); }
if (typeof corto.bocas !== 'function') { console.error('el motor de este vídeo es de antes: no sabe decir qué hace cada boca'); process.exit(3); }
try { await corto.listo; } catch (e) { console.error(String((e && e.message) || e)); process.exit(1); }
console.warn = aviso;
const fps = corto.fps, n = Math.round(corto.duracion * fps), fotogramas = [];
for (let f = 0; f < n; f++) fotogramas.push(corto.bocas(f / fps));
writeFileSync(salida, JSON.stringify({ fps, estilo: corto.estilo, labios: corto.labios, idioma: corto.idioma, planos: corto.planos.map((p) => [p.de, p.a]),
  ancho: corto.ancho, alto: corto.alto, reparto: Object.fromEntries(Object.entries(corto.def.reparto || {}).map(([k, v]) => [k, [].concat(v.quien ?? k)])),
  animales: Object.keys(corto.reparto).filter((k) => corto.reparto[k].animal), dichas: corto.dichas(), fotogramas }));
process.exit(0);
