// Las láminas para elegir: una por dirección (`?d=tela`) y la que las pone juntas, con los de hoy al lado (`?d=todas`). Los números los trae
// datos.json (datos.py los saca de donde se miden); aquí solo está lo que hay que contar de cada una.
import { REPARTO } from './reparto.js';
const D = await (await fetch('/fotos/datos.json')).json(), d = new URLSearchParams(location.search).get('d') || 'todas', f = (n) => `<img src="/fotos/${n}.png" alt="">`;
const N = ['nina', 'abuelo', 'zorro', 'robot'], E = ['contento', 'sorpresa', 'triste', 'enfado', 'miedo'], H = ['progra', 'rey', 'guardia', 'banquero'], hoy = D.hoy.ms;
const frente = (ms) => { const q = Math.round((ms / hoy - 1) * 100); return Math.abs(q) < 8 ? 'lo mismo que los de hoy' : q < 0 ? `un ${-q} % menos que los de hoy` : `un ${q} % más que los de hoy`; };
const PAL = ['ninguno', 'uno', 'dos', 'tres', 'los cuatro'], alto = (x) => x.cerca.filter((c) => c.n >= D.tope).length, peor = (x) => x.cerca.reduce((a, b) => (b.n > a.n ? b : a));
const T = {
  tela: { n: 1, nombre: 'Hechos en la fábrica', lema: 'Muñecos de fieltro y lana, cosidos a mano. Donde otros llevan una línea negra, estos llevan una costura.',
    bien: [`Poco vista: de los ${D.conocidos} personajes conocidos de la tabla, solo ${D.de_tela} son de tela o de lana.`, 'Se gira, se ve bien de espaldas y aguanta un primer plano.', 'Cada uno lleva cosida su etiqueta con el engranaje: es la firma.'],
    mal: ['En pequeño, el fieltro casi no se nota: quedan la forma y el color.', 'Una niña de trapo con pelo de lana recuerda a Raggedy Ann: nada de rojo ni de medias a rayas.', `La más lenta de las tres (${D.tela.ms} ms por fotograma): ${frente(D.tela.ms)}.`] },
  semillas: { n: 2, nombre: 'Semillas', lema: 'Formas lisas que parecen brotes, bellotas y vainas: pelo de pétalos, hojas por orejas.',
    bien: [`Rápida de pintar: ${frente(D.semillas.ms)}.`, 'Muy limpia en pequeño, y se gira sin problema.'],
    mal: [`La que más se acerca al 3D infantil de siempre: ${PAL[alto(D.semillas)]} de los cuatro están justo en el límite de parecido, y con personajes muy vistos.`, 'Lo vegetal ata: a un bombero o a un camión hay que buscarles su semilla.'] },
  papel: { n: 3, nombre: 'Recortes', lema: 'Hojas de papel estampado, en capas, como un teatrillo.',
    bien: ['De frente es muy gráfica: parece un libro de recortes.', `Rápida de pintar: ${frente(D.papel.ms)}.`],
    mal: ['Solo vale de frente: a 45° las hojas se separan y de perfil el personaje desaparece.', 'Habría que renunciar a que anden de lado y se miren al hablar, que es lo bueno del 3D.'] } };
