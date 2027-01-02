// Las fichas de diseño de los nueve (`?q=catalejo`…), la que los junta (`?q=todos`), la de la ropa (`?q=ropa`) y la de los que salen de una frase (`?q=frases`). Lo que se mide —colores, proporciones, voz, parecido— viene de
// datos.json (datos.py); lo que es del personaje —carácter, humor, frases, voz—, de su ficha (motor/munecos/fichas/). Aquí solo está dónde mirar.
const D = await (await fetch('/fotos/datos.json')).json(), q = new URLSearchParams(location.search).get('q') || 'todos', IDS = Object.keys(D.todos);
const HECHOS = await (await fetch('/motor/munecos/hechos.json')).json();
const num = (x, d = 1) => (+x).toFixed(d).replace('.', ','), foto = (n) => `<img src="/fotos/${n}" alt="">`, EL = { hombre: 'él', mujer: 'ella' }, SIN = { farandula: 'la cresta', edredona: 'el penacho', tulipa: 'el brote', bellotti: 'la boina', guisandra: 'la antena' };
const CARAS = ['contento', 'sorpresa', 'triste', 'enfado', 'miedo'], VISTAS = ['de frente', 'a tres cuartos', 'de perfil', 'de espaldas', 'andando'];
// rasgos: [título, por qué, dónde está en la foto grande, dónde va su número]; en píxeles de una foto de 900 de ancho por cada 1080. colores: nombre y dónde va
const T = {
  catalejo: { hace: 'Pregunta', rasgos: [
    ['El catalejo cosido', 'Un aro con su mango alrededor de un ojo. No se lo quita: es su cara.', [553, 334], [634, 300]], ['Una oreja girada', 'Escucha otra cosa mientras te escucha a ti.', [578, 202], [664, 160]],
    ['La cola, un interrogante', 'Es su signo, y se lee en negro y de espaldas.', [757, 392], [816, 318]], ['Su libreta, en bandolera', 'Lo que ve, lo apunta.', [496, 556], [560, 494]], ['Guantes y calcetines ciruela', 'La mano que señala se ve de lejos sobre el verde.', [357, 520], [262, 548]]],
    colores: { '#b2c044': ['Lima', 'el cuerpo'], '#4a2536': ['Ciruela', 'catalejo, guantes, calcetines y punta de la cola'], '#eaf2a6': ['Lima claro', 'hocico, barriga y orejas por dentro'], '#177e86': ['Petróleo', 'la bandolera'], '#f2a22b': ['Ámbar', 'los ojos'] },
    frente: 'El Gato con Botas es naranja y lleva sombrero, capa y espada. Catalejo es verde lima, de fieltro, y lo suyo es un catalejo cosido a la cara.' },
  ocurrencio: { hace: 'Hace el aparte', rasgos: [
    ['Orejas en paréntesis', 'Las dos juntas hacen ( ): lo que dice siempre es un aparte.', [350, 196], [258, 156]], ['Flequillo de lana volcado', 'Ámbar, y siempre hacia el mismo lado.', [546, 262], [664, 226]], ['Más morro que frente', 'Cabeza de pera: la boca se lee desde lejos.', [355, 452], [252, 402]],
    ['Pajarita torcida', 'Se arregló para la ocasión. Casi.', [376, 536], [268, 640]], ['Cola de escoba', 'Del color del flequillo.', [700, 660], [780, 606]]],
    colores: { '#7458ab': ['Violeta', 'el cuerpo'], '#d8c6f2': ['Lavanda', 'morro, barriga y orejas por dentro'], '#2b3566': ['Azul noche', 'manos y pezuñas'], '#f2a22b': ['Ámbar', 'flequillo, crin y cola'], '#a9c934': ['Lima', 'la pajarita'], '#58a8e4': ['Cielo', 'los ojos'] },
    frente: 'Asno, el de «Shrek», es gris, de pelo realista y va a cuatro patas. Ocurrencio es violeta, de fieltro, va a dos patas y lleva flequillo de lana y pajarita.' },
  tulipa: { hace: 'Inventa palabras', rasgos: [
    ['Una flor del revés', 'La media melena son los pétalos de un tulipán boca abajo.', [545, 300], [650, 262]], ['El brote', 'Le crece de la coronilla, también a través de un gorro.', [482, 142], [600, 104]],
    ['Hojas al cuello', 'Donde empieza el tallo.', [470, 429], [610, 436]], ['Vestido de capullo', 'Cerrado por abajo, como una flor sin abrir.', [360, 540], [232, 566]], ['Cara ancha', 'Más ancha que alta: en miniatura se la reconoce por eso.', [306, 380], [196, 414]]],
    colores: { '#b8733f': ['Canela', 'la piel'], '#a9c934': ['Lima', 'el vestido'], '#3d2b66': ['Uva oscuro', 'el pelo'], '#74397f': ['Violeta', 'las medias'], '#3f8f4a': ['Verde hoja', 'el brote y las hojas del cuello'], '#f2a22b': ['Ámbar', 'los zapatos'], '#7a55b8': ['Lila', 'los ojos'] },
    frente: 'Dora lleva camiseta rosa y mochila morada; Coraline, el pelo azul y un impermeable amarillo. Tulipa es una flor: pelo de pétalos, brote en la coronilla y vestido de capullo.' },
  bellotti: { hace: 'Lo cuenta con pelos y señales', rasgos: [
    ['Boina de bellota', 'El sombrero de una bellota, con su rabillo, vencido a la derecha.', [508, 186], [620, 150]], ['El bigote', 'Más ancho que su sonrisa: se le ve de lejos.', [456, 306], [600, 292]],
    ['Nariz redonda', 'Colorada, en mitad de la cara.', [352, 286], [232, 246]], ['Alto y barrigón', 'Es el más alto de los nueve.', [306, 510], [196, 540]], ['Chaqueta de sobremesa', 'Siempre abierta, con el chaleco ámbar.', [478, 480], [616, 506]]],
    colores: { '#eeb48c': ['Melocotón', 'la piel'], '#74397f': ['Violeta', 'la chaqueta'], '#177e86': ['Petróleo', 'la boina y el pantalón'], '#f2a22b': ['Ámbar', 'el chaleco'], '#fbf6ff': ['Blanco', 'el bigote'], '#b8503c': ['Teja', 'los zapatos'], '#9a5f2c': ['Avellana', 'los ojos'] },
    frente: 'Carl, el de «Up», tiene la cabeza cuadrada, gafas negras y pajarita. Bellotti la tiene de pera, va sin gafas, y lo suyo son el bigote y una bellota por boina.' },
  hojarasco: { hace: 'Tiene un plan', rasgos: [
    ['Cara de corazón', 'Ancha arriba, acabada en punta, en dos colores.', [610, 382], [712, 340]], ['Orejas de hoja', 'La derecha, doblada. No escucha del todo.', [576, 216], [686, 176]],
    ['Pañuelo de tres hojas', 'Su uniforme de estratega.', [524, 500], [648, 512]], ['Una cola enorme', 'Le asoma siempre por la izquierda: es media silueta.', [346, 560], [226, 588]], ['Brazos y piernas ciruela', 'Como si llevara calcetines hasta arriba.', [418, 676], [286, 700]]],
    colores: { '#ee7524': ['Naranja', 'el pelaje'], '#ffe2b4': ['Crema', 'la cara, la barriga y la punta de la cola'], '#4a2536': ['Ciruela', 'brazos, piernas y nariz'], '#177e86': ['Petróleo', 'el pañuelo'], '#f0a01c': ['Ámbar', 'los ojos'] },
    frente: 'Nick Wilde es adulto, con camisa y corbata; Tails tiene dos colas. Hojarasco tiene la cara de corazón, las orejas de hoja y un pañuelo de tres hojas.' },
  guisandra: { hace: 'Lo calcula', rasgos: [
    ['Tres guisantes', 'Una vaina abierta: son sus luces.', [378, 536], [232, 500]], ['Antena vencida', 'Acaba en una bola ámbar, siempre a la derecha.', [516, 102], [640, 84]],
    ['Cara dentro de la vaina', 'Se asoma, no la lleva pintada en una pantalla.', [268, 280], [160, 232]], ['Orejeras y manos frambuesa', 'Lo que se mueve se ve de lejos.', [562, 272], [676, 234]], ['Sin una sola arista', 'Es un robot que parece de la huerta.', [508, 540], [632, 560]]],
    colores: { '#6fcdb4': ['Menta', 'la vaina y la capucha'], '#fbecd0': ['Crudo', 'la cara'], '#4a2536': ['Ciruela', 'brazos, piernas y el interior'], '#d62f5d': ['Frambuesa', 'manos, pies y orejeras'], '#f2a22b': ['Ámbar', 'los guisantes y la bola de la antena'], '#7458ab': ['Violeta', 'los ojos'] },
    frente: 'Baymax es blanco, hinchado y sin boca; BMO es una consola con la cara en una pantalla. Guisandra es una vaina de guisantes, con cara de persona y una antena vencida.' },
  yavoy: { hace: 'Se lanza', rasgos: [
    ['Orejas al viento', 'Volcadas a un lado, como si ya fuera corriendo.', [704, 226], [782, 176]], ['La raya y la nariz', 'Juntas hacen una exclamación.', [388, 268], [340, 236]], ['Cuatro calcetines, cuatro colores', 'Dos en las manos y dos en los pies: se vistió con prisa.', [526, 712], [618, 652]],
    ['Cabezón y bajito', 'Dos cabezas de alto: el más pequeño del grupo.', [254, 396], [156, 346]], ['Una cola que no para', 'Se mueve más cuanto más contento está.', [612, 402], [694, 432]]],
    colores: { '#ee7524': ['Naranja', 'el cuerpo'], '#4b3579': ['Uva', 'orejas, raya y punta de la cola'], '#ffc9a3': ['Melocotón', 'hocico y barriga'], '#a9c934': ['Lima', 'una mano'], '#d62f5d': ['Frambuesa', 'la otra mano'], '#58a8e4': ['Cielo', 'un pie'], '#6fcdb4': ['Menta', 'el otro pie'], '#2fae93': ['Jade', 'los ojos'] },
    frente: 'Bluey es azul, de dibujo plano y cabeza cuadrada; Chase va de uniforme. Yavoy es naranja y uva, de fieltro, y toda su ropa son cuatro calcetines distintos.' },
  farandula: { hace: 'Se cita a sí misma', rasgos: [
    ['Cresta en abanico', 'Seis plumas que se abren del todo con la sorpresa.', [594, 196], [682, 150]], ['Comillas en la pechera', 'Habla como si la estuvieran citando.', [490, 524], [642, 584]], ['Falda de volantes', 'Tres capas: petróleo, lima y fucsia.', [368, 584], [264, 626]],
    ['Cola de gala', 'La arrastra como la de un vestido.', [652, 654], [742, 612]], ['Alas con dedos', 'Con ellas señala, coge y saluda a su público.', [166, 428], [104, 340]]],
    colores: { '#c42f6b': ['Fucsia', 'el cuerpo'], '#177e86': ['Petróleo', 'mangas, falda, cresta y punta del pico'], '#f2a22b': ['Ámbar', 'pico, patas y plumas'], '#a9c934': ['Lima', 'plumas y un volante'], '#f9c6da': ['Rosa', 'las mejillas y las comillas'], '#8fbf2c': ['Verde', 'los ojos'] },
    frente: 'Blu y Zazú son azules, y Iago es rojo; ninguno va vestido. Farándula es fucsia y petróleo, de fieltro, con falda, collar y unas comillas en el pecho.' },
  edredona: { hace: 'Llega tarde', rasgos: [
    ['Barriga de edredón', 'Rombos acolchados con su pespunte: es media silueta.', [246, 604], [146, 672]], ['Tres botones en fila', 'Sus puntos suspensivos.', [270, 490], [176, 388]], ['Penacho despeinado', 'Tres plumas, cada una a lo suyo.', [508, 164], [602, 126]],
    ['Patas grandes', 'No vuela: rueda.', [542, 738], [634, 684]], ['Alas cortas', 'De abrazar, no de volar.', [664, 488], [752, 430]]],
    colores: { '#177e86': ['Petróleo', 'el cuerpo'], '#f2a22b': ['Ámbar', 'pico, patas y rombos'], '#6fcdb4': ['Menta', 'mangas y rombos'], '#4b3579': ['Uva', 'el ribete y los botones'], '#f0665a': ['Coral', 'rombos y una pluma'], '#d9c8f0': ['Lavanda', 'rombos'], '#7a55b8': ['Violeta', 'los ojos'] },
    frente: 'Kevin, la de «Up», es alta, de cuello largo y plumas irisadas, y no habla. Edredona es una bola de fieltro petróleo, sin cuello, con barriga de edredón, y no calla.' } };
