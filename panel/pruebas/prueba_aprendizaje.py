"""    python panel/pruebas/prueba_aprendizaje.py

El autoaprendizaje (plan de trabajo, F3), sin Claude y sin red: las medidas de un vídeo, el ciclo de las lecciones (los 10
primeros vídeos solo las activa el dueño; después, solas al confirmarse en 2; se retiran con 2 culpas y caducan en 10
vídeos), lo que recibe el director en su carta (solo las que le valen, con tope), la biblioteca (que guarda solo ficheros
de la escena y copia solo a la carpeta de un vídeo), lo que se pide al motor, lo que el dueño elimina (y que no vuelve), y que `fabrica.py` mete «Lo aprendido» en la
carta y apunta qué lecciones dio."""
import atexit
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ORIGEN = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding="utf-8")
fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


T = Path(tempfile.mkdtemp(prefix="fabrica-aprende-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca", "claves.env"))
ENV = {**os.environ, "HOME": str(T / "home"), "PYTHONUTF8": "1", "FABRICA_SIN_MAQUINAS": "1", "NOCTURNO_DATOS": str(T / "datos"),
       "MANOS_CASA": str(T / "manos")}
(T / "home").mkdir()


def py(codigo: str) -> dict:
    r = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, 'herramientas'); import aprendizaje as a\n" + codigo],
                       cwd=R, env=ENV, capture_output=True, text=True, encoding="utf-8", timeout=120)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": (r.stdout + r.stderr)[-900:]}


def video(nombre: str, **encargo) -> Path:
    v = R / "videos" / nombre
    (v / "escena" / "platos").mkdir(parents=True, exist_ok=True)
    (v / "escena" / "fotos-banco" / "banco").mkdir(parents=True, exist_ok=True)
    (v / "renders").mkdir(parents=True, exist_ok=True)
    (v / "encargo.json").write_text(json.dumps({"nombre": nombre, "idioma": "es-ES", "idioma_nombre": "español", "nicho": "finanzas",
                                                "modelo": "claude-opus-5-5", "idea": "una idea", "fuente_url": "", "fuente_fichero": "",
                                                **encargo}), encoding="utf-8")
    (v / "escena" / "platos" / "banco.js").write_text("export default { luz: 'dia' };\n", encoding="utf-8")
    (v / "escena" / "fotos-banco" / "banco" / "c1.jpg").write_bytes(b"\xff\xd8foto")
    (v / "sesiones.jsonl").write_text(json.dumps({"sesion": 1, "minutos": 40.5, "coste_api_usd": 30.2}) + "\n" +
                                      json.dumps({"sesion": 2, "minutos": 10, "coste_api_usd": 5}) + "\n", encoding="utf-8")
    (v / "critica-imagen.json").write_text(json.dumps({"veredicto": "sale", "notas": {"a": 8, "b": 6}}), encoding="utf-8")
    # un máster de verdad, aunque de un segundo: con uno roto el vídeo no cuenta como terminado (entrega.py)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=s=1080x1920:r=30", "-frames:v", "30", "-preset", "ultrafast", str(v / "renders" / f"{nombre}.mp4")], check=True)
    return v


atexit.register(shutil.rmtree, T, ignore_errors=True)
video("uno")
(T / "manos").mkdir()
(T / "manos" / "manos-gasto.jsonl").write_text(json.dumps({"trabajo": "render-uno", "coste": 0.12}) + "\n" +
                                               json.dumps({"trabajo": "render-otro-uno", "coste": 9}) + "\n", encoding="utf-8")
# ---- 1. las medidas
d = py("from pathlib import Path; print(json.dumps(a.mide(Path('videos/uno').resolve())))")
comprueba("las medidas de un vídeo: minutos y coste de sus sesiones, críticas y su nota, máquinas (solo las suyas)",
          d.get("minutos") == 50.5 and d.get("api_usd") == 35.2 and d.get("nota") == 7.0 and d.get("vast_usd") == 0.12
          and d.get("criticas", {}).get("critica-imagen", {}).get("veredicto") == "sale", d)
d = py("from pathlib import Path; a.mide(Path('videos/uno').resolve()); print(json.dumps(len(a.metricas())))")
comprueba("medir dos veces el mismo vídeo deja una sola fila", d == 1, d)

