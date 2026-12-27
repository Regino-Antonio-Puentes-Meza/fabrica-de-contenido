"""    python panel/pruebas/prueba_expresiones.py

Las expresiones del guion (plan de trabajo, F2), sin red y sin gastar voz: `[LUCÍA · sorpresa]` se lee bien, cada emoción se
pide aparte, la risa dentro de la frase, lo que va a Cartesia en cada idioma (la emoción solo en inglés, el volumen en todos),
que una intervención de antes sin emoción no se vuelve a pedir, que turnos.json lleva la cara y el efecto de cada una para el
motor (con nombres que el motor conoce) y los avisos (una que no existe, dos fuertes juntas)."""
import json
import os
import re
import struct
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "herramientas"))
sys.stdout.reconfigure(encoding="utf-8")
os.environ["FABRICA_CACHE"] = tempfile.mkdtemp(prefix="fabrica-expresiones-cache-")
import voz  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


# ---- 1. leer el guion
g = ("[NARRADOR] Aquel día, Lucía volvió a casa.\n[LUCÍA · sorpresa] ¡¿Has vendido la casa?!\n[MATEO | contento] Para comprar un barco.\n"
     "Uno precioso.\n[MATEO, risa] Je, je.\n[LUCIA] No me lo puedo creer [risa]\n[risa] Y se fue.\n")
t = voz.turnos_de(g)
comprueba("lee la expresión de la etiqueta, con «·», «|» o «,», y las tildes no cuentan",
          [(x["personaje"], x["emocion"]) for x in t] == [("narrador", None), ("lucia", "sorpresa"), ("mateo", "contento"), ("mateo", "risa"), ("lucia", None)],
          [(x["personaje"], x["emocion"]) for x in t])
comprueba("la línea sin etiqueta sigue con quien hablaba y con su misma expresión", t[2]["texto"] == "Para comprar un barco. Uno precioso.", t[2])
comprueba("el mismo personaje con otra expresión es otra intervención (cada emoción se pide aparte)", t[2]["emocion"] != t[3]["emocion"] and len(t) == 5)
comprueba("[risa] al principio de una línea no es un personaje: la frase sigue con quien hablaba",
          t[4]["personaje"] == "lucia" and t[4]["texto"].endswith("[risa] Y se fue."), t[4])
comprueba("un guion sin etiquetas sigue siendo de una sola voz, aunque lleve [risa]", voz.turnos_de("Hola.\nJa [risa]\n") == [])

# ---- 2. lo que va a Cartesia
comprueba("en inglés: la emoción de Cartesia", voz.config_de("en", "sorpresa") == {"emotion": "surprised"}, voz.config_de("en", "sorpresa"))
comprueba("en español: nada de emoción (Cartesia no la atiende), pero el volumen sí",
          voz.config_de("es-CO", "sorpresa") == {} and voz.config_de("es-CO", "susurro") == {"volume": 0.65}
          and voz.config_de("es-ES", "grito") == {"volume": 1.4}, (voz.config_de("es-CO", "sorpresa"), voz.config_de("es-CO", "susurro")))
comprueba("una expresión que no existe o ninguna: nada", voz.config_de("en", "misterio") == {} and voz.config_de("en", None) == {})
comprueba("la risa: [laughter] en inglés; en español se quita (no se sabe si la leería en voz alta)",
          voz.texto_cartesia("No way [risa] really", "en") == "No way [laughter] really"
          and voz.texto_cartesia("No me lo creo [risa]", "es-MX") == "No me lo creo", voz.texto_cartesia("No me lo creo [risa]", "es-MX"))
comprueba("cada expresión de la casa tiene una cara y un efecto que el motor conoce (motor/API.md § 14)",
          all(e[2] in voz_api for e in voz.EMOCIONES.values() for voz_api in [re.search(r"\*\*Expresiones\*\* \(\d+\): ([^\n]+)", (RAIZ / "motor" / "API.md").read_text(encoding="utf-8")).group(1)])
          and all(not e[3] or e[3] in re.search(r"\*\*Efectos\*\* \(\d+\): ([^\n]+)", (RAIZ / "motor" / "API.md").read_text(encoding="utf-8")).group(1)
                  for e in voz.EMOCIONES.values()))