const puntos = (en) => `<span class="puntos">${D.rasgos.map((r) => `<i class="${en.includes(r) ? 'si' : ''}"></i>`).join('')}</span>`, dice = (en) => en.map((k) => D.dice[k]).join(', ');
const cab = (signo, h1, p, lado) => `<header><div class="signo">${signo}</div><div><h1>${h1}</h1><p>${p}</p></div><div class="lado"><span class="pill">Estilo «3D»</span><br>${lado}</div></header>`;

const mayus = (s) => s[0].toUpperCase() + s.slice(1), percha = (id) => `<div class="cinco">${HECHOS.ropa[id].map((r) => `<div>${foto(r.foto)}<p>${r.titulo || (r.dice ? 'Con una frase' : 'La de siempre')}</p>${r.dice ? `<small>${mayus(r.dice)}</small>` : ''}</div>`).join('')}</div>`;

function una(id) {
  const x = D.todos[id], t = T[id], K = 1.2, k = x.tope, H = 525, Y = (m) => H * (0.5 - (m - 0.5 * k) / (1.24 * k)), h = 1 / x.cabezas, suelta = [...x.colores.filter(([, v]) => !x.liso || v > 0.008), [x.iris, 0]];
  const marcas = t.rasgos.map(([, , a, b], i) => `<line x1="${a[0] * K}" y1="${a[1] * K}" x2="${b[0] * K}" y2="${b[1] * K}" stroke="#2a1c3b" stroke-width="4"/><circle cx="${a[0] * K}" cy="${a[1] * K}" r="9" fill="#2a1c3b" stroke="#fbecd0" stroke-width="3"/><circle class="num" cx="${b[0] * K}" cy="${b[1] * K}" r="26"/><text x="${b[0] * K}" y="${b[1] * K + 10}">${i + 1}</text>`).join('');
  const filas = [...x.cerca, ...x.recuerda.filter((r) => !x.cerca.some((c) => c.con === r.con))];
  document.body.innerHTML = cab(x.signo, x.nombre, `${x.caracter}`, `${x.dicho[0].toUpperCase() + x.dicho.slice(1)} · ${EL[x.sexo]}<br>ficha de diseño · 31-12-2026`) + `
  <div class="heroe">${foto(`grande-${id}.jpg`)}<svg viewBox="0 0 1800 1010">${marcas}</svg><div class="rasgos"><h2>Rasgos distintivos</h2>${t.rasgos.map(([a, b], i) => `<div><i>${i + 1}</i><b class="t">${a}</b><span>${b}</span></div>`).join('')}</div></div>
  <main>
    <div class="tres">
      <section><h2>Silueta</h2><div class="negro"><span class="g">${foto(`silueta-${id}.png`)}</span><span class="m">${foto(`silueta-${id}.png`)}</span><span class="p">${foto(`silueta-${id}.png`)}</span></div></section>
      <section><h2>Proporciones</h2><div class="mide">${foto(`vista-${id}-0.jpg`)}${[1, 1 - h, 1 - 2 * h, 0].filter((m) => m > -0.01).map((m) => `<i style="top:${Y(m)}px"></i>`).join('')}<b style="top:${(Y(1) + Y(1 - h)) / 2 - 18}px">1</b><b style="top:${(Y(1 - h) + Y(Math.max(0, 1 - 2 * h))) / 2 - 18}px">2</b></div><small>${num(x.cabezas)} cabezas de alto. En la escena mide ${num(x.talla, 2)}&nbsp;m, sin contar ${SIN[id] || 'las orejas'}.</small></section>
      <section><h2>Paleta <small>lo que ocupa cada color, medido</small></h2><div class="barra">${x.colores.map(([c, v]) => `<i style="background:${c};flex:${v}"></i>`).join('')}</div><div class="chips">${suelta.map(([c, v]) => { const [n, d] = t.colores[c] || ['?', '?']; return `<div><i style="background:${c}"></i><span><b>${n}</b>${d}<code>${c}</code></span></div>`; }).join('')}</div></section>
    </div>
    <section><h2>Por todos los lados</h2><div class="cinco">${VISTAS.map((v, i) => `<div>${foto(`vista-${id}-${i}.jpg`)}<p>${v}</p></div>`).join('')}</div></section>
    <section><h2>Cinco caras <small>de las 24 que sabe poner</small></h2><div class="cinco">${CARAS.map((e) => `<div>${foto(`cara-${id}-${e}.jpg`)}<p>${e}</p></div>`).join('')}</div></section>
    ${x.liso ? `<section><h2>Su ropa y su pelo <small>es lo único que se le cambia: la cara, el cuerpo y la voz son siempre los suyos</small></h2>${percha(id)}</section>` : ''}
    <div class="dos">
      <section class="habla">${foto(`habla-${id}.jpg`)}<div class="frases">${x.frases.map((f) => `<p>«${f}»</p>`).join('')}</div></section>
      <section><h2>Personalidad</h2><dl class="def"><dt>Carácter</dt><dd>${x.caracter}</dd><dt>Su humor</dt><dd>${x.humor}</dd><dt>Nunca</dt><dd>${x.nunca}</dd></dl>
        <h2>Tono de voz <small>fijo: el mismo en todos sus vídeos</small></h2><p style="margin-bottom:18px">${x.suena}</p>
        <table><tr><th>Habla en</th><th>voz de Cartesia</th><th class="c">altura</th><th class="c">sílabas/s</th><th class="c">velocidad</th><th class="c">tono</th></tr>${x.voz.map((v) => `<tr><td>${v.lengua}</td><td><b>${v.nombre[0].toUpperCase() + v.nombre.slice(1)}</b></td><td class="c">${v.hz} Hz</td><td class="c">${num(v.silabas)}</td><td class="c">×${num(v.velocidad, 2)}</td><td class="c">${v.tono > 0 ? '+' : v.tono < 0 ? '−' : ''}${num(Math.abs(v.tono))}</td></tr>`).join('')}</table>
        <p class="nota" style="margin-top:14px">${x.voz[0].espera ? `Antes de contestar calla ${num(x.voz[0].espera, 2)} s. ` : ''}Altura y ritmo, con su tono y su velocidad ya puestos: los de la primera voz, medidos diciendo su frase; los demás, en la muestra gratuita, que suena más apagada. El tono, en semitonos sobre la voz original. No imita a ningún actor.</p></section>
    </div>
    <section><h2>¿Es nuestro?</h2><div class="ok"><b>Sí: no reproduce el diseño de ningún personaje de la tabla.</b>Comparado con ${D.conocidos} personajes conocidos en diez rasgos, con ninguno coincide en más de ${D.tope}, que es el límite. ${t.frente}</div>
      <table><tr><th>Los más cercanos${x.recuerda.some((r) => !x.cerca.some((c) => c.con === r.con)) ? ', y los que el encargo podría recordar' : ''}</th><th>rasgos en común, de diez</th><th></th><th>en qué coinciden</th></tr>${filas.map((c) => `<tr><td><b>${c.con}</b>${c.de !== c.con ? ` <small>${c.de}</small>` : ''}</td><td>${puntos(c.en)}</td><td><b>${c.en.length}</b></td><td><small style="color:inherit">${dice(c.en)}</small></td></tr>`).join('')}</table>
      <p class="nota" style="margin-top:16px">La tabla la mide herramientas/parecido.py. Dice si a alguien que mira la miniatura se le puede ir la cabeza a otro personaje; no es un informe legal de marcas.</p></section>
  </main>`;
}

