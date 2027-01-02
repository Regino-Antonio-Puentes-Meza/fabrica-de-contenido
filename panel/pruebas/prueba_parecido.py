"""    python panel/pruebas/prueba_parecido.py

¿Se parece un personaje nuestro a uno conocido? (herramientas/parecido.py, 31-12-2026). Lo que se comprueba:

  - la distancia entre colores es la publicada (pares de referencia de Sharma, Wu y Dalal, 2005);
  - la tabla de conocidos está entera, con su fuente, y no dice que algo tiene fuente si es a ojo sin decirlo;
  - las reglas: una copia suspende, con cuatro rasgos pasa y con cinco no, y la especie, el color y el emblema juntos bastan para suspender;
  - no se cuela nadie por un hueco: colores cambiados de orden, fieltro contra lana, un personaje a medio describir;
  - los personajes de hoy suspenden (es la queja de la que salió todo esto) y los de la muestra pasan, menos uno que se dice;
  - y las siluetas: igual a otro tamaño o en espejo es igual.

Sin red, sin Claude y sin navegador."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "herramientas"))
sys.stdout.reconfigure(encoding="utf-8")
import parecido as p  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def falla(f, *a) -> str:
    try: f(*a)
    except ValueError as e: return str(e)
    return ""


print("Los colores")
PARES = [((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425), ((50, -1.3802, -84.2814), (50, 0, -82.7485), 1.0), ((50, 2.5, 0), (73, 25, -18), 27.1492), ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644),
         ((22.7233, 20.0904, -46.6940), (23.0331, 14.9730, -42.5619), 2.0373), ((50, 2.49, -0.0010), (50, -2.49, 0.0011), 7.2195), ((6.7747, -0.2908, -2.4247), (5.8714, -0.0985, -2.2286), 0.6377)]
lab, p._lab = p._lab, lambda x: x
mal = [(a, b, bien, round(p.distancia(a, b), 4)) for a, b, bien in PARES if abs(p.distancia(a, b) - bien) > 1e-3]
p._lab = lab
comprueba("la distancia entre colores da lo publicado en siete pares de referencia", not mal, mal)
comprueba("el blanco es blanco, y un color contra sí mismo, 0", all(abs(x - y) < 0.01 for x, y in zip(p._lab("#ffffff"), (100, 0, 0))) and p.distancia("#d62f5d", "#D62F5D") == 0)
comprueba("lo que no es un color se dice", "no es un color" in falla(p.distancia, "rojo", "#ffffff"))

print("La tabla")
T = p.conocidos()
comprueba("hay al menos veinte conocidos, y ninguno repetido", len(T) >= 20 and len({q["nombre"] for q in T}) == len(T), len(T))
comprueba("cada uno trae los diez rasgos (o null, si no se sabe)", not [q["nombre"] for q in T if any(r not in q for r in p.RASGOS)], [q["nombre"] for q in T if any(r not in q for r in p.RASGOS)])
comprueba("y su fuente, con dirección", all(q["fuentes"] and all(f.startswith("https://") for f in q["fuentes"]) for q in T))
raros = [(q["nombre"], r) for q in T for r in q["confirma"] if r not in p.RASGOS or q[r] is None]
comprueba("lo que dice confirmado es un rasgo que está puesto", not raros, raros)
comprueba("los colores lo son", not [q["nombre"] for q in T for c in ("color", "color2") if q[c] and falla(p._lab, q[c])])
comprueba("no hay ninguna imagen: solo palabras y medidas", not [f for q in T for f in q["fuentes"] if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".gif"))])

print("Las reglas")
# un conocido inventado: los de la tabla pueden cambiar, y la regla no
C = {"nombre": "Uno", "de": "prueba", "especie": "pato", "color": "#2060c0", "color2": "#f0d020", "emblema": ["casco"], "prenda": "mono", "pelo": "cresta", "ojos": "iris #2fae93", "borde": "sin", "acabado": "3d_liso", "cabeza": ["pera", 3]}
OTRO = {"nombre": "Otro", "especie": "oso", "color": "#c02020", "color2": "#101010", "emblema": ["llave"], "prenda": "capa", "pelo": "tupe", "ojos": "punto", "borde": "tinta", "acabado": "2d", "cabeza": ["caja", 5]}
con = lambda *r, **k: {**OTRO, **{x: C[x] for x in r}, **k}
uno = lambda q, c=C: p.mira(q, [c])["cerca"][0]
comprueba("una copia coincide en los diez y suspende", len(uno({**C, "nombre": "Copia"})["en"]) == 10 and not p.mira({**C, "nombre": "Copia"}, [C])["pasa"], uno({**C, "nombre": "Copia"}))
comprueba("uno distinto en todo no coincide en nada", uno(OTRO)["en"] == [], uno(OTRO))
comprueba("con cuatro rasgos iguales pasa", uno(con("prenda", "pelo", "ojos", "borde"))["pasa"] and len(uno(con("prenda", "pelo", "ojos", "borde"))["en"]) == 4)
comprueba("con cinco, no", not uno(con("prenda", "pelo", "ojos", "borde", "cabeza"))["pasa"])
tres = uno(con("especie", "color", "emblema"))
comprueba("la especie, el color y el emblema juntos bastan para suspender, aunque solo sean tres", len(tres["en"]) == 3 and tres["clave"] and not tres["pasa"], tres)
cruz = uno(con(color=C["color2"], color2=C["color"]))
comprueba("los mismos colores en otro orden son los mismos colores", cruz["en"] == ["color", "color2"], cruz)
comprueba("si solo se cruza uno, cuenta uno", uno(con(color2=C["color"]))["en"] == ["color2"], uno(con(color2=C["color"])))
comprueba("un tono casi igual cuenta; uno que se distingue, no", uno(con(color="#2a68c8"))["en"] == ["color"] and uno(con(color="#20a0c0"))["en"] == [])
comprueba("el iris cuenta por su color, no por ser iris", uno(con(ojos="iris #35a890"))["en"] == ["ojos"] and uno(con(ojos="iris #7a3a18"))["en"] == [])
comprueba("fieltro, lana y trapo son lo mismo a la vista", p.igual("acabado", "fieltro", "lana") and p.igual("acabado", "trapo", "fieltro") and not p.igual("acabado", "fieltro", "3d_liso"))
comprueba("que ninguno lleve ropa no es parecerse", uno(con(prenda="ninguna"), {**C, "prenda": "ninguna"})["en"] == [])
comprueba("la cabeza: la misma forma y casi las mismas cabezas de alto", p.igual("cabeza", ["pera", 3], ["pera", 3.4]) and not p.igual("cabeza", ["pera", 3], ["pera", 4]) and not p.igual("cabeza", ["pera", 3], ["caja", 3]))
nose = uno({**C, "nombre": "Copia"}, {**C, "color": None, "prenda": None})
comprueba("lo que no se sabe de un conocido no cuenta, y se dice", "color" not in nose["en"] and nose["sin_saber"] == ["color", "prenda"], nose)
comprueba("un personaje a medio describir no pasa: se pide lo que falta", "le falta" in falla(p.mira, {k: v for k, v in OTRO.items() if k != "ojos"}, [C]))
comprueba("el que se parece demasiado sale el primero, aunque otro coincida en más", p.mira(con("especie", "color", "emblema"), [{**OTRO, "nombre": "Cuatro", "de": "x", "especie": "x", "color": "#00ff00", "color2": "#ff00ff", "emblema": [], "prenda": "x", "pelo": "x"}, C])["cerca"][0]["con"] == "Uno")

print("Los nuestros")
M = RAIZ / "docs/muestra-personajes"
if (M / "rasgos.json").is_file():
    hoy, nuevos = [json.loads((M / f).read_text(encoding="utf-8")) for f in ("rasgos-hoy.json", "rasgos.json")]
    comprueba("los personajes de hoy suspenden: es la queja de la que salió esto", hoy and not [q["nombre"] for q in hoy if p.mira(q)["pasa"]])
    mal = [(q["nombre"], q["de"], p.mira(q)["cerca"][0]["con"]) for q in nuevos if not p.mira(q)["pasa"]]
    # el robot de «Semillas» pasaba con 40 conocidos; con 81 coincide en cinco rasgos con Chase. Sus rasgos no se retocan para que pase: se dice cuál es
    comprueba(f"de los {len(nuevos)} de la muestra pasan todos menos el robot de «Semillas»", len(nuevos) == 12 and [(a, b) for a, b, _ in mal] == [("El robot", "Semillas")], mal)

print("Las siluetas")
with tempfile.TemporaryDirectory(prefix="fabrica-parecido-") as d:
    D = Path(d)

    def pinta(nombre: str, dentro, an: int = 200, al: int = 200) -> Path:      # un PGM a mano: figura negra sobre blanco
        f = D / f"{nombre}.pgm"; f.write_bytes(f"P5 {an} {al} 255\n".encode() + bytes(0 if dentro(x, y) else 255 for y in range(al) for x in range(an))); return f
    ele = lambda x, y: (40 <= x < 70 and 20 <= y < 180) or (40 <= x < 130 and 150 <= y < 180)
    s = {n: p.silueta(f) for n, f in {"ele": pinta("ele", ele), "chica": pinta("chica", lambda x, y: ele(x * 2 - 60, y * 2 - 60)), "espejo": pinta("espejo", lambda x, y: ele(199 - x, y)), "redonda": pinta("redonda", lambda x, y: (x - 100) ** 2 + (y - 100) ** 2 < 6400)}.items()}
    comprueba("la misma figura, a la mitad de tamaño y en otro sitio, es la misma", p.solape(s["ele"], s["chica"]) > 95, p.solape(s["ele"], s["chica"]))
    comprueba("y en espejo también", p.solape(s["ele"], s["espejo"]) > 95, p.solape(s["ele"], s["espejo"]))
    comprueba("dos figuras distintas se solapan poco", p.solape(s["ele"], s["redonda"]) < 60, p.solape(s["ele"], s["redonda"]))
    comprueba("una foto sin figura se dice", "no hay ninguna figura" in falla(p.silueta, pinta("vacia", lambda x, y: False)))

    print("La orden")
    corre = lambda *a: subprocess.run([sys.executable, str(RAIZ / "herramientas/parecido.py"), *map(str, a)], capture_output=True, text=True, encoding="utf-8")
    j = D / "uno.json"; j.write_text(json.dumps([{**T[0], "nombre": "Copia"}]), encoding="utf-8"); c = corre("mira", j)
    comprueba("con una copia avisa y sale mal", c.returncode == 1 and "se parece demasiado" in c.stdout and T[0]["nombre"] in c.stdout, c.stdout + c.stderr)
    c = corre("mira", j, "--json"); comprueba("con --json, los datos y nada más", c.returncode == 0 and json.loads(c.stdout)[0]["pasa"] is False, c.stdout[:200])
    j.write_text(json.dumps([{"nombre": "A medias"}]), encoding="utf-8"); c = corre("mira", j)
    comprueba("si a uno le falta algo, lo dice sin volcar el error", c.returncode == 1 and "le falta" in c.stderr and "Traceback" not in c.stderr, c.stderr)
    comprueba("la tabla se lee y cuenta lo que tiene fuente", f"{len(T)} conocidos" in corre("tabla").stdout and "a ojo" in corre("tabla").stdout)
    comprueba("dos siluetas iguales salen mal", corre("siluetas", D / "ele.pgm", D / "espejo.pgm").returncode == 1)
    comprueba("sin nada, enseña la ayuda", "parecido.py mira" in corre().stdout)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
