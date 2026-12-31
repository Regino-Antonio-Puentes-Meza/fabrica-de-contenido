---
name: estilo-realista
description: Cómo se hace un vídeo de la fábrica en estilo «3D realista» (personas casi de verdad, con telas, luz y clima, pintadas en Blender y no con el motor de dibujos). Cómo se pasa del plan de planos a los actos (un guion de obra.py o un JSON de escena.py), el reparto, la cámara vertical, los tiempos atados a la voz, las fotos, los labios y un render que tarda horas. Úsala cuando el encargo diga `"estilo": "realista"`, junto con short-animado.
---

# Un vídeo en «3D realista»

El procedimiento es el de `short-animado`, puerta a puerta. El guion, la voz, el sonido, la verificación, la crítica, los
textos y los topes son los de siempre. Aquí está **solo lo que cambia** cuando el encargo lleva `"estilo": "realista"`: la escena la
pinta Blender. No leas `motor/API.md`, que es del motor de dibujos: aquí mandan `motor/taller/estudio/OBRAS.md` y `ESCENAS.md`.

| Puerta | Lo que cambia |
|---|---|
| 1 y 2 · Historia y guion | Que quepa en **de 2 a 5 sitios y con de 1 a 4 personas**, y que no pida lo que este estilo no sabe hacer (abajo) |
| 3 · La voz | Nada |
| 4 · El plan | Los planos, agrupados por actos: **un acto es un mismo sitio en un mismo momento**. Los encuadres, con los nombres de abajo |
| 5 · La escena | `historia.json`, `reparto.json`, `actos/` y `platos/`. Todo con `python herramientas/realista.py` |
| 6 · El sonido | Si alguien cava, coge algo o hay agua, `realista.py suena V` da el segundo de cada golpe de pala, de cada caída de tierra, de cada pisada en el agua y de cada ola que rompe. Lo demás, igual |
| 7 y 8 · Previa y máster | El render **no se espera** (aquí son horas; en máquinas alquiladas, minutos): queda pedido, acabas tu turno y la fábrica te vuelve a llamar con él hecho |

**Lo que hace bien**: dos o tres personas que hablan y reaccionan, caras de cerca, gente que anda, corre, se sienta (en una banca, a la mesa, en el suelo), se agacha o salta,
la hora del día, la niebla, **que rompa a llover a la vista** (`ob.llueve`: se va la luz, y se mojan el suelo, la madera y la ropa, gota a gota), una tormenta que se ve venir (`ob.nube`; `OBRAS.md` § La lluvia), que nieve (`ob.nieva`), llevar algo en la mano (`viejo.lleva(paraguas)`),
un lugar que se transforma delante de la cámara. Y esto otro, **que se pide con una frase**, en un guion o en un JSON:

| Qué | En un guion | Dónde está contado (`ESCENAS.md`) |
|---|---|---|
| Cualquier sitio: una cala, un bosque nevado con su sendero, un pueblo con su iglesia, un desierto con una pirámide al fondo | `ob.lugar("una cala con palmeras y dos chozas a la derecha")` | § El sitio |
| Agua que corre, salpica y moja: un arroyo que se cruza a pie o por un puente, una cascada, una calle que se inunda; el mar en calma, en la orilla o contra las rocas | `ob.rio("arroyo", hasta="rodilla")`, `ob.mar("temporal", situacion="rocas")` | § El agua, § El mar |
| Cavar, plantar, tapar, nivelar, picar, desenterrar, llenar una carretilla: con pala, pico, azada, rastrillo, las manos o una excavadora. El hoyo y el montón son de verdad | `regi.trabaja("cava una zanja en barro, cansado")` | § Un trabajo, desde una frase |
| Coger algo, llevarlo, llenarlo, dárselo a otro, dejarlo; una caja entre dos, un saco al hombro | `nina.hace({"coge": "cubo"}, {"da": "cubo", "a": padre})` | § Coger, llevar y dar |
| Un grupo que charla, una pareja que pasea, un sitio lleno de gente; alguien que surfea o va de pie en una barca | `ob.corros(ana, eva, luz)`, `ob.andan(ana, luis)`, `ob.multitud(40, "turistas")`, `leo.sube_a("tabla de surf")` | § La gente, § De pie en algo que se mueve |

