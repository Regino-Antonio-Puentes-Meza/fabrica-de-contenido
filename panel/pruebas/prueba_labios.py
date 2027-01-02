"""    python panel/pruebas/prueba_labios.py

Los labios van con la voz (herramientas/labios.py, motor/src/boca.js):

  - la tabla conoce todas las letras de los idiomas de la fábrica, y japonés, coreano y chino; las cifras, las siglas y un alfabeto que
    no está mueven la boca de forma genérica: nunca se queda cerrada;
  - el cálculo del motor (JavaScript) y el de las herramientas y Blender (Python) dan lo mismo;
  - es-MX, inglés, ruso, árabe, japonés y coreano, en 2D, en 3D y con muñecos, pasan la comprobación; y también la cara del «3D realista»;
  - y la comprobación detecta lo que tiene que detectar: un desfase metido a propósito, una boca que habla con la frase de otro, una que
    no se mueve, unas palabras de otra toma, una voz corrida dentro del máster, y quien habla de espaldas o de lejos.

Las voces son de verdad (espeak-ng), pero sin su audio: en `labios_voces.json` está, cada 10 ms, cuánto suena en la banda de las vocales y
fuera de ella, y aquí se rehacen con dos tonos. Miden lo mismo que las originales. Sin red, sin Claude y sin Cartesia (uno de mentira)."""
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se pueden probar los labios (pip install numpy)")
    sys.exit(0)

ORIGEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cartesia_falso import CartesiaFalso  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


T = Path(tempfile.mkdtemp(prefix="fabrica-labios-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca", "referencias", "claves.env"))
C = CartesiaFalso()
os.environ.update(NOCTURNO_DATOS=str(T / "datos"), FABRICA_SIN_MAQUINAS="1", HOME=str(T), USERPROFILE=str(T), PYTHONUTF8="1", **C.entorno(T / "cache"))
sys.path.insert(0, str(R / "herramientas"))
import idiomas  # noqa: E402
C.solo_yo(idiomas)
import labios as L  # noqa: E402

DATOS = json.loads((Path(__file__).resolve().parent / "labios_voces.json").read_text(encoding="utf-8"))
ALFABETOS = DATOS.pop("alfabetos")
CIFRAS = "0123456789abcdefghijklmnopqrstuvwxyz"
HAY_NODE, HAY_FFMPEG = bool(shutil.which("node")), bool(shutil.which("ffmpeg"))


