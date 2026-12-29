"""    python panel/pruebas/prueba_integraciones.py

Los contratos de integraciones/ (sobre una copia de la fábrica): que el registro encuentra los proveedores de render
(HyperFrames y Blender; el render de Blender, en prueba_realista) y ningún publicador todavía; que lo que una integración dice que admite se cumple; que la estimación crece
con la duración y los píxeles; que una integración mal hecha no se carga a medias; y las reglas de la cola de publicación
(nunca se sube dos veces algo que pudo publicarse). Sin red, sin máquinas."""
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


T = Path(tempfile.mkdtemp(prefix="fabrica-integraciones-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca"))
ENV = {**os.environ, "HOME": str(T), "USERPROFILE": str(T), "PYTHONUTF8": "1", "FABRICA_SIN_MAQUINAS": "1", "NOCTURNO_DATOS": str(T / "datos"), "FABRICA_BLENDER": str(T / "no-hay")}


def corre(codigo: str) -> dict:
    r = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, '.')\n" + codigo], cwd=R, env=ENV,
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": (r.stdout + r.stderr)[-600:]}


try:
    d = corre("""from integraciones import registro
r, p = registro('render'), registro('publicadores')
h, b = r['hyperframes'](), r['blender']()
sys.path.insert(0, 'herramientas'); import formatos
print(json.dumps({'render': sorted(r), 'publicadores': list(p), 'admite': [h.admite(1080, 1920, 58), h.admite(3840, 2160, 30), h.admite(1080, 1080, 600)],
                  'pintan': sorted(e for x in r.values() for e in x.estilos), 'estilos': sorted(formatos.ESTILOS), 'blender': [b.admite(1080, 1920, 58), *b.listo()]}))""")
    comprueba("el registro encuentra los dos proveedores de render, HyperFrames y Blender", d.get("render") == ["blender", "hyperframes"], d)
    comprueba("cada estilo lo pinta uno, y solo uno", bool(d.get("estilos")) and d["pintan"] == d["estilos"], d)
    comprueba("sin Blender en la máquina, el suyo dice que no está listo, y por qué", (d.get("blender") or [])[:2] == ["", False] and "Blender" in d["blender"][2], d)
    comprueba("y ningún publicador todavía (solo el contrato)", d.get("publicadores") == [], d)
    a = d.get("admite") or ["?", "", ""]
    comprueba("admite un short vertical, y dice por qué no un 4K ni 10 minutos", a[0] == "" and "1920" in a[1] and "180" in a[2], a)

    import_vid = """import formatos, json
from pathlib import Path
from integraciones.render.hyperframes import HyperFrames
h = HyperFrames(); salida = {}
for nombre, e in {'corto': {'duracion_objetivo': 58}, 'medio': {'duracion_objetivo': 29}, 'ancho': {'duracion_objetivo': 58,
                  'formato': {'clave': 'horizontal', 'ancho': 1920, 'alto': 1080}}, 'pequeno': {'duracion_objetivo': 58,
                  'formato': {'clave': 'libre', 'ancho': 540, 'alto': 960}}}.items():
    v = Path('videos') / nombre; v.mkdir(parents=True, exist_ok=True)
    (v / 'encargo.json').write_text(json.dumps(e), encoding='utf-8')
    x = h.estima(v); salida[nombre] = [x.dolares, x.minutos, x.nota]
print(json.dumps(salida))"""
    d = corre("sys.path.insert(0, 'herramientas')\n" + import_vid)
    comprueba("estimar no gasta ni pide red, y dice qué no cuenta", "corto" in d and "cota alta" in d["corto"][2], d)
    if "corto" in d:
        comprueba("la mitad de duración, la mitad", abs(d["medio"][1] * 2 - d["corto"][1]) < 0.11, d)
        comprueba("16:9 tiene los mismos píxeles que 9:16: lo mismo", d["ancho"][:2] == d["corto"][:2], d)
        comprueba("un cuarto de píxeles, un cuarto", abs(d["pequeno"][1] * 4 - d["corto"][1]) < 0.11, d)
        comprueba("la cota sale del precio máximo de manos.py por el factor de la factura (unos 3 céntimos un short)",
                  0.02 <= d["corto"][0] <= 0.05, d["corto"])

    d = corre("""import formatos
from pathlib import Path
from integraciones.render.blender import Blender
b, salida = Blender(), {}
for nombre, e in {'corto': {}, 'medio': {'duracion_objetivo': 29}, 'fuera': {'pintar': 'maquinas'}}.items():
    v = Path('videos') / ('r-' + nombre); v.mkdir(parents=True, exist_ok=True)
    (v / 'encargo.json').write_text(json.dumps({'estilo': 'realista', 'duracion_objetivo': 58, **e}), encoding='utf-8')
    x = b.estima(v); salida[nombre] = [x.dolares, x.minutos, x.nota]
print(json.dumps(salida))""".replace("import formatos", "sys.path.insert(0, 'herramientas'); import formatos", 1))
    comprueba("pintar con Blender en este equipo no cuesta dinero, y son horas", "corto" in d and d["corto"][0] == 0 and d["corto"][1] > 300 and "a ojo" in d["corto"][2], d)
    comprueba("la mitad de vídeo, la mitad de tiempo", "medio" in d and abs(d["medio"][1] * 2 - d["corto"][1]) < 0.3, d)
    comprueba("en máquinas alquiladas cuesta menos de un dólar, y son minutos", "fuera" in d and 0.2 < d["fuera"][0] < 1 and 5 < d["fuera"][1] < 20 and "10 máquinas" in d["fuera"][2], d)

    # una integración mal hecha
    mala = R / "integraciones" / "publicadores" / "youtube.py"
    mala.write_text("from .base import Publicador\nclass YouTube(Publicador):\n    clave = 'youtube'\n", encoding="utf-8")
    d = corre("from integraciones import registro\ntry:\n    registro('publicadores'); print(json.dumps({'ok': True}))\n"
              "except ValueError as e:\n    print(json.dumps({'error': str(e)}))")
    comprueba("un publicador sin sus alcances OAuth no se carga, y dice qué le falta", "alcances" in str(d.get("error")), d)
    mala.write_text("from .base import Publicador\nclass YouTube(Publicador):\n    clave = 'youtube'\n    alcances = ('youtube.upload',)\n", encoding="utf-8")
    d = corre("from integraciones import registro\nprint(json.dumps(list(registro('publicadores'))))")
    comprueba("uno bien hecho sale solo, sin tocar nada más", d == ["youtube"], d)
    d = corre("from integraciones import registro\ntry:\n    registro('otra')\nexcept ValueError as e:\n    print(json.dumps({'error': str(e)}))")
    comprueba("un tipo de integración que no existe, se dice", "render" in str(d.get("error")), d)

    # la cola
    d = corre("""from integraciones import cola
casos = {'pendiente': {'estado': 'pendiente'}, 'subiendo': {'estado': 'subiendo'}, 'procesando': {'estado': 'procesando', 'cuando': 1000},
         'publicado': {'estado': 'publicado'}, 'borrador': {'estado': 'borrador'}, 'incierto': {'estado': 'incierto'},
         'fallo0': {'estado': 'fallo', 'intentos': 0, 'cuando': 1000}, 'fallo3': {'estado': 'fallo', 'intentos': 3, 'cuando': 1000},
         'fallo4': {'estado': 'fallo', 'intentos': 4, 'cuando': 1000}, 'no_reintentable': {'estado': 'fallo', 'reintentable': False}}
print(json.dumps({k: list(cola.siguiente(v, 5000)) for k, v in casos.items()}))""")
    comprueba("cola: lo pendiente se sube; lo publicado o en borrador, nada", d.get("pendiente", [""])[0] == "subir"
              and d["publicado"][0] == "nada" and d["borrador"][0] == "nada", d)
    comprueba("lo que se quedó «subiendo» o «incierto» lo mira una persona: nunca se sube dos veces solo",
              d.get("subiendo", [""])[0] == "persona" and d["incierto"][0] == "persona", d)
    comprueba("un fallo se reintenta espaciado (1 min, … 2 h) y después se queda para una persona",
              d.get("fallo0") == ["reintentar", 1060] and d["fallo3"] == ["reintentar", 8200] and d["fallo4"][0] == "persona"
              and d["no_reintentable"][0] == "persona", d)
    comprueba("lo que se está procesando se consulta al minuto", d.get("procesando") == ["consultar", 1060], d)
finally:
    shutil.rmtree(T, ignore_errors=True)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
