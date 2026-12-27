"""    python panel/pruebas/prueba_esfuerzo.py

Los dos Opus y el nivel de esfuerzo (bajo, medio, alto), sobre una copia de la fábrica: que Opus 5.6 es un modelo más del mismo
cupo que el 5.5; que el esfuerzo viaja del perfil al encargo y de ahí a la sesión; que un encargo de antes sin esfuerzo sigue siendo
«alto»; que lo que se estima gastar por nivel sale del de «alto» y se cambia por la mediana en cuanto hay vídeos medidos. Sin red,
sin máquinas y sin Claude."""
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


T = Path(tempfile.mkdtemp(prefix="fabrica-esfuerzo-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca"))
HOME = T / "home"
HOME.mkdir()
ENV = {**os.environ, "HOME": str(HOME), "USERPROFILE": str(HOME), "PYTHONUTF8": "1", "FABRICA_SIN_MAQUINAS": "1",
       "NOCTURNO_DATOS": str(T / "datos")}


def py(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=R, env=ENV, capture_output=True, text=True, encoding="utf-8", timeout=120)


def en_panel(codigo: str) -> str:
    r = py("-c", "import sys, json; sys.path.insert(0, 'panel'); sys.path.insert(0, 'herramientas')\n" + codigo)
    return ("ERROR " + r.stderr[-900:]) if r.returncode else r.stdout.strip()