function todos() {
  const grupo = (liso) => {
    const X = IDS.filter((id) => D.todos[id].liso === liso).map((id) => [id, D.todos[id], T[id]]), fila = (r, g, s = '') => `<div class="rot">${r}${s ? `<small>${s}</small>` : ''}</div>${X.map((x) => `<div>${g(...x)}</div>`).join('')}`;
    return `<div class="grupo" style="grid-template-columns:repeat(${X.length}, 1fr)">${X.map(([id, x]) => `<div class="cab"><i>${x.signo}</i><div><h3>${x.nombre}</h3><small>${x.dicho}, ${EL[x.sexo]}</small></div></div>`).join('')}
    ${fila('En negro', (id) => `<div class="sil">${foto(`silueta-${id}.png`)}${foto(`silueta-${id}.png`)}</div>`, `de los nueve, las dos que más se solapan, un ${num(D.entre.n, 0)} %; el límite es ${D.solape} %`)}
    ${fila('Su humor', (id, x, t) => `<p class="d">${t.hace}</p><p>${x.humor}</p>`, 'cada uno hace gracia a su manera: nadie repite la de otro')}
    ${fila('Así habla', (id, x) => `<p>«${x.frases[0]}»</p>`)}
    ${fila('Lo que nunca hace', (id, x) => `<p>${x.nunca}</p>`)}
    ${fila('Cómo suena', (id, x) => `<p class="d">${x.voz[0].pais} · ${x.voz[0].hz} Hz</p><p>${x.suena}</p>`, 'en español; la voz es fija, como la cara')}
    ${fila('El conocido más cercano', (id, x) => `<p class="d">${x.cerca[0].en.length} de 10 rasgos</p><p>${x.cerca[0].con}${x.cerca[0].de !== x.cerca[0].con ? ` (${x.cerca[0].de})` : ''}</p>`, `comparados con ${D.conocidos} en diez rasgos: ninguno pasa de ${D.tope}, que es el límite`)}</div>`;
  }, tira = (n, ts) => `<div class="seis">${ts.map((t) => foto(`${n}-${t}.jpg`)).join('')}</div>`;
  document.body.innerHTML = cab(IDS.length, 'Los nueve', 'Cinco animales de fieltro, con sus costuras, y cuatro de «Semillas»: una niña, un abuelo, un zorro y una robot.', 'fichas de diseño<br>31-12-2026') + `
  <div class="heroe">${foto('grupo.jpg')}</div>
  <main><section><h2>De fieltro <small>fijos: ni el dibujo, ni los colores, ni lo que llevan cambia</small></h2>${grupo(false)}</section>
    <section><h2>De «Semillas» <small>se les cambia la ropa y el pelo; la cara, el cuerpo y la voz, no</small></h2>${grupo(true)}</section>
    <section><h2>En un vídeo <small>con el motor, la cámara y los subtítulos de siempre</small></h2>${tira('escena', ['1_2', '3_9', '6_75', '11_95', '16_2', '17_5'])}<div style="height:12px"></div>${tira('escena2', ['1_2', '3_9', '7_05', '10_6', '13_6', '17'])}</section>
  </main>`;
}

