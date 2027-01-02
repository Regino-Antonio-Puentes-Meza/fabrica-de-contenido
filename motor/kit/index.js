// El kit de piezas: cada fichero registra las suyas con `registrar(nombre, ficha, fn)`.
import './medieval.js';
import './actual.js';
import './dinero.js';
import './naturaleza.js';
import './comun.js';
import './pueblo.js';
import './blandas.js';      // después de las demás: rehace algunas para el decorado blando
export { KIT, FICHAS } from '../src/registro.js';
