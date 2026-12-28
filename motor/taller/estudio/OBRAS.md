# Obras: de unas indicaciones a una escena que cambia

Es la forma de trabajar del 2D, en Blender. A partir del texto, el director escribe un guion corto en Python por escena: qué lugar es, quién
sale, qué se transforma y cuándo. No hay catálogo que rellenar: el lugar se hace con generadores, y lo que no cubran se modela en ese
mismo guion con las piezas de `formas.py`.

El modo JSON (`ESCENAS.md`) sigue sirviendo para un plano hecho de objetos de la librería.

## Las órdenes

```bash
B=~/taller-3d/blender-4.5.18-linux-x64/blender; E=motor/taller/estudio; S=~/estudio3d/obras/puente; G=$E/ejemplos/puente_que_cambia.py
$B -b --python $E/obra.py -- $G $S                                                        # monta el .blend
$B -b $S/puente_que_cambia.blend --python $E/comprueba_movimiento.py                      # pies que resbalan, tirones, y si va erguida
$B -b --python $E/obra.py -- $G $S --solo-render --foto 1,90,140,270 --ancho 400 --muestras 16      # fotos, para mirar y corregir
$B -b --python $E/obra.py -- $G $S --solo-render --render --ancho 720 --muestras 24       # los fotogramas y el vídeo
```

`--desde` y `--hasta` hacen un tramo. Un render cortado sigue por donde iba; tras cambiar el guion, hay que borrar `fotogramas/`.

## El guion

Define `SEGUNDOS`, y si quiere `TAMANO` y `SEMILLA`, y una función `haz(ob)`. Se copia de `ejemplos/puente_que_cambia.py` (un lugar
que se transforma) o de `ejemplos/encuentro.py` (dos personas que se hablan y salen corriendo).

| De | Qué hay |
|---|---|
| `ob` (`obra.py`) | `persona(quien)`: alguien de la librería, una frase o los campos de `ESCENAS.md` (también `recurrente` y `cambios`). A ella se le dan indicaciones (abajo); `cielo`, `luz`, `camara`, `col` |
| `generadores.py`: ciudad | `pasarela`, `barrio`, `farolas`, `arbol` |
| `generadores.py`: campo | `malla_terreno` (con una altura por estado), `suelo_de_montana`, `mata`, `rio`, `reparte` (miles de copias sobre una superficie) |
| `generadores.py`: otros | `puente_de_cuerda`; `junta` y `copia` para piezas propias; `fractal` para relieves |
| `cambios.py` | `deshace`, `arma`, `teje` (sogas que crecen a lo largo), `hunde`, `crece`, `transforma` (el suelo pasa a otra forma), `cielo` (hora y luz), y `ola`, que reparte los tiempos |

Los tiempos van en segundos. La cámara se da por puntos, y cada punto puede seguir a quien anda.

## Las indicaciones a una persona

```python
ella = ob.persona("ref_mujer")      # o ob.persona("mujer mayor, piel morena, abrigo verde", "abuela")
ella.mueve([("camina", {"a": (0, 1)}), ("espera", {"seg": 1.2}), ("corre", {"metros": 12, "animo": "alegre"})], sitio=(0, 5), en_marcha=True, sigue=True)
ella.mira((0.8, el), (4.7, None)); ella.siente((1.7, "contento"), (5.0, "risa")); ella.dice(3.1, "¡Vamos, corre!"); ella.gesto("saluda", 0.5, 1.6)
```