# ---- 2. el ciclo de una lección
d = py("""
L = 'En la puerta 5, construir la sala con sala() y no pieza a pieza: ahorra unos 20 minutos'
r1 = a.registra('uno', {'lecciones': [{'texto': L, 'cuando': {'puerta': 5, 'nicho': 'finanzas', 'raro': 'x'}, 'evidencia': '25 min frente a 45'}],
                        'biblioteca': [{'tipo': 'plato', 'ruta': 'escena/platos/banco.js', 'por_que': 'pasó la crítica'},
                                       {'tipo': 'plato', 'ruta': '../../CLAUDE.md'}, {'tipo': 'plato', 'ruta': 'encargo.json'}],
                        'motor': [{'pide': 'Que un personaje se siente en una silla'}]})
lid = r1['nuevas'][0]
r2 = a.registra('dos', {'lecciones': [{'texto': '', 'confirma': lid}]})
x = next(l for l in a.lecciones()['lecciones'] if l['id'] == lid)
print(json.dumps({'r1': r1, 'r2': r2, 'estado': x['estado'], 'veces': x['veces'], 'cuando': x['cuando'], 'manual': a.manual(),
                  'bib': a.biblioteca(), 'motor': a.motor()}))""")
comprueba_ok = d.get("r1", {}).get("nuevas")
comprueba("una lección nueva nace propuesta, con su «cuándo» limpio (lo que no se conoce se queda fuera)",
          comprueba_ok and d.get("cuando") == {"puerta": 5, "nicho": "finanzas"}, d)
comprueba("confirmada por otro vídeo cuenta dos, pero en los 10 primeros no se activa sola (la activa el dueño)",
          d.get("veces") == 2 and d.get("estado") == "propuesta" and d.get("manual") is True, d)
comprueba("la biblioteca guarda solo el .js de la escena del vídeo (ni rutas que salen de él ni otros ficheros), con su foto",
          len(d.get("bib") or []) == 1 and d["bib"][0]["nombre"] == "banco" and d["bib"][0]["foto"] is True, d.get("bib"))
comprueba("lo que se pide al motor se apunta", (d.get("motor") or [{}])[0].get("pide", "").startswith("Que un personaje"), d.get("motor"))

d = py("""
lid = a.lecciones()['lecciones'][0]['id']
for i in range(3, 12):
    a.registra(f'v{i}', {})
sola = next(l for l in a.lecciones()['lecciones'] if l['id'] == lid)['estado']
L2 = 'En la puerta 2, escribir las cifras con letra desde el primer borrador para no regrabar la voz'
r = a.registra('v12', {'lecciones': [{'texto': L2}]})
r = a.registra('v13', {'lecciones': [{'texto': L2}]})
nueva = next(l for l in a.lecciones()['lecciones'] if l['texto'] == L2)
L4 = 'En la puerta 6, una lección que nadie confirma y nadie usa durante diez vídeos'
l4 = a.registra('v14', {'lecciones': [{'texto': L4}]})['nuevas'][0]
for i in range(15, 25):
    a.registra(f'v{i}', {})
vieja = next(l for l in a.lecciones()['lecciones'] if l['id'] == l4)['estado']
print(json.dumps({'analizados': a.lecciones()['analizados'], 'sola': sola, 'nueva': nueva['estado'], 'vieja': vieja, 'manual': a.manual()}))""")
comprueba("pasados los 10 primeros vídeos, una lección confirmada en 2 se activa sola (también la que esperaba de antes)",
          d.get("nueva") == "activa" and d.get("sola") == "activa" and d.get("manual") is False, d)
comprueba("una que nadie confirma ni usa en 10 vídeos caduca", d.get("vieja") == "caducada", d)

d = py("""
L3 = 'En la puerta 7, pedir solo una previa si la primera crítica dice sale'
lid = a.registra('w1', {'lecciones': [{'texto': L3}]})['nuevas'][0]
a.decide(lid, 'aprobar')
a.registra('w2', {'empeora': [lid]})
uno = next(l for l in a.lecciones()['lecciones'] if l['id'] == lid)['estado']
a.registra('w3', {'empeora': [lid]})
x = next(l for l in a.lecciones()['lecciones'] if l['id'] == lid)
try:
    a.decide(lid, 'borrar'); malo = False
except ValueError:
    malo = True
print(json.dumps({'uno': uno, 'dos': x['estado'], 'motivo': x.get('motivo'), 'malo': malo}))""")
comprueba("el dueño activa una; con una culpa sigue, con dos se retira sola y dice por qué",
          d.get("uno") == "activa" and d.get("dos") == "retirada" and "peor" in (d.get("motivo") or ""), d)
comprueba("una acción que no existe no se acepta", d.get("malo") is True, d)