# ---- 3. montar con Cartesia de mentira
llamadas = []


def falsa(texto, voz_id, idioma, emocion=None, config=None, crudo=False):
    llamadas.append({"texto": voz.texto_cartesia(texto, idioma), "config": voz.config_de(idioma, emocion)})
    pal = voz.texto_cartesia(texto, idioma).split()
    n = int(44100 * 0.3 * len(pal))
    return bytes(n * 2), [{"texto": w, "ini": 0.3 * i, "fin": 0.3 * (i + 1)} for i, w in enumerate(pal)]


voz.locuta = falsa
carpeta = Path(tempfile.mkdtemp(prefix="fabrica-expresiones-"))
voces = voz.asigna_voces("en", ["narrador", "lucia", "mateo"], {}, {})
turnos = voz.turnos_de(g)
pcm, pal, n = voz.ensambla(turnos, voces, "en", carpeta, False)
comprueba("en inglés, cada intervención con emoción la pide a Cartesia", [x["config"] for x in llamadas][1:4] == [{"emotion": "surprised"}, {"emotion": "happy"}, {"emotion": "happy"}],
          [x["config"] for x in llamadas])
comprueba("y la risa de dentro de la frase va como [laughter]", "[laughter]" in llamadas[-1]["texto"], llamadas[-1])
# una intervención grabada antes de esto (sin emoción) no se vuelve a pedir: su clave no cambia
carpeta2 = Path(tempfile.mkdtemp(prefix="fabrica-expresiones-2-"))
t2 = voz.turnos_de("[A] Hola.\n[B] Adiós.\n")
voz.ensambla(t2, {"a": ("x", "1"), "b": ("y", "2")}, "es-MX", carpeta2, False)
ficha = json.loads((carpeta2 / "turnos" / "00.json").read_text(encoding="utf-8"))
import hashlib  # noqa: E402
comprueba("una intervención sin emoción guarda la misma clave que antes de F2 (no se vuelve a pagar)",
          ficha["clave"] == hashlib.sha1("es-MX|1|Hola.".encode("utf-8")).hexdigest(), ficha["clave"])

# ---- 4. turnos.json y los avisos
final = [{"i": i, "texto": w["texto"], "ini": i * 0.3, "fin": i * 0.3 + 0.3} for i, w in enumerate(pal)]
voz.escribe_turnos(carpeta, turnos, voces, final)
datos = json.loads((carpeta / "turnos.json").read_text(encoding="utf-8"))
em = datos.get("emociones") or []
comprueba("turnos.json lleva las expresiones: quién, cuál, desde qué palabra, su cara y su efecto",
          em and em[0] == {"personaje": "lucia", "emocion": "sorpresa", "t": f"p{turnos[1]['desde']}", "hasta": f"p{turnos[1]['hasta']}f",
                           "cara": "sorpresa", "efecto": "exclamacion"}, em[:1])
av = voz.avisos_emociones(turnos, final)
comprueba("avisa de dos expresiones fuertes demasiado juntas (la sorpresa y la risa, a menos de 8 s)", any("dos expresiones fuertes" in a for a in av), av)
t3 = voz.turnos_de("[A · misterio] Hola.\n")
t3[0]["desde"] = 0
comprueba("y de una expresión que la casa no conoce", any("misterio" in a for a in voz.avisos_emociones(t3, final)), voz.avisos_emociones(t3, final))
sin = voz.turnos_de("[A] Hola.\n[B] Adiós.\n")
voz.escribe_turnos(carpeta, voz.ensambla(sin, {"a": ("x", "1"), "b": ("y", "2")}, "es-MX", carpeta, False) and sin, {"a": ("x", "1"), "b": ("y", "2")}, final)
comprueba("sin expresiones, turnos.json es el de siempre (sin `emociones`)", "emociones" not in json.loads((carpeta / "turnos.json").read_text(encoding="utf-8")))

print("\nTODO BIEN" if not fallos else f"\n{len(fallos)} MAL")
sys.exit(1 if fallos else 0)