**Lo que aún no sabe**: animales; nadar; tocarse entre personas (abrazarse, darse la mano, pelear); comer, y lo que piden los dedos en algo menudo (escribir, coser, tocar un instrumento); lanzar algo. Si la historia lo necesita, cuéntalo de
otra forma (se habla de ello, o se ve el antes y el después). Si ni así, dilo en el `INFORME.md`: ese vídeo era para otro estilo.

**La ropa de baño es solo para adultos.** A un menor, en la playa, le sale camiseta y pantalón corto de calle, y es lo que tiene que salir: no busques la vuelta.

## Los ficheros (`V/escena/`)

`historia.json`: los actos por orden, y en qué palabra empieza cada uno.

```json
{"actos": [{"acto": "plaza", "de": 0}, {"acto": "calle", "de": "p10-0.05"}]}
```

`reparto.json`: quién es cada uno en todo el vídeo, **con su etiqueta del guion** en minúsculas y sin tildes. Así le llegan solos sus palabras, sus
labios y la expresión que marcaste (`[KEY · sorpresa]`).

```json
{"tendero": {"descripcion": "hombre de 60 años, calvo, bigote canoso, camisa blanca y pantalón gris"}, "key": {"principal": "key"}, "regi": {"principal": "regi"}}
```

- **Uno inventado**: una frase, o los campos de `ESCENAS.md` (§ Los personajes dinámicos). Sale igual en todos los actos. Dilo con lo que se ve:
  edad, piel, pelo, ropa y colores. La ropa se dice como se habla: «vestido de verano amarillo», «traje de rayas azul marino», «falda de cuadros»
  (`ESCENAS.md` § La gente). En `personajes.json` van su sexo y su edad, los mismos con los que se le eligió la voz.
- **Un principal**, solo si lo trae tu carta: `{"principal": "key", "ropa": "sueter_rosa"}`. Su cara no se toca. Su vestuario, en la carta. Si no trae
  a ninguno, todos son inventados: pedir a Key o a Regi da error (los ejemplos de abajo son de un vídeo que sí los lleva).
- **Uno ya creado para este vídeo**: `{"creado": "<id>"}`. El id, en la carta.

`actos/<acto>`: un guion `.py` o una escena `.json`. `platos/<sitio>`: lo que comparten dos actos en el mismo lugar.

| | Guion de `obra.py` (`OBRAS.md`) | JSON de `escena.py` (`ESCENAS.md`) |
|---|---|---|
| Cuándo | Algo del sitio se modela para la historia; alguien llega, se va o se cruza a su hora; algo se transforma; cambia la luz | El sitio se describe con una frase (`"escenario": {"descripcion": "…"}`) y la gente habla, trabaja, coge algo, hace un gesto o anda |
| Cuesta | De una línea (`ob.lugar`) a 30, si se modela | Media docena de líneas |

En la duda, el guion: se parece más a lo que imaginas, y lo que falte se modela allí mismo.

### Un acto en guion, con su plató

```python
"""platos/plaza.py · La plaza del barrio: losas, casas alrededor, árboles y farolas."""
import generadores as GE


def haz(ob):
    az, c = ob.az, ob.col("Plaza")
    GE.caja("Losas", c, (60, 60, 0.1), (0, 10, -0.05), GE.material("Losa de plaza", "#a49a8a", 0.85, relieve=0.4, escala=3.0, desgaste=0.3))
    GE.barrio(c, [(x, 19) for x in range(-26, 27, 13)] + [(s * 17, y) for s in (-1, 1) for y in (0, 12)], 0.0, az, 0.10)
    [GE.arbol(c, (x, y, 0), az.uniform(4.6, 5.8), az) for x, y in ((-5, 5.5), (5, 7))]
    GE.farolas(c, [(-2.9, 4.4, 0), (3.1, 9.0, 0)], 4.2, 0)      # 0 vatios: es de día
    ob.pon("banca", (-2.2, 3.2), 20)
    ob.cielo((0, "tarde"))
```

```python
"""actos/plaza.py · Key espera y Regi llega tarde."""
from platos import plaza

SEMILLA = 11


def haz(ob):
    plaza.haz(ob)
    key, regi = ob.persona("key"), ob.persona("regi")
    key.mueve([("espera", {})], (-0.42, 0.0), 40)                       # las órdenes, dónde empieza y hacia dónde mira el cuerpo
    regi.mueve([("camina", {"a": (0.46, 0.10), "hasta": "p4"}), ("gira", {"hacia": (-0.42, 0.0)}), ("espera", {})], (1.5, 0.9), -55, en_marcha=True)
    regi.gesto("explica", "p4", 1.4)
    ob.planos((0, "conjunto"), ("p2", "primer", key), ("p4-0.1", "medio", regi, {"tras": key}))
```