function ropa() {
  document.body.innerHTML = cab('4', 'Su ropa y su pelo', 'A los cuatro de «Semillas» se les cambia con una frase. Los tres del centro son conjuntos que ya traen; el último, uno inventado para la ficha.', 'fichas de diseño<br>31-12-2026') + `
  <main>${Object.keys(HECHOS.ropa).map((id) => `<section><h2>${D.todos[id].nombre} <small>${D.todos[id].dicho}</small></h2>${percha(id)}</section>`).join('')}
    <p class="nota">Si con una ropa recuerda demasiado a un personaje conocido, se le cambia un color por otro, y se dice: por eso el astronauta va de naranja, y no de blanco. Si ni así, no se hace.</p></main>`;
}

function frases() {
  document.body.innerHTML = cab('+', 'Con una frase', 'Personajes corrientes para una historia cualquiera. Debajo de cada uno, lo que se escribió para que saliera.', 'ejemplos<br>31-12-2026') + `
  <main><div class="cuatro">${HECHOS.frases.map((r) => `<div>${foto(r.foto)}<p>${mayus(r.dice)}</p><small>${r.liso ? 'de «Semillas»' : 'de fieltro'}</small></div>`).join('')}</div>
    <p class="nota">La gente, los robots y quien lleva ropa salen lisos, como los de «Semillas»; un animal sin ropa, de fieltro, si no se pide lo contrario. Todos pasan la misma comparación con ${D.conocidos} personajes conocidos y con los nueve de la fábrica. La rana aún no se sabe hacer: sale una criatura inventada, y la herramienta lo avisa.</p></main>`;
}
({ todos, ropa, frases }[q] || (() => una(q)))(); window.listo = true;