def rehaz_voz(idioma: str, ruta: Path, tarde: float = 0) -> None:
    """La voz de un idioma: un tono de 600 Hz con lo que suena en la banda de las vocales y otro de 3.000 con lo demás. `tarde`: segundos de silencio delante."""
    e = lambda s: (np.array([CIFRAS.index(c) for c in s]) / 35) ** 2      # noqa: E731
    d, hz = DATOS[idioma], 16000
    n = len(d["vocales"])
    s, c = np.arange(n * hz // 100) / hz, (np.arange(n) + 0.5) / 100
    x = np.interp(s, c, e(d["vocales"])) * np.sin(2 * np.pi * 600 * s) + np.interp(s, c, e(d["resto"])) * np.sin(2 * np.pi * 3000 * s)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(hz)
        w.writeframes(bytes(2 * int(tarde * hz)) + (x * 14000).astype("<i2").tobytes())


def palabras_de(idioma: str) -> list[dict]:
    l = [(q, *w) for q, ws in DATOS[idioma]["frases"] for w in ws]
    return [{"i": i, "texto": t, "ini": a, "fin": b, "quien": q} for i, (q, t, a, b) in enumerate(l)]


HISTORIA = """import {{ crearCorto }} from './motor/src/motor.js';
import ejemplo from './platos/ejemplo.js';
crearCorto({{
  duracion: {dur}, palabras: './palabras.json', platos: {{ ejemplo }},
  reparto: {{ lucia: {lucia}, {el}: {mateo} }},
  planos: [
{planos}
  ],
}});
"""


def monta(nombre: str, idioma: str, estilo: str) -> Path:
    """Un vídeo encargado de verdad, con su voz ya hecha y una escena de dos que se hablan: un plano por frase, de quien la dice. «munecos»: en 3D, con dos
    de los de fieltro, uno con boca y otra con pico. «semillas»: con dos de los lisos, y él con otra ropa, que es otro nombre en el reparto y la misma voz."""
    gente = {"munecos": ("{ muneco: 'farandula' }", "{ muneco: 'yavoy' }"), "semillas": ("{ muneco: 'tulipa' }", "{ muneco: 'bellotti', quien: 'mateo' }")}.get(estilo, ("{ ropa: { color: '#2e86de' }, pelo: 'coleta' }", "{ ropa: { color: '#c0392b' } }"))
    el, munecos, estilo = "mateo_vestido" if estilo == "semillas" else "mateo", estilo in ("munecos", "semillas"), "3d" if estilo in ("munecos", "semillas") else estilo
    r = subprocess.run([sys.executable, "fabrica.py", "nuevo", nombre, "--idioma", idioma if idioma in idiomas.IDIOMAS else "es-MX", "--nicho", "historia", "--estilo", estilo, "--modo-voces", "dialogo"],
                       cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=120)
    V = R / "videos" / nombre
    if r.returncode:
        raise RuntimeError(r.stderr[-400:])
    pal, turnos = palabras_de(idioma), []
    for p in pal:
        if not turnos or turnos[-1]["personaje"] != p["quien"]:
            turnos.append({"personaje": p["quien"], "desde": p["i"], "ini": p["ini"]})
        turnos[-1].update(hasta=p["i"], fin=p["fin"])
    (V / "voz").mkdir(exist_ok=True)
    rehaz_voz(idioma, V / "voz" / "voz.wav")
    for f in ("voz", "escena"):
        (V / f / "palabras.json").write_text(json.dumps(pal, ensure_ascii=False), encoding="utf-8")
    (V / "voz" / "turnos.json").write_text(json.dumps({"personajes": {}, "turnos": turnos}), encoding="utf-8")
    dur = len(DATOS[idioma]["vocales"]) / 100
    for f in (f for f in (R / "motor/munecos/modelos").iterdir() if f"'{f.stem}'" in "".join(gente)) if munecos else ():
        (V / "escena/motor/munecos").mkdir(exist_ok=True)
        shutil.copy2(f, V / "escena/motor/munecos")
    planos = [f"    {{ plato: 'ejemplo', de: {t['desde'] and repr('p' + str(t['desde']))}, camara: {{ a: '{el if t['personaje'] == 'mateo' else t['personaje']}', plano: 'primer', lado: {-34 if k % 2 else 34} }}, "
              f"actores: {{ lucia: {{ en: [-0.45, 0, 0], miraA: '{el}', expresion: 'contento' }}, {el}: {{ en: [0.45, 0, 0], miraA: 'lucia', expresion: 'neutro' }} }} }}," for k, t in enumerate(turnos)]
    (V / "escena" / "historia.js").write_text(HISTORIA.format(dur=dur, lucia=gente[0], el=el, mateo=gente[1], planos="\n".join(planos)), encoding="utf-8")
    pagina = V / "escena" / "index.html"
    h = re.sub(r'data-duration="[\d.]+"', f'data-duration="{dur}"', pagina.read_text(encoding="utf-8"))
    pagina.write_text(re.sub(r'data-idioma="[^"]*"', f'data-idioma="{idioma}"', h), encoding="utf-8")
    return V


try:
    # ---- 1. la tabla: todos los idiomas, y la boca nunca se queda cerrada
    conocidas = lambda b: {k.strip("^$") for k in (*L.LETRAS, *L._de_idioma(b))}      # noqa: E731
    bases = {k.split("-")[0] for k in idiomas.IDIOMAS}
    comprueba(f"hay una frase de prueba en cada idioma de la fábrica ({len(bases)})", bases <= set(ALFABETOS), sorted(bases - set(ALFABETOS)))
    raras, quietas = {}, []
    for b, frase in ALFABETOS.items():
        de = conocidas(b)
        x = {c for c in L._llano(frase.lower(), L._de_idioma(b)) if L._clase(c) == "L" and c not in de and not L._ideograma(ord(c))}
        raras.update({b: "".join(sorted(x))} if x else {})
        quietas += [(b, w) for w in frase.split() if not any(f in L.VOCALES for f, _ in L.formas(w, 0.3, b))]
    comprueba(f"la tabla conoce todas las letras de los {len(ALFABETOS)}", not raras, raras)
    comprueba("y con cualquier palabra la boca se abre", not quietas, quietas[:8])
    sin = [w for w in ("1987", "3,5", "50%", "$20", "H2O", "FBI", "GPS", "NASA", "ß", "ł", "漢字", "ไทย", "አማርኛ", "km", "&") if not any(f in L.VOCALES for f, _ in L.formas(w, 0.5, "es"))]
    comprueba("también con cifras, siglas, símbolos, letras sueltas y alfabetos que no están en la tabla", not sin, sin)
    comprueba("lo que no se dice no la mueve", not any(L.formas(w, 0.3, "es") for w in ("—", "…", "¿?", "", "«»")))
    f = lambda w, i: [x for x, _ in L.formas(w, 0.4, i)]      # noqa: E731
    comprueba("cada idioma lee a su manera: la «j» y la «ch», las siglas letra a letra", f("jamón", "es")[0] == "kk" and f("jour", "fr")[0] == "CH" and f("Licht", "de").count("kk") == 1
              and len(f("FBI", "en")) > len(f("OTAN", "es")) - 1 and f("بيت", "ar")[0] == "PP" and f("まど", "ja")[:2] == ["PP", "aa"] and f("밥", "ko") == ["PP", "aa", "PP"], [f("jour", "fr"), f("FBI", "en"), f("밥", "ko")])
    b = L.boca([{"texto": "mapa", "ini": 0.5, "fin": 0.9}], np.arange(0, 1.6, 0.005), "es")
    comprueba("la «m» y la «p» juntan los labios, la «a» abre la boca, y antes y después está quieta", b["pesos"]["PP"].max() > 0.9 and b["abre"].max() > 0.7 and not b["abre"][:60].any() and not b["abre"][-90:].any())
    con = L.boca([{"texto": "mapa", "ini": 0.5, "fin": 1.4, "suena": [0.5, 0.9]}], np.arange(0, 1.6, 0.005), "es")
    comprueba("si la voz calla antes de que acabe la palabra (`suena`), la boca también", np.allclose(con["abre"], b["abre"]))
    # una boca abierta por la expresión (de 0 a 1,5 s), una palabra suya (de 0,5 a 1 s) y, a los 2,5 s, letras que no son de ninguna palabra suya
    de = L.de_hablar(np.r_[np.ones(45), np.zeros(15), np.ones(30)], np.r_[np.zeros(75), np.ones(15)], [{"texto": "¡Ay!", "ini": 0.5, "fin": 1.0}])
    comprueba("la boca abierta de una sorpresa o de una risa no es hablar; la que mueven las letras, sí",
              not de[:11].any() and de[15:30].all() and not de[35:75].any() and de[75:].all(), np.flatnonzero(de).tolist())

    # ---- 2. JavaScript y Python, lo mismo
    if HAY_NODE:
        az = random.Random(3)
        letras = [c for m in (L.LETRAS, *(L._de_idioma(b) for b in L.TABLA["idiomas"])) for k in m for c in k.strip("^$")] + list("0123456789%€—…'’-.漢字ไทย") + [chr(0xac00 + az.randrange(11172)) for _ in range(150)]
        suelta = lambda: "".join(az.choice(letras) for _ in range(az.randint(1, 9)))      # noqa: E731
        casos = [[b, w, round(az.uniform(0, 1.2), 3)] for b, t in ALFABETOS.items() for w in t.split()] + [[az.choice(list(ALFABETOS)), suelta(), 0.4] for _ in range(1500)] \
            + [["en", "".join(az.choice("ABCEFGMOPRSTU.") for _ in range(az.randint(2, 5))), 0.5] for _ in range(200)]
        frases = []
        for n in range(30):
            x, ws = 0.0, []
            for _ in range(az.randint(2, 9)):
                d = az.uniform(0.05, 0.6)
                w = {"texto": suelta(), "ini": round(x, 3), "fin": round(x + d, 3)}
                if n % 5 == 1:
                    w["suena"] = [round(x + d * 0.1, 3), round(x + d * 0.7, 3)]
                if n % 5 == 2:
                    w["fonemas"] = [[s, round(x + d * k / 3, 3), round(x + d * (k + 1) / 3, 3)] for k, s in enumerate(az.sample(["h", "oʊ", "tʃ", "m", "p", "aː", "ɲ", "d͡ʒ", "kʰ"], 3))]
                ws.append(w)
                x += d + az.choice([0, 0, 0.05, 0.4])
            frases.append({"idioma": az.choice(list(ALFABETOS)), "palabras": ws, "t": [round(az.uniform(-0.3, x + 0.3), 4) for _ in range(60)]})
        (T / "par.mjs").write_text("""import { pathToFileURL } from 'node:url'; import { readFileSync, writeFileSync } from 'node:fs';
const { formas, bocaEn } = await import(pathToFileURL(process.argv[2])); const d = JSON.parse(readFileSync(process.argv[3], 'utf8'));
writeFileSync(process.argv[4], JSON.stringify({ formas: d.casos.map(([i, w, s]) => formas(w, s, i)), bocas: d.frases.map((f) => { const p = f.palabras.map((w) => ({ ...w })); return f.t.map((t) => { const b = bocaEn(p, t, f.idioma); return [b.abre, b.ancho, b.habla, b.pesos]; }); }) }));""", encoding="utf-8")
        (T / "e.json").write_text(json.dumps({"casos": casos, "frases": frases}), encoding="utf-8")
        subprocess.run(["node", str(T / "par.mjs"), str(R / "motor/src/boca.js"), str(T / "e.json"), str(T / "s.json")], check=True, timeout=60)
        j = json.loads((T / "s.json").read_text(encoding="utf-8"))
        mal = [(i, w) for (i, w, s), v in zip(casos, j["formas"]) if [list(x) for x in L.formas(w, s, i)] != v]
        comprueba(f"las mismas formas en JavaScript y en Python, con {len(casos)} palabras de todos los alfabetos", not mal, mal[:5])
        peor = 0.0
        for q, r in zip(frases, j["bocas"]):
            b = L.boca(q["palabras"], q["t"], q["idioma"])
            for k, (abre, ancho, habla, pesos) in enumerate(r):
                peor = max(peor, abs(abre - b["abre"][k]), abs(ancho - b["ancho"][k]), abs(habla - b["habla"][k]), *[abs(pesos.get(n, 0) - v[k]) for n, v in b["pesos"].items()])
        comprueba("y la misma boca en el mismo instante, también con fonemas", peor < 1e-9, peor)
    else:
        print("  · sin Node no se compara con JavaScript ni se miran las escenas")

    # ---- 3. seis idiomas en los dos estilos del motor, y con muñecos
    if HAY_NODE:
        ESTILOS = ("2d", "3d", "munecos", "semillas")
        TODOS = [(i, e) for i in DATOS for e in ESTILOS]
        with ThreadPoolExecutor(6) as P:
            hechos = dict(zip(TODOS, P.map(lambda k: monta(f"{k[0].lower()}-{k[1]}", *k), TODOS)))
            salen = dict(zip(TODOS, P.map(lambda k: L.comprueba(hechos[k]), TODOS)))
        for i in DATOS:
            m = {e: salen[i, e] for e in ESTILOS}
            comprueba(f"{i}: en 2D, en 3D y con muñecos, los labios van con la voz", all(not r["fallos"] and abs(r["medidas"].get("desfase", 9)) <= 1 and abs(r["medidas"].get("desfase_voz", 9)) <= 1.5
                      and r["medidas"].get("cierres", 0) >= 90 and set(r["personajes"]) == {"lucia", "mateo_vestido" if e == "semillas" else "mateo"} for e, r in m.items()), {e: (r["fallos"], r["medidas"]) for e, r in m.items()})
            comprueba(f"{i}: y a cada uno se le ve la cara", all(not r["avisos"] for r in m.values()), {e: r["avisos"] for e, r in m.items()})

        # ---- 4. lo que tiene que detectar
        def palabras(V, donde, cambia):
            f = V / donde / "palabras.json"
            w = json.loads(f.read_text(encoding="utf-8"))
            for x in w:
                cambia(x)
            f.write_text(json.dumps(w), encoding="utf-8")

        def corre(d):
            return lambda w: w.update(ini=round(w["ini"] + d / 30, 3), fin=round(w["fin"] + d / 30, 3))

        def historia(V, *pares):
            f = V / "escena" / "historia.js"
            t = f.read_text(encoding="utf-8")
            for a, b in pares:
                t, n = re.subn(a, b, t)
                assert n, a
            f.write_text(t, encoding="utf-8")

        def otro(V, habla, quien=""):                        # un tercero en todos los planos
            historia(V, (r"mateo: (\{[^\n]*\}) \},\n  planos", rf"mateo: \1, extra: {{ {quien} ropa: {{ color: '#555555' }} }} }},\n  planos"), (r"actores: \{ lucia", f"actores: {{ extra: {{ en: [0, 0, 0.3], {habla} }}, lucia"))

        def sin_quien(V):                                    # un vídeo de antes: las palabras no dicen de quién son (lo dice turnos.json)
            for d in ("voz", "escena"):
                palabras(V, d, lambda w: w.pop("quien"))

        CASOS = {
            "un fotograma de más no es nada": (lambda V: [palabras(V, d, corre(1)) for d in ("voz", "escena")], None),
            "3 fotogramas tarde respecto a la voz": (lambda V: [palabras(V, d, corre(3)) for d in ("voz", "escena")], "respecto al sonido"),
            "3 fotogramas antes de tiempo": (lambda V: [palabras(V, d, corre(-3)) for d in ("voz", "escena")], "antes de tiempo"),
            "la escena con los tiempos de otra toma": (lambda V: palabras(V, "escena", corre(4)), "no es la de la voz final"),
            "un tercero mueve la boca con lo que dicen los otros": (lambda V: otro(V, "habla: true"), "«extra» mueve la boca con lo que dice «lucia»"),
            "ese tercero es otra versión de quien habla (`quien`)": (lambda V: otro(V, "", "quien: 'lucia',"), None),
            "quien habla no la mueve": (sin_quien, "no mueve la boca"),
            "calla a propósito (`habla: false`)": (lambda V: historia(V, (r"expresion: '(\w+)' \}", r"expresion: '\1', habla: false }")), None),
            "la historia no se monta": (lambda V: historia(V, (r"plato: 'ejemplo'", "plato: 'noesta'")), "no se puede saber qué hace cada boca"),
        }
        AVISAN = {"de espaldas": (lambda V: historia(V, (r"expresion: '(\w+)' \}", r"expresion: '\1', espaldas: true }")), "de espaldas"),
                  "de lejos": (lambda V: historia(V, (r"plano: 'primer'", "plano: 'gran_general'")), "demasiado lejos"),
                  "nadie del reparto se llama así": (lambda V: historia(V, ("mateo", "pepe")), "habla «mateo» y nadie del reparto se llama así"),
                  "el motor es de antes": (lambda V: (V / "escena/motor/src/motor.js").write_text((V / "escena/motor/src/motor.js").read_text(encoding="utf-8").replace("  bocas(t) {", "  otra(t) {"), encoding="utf-8"), "es de antes")}

        def estropea(k):
            n, (hace, _) = k
            V = R / "videos" / f"malo-{abs(hash(n))}"
            shutil.copytree(hechos["es-MX", "2d"], V)
            hace(V)
            return L.comprueba(V)

        with ThreadPoolExecutor(6) as P:
            for (n, (_, espera)), r in zip(CASOS.items(), P.map(estropea, CASOS.items())):
                comprueba(f"{n}: {'falla y lo dice' if espera else 'pasa'}", any(espera in x for x in r["fallos"]) if espera else not r["fallos"], r["fallos"] or r["medidas"])
            for (n, (_, espera)), r in zip(AVISAN.items(), P.map(estropea, AVISAN.items())):
                comprueba(f"{n}: avisa y no falla", not r["fallos"] and any(espera in x for x in r["avisos"]), r)
        p = subprocess.run([sys.executable, "herramientas/labios.py", str(hechos["ru-RU", "3d"])], cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=120)
        comprueba("`labios.py <vídeo>` lo enseña, sale con 0 y lo deja en labios.json", p.returncode == 0 and "los labios van con la voz" in p.stdout and json.loads((hechos["ru-RU", "3d"] / "labios.json").read_text(encoding="utf-8"))["idioma"] == "ru-RU", p.stdout + p.stderr[-300:])

        # ---- 5. dentro del máster, y en el control de calidad
        if HAY_FFMPEG:
            V = hechos["es-MX", "2d"]
            (V / "renders").mkdir(exist_ok=True)
            for n, tarde in (("bien", 0), ("mal", 0.2)):
                rehaz_voz("es-MX", T / f"{n}.wav", tarde)
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=270x480:r=30:d=11.4", "-i", str(T / f"{n}.wav"), "-f", "lavfi", "-i", "sine=f=220:d=11.4", "-filter_complex",
                                "[1:a][2:a]amix=inputs=2:normalize=0:weights=1 0.3[a]", "-map", "0:v", "-map", "[a]", "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", str(V / "renders" / f"{n}.mp4")], check=True, timeout=60)
            bien, mal = (L.comprueba(V, V / "renders" / f"{n}.mp4") for n in ("bien", "mal"))
            comprueba("la voz, en su sitio dentro del vídeo aunque suene música", not bien["fallos"] and bien.get("voz_en_el_video") and max(map(abs, bien["voz_en_el_video"])) <= 1, bien)
            comprueba("corrida 6 fotogramas en la mezcla: falla", any("dentro del vídeo, la voz suena" in x for x in mal["fallos"]) and 5 <= mal["voz_en_el_video"][0] <= 7, mal)
            q = subprocess.run([sys.executable, "herramientas/hoja.py", "qa", str(V / "renders" / "mal.mp4")], cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=180)
            comprueba("el control de calidad lo incluye", q.returncode != 0 and "labios: dentro del vídeo, la voz suena" in q.stdout, (q.stdout + q.stderr)[-600:])
        else:
            print("  · sin ffmpeg no se mira el máster")

    # ---- 6. antes de montar: el plan de planos
    V = R / "videos" / "plan"
    (V / "voz").mkdir(parents=True)
    pal = palabras_de("es-MX")
    (V / "voz" / "palabras.json").write_text(json.dumps(pal), encoding="utf-8")
    corte = [next(p["i"] for p in pal if p["ini"] == ws[0][1]) for _, ws in DATOS["es-MX"]["frases"]] + [len(pal)]
    fila = lambda n, k, camara, ve: f"| {n} | p{corte[k]}–p{corte[k + 1] - 1} | {camara} | {ve} |"      # noqa: E731
    cabeza = "# Planos\n\n| Plano | Palabras | Cámara | Lo que se ve |\n|---|---|---|---|\n"
    (V / "planos.md").write_text(cabeza + "\n".join([fila(1, 0, "medio de lucia, lado 30", "Lucia le habla"), fila(2, 1, "medio, por detrás", "Mateo contesta"), fila(3, 2, "gran general, cenital", "Lucia y Mateo, pequeños"), fila(4, 3, "primer plano de lucia", "ella escucha")]) + "\n", encoding="utf-8")
    r = L.plan(V)
    comprueba("el plan avisa de quien habla de espaldas, de lejos o sin salir, y de nadie más", r["frases"] == 4 and len(r["avisos"]) == 3 and "plano 2: «mateo» habla de espaldas" in r["avisos"][0]
              and "plano 3: «lucia»" in r["avisos"][1] and "lejos" in r["avisos"][1] and "plano 4: habla «mateo» y el plan no dice que salga" in r["avisos"][2], r)
    comprueba("sin plan o sin voz, lo dice", L.plan(R / "videos")["avisos"] == ["falta planos.md o la voz"])

    # ---- 7. lo que deja escrito la voz (con un Cartesia de mentira)
    r = subprocess.run([sys.executable, "fabrica.py", "nuevo", "graba", "--idioma", "es-MX", "--nicho", "historia", "--modo-voces", "dialogo"], cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=60)
    V = R / "videos" / "graba"
    (V / "guion.txt").write_text("[LUCÍA] ¿Quién ha robado mi pan? Dímelo ahora mismo.\n[MATEO] Yo no he sido. Te lo prometo.\n", encoding="utf-8")
    (V / "personajes.json").write_text(json.dumps({"lucia": {"sexo": "mujer", "edad": "joven"}, "mateo": {"sexo": "hombre", "edad": "adulto"}}), encoding="utf-8")
    r = subprocess.run([sys.executable, "herramientas/voz.py", str(V), "--pps", "0"], cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=120)
    pal = json.loads((V / "voz" / "palabras.json").read_text(encoding="utf-8")) if (V / "voz" / "palabras.json").is_file() else []
    comprueba("cada palabra de un diálogo dice quién la dice", r.returncode == 0 and {p["quien"] for p in pal[:7]} == {"lucia"} and {p["quien"] for p in pal[9:]} == {"mateo"}, (r.stdout + r.stderr)[-400:] or pal)
    pan = next((p for p in pal if p["texto"] == "pan?"), {})
    comprueba("la última de una frase, que Cartesia alarga hasta la siguiente, lleva hasta cuándo suena de verdad", pan.get("suena") and pan["fin"] - pan["suena"][1] > 0.1 and abs(pan["suena"][1] - pan["ini"] - 0.26) < 0.05, pan)
    comprueba("y las demás, no", not any(p.get("suena") for p in pal if p["texto"] in ("ha", "mi", "no", "he")), pal)
    comprueba("los fonemas no se piden si no se han probado", not any(p.get("fonemas") for p in pal))
    r = subprocess.run([sys.executable, "herramientas/voz.py", "fonemas", "es-MX", "--frase", "Mi mamá compra pan bueno."], cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=60)
    comprueba("`voz.py fonemas` dice si Cartesia los da en un idioma y cuánto cambia la boca", r.returncode == 0 and "fonemas en 5 de 5 palabras" in r.stdout and "25 caracteres" in r.stdout, r.stdout + r.stderr[-300:])
    f = R / "pruebas" / "fonemas-es-MX" / "palabras.json"
    comprueba("cada fonema, en su palabra", f.is_file() and [x[0] for x in json.loads(f.read_text(encoding="utf-8"))[1]["fonemas"]] == list("mamá"), f.read_text(encoding="utf-8")[:300] if f.is_file() else "")
    r = subprocess.run([sys.executable, "herramientas/voz.py", "fonemas", "sv-SE", "--frase", "God morgon."], cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=60)
    comprueba("y donde no los da, lo dice: siguen las letras", r.returncode == 0 and "no ha devuelto fonemas" in r.stdout, r.stdout + r.stderr[-300:])

    # ---- 8. la cara del «3D realista», sin Blender (la malla la mide motor/taller/estudio/medidas.py)
    sys.path.insert(0, str(R / "motor" / "taller" / "estudio"))
    import actuacion as AT
    mal = {}
    for i in DATOS:
        pal, wav = [{k: p[k] for k in ("texto", "ini", "fin")} for p in palabras_de(i)], T / f"{i}.wav"
        rehaz_voz(i, wav)
        n = len(DATOS[i]["vocales"]) * 30 // 100
        for d in (0, 3):
            v, _ = AT.labios([{**p, "ini": p["ini"] + d / 30, "fin": p["fin"] + d / 30} for p in pal], n, i)
            m = L.mide([(np.arange(n) / 30, sum(x * L.FORMAS[k[7:]]["abre"] for k, x in v.items()), pal)], L.sonido(wav), i, "realista")
            f = []
            L.juzga(m, "realista", "", f, [])
            if bool(f) != bool(d):
                mal[i, d] = (m, f)
    comprueba("realista: en los seis idiomas va con la voz, y con 3 fotogramas de más se nota", not mal, mal)
    cara, _ = AT.actua({f"viseme_{f}": 0 for f in L.FORMAS} | {"jawOpen": 0, "mouthSmileLeft": 0, "eyeBlinkLeft": 0}, 90, [(0, "contento")], [(0.5, "Мама мыла раму")], idioma="ru-RU")
    comprueba("sin voz, un texto en ruso también mueve los labios, y callada no", cara["viseme_aa"].max() > 0.4 and cara["viseme_PP"].max() > 0.6 and cara["viseme_aa"][:9].max() < 0.02 and cara["viseme_aa"][-20:].max() < 0.02, {k: round(float(x.max()), 2) for k, x in cara.items()})
    r = [len(AT.ritmo(t, 0)) for t in ("Hola, ¿qué tal?", "Привет, как дела?", "كيف حالك اليوم", "こんにちは 元気 ですか。", "안녕하세요 여러분", "你好 朋友", "Tengo 25 años")]
    comprueba("y el ritmo sale en cualquier alfabeto", r == [3, 3, 3, 3, 2, 2, 3], r)
    w = AT.mueve({"texto": "a", "ini": 1, "fin": 2, "suena": [1, 1.5], "fonemas": [["a", 1, 1.5]]}, 2)
    comprueba("una palabra llevada a otro momento se lleva lo medido de ella", w == {"texto": "a", "ini": 3, "fin": 4, "suena": [3, 3.5], "fonemas": [["a", 3, 3.5]]}, w)
finally:
    C.apaga()
    shutil.rmtree(T, ignore_errors=True)

print("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS")
sys.exit(1 if fallos else 0)