| Indicación | Qué admite |
|---|---|
| `mueve`: ir | `pasea`, `camina`, `deprisa`, `trota`, `corre`, `esprinta`. A un punto o por varios (`a`), unos `metros` o unos `seg`, con `giro` y `vel` si hacen falta |
| `mueve`: de lado y de espaldas | `lado` (abre un pie y junta el otro) y `cruza` (más deprisa: un pie pasa por delante y luego por detrás), con `hacia` `izquierda` o `derecha`, las suyas; `retrocede`. El cuerpo sigue mirando a donde miraba |
| `mirando`, en cualquiera de ir | Va a un sitio con el cuerpo hacia otro: un punto, unos grados o `"frente"` |
| `dirige` | Como con una palanca: `{"vector": [(0, (0, 1)), (2, (-1, 0)), (4, (0, 0))]}`. Cada (x, y) vale hasta el siguiente: x a su derecha, y hacia delante, 1 es andar normal. La mezcla y los cambios suaves salen solos |
| `mueve`: en el sitio | `espera`, `gira` (`grados` o `hacia`), `salta` (`alto`, `metros`), `agacha`, `sienta` (`asiento`) |
| `animo`, en cada orden | Cómo actúa: `nervioso`, `confiado`, `miedo`, `enfadado`, `timido`, `relajado`, `alegre`, `cansado`, `triste`, `prisa`, `orgulloso`, `sigiloso`, `mayor`. Con «muy» o «un poco», y mezclados: `{"nervioso": 0.6, "cansado": 0.4}`. Cada orden puede llevar el suyo |
| `siente` | `neutro` (la de serie), `contento`, `sonrisa`, `risa`, `sorpresa`, `miedo`, `preocupado`, `enfado`, `triste`, `serio`, `pensativo`… (`EXPRESIONES`, en `actuacion.py`) |
| `dice` | Un texto, o las palabras con su tiempo (`palabras.json` de la voz): los labios hacen cada letra |
| `gesto` | `saluda`, `explica`, `celebra`, `en_jarras`, `se_frota` (las manos), `cruza_los_brazos`, `piensa`, `se_protege`, `equilibrio`, `señala` (a un punto) |
| `mira` | Un punto, otra persona, unos grados o `None` (al frente). Un tercer número, de 0 a 1, es cuánto de la mirada hace la cabeza; sin él, casi toda parada y un 40 % en marcha, y los ojos ponen el resto |
| `atiende` | La cabeza sigue en vivo a un objeto de Blender que se mueve: `ella.atiende(bola, (1, 1), (6, 0))`. Es una restricción del hueso de la cabeza y se puede tocar en el .blend |

No hay una animación por acción. Un plan da la velocidad y el rumbo, de ahí salen las pisadas y de las pisadas el resto del cuerpo; por eso
arrancar, frenar, girar o pasar de andar a correr no necesita nada nuevo. Una forma de ir más es una línea en `VELOCIDAD` o en `ANIMOS`
(`movimiento.py`). Cómo pisa quien anda y quien corre está en `PISA`; de lado y de espaldas, en `LADO` y `ATRAS`.

**Las direcciones se mezclan antes de pisar, no después.** La mezcla de adelante, de lado y atrás se hace con las reglas del paso, y las pisadas salen ya
mezcladas. Mezclar poses o pistas NLA movería el pie que está apoyado. `ejemplos/en_todas_direcciones.py` lo enseña todo en un plano.

**La actuación va en capas del NLA.** La pista `locomoción` lleva las piernas y la cadera, con el paso ya cambiado por el ánimo; cada estilo suma
encima su tronco, sus brazos y su cabeza, con la influencia que le toque. Por eso los pies no resbalan al mezclar dos.

**La cara es neutra si no se dice otra cosa.** Con una actuación pone la suya, y `siente` manda sobre ella. La expresión va con lo que pasa, y vuelve a `neutro` cuando el momento acaba.

## Lo que conviene saber

- **Una transformación se entiende si algo no cambia.** En el ejemplo, ella sigue andando al mismo paso mientras cambia todo lo demás.
- **Lo nuevo asoma antes de que se vaya lo viejo**: los pasamanos de cuerda crecen un tercio de segundo antes de que se abra el suelo.
- **Lo que sale o se va no cuesta**: `arma`, `deshace` y compañía lo quitan del render cuando no está.
- **De lejos, `aligera`**: el pelo rizado es lo que más tarda en prepararse.
- **EEVEE no arranca dentro de WSL** (no hay acceso a la gráfica para OpenGL), así que aquí se renderiza con Cycles.
