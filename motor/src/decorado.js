// De qué está hecho el decorado: «clasico» (caras planas, texturas pintadas y línea de tinta, el de siempre), «fieltro» (tela con fibra y
// costuras, como los muñecos cosidos) o «liso» (las mismas formas blandas, mates y sin costuras, como los de «Semillas»).
//
// Solo el interruptor: los materiales y las formas blandas están en telas.js y las piezas rehechas, en kit/blandas.js. Lo pone cada plató al
// montarse (plato.js) con su `decorado` o, si no lo dice, con el de la historia. Lo que se monta después se lo vuelve a preguntar a su plató.
export const DECORADOS = ['clasico', 'fieltro', 'liso'];
/** El de un vídeo que no dice nada. Mientras el dueño no elija entre fieltro y liso, el de siempre (dev-motor: lo nuevo, detrás de una opción). */
export const POR_DEFECTO = 'clasico';
let ahora = POR_DEFECTO;
export function ponDecorado(cual) {
  const c = cual || POR_DEFECTO;
  if (!DECORADOS.includes(c)) throw new Error(`decorado desconocido: «${c}» (${DECORADOS.join(', ')})`);
  ahora = c;
}
export const decorado = () => ahora;
/** Si las formas van blandas (fieltro o liso). */
export const blando = () => ahora !== 'clasico';
