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
| 6 · El sonido | Si alguien cava, `realista.py suena V` da el segundo de cada golpe de pala y de cada caída de tierra. Lo demás, igual |
| 7 y 8 · Previa y máster | El render **no se espera** (aquí son horas; en máquinas alquiladas, minutos): queda pedido, acabas tu turno y la fábrica te vuelve a llamar con él hecho |

**Lo que hace bien**: dos o tres personas que hablan y reaccionan, caras de cerca, gente que anda, corre, se sienta, se agacha o salta,
la hora del día, la niebla, **que rompa a llover a la vista** (`ob.llueve`: la gente, la ropa y el suelo se van mojando), llevar algo en la mano (`viejo.lleva(paraguas)`),
un lugar que se transforma delante de la cámara, y **cavar con una pala**, con el hoyo, el montón y la tierra que vuela de verdad. Se pide con una frase: `regi.trabaja("cava una zanja en barro, cansado")` en un guion, o `"trabajo"` en un
JSON (`ESCENAS.md` § Un trabajo, desde una frase).

**Lo que aún no sabe**: animales; agua con corriente, olas o que salpica al pisarla; plantar, tapar, picar o usar otra herramienta; comer, beber o manejar cosas con los
dedos (en la mano se lleva algo). Si la historia lo necesita, cuéntalo de
otra forma (se habla de ello, o se ve el antes y el después). Si ni así, dilo en el `INFORME.md`: ese vídeo era para otro estilo.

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
  edad, piel, pelo, ropa y colores. En `personajes.json` van su sexo y su edad, los mismos con los que se le eligió la voz.
- **Un principal**, solo si lo trae tu carta: `{"principal": "key", "ropa": "sueter_rosa"}`. Su cara no se toca. Su vestuario, en la carta. Si no trae
  a ninguno, todos son inventados: pedir a Key o a Regi da error (los ejemplos de abajo son de un vídeo que sí los lleva).
- **Uno ya creado para este vídeo**: `{"creado": "<id>"}`. El id, en la carta.

`actos/<acto>`: un guion `.py` o una escena `.json`. `platos/<sitio>`: lo que comparten dos actos en el mismo lugar.

| | Guion de `obra.py` (`OBRAS.md`) | JSON de `escena.py` (`ESCENAS.md`) |
|---|---|---|
| Cuándo | El sitio se hace para la historia; alguien llega, se va o se cruza; algo se transforma; cambia la luz | El sitio es de los que ya hay (`via`, `interior`, `obra`, `bosque`, `huerto`, `industrial`, `tunel_construccion`) y la gente habla, hace un gesto o anda un poco |
| Cuesta | Escribir el lugar: de 10 a 30 líneas | Media docena de líneas |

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

- **El lugar**: los generadores (`GE.barrio`, `farolas`, `arbol`, `pasarela`, `malla_terreno`, `rio`, `mata`, `reparte`…), las cosas de la librería con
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
python herramientas/realista.py plan V                                 # qué le toca a cada acto, y lo que no cuadra. Sin Blender: lo primero
python herramientas/realista.py monta V [acto]                         # de 10 a 20 s por acto; la primera vez, medio minuto más por persona nueva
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

- **Cada cambio en un acto obliga a pintarlo entero otra vez**: junta las correcciones de los tres críticos y hazlas de una vez. Una sola previa, y otra solo si
  un crítico dijo `rehacer`.
- Lo que no tocas no se repite, y un render cortado sigue por donde iba.
- **Los subtítulos y el sonido se cambian sin pintar nada**: `realista.py une V` y `mezcla.py V`.
- No uses `manos.py render` ni `fotos.py --comprobar`: son del motor de dibujos (aquí la puerta es `monta` sin errores y `labios.py`).

## Trampas

- El público está en `-y` y el fondo en `+y`. Un `giro` de 0 mira a cámara; positivo, hacia la derecha.
- `señala` pide un punto que la persona tenga delante o al lado. Si le queda a la espalda, `monta` avisa.
- Dos que hablan, a un metro, que es donde los pone `ob.charla`: más cerca se rozan al mover las manos, y más lejos sobra aire en medio.
- Andar y correr piden sitio: son 1,25 y 3,8 m por segundo. Si no lo hay, acorta el plano, no el paso.
- La multitud pide memoria (24 extras, 5 GB). Para una calle con vida, dos o tres personas bastan.
- Un cielo de tormenta deja las caras negras: en los planos de cara bajo la lluvia, `"relleno": 1.7`.
- Con mucho cielo en el cuadro, la cara baja hasta los subtítulos: apunta más abajo (`"apunta": 1.1`) o abre el plano.
- La noche se ilumina: farolas con sus vatios (260), una ventana encendida, una luz con `ob.luz`. Sin nada, sale oscura.
- Todo lo que escribes va en `V/`. El taller (`motor/taller/`) no se toca desde un vídeo: lo que le falte, al `INFORME.md`.