# ---- 3. lo que recibe el director
d = py("""
ls = [{'texto': f'Lección número {i} para probar el tope de la carta, con texto suficiente para contar',
       'cuando': {'estilo': '3d'} if i == 0 else {'nicho': 'cocina'} if i == 1 else {}} for i in range(20)]
for k, trozo in (('c1', ls[:10]), ('c2', ls[10:])):
    for lid in a.registra(k, {'lecciones': trozo})['nuevas']:
        a.decide(lid, 'aprobar')
lin, ids = a.para_carta({'nicho': 'finanzas personales', 'estilo': '2d', 'idioma': 'es-ES'})
print(json.dumps({'n': len(ids), 'lineas': lin, 'ids': ids}))""")
texto = "\n".join(d.get("lineas") or [])
comprueba("la carta lleva como mucho 15 lecciones, y solo las que valen (ni la de 3D ni la de cocina)",
          d.get("n") == 15 and "número 0 " not in texto and "número 1 " not in texto, d.get("n"))
comprueba("y dice que no mandan sobre las reglas, y la biblioteca de su nicho", "No mandan sobre" in texto and "banco" in texto, texto[:300])

# ---- 4. copiar de la biblioteca, solo a la carpeta de un vídeo
video("tres")
d = py("""from pathlib import Path
pid = a.biblioteca()[0]['id']
ok = str(a.copiar(pid, Path('videos/tres')))
malos = []
for destino in ('.', 'videos', '/tmp'):
    try:
        a.copiar(pid, Path(destino)); malos.append(destino)
    except ValueError:
        pass
try:
    a.copiar('../../etc', Path('videos/tres')); malos.append('id')
except ValueError:
    pass
print(json.dumps({'ok': ok, 'malos': malos}))""")
comprueba("copiar deja la pieza en la escena del vídeo (sin pisar la suya) y no acepta otro destino ni un id raro",
          "videos/tres/escena/platos/banco-de-uno.js" in (d.get("ok") or "").replace("\\", "/") and d.get("malos") == [], d)

# ---- 4b. lo que el dueño elimina
d = py("""
L, M = 'En la puerta 7, poner un efecto de sonido en cada corte de plano para que no decaiga', 'En la puerta 2, dejar una pausa de medio segundo antes de la cifra'
def falla(*x):
    try:
        a.elimina(*x); return False
    except (KeyError, ValueError):
        return True
todo = {'lecciones': [{'texto': L}, {'texto': M}], 'biblioteca': [{'tipo': 'plato', 'ruta': 'escena/platos/banco.js'}], 'motor': [{'pide': 'Que llueva en el mundo de dibujos'}]}
l, m = a.registra('uno', todo)['nuevas']
hay = lambda: [x['id'] for x in a.lecciones()['lecciones']]
antes, pid = len(hay()), a.biblioteca()[0]['id']
malas = [falla('leccion', [l, 'l-00000000']), falla('leccion', []), falla('pieza', ['../../uno']), falla('pieza', ['..']), falla('otra', [l])]
igual = len(hay()) == antes and len(a.biblioteca()) == 1
n = a.elimina('leccion', [l, l]), a.elimina('pieza', [pid]), a.elimina('motor', [x['id'] for x in a.motor() if 'llueva' in x['pide']])
fuera = l not in hay() and m in hay() and not (a.carpeta() / 'biblioteca' / pid).exists() and (a.carpeta() / 'biblioteca').is_dir() and not any('llueva' in x['pide'] for x in a.motor())
a.registra('dos', {'lecciones': [{'texto': '', 'confirma': l}]})
r = a.registra('uno', todo)
print(json.dumps({'malas': malas, 'igual': igual, 'n': n, 'fuera': fuera, 'vuelve': l in hay() or l in r['nuevas'], 'bib': a.biblioteca(), 'motor': [x for x in a.motor() if 'llueva' in x['pide']],
                  'dice': [x['dice'] for x in a.eliminados('leccion')] == [L]}))""")
comprueba("eliminar es todo o nada: con un id que no está, ninguno, una ruta o un tipo desconocido no se borra nada", d.get("malas") == [True] * 5 and d.get("igual") is True, d)
comprueba("se eliminan una lección, una pieza con su carpeta y algo del motor, y solo eso", d.get("n") == [1, 1, 1] and d.get("fuera") is True, d)
comprueba("si otro vídeo la propone o la confirma, lo eliminado no vuelve; lo que se pide al motor, sí, con el estilo que lo pidió",
          d.get("vuelve") is False and d.get("bib") == [] and len(d.get("motor") or []) == 1 and d["motor"][0].get("veces") == 1 and d.get("dice") is True, d)

