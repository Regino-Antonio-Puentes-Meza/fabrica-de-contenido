"""    python panel/pruebas/prueba_dialogo.py

El guion con varios personajes de herramientas/voz.py, sin red y sin gastar voz: se sustituye la llamada a Cartesia por un tono
falso (una palabra por cada palabra del texto, 0,3 s). Comprueba que las etiquetas `[PERSONAJE]` se leen bien (también la línea
sin etiqueta y los guiones sin ninguna), que a cada personaje le toca su voz, que cada intervención se pide una sola vez y no
se repite al volver a lanzar, que las palabras de voz/turnos.json caen donde deben, y que un guion de siempre no cambia."""
import json
import math
import os
import struct
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "herramientas"))
sys.stdout.reconfigure(encoding="utf-8")
os.environ["FABRICA_CACHE"] = tempfile.mkdtemp(prefix="fabrica-dialogo-cache-")   # sin catálogo de Cartesia: nada de red
import voz  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


# ---- 1. leer el guion
g = "Aquel día todo cambió.\n[REY] ¿Quién la ha cogido?\n[Reina] Tú mismo, anoche.\nY no te acordabas.\n[REY] Vaya.\n"
t = voz.turnos_de(g)
comprueba("lee las etiquetas: narrador antes de la primera, minúsculas, y la línea sin etiqueta sigue con quien hablaba",
          [(x["personaje"], x["texto"]) for x in t] == [("narrador", "Aquel día todo cambió."), ("rey", "¿Quién la ha cogido?"),
                                                         ("reina", "Tú mismo, anoche. Y no te acordabas."), ("rey", "Vaya.")], t)
comprueba("un guion sin etiquetas no es un diálogo", voz.turnos_de("Una frase.\nOtra frase.\n") == [])
comprueba("una etiqueta sola, sin texto, no crea una intervención vacía", [x["personaje"] for x in voz.turnos_de("[A] hola\n[B]\n[A] adiós")] == ["a"])
comprueba("--voces: pares personaje=voz", voz._pares("rey=laura, reina = ramon,mal") == {"rey": "laura", "reina": "ramon"})

# ---- 2. las voces
v = voz.asigna_voces("es-MX", ["rey", "reina", "bufon"], {"reina": "alonso"}, {})
comprueba("la voz pedida manda y a los demás les tocan otras distintas de la casa",
          v["reina"][0] == "alonso" and len({i for _, i in v.values()}) == 3 and v["rey"][0] != "alonso", v)
v5 = voz.asigna_voces("es-MX", list("abcde"), {}, {})
comprueba("si hay más personajes que voces, se repiten sin romper", len(v5) == 5)
v2 = voz.asigna_voces("es-MX", ["rey"], {}, {"rey": voz.VOCES["es-MX"]["mateo"]})
comprueba("se recuerda la voz de la vez anterior (voz.json)", v2["rey"][0] == "mateo", v2)

# ---- 3. montar con Cartesia de mentira
llamadas = []


def falsa(texto: str, voz_id: str, idioma: str):
    llamadas.append((texto, voz_id))
    pal = texto.split()
    n = int(44100 * 0.3 * len(pal))
    pcm = b"".join(struct.pack("<h", int(8000 * math.sin(2 * math.pi * 440 * k / 44100))) for k in range(n))
    return pcm, [{"texto": w, "ini": 0.3 * i, "fin": 0.3 * (i + 1)} for i, w in enumerate(pal)]


voz.locuta = falsa
carpeta = Path(tempfile.mkdtemp(prefix="fabrica-dialogo-"))
turnos = voz.turnos_de(g)
voces = voz.asigna_voces("es-MX", ["narrador", "rey", "reina"], {}, {})
pcm, pal, n = voz.ensambla(turnos, voces, "es-MX", carpeta, False)
comprueba("pide una vez cada intervención, con la voz de su personaje",
          n == 4 and [x[1] for x in llamadas] == [voces[x["personaje"]][1] for x in turnos], llamadas)
comprueba("las palabras salen en orden y con sus índices: 4 + 4 + 7 + 1 = 16", len(pal) == 16 and
          [(x["desde"], x["hasta"]) for x in turnos] == [(0, 3), (4, 7), (8, 14), (15, 15)], [(x["desde"], x["hasta"]) for x in turnos])
comprueba("cada intervención empieza después de que acabe la anterior (más el hueco)",
          all(pal[b["desde"]]["ini"] >= pal[a["hasta"]]["fin"] for a, b in zip(turnos, turnos[1:])))
llamadas.clear()
voz.ensambla(voz.turnos_de(g), voces, "es-MX", carpeta, False)
comprueba("al volver a lanzar sin cambios no llama a Cartesia", llamadas == [], llamadas)
voz.ensambla(voz.turnos_de(g.replace("Vaya.", "Caramba.")), voces, "es-MX", carpeta, False)
comprueba("si cambia una intervención, solo se vuelve a pedir esa", [x[0] for x in llamadas] == ["Caramba."], llamadas)
voz.ensambla(voz.turnos_de(g.replace("Vaya.", "Caramba.")), voces, "es-MX", carpeta, True)
comprueba("--rehacer las pide todas", len(llamadas) == 1 + 4, len(llamadas))
voz.ensambla(voz.turnos_de("[A] hola"), {"a": ("x", "1")}, "es-MX", carpeta, False)
comprueba("un guion más corto no deja intervenciones viejas en voz/turnos/", sorted(p.stem for p in (carpeta / "turnos").glob("*.wav")) == ["00"])

# ---- 4. el habla de cada personaje
turnos = voz.turnos_de(g)
voz.ensambla(turnos, voces, "es-MX", carpeta, True)
final = [{"i": i, "texto": w["texto"], "ini": i * 0.3, "fin": i * 0.3 + 0.3} for i, w in enumerate(pal)]
habla = voz.escribe_turnos(carpeta, turnos, voces, final)
datos = json.loads((carpeta / "turnos.json").read_text(encoding="utf-8"))
comprueba("habla: tramos de palabras por personaje, en el formato del motor (el rey, dos veces)",
          habla == {"narrador": [["p0", "p3f"]], "rey": [["p4", "p7f"], ["p15", "p15f"]], "reina": [["p8", "p14f"]]}, habla)
comprueba("turnos.json lleva la voz de cada personaje y los tiempos de cada intervención",
          datos["personajes"]["rey"]["voz"] == voces["rey"][0] and abs(datos["turnos"][1]["ini"] - 1.2) < 1e-6, datos["personajes"]["rey"])

print("\nTODO BIEN" if not fallos else f"\n{len(fallos)} MAL")
sys.exit(1 if fallos else 0)
