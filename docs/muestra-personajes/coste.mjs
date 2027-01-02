// Lo que tarda un fotograma vertical (1080×1920) con cuatro personajes en la plaza: el plató vacío, los de hoy (con su línea de tinta) y las tres
// direcciones, dos vueltas. La primera medida de todas es la del calentamiento: no cuenta.
//   node docs/muestra-personajes/pinta.mjs docs/muestra-personajes/coste.mjs <modelos> <fotos>      (sin nada más usando la tarjeta gráfica)
const CAM = { pos: [0.12, 0.98, 4.5], mira: [0.0, 0.92, 0], fov: 35, radio: 3.4, sombra: [0, 0.6, -0.8] }, EN = [[-0.40, 0, 0], [0.42, 0, 0.35], [0.06, 0, -1.9], [-1.0, 0, -2.4]], YAW = [16, -14, -4, 14];
const de = (dir, ns) => ns.map((nombre, i) => ({ dir, nombre, en: EN[i], yaw: YAW[i], cara: dir === 'hoy' ? 'feliz' : 'contento' })), N = ['nina', 'zorro', 'abuelo', 'robot'], H = ['progra', 'rey', 'guardia', 'banquero'];
const CASOS = [['calienta', de('hoy', H), true], ['vacio', [], false], ['hoy', de('hoy', H), true], ['tela', de('tela', N), false], ['semillas', de('semillas', N), false], ['papel', de('papel', N), false]];
export const fotos = [1, 2].flatMap((v) => CASOS.slice(v - 1).map(([n, quien, tinta]) => ({ fn: 'mide', nombre: `coste-${n}-${v}.json`, ancho: 1080, alto: 1920, plato: 'plaza', quien, tinta, camara: CAM, foco: 4.4, desenfoque: 0.5, n: 9 })));