Para dos o tres que hablan sin moverse del sitio, basta con `ob.charla(key, regi)`: los pone a la distancia y con el giro que mejor quedan.

- **El lugar**: lo primero, probar a describirlo, `ob.lugar("la plaza de un pueblo, con una fuente en medio y farolas")`; trae su suelo, y va antes que la gente. Lo que tenga que ser de una manera concreta, con los generadores (`GE.barrio`, `farolas`, `arbol`, `pasarela`, `malla_terreno`, `rio`, `mata`, `reparte`…), las cosas de la librería con
  `ob.pon("mesa", (1, 2), 30)` (mesa, silla, banca, carro, camioneta, camion, moto, semaforo, senal, poste, cono, valla, bidon, caja_madera,
  andamio, carretilla, pala, roca, pino…) y lo que falte, con las piezas de `formas.py` (`GE.caja`, `cilindro`, `torno`, `tubo`, `perfil`, con su `GE.material`).
- **Lo que cambia a la vista**: `cambios.py` (`arma`, `deshace`, `transforma`, `crece`, `hunde`, `teje`), con sus tiempos por `ob.t("p14")`; y `ob.cielo((0, "tarde"), (("p20", "p26"), "noche"))`, que anochece entre esas dos palabras.

### Si van en algo: que se vea que van

Si la historia pasa en un tren, un coche, un autobús, un barco o un avión, **un plano lo enseña entero y en marcha**, y mejor en los diez primeros segundos. Es una toma de dron, sin cortes, de lejos a cerca: sale con el
vehículo entero en su camino y baja hasta la gente. Dale una frase del narrador de 3,5 a 5 s. Sin ella, parecen estar en un decorado; `realista.py plan` avisa si falta.

```
V = ob.marcha("tren", paisaje="campo seco")      # o ob.marcha([mis piezas], por="via", …)
ob.planos({"de": "p17-0.05", "plano": "aerea", "a": V, "llega": [ana, luis]}, …)
```

Cómo se hace con un vagón o una cabina modelados por ti, con el resto del tren y sin que pese en los demás planos: `OBRAS.md`, § Lo que va en marcha. Es de los actos en guion, no de los de JSON.

### Un acto en JSON

```json
{"escenario": {"tipo": "via", "clima": {"condicion": "despejado", "hora_dia": "tarde"}},
 "personajes": [{"personaje_id": "key", "posicion": [-0.48, 0, 0], "gestos": [["en_jarras", "p11", 1.6]]},
                {"personaje_id": "regi", "posicion": [0.48, 0.1, 0], "gestos": [["señala", "p19", 1.2, [-3, -4, 1.4]]]}],
 "camara": {"planos": [{"de": 0, "plano": "medio", "a": "key"}, {"de": "p12", "plano": "conjunto"}, {"de": "p15-0.1", "plano": "primer", "a": "regi"}]}}
```

Quien habla con otro lo mira sin decirlo. `"plato": "calle"` le pone debajo `platos/calle.json`.

## Los tiempos: con palabras

En cualquier sitio donde vaya un tiempo vale una palabra de la voz: `"p14"`, cuando empieza la 14 del vídeo; `"p14f"`, cuando acaba; `"p14+0.2"`, un poco
después. Nunca segundos a mano. No escribas lo que dicen ni pongas `dice`: sale de la voz. Quien no habla en un acto, escucha: ponle una expresión
(`regi.siente(("p12", "sorpresa"))`) en la palabra que le toca. Quien va a un sitio puede llegar en una palabra: `{"a": (0.5, 0.1), "hasta": "p2"}`
ajusta el paso, y `monta` avisa si no le da tiempo. A quien se le oye y no se le ve hablar (piensa, o su voz va por encima), `habla=False`.

## La cámara, en vertical