try:
    # -- los modelos y los niveles
    r = en_panel("import nucleo; m = nucleo.MODELOS; print(json.dumps({'opus56': m.get('claude-opus-5-6'), 'esf': list(nucleo.ESFUERZOS), "
                 "'factores': [nucleo.ESFUERZOS[k]['factor'] for k in nucleo.ESFUERZOS], 'pro': nucleo.modelo_en_plan('claude-opus-5-6', 'pro'), "
                 "'defecto': nucleo.ESFUERZO_DEFECTO}))")
    d = json.loads(r) if r.startswith("{") else {}
    comprueba("Opus 5.6 es un modelo más, del mismo cupo semanal que el 5.5, y entra en el plan Pro",
              (d.get("opus56") or {}).get("cupo") == "semanal" and d.get("pro") == "", d)
    comprueba("tres niveles (bajo, medio, alto), de menos a más gasto, y el de siempre es alto",
              d.get("esf") == ["low", "medium", "high"] and d.get("factores") == sorted(d.get("factores") or []) and d.get("defecto") == "high", d)

    # -- el encargo
    c = py("fabrica.py", "nuevo", "sin-nivel", "--idioma", "es-ES", "--idea", "un herrero")
    e0 = json.loads((R / "videos" / "sin-nivel" / "encargo.json").read_text(encoding="utf-8")) if c.returncode == 0 else {}
    comprueba("un encargo sin --esfuerzo lleva el de siempre: alto, con Opus 5.5", (e0.get("esfuerzo"), e0.get("modelo")) == ("high", "claude-opus-5-5"), e0)
    c = py("fabrica.py", "nuevo", "con-56", "--idioma", "es-ES", "--modelo", "claude-opus-5-6", "--esfuerzo", "medium", "--idea", "un herrero")
    e1 = json.loads((R / "videos" / "con-56" / "encargo.json").read_text(encoding="utf-8")) if c.returncode == 0 else {}
    comprueba("con Opus 5.6 y esfuerzo medio, el encargo lo guarda", (e1.get("esfuerzo"), e1.get("modelo")) == ("medium", "claude-opus-5-6"), c.stderr[-300:] or e1)
    c = py("fabrica.py", "nuevo", "malo", "--idioma", "es-ES", "--esfuerzo", "muchisimo", "--idea", "x")
    comprueba("un nivel que no existe se rechaza y no crea el vídeo", c.returncode != 0 and "--esfuerzo" in c.stderr and not (R / "videos" / "malo").exists(), c.stderr[-200:])
    c = py("fabrica.py", "nuevo", "mal-modelo", "--idioma", "es-ES", "--modelo", "claude-opus-9-9", "--idea", "x")
    comprueba("un modelo que no existe sigue rechazándose", c.returncode != 0 and "--modelo" in c.stderr, c.stderr[-200:])

    # -- Sonnet 5.6, y los precios de cada modelo (de platform.claude.com, 26-12-2026)
    r = en_panel("""import nucleo, videos
m = nucleo.MODELOS
print(json.dumps({"hay_sonnet": "claude-sonnet-5-6" in m, "cupo": (m.get("claude-sonnet-5-6") or {}).get("cupo"),
                  "probar": [k for k, x in m.items() if x.get("probar")],
                  "opus_viejos": [k for k in m if k.startswith("claude-opus-4") or k == "claude-opus-5"],
                  "precios": {k: videos._precios().get(k) or videos._precios()["*"] for k in
                              ("claude-fable-5-2", "claude-opus-5-6", "claude-opus-5-5", "claude-sonnet-5-6", "claude-opus-4-8")},
                  "familias": [videos._familia(k) for k in ("claude-fable-5-2", "claude-opus-5-6", "claude-sonnet-5-6")]}))""")
    d = json.loads(r) if r.startswith("{") else {}
    pr = d.get("precios") or {}
    comprueba("Sonnet 5.6 está, gasta del cupo semanal y va marcado «a probar» (no es el de por defecto)",
              d.get("hay_sonnet") and d.get("cupo") == "semanal" and d.get("probar") == ["claude-sonnet-5-6"], d)
    comprueba("los Opus anteriores NO se añaden: cuestan más por token que el 5.5 y el 5.6",
              d.get("opus_viejos") == [] and pr.get("claude-opus-4-8", [0])[0] > pr.get("claude-opus-5-5", [0])[0], d)
    comprueba("cada modelo tiene su precio real por millón de tokens (antes todos iban al de los Opus antiguos)",
              pr.get("claude-fable-5-2") == [8.0, 40.0, 0.2, 10.0] and pr.get("claude-opus-5-6") == [4.0, 20.0, 0.2, 5.0]
              and pr.get("claude-sonnet-5-6") == [2.0, 10.0, 0.1, 2.5], pr)
    comprueba("y Sonnet cuesta la mitad que Opus, que es lo que lo hace interesante",
              pr["claude-sonnet-5-6"][0] * 2 == pr["claude-opus-5-5"][0] and pr["claude-sonnet-5-6"][1] * 2 == pr["claude-opus-5-5"][1], pr)
    comprueba("Sonnet es su propia familia (ni opus ni fable): así no se mezcla su ritmo ni su columna de «a la vez»",
              d.get("familias") == ["fable", "opus", "sonnet"], d.get("familias"))
    c = py("fabrica.py", "nuevo", "con-sonnet", "--idioma", "es-ES", "--modelo", "claude-sonnet-5-6", "--idea", "un herrero")
    e2 = json.loads((R / "videos" / "con-sonnet" / "encargo.json").read_text(encoding="utf-8")) if c.returncode == 0 else {}
    comprueba("se puede encargar un vídeo con Sonnet 5.6", e2.get("modelo") == "claude-sonnet-5-6", c.stderr[-300:] or e2)

    # -- el perfil y la idea
    r = en_panel("import esquema, perfiles; d = esquema.defectos(); print(json.dumps({'defecto': d['costes'].get('esfuerzo'), "
                 "'args': perfiles.args_de({**d, 'id': 'p', 'nombre': 'P'}, {'esfuerzo': 'low', 'modelo': 'claude-opus-5-6'})}))")
    d = json.loads(r) if r.startswith("{") else {}
    a = d.get("args") or []
    comprueba("un perfil nuevo trae alto, y lo que se elige para este vídeo manda sobre el perfil",
              d.get("defecto") == "high" and a[a.index("--esfuerzo") + 1:a.index("--esfuerzo") + 2] == ["low"]
              and a[a.index("--modelo") + 1:a.index("--modelo") + 2] == ["claude-opus-5-6"], d)
    r = en_panel("import esquema; d = esquema.defectos(); d['costes']['esfuerzo'] = 'tope'; l, err = esquema.valida(d); print(json.dumps(err)[:300])")
    comprueba("el esquema no deja guardar un esfuerzo que no existe", "esfuerzo" in r.lower() or "costes" in r.lower(), r)

    # -- lo que se estima gastar por nivel
    r = en_panel("""import costes
class Falso:
    def usd_punto(self, cupo): return 0.05
def vid(modelo, esfuerzo, usd):
    return {'modelo': modelo, 'esfuerzo': esfuerzo, 'estado': 'terminado', 'minutos': 90, 'coste': {'claude': usd}}
t = costes.Costes.gasto_tipico(Falso(), [vid('claude-opus-5-5', 'high', 2.0), vid('claude-opus-5-5', 'high', 2.0), vid('claude-opus-5-5', 'medium', 1.0),
                                          {'modelo': 'claude-opus-5-5', 'estado': 'terminado', 'minutos': 90, 'coste': {'claude': 2.0}}])
print(json.dumps({k: {n: [x['usd'], x['medido']] for n, x in v['esfuerzo'].items()} for k, v in t.items() if 'opus' in k}))""")
    d = json.loads(r) if r.startswith("{") else {}
    o55, o56 = d.get("claude-opus-5-5") or {}, d.get("claude-opus-5-6") or {}
    comprueba("con vídeos medidos, alto es su mediana (el de antes, sin esfuerzo, cuenta como alto) y medio la suya",
              o55.get("high") == [2.0, 3] and o55.get("medium") == [1.0, 1], o55)
    comprueba("sin ninguno medido de ese nivel, sale de alto por el factor de la casa (bajo, la mitad)", o55.get("low") == [1.0, 0], o55)
    comprueba("el 5.6, sin vídeos, parte de lo de defecto (como el 5.5) y se escala igual", o56.get("high", [0])[0] == 1.5 and o56.get("medium", [0])[0] == 1.12 and o56.get("low", [0])[0] == 0.75, o56)
finally:
    shutil.rmtree(T, ignore_errors=True)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