const li = (x) => x.map((q) => `<li>${q}</li>`).join('');
if (d === 'todas') {
  const C = ['tela', 'semillas', 'papel'], fila = (r, h, g) => `<div class="rot">${r}</div>${h}${C.map(g).join('')}`;
  document.body.innerHTML = `<header><div><h1>Tres caminos para los personajes nuevos</h1><p>Los mismos cuatro personajes, en el mismo sitio y con la misma luz. Todo es estilo «3D».</p></div><div class="lado">Muestra para elegir<br>31-12-2026</div></header>
  <main><div class="cuatro">
    <div class="cab"><h2>Los de hoy</h2></div>${C.map((t) => `<div class="cab">${t === 'tela' ? '<span class="pill">La que recomiendo</span>' : ''}<h2>${T[t].n} · ${T[t].nombre}</h2></div>`).join('')}
    <div class="foto">${f('mundo-hoy')}</div>${C.map((t) => `<div class="foto">${f('mundo-' + t)}</div>`).join('')}
    ${fila('Al girarse: 45°, de perfil y de espaldas', `<div class="par">${['progra', 'rey'].flatMap((n) => [1, 2, 3].map((i) => f(`vista-hoy-${n}-${i}`))).join('')}</div>`, (t) => `<div class="par">${[1, 2, 3].map((i) => f(`vista-${t}-nina-${i}`)).join('')}${[1, 2, 3].map((i) => f(`vista-${t}-zorro-${i}`)).join('')}</div>`)}
    ${fila('En negro: lo que se reconoce en una miniatura', `<div class="sil">${H.map((n) => f('silueta-hoy-' + n)).join('')}</div>`, (t) => `<div class="sil">${N.map((n) => f(`silueta-${t}-${n}`)).join('')}</div>`)}
    ${fila(`Rasgos que comparten con el conocido que más se les acerca (hasta ${D.tope} de 10, vale)`, `<div class="d no">${peor(D.hoy).n} de 10<small>${peor(D.hoy).con}: no pasan</small></div>`, (t) => `<div class="d si">${peor(D[t]).n} de 10<small>${PAL[alto(D[t])]} de los cuatro ${alto(D[t]) < 2 ? 'llega' : 'llegan'} a ${D.tope}: ${[...new Set(D[t].cerca.filter((c) => c.n >= D.tope).map((c) => c.con))].join(', ')}</small></div>`)}
    ${fila('Lo que tarda un fotograma, con cuatro personajes en la plaza', `<div class="d">${hoy} ms<small>con su línea de tinta</small></div>`, (t) => `<div class="d">${D[t].ms} ms<small>${frente(D[t].ms)}</small></div>`)}
    ${fila('A favor y en contra', '<div class="txt"><ul class="mal"><li>Cabeza blanca, ojos de punto y línea negra: lo que ya hacen otros canales.</li></ul></div>', (t) => `<div class="txt"><ul class="bien">${li(T[t].bien.slice(0, 2))}</ul><ul class="mal" style="margin-top:9px">${li(T[t].mal.slice(0, 1))}</ul></div>`)}
  </div></main>`;
} else {
  const t = T[d], x = D[d], FUERTES = ['principal', 'segundo', 'segundo2', 'blanco', 'acento', 'medias', 'tercero', 'pelo', 'oscuro', 'brote', 'zapato'];
  const col = [...new Set((await Promise.all(N.map(async (n) => { const c = REPARTO[d][n].colores, m = await (await fetch(`/modelos/${d === 'papel' ? 'papel' : d}/${n}.json`)).json(), usa = new Set([...m.piezas.map((p) => p.color), ...m.hebras.map((h) => h.color)]); return FUERTES.filter((k) => usa.has(k)).map((k) => c[k].toLowerCase()); }))).flat())];      // solo los que lleva alguna pieza
  document.body.innerHTML = `<header><div class="n">${t.n}</div><div><h1>${t.nombre}</h1><p>${t.lema}</p></div><div class="lado">${d === 'tela' ? '<span class="pill">La que recomiendo</span><br>' : ''}Estilo «3D» · muestra</div></header><div class="hero">${f('grupo-' + d)}</div>
  <main><div class="dos"><section><h2>Cinco caras</h2><div class="caras">${E.map((e) => `<b>${e}</b>`).join('')}${N.flatMap((n) => E.map((e) => f(`cara-${d}-${n}-${e}`))).join('')}</div><h2 style="margin-top:30px">Sus colores</h2><div class="chips">${col.map((c) => `<i style="background:${c}"></i>`).join('')}</div></section>
    <section><h2>En un sitio de verdad</h2><div class="sitio">${f('mundo-' + d)}<div class="mini">${f('mundo-' + d)}Así de pequeño sale en la rejilla del móvil</div></div>
      <h2 style="margin-top:34px">A quién se acercan más</h2><table>${x.cerca.map((c) => `<tr><td>${c.nombre}</td><td>${c.con}</td><td class="${c.pasa ? 'si' : 'no'}">${c.n} de 10</td></tr>`).join('')}</table><p style="font-size:21px;color:var(--gris);margin-top:9px">Rasgos en común con el más parecido de ${D.conocidos} conocidos. Hasta ${D.tope}, vale.</p></section></div>
    <section><h2>Por los cuatro lados</h2><div class="vistas">${['nina', 'zorro'].flatMap((n) => [0, 1, 2, 3].map((i) => f(`vista-${d}-${n}-${i}`))).join('')}</div></section>
    <div class="tres"><section><h2>En negro <small>se solapan un ${Math.max(x.entre, x.con_hoy)} % como mucho (límite, ${D.solape} %)</small></h2><div class="sil">${N.map((n) => f(`silueta-${d}-${n}`)).join('')}</div></section><section><h2>Los de hoy, en negro</h2><div class="sil gris">${H.map((n) => f('silueta-hoy-' + n)).join('')}</div></section></div>
    <div class="tres"><section><h2>A favor</h2><ul class="bien">${li(t.bien)}</ul></section><section><h2>En contra</h2><ul class="mal">${li(t.mal)}</ul></section></div></main>`;
}
window.listo = true;