| `plano` | Qué se ve | Para qué |
|---|---|---|
| `detalle`, `primer` | La cara; la cara y los hombros | La palabra fuerte. Al menos uno por acto |
| `medio`, `americano` | Hasta la cintura; hasta las rodillas | Hablar con las manos |
| `conjunto`, `entero` | A todos los que salen, enteros | Quién está y dónde. Dos juntos caben a un metro: más separados salen pequeños |
| `general`, `gran_general` | El sitio | Abrir. No se ve quién habla: que no hable nadie, o el narrador |

- **Un corte más no cuesta nada**: es otra cámara en el mismo acto. Cambia de encuadre cada 1,5 a 4,5 s y alterna tamaños. Un acto en un
  solo plano de 8 s es una oportunidad perdida.
- Hablando dos: `conjunto`, `primer` de uno, y `medio` del otro por encima del hombro (`{"tras": key}`), cuando los dos estén ya en su sitio: a quien aún llega lo tapa
  la cabeza del que está de espaldas, y `monta` avisa. La cámara se queda siempre del lado del público.
- `empuje` (0,1 en la palabra fuerte), `gira`, `sube` y los demás, en la cabecera de `encuadre.py`. Todo plano avanza un poco sin decirlo.
- La cámara esquiva lo que tapa, y a una cara que queda a la sombra se le pone sola una luz suave. Si lo quieres oscuro, `"relleno": 0`.
- Los ojos caen por encima del 40 % y los subtítulos van al 70 %. No pongas la cara de nadie agachado o sentado a esa altura.

## Montar y mirar (puerta 5)

```bash
python herramientas/realista.py plan V                                 # qué le toca a cada acto, lo que no cuadra y, de los que van en JSON, lo que no va a salir. Sin Blender: lo primero
python herramientas/realista.py valida "una cala con palmeras"         # cómo se entiende una frase antes de ponerla: qué sale, qué queda con su bulto y qué no
python herramientas/realista.py monta V [acto]                         # de 10 a 20 s por acto; la primera vez, medio minuto más por persona nueva
python herramientas/realista.py revisa V [acto] [--primeros-planos]    # que nada flote, se clave ni se atraviese. Ya lo pasa `monta`; con las fotos de cerca de cada mano, para mirarlas
python herramientas/realista.py fotos V --nombre todos                 # una foto por plano, con su subtítulo, y su hoja
python herramientas/realista.py fotos V --at p12,p31+0.3 --nombre dudas
python herramientas/realista.py fotos V --de 3 --a 5 --fps 6 --nombre anda     # el movimiento de un tramo
python herramientas/labios.py V                                        # los labios, contra la voz: tiene que pasar
```

Lee los avisos de `monta`: miden los pies que resbalan, la gente que se atraviesa, la ropa que asoma, quien se pone delante y quien habla de lejos o de
espaldas. **Mira la hoja entera** con la lista de `short-animado` § 5.4, y además:

- las caras se reconocen y hacen lo que dice la frase; quien escucha también está vivo;
- los pies pisan el suelo y nadie atraviesa una mesa, una pared ni a otro;
- nadie tiene los brazos colgando durante todo el acto: un gesto por frase importante;
- el sitio se reconoce y no está vacío: algo en primer término, algo a media distancia y el fondo. La hora y el tiempo son los de la historia;
- no queda ningún bulto a rayas (un objeto que no existe): hazlo en tu acto con las piezas de `formas.py`, o cámbialo por otro. No lances `modelar.py`: gasta cupo y lo decide una persona.

### Si un acto «requiere corrección»

`monta` pasa el revisor, y con un solo fallo que se vea ese acto **no se pinta en final** (la previa y las fotos, sí). No es un aviso: se arregla en el acto y se monta otra vez. Cada línea dice el fotograma, el objeto, cuánto y qué hacer; el registro entero, en
`renders/realista/<acto>/revision.json`. Lo que más sale:

- **`objeto_flotante` u `objeto_incrustado`**: que lo coja `lleva` (o `hace`), que lo mide, y no una clave puesta a mano. Si ya lo hace, dile por dónde: `por="el lado"`, `pulgar="detrás"`.
- **`orientacion_incoherente`**: la cosa gira sola en una mano quieta. Para verter o enseñar, `inclina=`: gira la muñeca. Nada de claves de giro en el objeto mientras alguien lo lleva.
- **`solapamiento` con un mueble**: sepáralo, o sube la mano (`baja`). Una mano que descansa en la mesa se pide con `sienta` y `manos`, no con el brazo a ojo.
- **`apoyo_*`**: ponlo a la altura que dice la línea.
- Algo que atraviesa **a propósito** (un fantasma, un chorro): `ob.no_revisa(cosa, "por qué")`. Varias piezas de una misma cosa: `ob.junta(a, b)`. Ni lo uno ni lo otro para callar un fallo: lo que se declara queda escrito y lo leen los críticos.

