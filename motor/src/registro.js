// Registro del kit de piezas. Cada fichero de `kit/` llama a `registrar(nombre, ficha, fn)`.
//   ficha: { mundo: 'medieval' | 'actual' | 'dinero' | 'naturaleza' | 'pueblo' | 'comun', desc: 'una línea', op: { opción: valor por defecto, ... } }
//   fn(o): recibe las opciones ya mezcladas con los valores por defecto y devuelve un THREE.Group (una `Pieza` terminada).
import { blando } from './decorado.js';

export const KIT = {};
export const FICHAS = {};

export function registrar(nombre, ficha, fn) {
  if (KIT[nombre]) throw new Error(`pieza repetida en el kit: «${nombre}»`);
  FICHAS[nombre] = { mundo: 'comun', desc: '', op: {}, ...ficha };
  KIT[nombre] = (o = {}) => {
    const g = fn({ ...FICHAS[nombre].op, ...o });
    if (!g || !g.isObject3D) throw new Error(`la pieza «${nombre}» no ha devuelto un grupo (¿falta "return p.fin()"?)`);
    g.userData.pieza = nombre;
    return g;
  };
}

/** Las piezas que en el decorado blando (decorado.js) tienen otra forma: se llaman igual y aceptan lo mismo. Ver kit/blandas.js. */
const BLANDAS = {};
/** `op`: los valores por defecto que cambian (un color). `vale(o)`: para qué opciones sirve; con las demás sale la de siempre, con el material nuevo. */
export function rehacer(nombre, { op = {}, vale = () => true }, fn) {
  if (!KIT[nombre]) throw new Error(`rehacer: no hay pieza «${nombre}» en el kit`);
  BLANDAS[nombre] = { op, vale, fn };
}
export const REHECHAS = () => Object.keys(BLANDAS);

/** Construye una pieza del kit por su nombre. */
export function hacer(nombre, opciones) {
  const b = blando() && BLANDAS[nombre];
  if (b) {
    const o = { ...FICHAS[nombre].op, ...b.op, ...(opciones || {}) };
    if (b.vale(o)) { const g = b.fn(o); g.userData.pieza = nombre; return g; }
  }
  const fn = KIT[nombre];
  if (!fn) {
    const n = Object.keys(KIT);
    const parecidas = n.filter((k) => k.includes(nombre) || nombre.includes(k)).slice(0, 6);
    throw new Error(`no hay pieza «${nombre}» en el kit.${parecidas.length ? ' ¿Querías: ' + parecidas.join(', ') + '?' : ''} (hay ${n.length}: ver API.md)`);
  }
  return fn(opciones);
}