# ---- 5. fabrica.py: «Lo aprendido» en la carta, y qué lecciones dio
r = subprocess.run([sys.executable, "-c", """import sys, json; sys.argv = ['fabrica.py']; sys.path.insert(0, '.'); import fabrica
from pathlib import Path
carta = fabrica._carta(Path('videos/tres').resolve(), False, 3)
import aprendizaje
print(json.dumps({'tiene': 'Lo aprendido en los vídeos anteriores' in carta, 'usos': aprendizaje.usos_de('tres')}))"""],
                   cwd=R, env=ENV, capture_output=True, text=True, encoding="utf-8", timeout=120)
try:
    d = json.loads(r.stdout.strip().splitlines()[-1])
except (ValueError, IndexError):
    d = {"error": (r.stdout + r.stderr)[-900:]}
comprueba("la carta del director lleva «Lo aprendido» y se apunta qué lecciones se le dieron",
          d.get("tiene") is True and len(d.get("usos") or []) == 15, d)

# ---- 6. el analista entero, con un Claude de mentira que lee su carta y deja propuestas donde se le dice
falso = T / "claude-analista.py"
falso.write_text('''#!/usr/bin/env python3
import json, re, sys
carta = sys.stdin.read()
ruta = re.search(r"Escribe tus propuestas en `([^`]+)`", carta).group(1)
json.dump({"args": sys.argv[1:], "eliminada": "Las que eliminó el dueño" in carta and "un efecto de sonido en cada corte" in carta, "papel": "Eres el analista" in carta, "medidas": '"minutos": 50.5' in carta}, open(ruta + ".visto", "w"))
json.dump({"lecciones": [{"texto": "En la puerta 4, planear los contraplanos antes de montar los actos ahorra una vuelta", "cuando": {"puerta": 4, "estilo": "3d"}}],
           "biblioteca": [{"tipo": "plato", "ruta": "escena/platos/banco.js"}]}, open(ruta, "w"))
print(json.dumps({"subtype": "success", "is_error": False, "total_cost_usd": 0.21, "num_turns": 6, "result": "ok"}))
''', encoding="utf-8")
falso.chmod(0o755)
video("cuatro", estilo="3d")
r = subprocess.run([sys.executable, "fabrica.py", "analizar", "cuatro"], cwd=R, env={**ENV, "FABRICA_CLAUDE_BIN": str(falso)},
                   capture_output=True, text=True, encoding="utf-8", timeout=120)
prop = T / "datos" / "aprendizaje" / "propuestas" / "cuatro.json"
visto = json.loads(Path(str(prop) + ".visto").read_text(encoding="utf-8")) if Path(str(prop) + ".visto").is_file() else {}
comprueba("`fabrica.py analizar` lanza al analista con Sonnet 5.6 y esfuerzo bajo, con su papel y las medidas del vídeo",
          r.returncode == 0 and visto.get("papel") and visto.get("medidas") and "claude-sonnet-5-6" in visto.get("args", []) and "low" in visto.get("args", []),
          (r.stdout + r.stderr)[-400:])
comprueba("al analista se le dice qué lecciones eliminó el dueño, para que no las proponga con otras palabras", visto.get("eliminada") is True, visto)
d = py("print(json.dumps({'l': [x for x in a.lecciones()['lecciones'] if 'contraplanos' in x['texto']], 'b': [p['video'] for p in a.biblioteca()]}))")
ses = [json.loads(x) for x in (R / "videos" / "cuatro" / "sesiones.jsonl").read_text(encoding="utf-8").splitlines()]
comprueba("y lo que propone acaba en las lecciones y en la biblioteca, con su coste apuntado en el vídeo",
          len(d.get("l") or []) == 1 and "cuatro" in (d.get("b") or []) and ses[-1].get("tipo") == "analista" and ses[-1].get("coste_api_usd") == 0.21, (d, ses[-1]))
falso.write_text("#!/usr/bin/env python3\nprint('{}')\n", encoding="utf-8")
r = subprocess.run([sys.executable, "fabrica.py", "analizar", "cuatro"], cwd=R, env={**ENV, "FABRICA_CLAUDE_BIN": str(falso)},
                   capture_output=True, text=True, encoding="utf-8", timeout=120)
comprueba("si el analista no deja nada, se dice y no se rompe", r.returncode == 1 and "no dejó propuestas" in r.stdout, (r.stdout + r.stderr)[-300:])

r = subprocess.run([sys.executable, "fabrica.py", "analizar", "no-existe"], cwd=R, env=ENV, capture_output=True, text=True, encoding="utf-8", timeout=60)
comprueba("`fabrica.py analizar` no mira un vídeo sin terminar", r.returncode != 0 and "no está terminado" in r.stderr, r.stderr[-200:])

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