`acepta` da por bueno un acto que el revisor rechaza, y **no es tuyo**: lo decide quien encarga el vídeo. Si crees que el revisor se equivoca, apúntalo en `ESTADO.md` y en `INFORME.md`, con la foto de cerca.
Que apruebe no quita mirar: mide si se atraviesan, no si la mano parece de verdad.

**Un solo Blender a la vez**: ocupa casi 4 GB, y los demás esperan su turno solos. Por eso aquí repartir ahorra poco. Con hasta tres actos, hazlos tú. Con más, un
`montador-acto` por acto, y tú los platós que compartan. Un acto se vuelve a montar solo si cambia su fichero, su plató, su gente o sus palabras.

## La previa y el máster (puertas 7 y 8)

```bash
python herramientas/realista.py estima V                 # cuánto falta y cuánto tardará
python herramientas/realista.py render V --previa        # deja V/renders/previa.mp4
python herramientas/realista.py render V                 # deja V/renders/render.mp4
```

Si contesta que el render **queda pedido**, es lo normal: apunta en `V/ESTADO.md` qué toca al volver y **acaba tu turno**. Es la única vez que se acaba con una
puerta a medias. La fábrica pinta sin gastar cupo y te vuelve a llamar. Entonces sigue `short-animado` donde lo dejaste: `mezcla.py`, `hoja.py`, los críticos.

**Con el render final pedido, o esperando permiso para alquilar (`⏸`), el vídeo está pendiente de render final, no terminado**: ni en `ESTADO.md`, ni en
`INFORME.md`, ni en lo que digas al acabar. Lo que hay hasta entonces es la previa (`V/renders/previa-con-sonido.mp4`).

- **Cada cambio en un acto obliga a pintarlo entero otra vez**: junta las correcciones de los tres críticos y hazlas de una vez. Una sola previa, y otra solo si
  un crítico dijo `rehacer`.
- Lo que no tocas no se repite, y un render cortado sigue por donde iba.
- **Los subtítulos y el sonido se cambian sin pintar nada**: `realista.py une V` y `mezcla.py V`.
- No uses `manos.py render` ni `fotos.py --comprobar`: son del motor de dibujos (aquí la puerta es `monta` sin errores y `labios.py`).

## Trampas

- El público está en `-y` y el fondo en `+y`. Un `giro` de 0 mira a cámara; positivo, hacia la derecha.
- Lo plano (una ficha, una carta, una foto) se coge por el margen, sin tapar lo impreso: ya sale solo. Con las dos manos, `mano="las dos"`.
- Quien habla mueve las manos: `gesticula`, `abre_las_manos`, `cuenta_con_los_dedos` (`ESCENAS.md` § Las manos de quien conversa). Con algo en una, gesticula la otra.
- `señala` pide un punto que la persona tenga delante o al lado. Si le queda a la espalda, `monta` avisa.
- Dos que hablan, a un metro, que es donde los pone `ob.charla`: más cerca se rozan al mover las manos, y más lejos sobra aire en medio.
- Andar y correr piden sitio: son 1,25 y 3,8 m por segundo. Si no lo hay, acorta el plano, no el paso.
- La multitud pide memoria (24 extras, 5 GB). Para una calle con vida, dos o tres personas bastan.
- Un cielo de tormenta deja las caras negras: en los planos de cara bajo la lluvia, `"relleno": 1.7`. La oscuridad es del cielo, no de la gente: no la quites con `oscurece=0`.
- La madera se moja como madera si su material se llama como lo que es (`Tablón`, `Tarima`, `Madera de…`).
- Con mucho cielo en el cuadro, la cara baja hasta los subtítulos: apunta más abajo (`"apunta": 1.1`) o abre el plano.
- La noche se ilumina: farolas con sus vatios (260), una ventana encendida, una luz con `ob.luz`. Sin nada, sale oscura.
- Todo lo que escribes va en `V/`. El taller (`motor/taller/`) no se toca desde un vídeo: lo que le falte, al `INFORME.md`.
