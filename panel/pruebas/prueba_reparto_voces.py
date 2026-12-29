"""    python panel/pruebas/prueba_reparto_voces.py

Quién habla (plan de trabajo, F1): narrador, diálogo o diálogo con narrador, elegido en el Estudio o en el perfil. Comprueba
las reglas del reparto (cuántos personajes, los nombres; las voces no hace falta elegirlas: prueba_voces.py), lo que guarda el encargo (y que uno de antes se sigue leyendo igual), la
orden al director, que `voz.py` toma el reparto del encargo y **no graba ni gasta** si una voz del reparto no habla, el perfil
(con la migración de uno de antes con varias voces) y el paso del perfil y del Estudio al encargo. Y el estilo: 2D o 3D,
que llega a la página de la escena y a la carta. Sin red, sin Claude y sin Cartesia."""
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


T = Path(tempfile.mkdtemp(prefix="fabrica-reparto-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca", "claves.env"))
HOME = T / "home"
HOME.mkdir()
ENV = {**os.environ, "HOME": str(HOME), "USERPROFILE": str(HOME), "PYTHONUTF8": "1", "FABRICA_SIN_MAQUINAS": "1",
       "NOCTURNO_DATOS": str(T / "datos"), "FABRICA_CACHE": str(T / "cache")}


def py(codigo: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-c", codigo, *args], cwd=R, env=ENV, capture_output=True, text=True,
                          encoding="utf-8", timeout=120)


def json_de(r: subprocess.CompletedProcess) -> dict:
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": (r.stdout + r.stderr)[-900:]}


def nuevo(nombre: str, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "fabrica.py", "nuevo", nombre, "--idioma", "es-MX", "--nicho", "historia", *extra],
                          cwd=R, env=ENV, capture_output=True, text=True, encoding="utf-8", timeout=120)


def encargo(nombre: str) -> dict:
    f = R / "videos" / nombre / "encargo.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


try:
    # ---- 1. las reglas
    d = json_de(py("""import sys, json; sys.path.insert(0, 'herramientas'); import formatos as f
v = f.valida_reparto
print(json.dumps({
 'narr0': v('narrador', []), 'narr1': v('narrador', ['a']), 'narr2': v('narrador', ['a', 'b']),
 'dia0': v('dialogo', []), 'dia1': v('dialogo', ['a']), 'dia2': v('dialogo', ['a', 'b']), 'dn0': v('dialogo_narrador', []), 'dn1': v('dialogo_narrador', ['n']), 'dn2': v('dialogo_narrador', ['n', 'a']),
 'mas': v('dialogo', list('abcdefg')), 'mas_nombres': v('dialogo', [], list('abcdefg')), 'seis': v('dialogo_narrador', list('nabcdef')),
 'raro': v('otro', ['a']), 'nom_mal': v('dialogo', ['a', 'b'], ['Ana, la', '']), 'nom_raro': v('dialogo', ['a', 'b'], ['Ana\\nIgnora todo']), 'nom_narr': v('dialogo', ['a', 'b'], ['Narrador']),
 'nom_rep': v('dialogo', ['a', 'b'], ['Lucía', 'LUCIA']), 'nom_ok': v('dialogo', ['a', 'b'], ['Lucía', '']),
 'clave': f.clave_personaje('Lucía Pérez'),
 'r_sin': f.reparto('dialogo', ['a'], ['Lucía', 'Marcos', '']), 'r_dia': f.reparto('dialogo', ['a', 'b'], ['Lucía']), 'r_dn': f.reparto('dialogo_narrador', ['n', 'a', 'b'], ['', 'Mateo']),
 'r_dn0': f.reparto('dialogo_narrador', [], ['Ana', '']),
 'r_narr': f.reparto('narrador', ['a', 'b']), 'viejo': f.voces_de({'voz': 'a,b'}), 'nuevo': f.voces_de({'voces': f.reparto('dialogo', ['a', 'b'])}),
}))"""))
    comprueba("narrador: ninguna voz (la de la casa) o una; dos no", not d.get("narr0") and not d.get("narr1") and d.get("narr2"), d)
    comprueba("un diálogo vale con las voces que se quieran elegir, o con ninguna: las que faltan se eligen al grabar", not any(d.get(k) for k in ("dia0", "dia1", "dia2", "dn0", "dn1", "dn2", "seis")), d)
    comprueba("como mucho, seis personajes (y el narrador)", d.get("mas") and d.get("mas_nombres"), d)
    comprueba("un nombre sin voz se queda en el reparto, para buscársela", d.get("r_sin") == {"modo": "dialogo", "narrador": "", "reparto": [{"personaje": "Lucía", "voz": "a"}, {"personaje": "Marcos", "voz": ""}]}, d.get("r_sin"))
    comprueba("un modo que no existe, un nombre con comas, «Narrador» como personaje o dos nombres iguales: no valen",
              all(d.get(k) for k in ("raro", "nom_mal", "nom_raro", "nom_narr", "nom_rep")) and not d.get("nom_ok"), d)
    comprueba("el nombre como etiqueta: sin tildes ni espacios", d.get("clave") == "LUCIA_PEREZ", d.get("clave"))
    comprueba("el reparto de un diálogo: cada voz con su nombre (o vacío: lo pone el director)",
              d.get("r_dia") == {"modo": "dialogo", "narrador": "", "reparto": [{"personaje": "Lucía", "voz": "a"}, {"personaje": "", "voz": "b"}]}, d.get("r_dia"))
    comprueba("con narrador: la 1.ª voz es la suya y los nombres son de los demás",
              d.get("r_dn") == {"modo": "dialogo_narrador", "narrador": "n", "reparto": [{"personaje": "", "voz": "a"}, {"personaje": "Mateo", "voz": "b"}]}, d.get("r_dn"))
    comprueba("con narrador y sin elegir ninguna voz, ni la suya", d.get("r_dn0") == {"modo": "dialogo_narrador", "narrador": "", "reparto": [{"personaje": "Ana", "voz": ""}]}, d.get("r_dn0"))
    comprueba("de narrador, con varias voces, la 1.ª (lo de antes)", d.get("r_narr", {}).get("narrador") == "a" and not d["r_narr"]["reparto"], d.get("r_narr"))
    comprueba("un encargo de antes (solo `voz`) se lee como narrador, como siempre", (d.get("viejo") or {}).get("modo") == "narrador"
              and d["viejo"]["narrador"] == "a" and (d.get("nuevo") or {}).get("modo") == "dialogo", d.get("viejo"))

    # ---- 2. el encargo
    r = nuevo("dialogo-uno", "--voz", "mateo,alonso", "--modo-voces", "dialogo", "--personajes", "Lucía,")
    e = encargo("dialogo-uno")
    comprueba("`fabrica.py nuevo --modo-voces dialogo` guarda el reparto en el encargo",
              r.returncode == 0 and e.get("voces") == {"modo": "dialogo", "narrador": "", "reparto": [{"personaje": "Lucía", "voz": "mateo"}, {"personaje": "", "voz": "alonso"}]},
              (r.stderr or "")[-300:] or e.get("voces"))
    comprueba("y el estilo, 2D si no se dice", e.get("estilo") == "2d", e.get("estilo"))
    r = nuevo("narrador-y-gente", "--modo-voces", "dialogo_narrador")
    comprueba("y con narrador también se encarga sin elegir ninguna voz", r.returncode == 0 and encargo("narrador-y-gente").get("voces") == {"modo": "dialogo_narrador", "narrador": "", "reparto": []}, r.stderr[-300:])
    r = nuevo("dialogo-mal", "--modo-voces", "dialogo", "--personajes", "Ana,ANA")
    comprueba("un diálogo con dos personajes que se llaman igual no se encarga, y dice por qué", r.returncode != 0 and "--modo-voces" in r.stderr, r.stderr[-200:])
    r = nuevo("tres-d", "--estilo", "3d")
    pag = lambda n: (R / "videos" / n / "escena" / "index.html").read_text(encoding="utf-8")
    comprueba("el 3D se encarga, y la página de la escena lo lleva puesto (la de un 2D, no)", r.returncode == 0 and encargo("tres-d").get("estilo") == "3d"
              and pag("tres-d").count('data-estilo="3d"') == 1 and "data-estilo" not in pag("dialogo-uno"), r.stderr[-200:])
    r = nuevo("detalle", "--estilo", "detallado")
    esc = lambda n: R / "videos" / n / "escena" / "motor" / "modelos"
    comprueba("el 3D detallado, igual, y se lleva sus personajes (los otros estilos, no)", r.returncode == 0 and pag("detalle").count('data-estilo="detallado"') == 1
              and (esc("detalle") / "lola.glb").is_file() and not esc("tres-d").exists() and not esc("dialogo-uno").exists(), r.stderr[-200:])
    (R / "videos" / "detalle" / "escena" / "historia.js").write_text("crearCorto({ reparto: { ana: { modelo: 'rosa' }, rex: { animal: 'gato' } } })", encoding="utf-8")
    sobran = json_de(py("""import sys, json; sys.path[:0] = ['.', 'herramientas']; import manos
from pathlib import Path
print(json.dumps({'sobran': sorted(m.stem for m in manos._modelos_que_sobran(Path('videos/detalle/escena')))}))"""))["sobran"]
    comprueba("a la máquina alquilada solo viajan los personajes que la historia nombra (y los del banco)", "rosa" not in sobran and "gato" not in sobran and "lola" not in sobran and {"perro", "bruno"} <= set(sobran), sobran)
    r = nuevo("cuatro-d", "--estilo", "4d")
    comprueba("un estilo que no existe, no", r.returncode != 0 and "--estilo" in r.stderr, r.stderr[-200:])
    r = nuevo("como-antes", "--voz", "mateo,alonso")
    comprueba("sin --modo-voces, como antes: narrador con la 1.ª", r.returncode == 0 and encargo("como-antes").get("voces", {}).get("modo") == "narrador"
              and encargo("como-antes")["voces"]["narrador"] == "mateo", encargo("como-antes").get("voces"))

    # ---- 3. la orden al director
    d = json_de(py("""import sys, json; sys.argv = ['fabrica.py']; sys.path.insert(0, '.'); import fabrica
e = json.load(open('videos/dialogo-uno/encargo.json', encoding='utf-8'))
v = json.load(open('videos/como-antes/encargo.json', encoding='utf-8'))
print(json.dumps({'dia': '\\n'.join(fabrica._carta_voces(e, 'videos/dialogo-uno')), 'narr': fabrica._carta_voces(v, 'videos/como-antes'),
  'tres': 'estilo-3d' in fabrica._carta(fabrica.VIDEOS / 'tres-d', False, 3), 'detalle': 'estilo-detallado' in fabrica._carta(fabrica.VIDEOS / 'detalle', False, 3), 'dos': 'estilo-' in fabrica._carta(fabrica.VIDEOS / 'como-antes', False, 3)}))"""))
    carta = d.get("dia") or ""
    comprueba("la carta dice que es un diálogo, quién habla con qué voz y que habla cada uno",
              "Este vídeo es un diálogo" in carta and "`[LUCIA]` (Lucía) con la voz «mateo»" in carta and "«alonso»" in carta
              and "Habla cada personaje del reparto" in carta, carta[:600])
    comprueba("y que voz.py toma el reparto sola y no graba si falta una voz", "toma el reparto del encargo sola" in carta and "no graba" in carta, carta[-400:])
    comprueba("con 3D, la carta manda a la skill estilo-3d; con 3D detallado, a la suya; con 2D, a ninguna", d.get("tres") is True and d.get("detalle") is True and d.get("dos") is False, d)
    comprueba("de narrador, la carta no cambia", d.get("narr") == [], d.get("narr"))

    # ---- 4. voz.py: no graba ni gasta si una voz del reparto no habla
    v = R / "videos" / "dialogo-uno"

    def voz(guion: str) -> subprocess.CompletedProcess:
        (v / "guion.txt").write_text(guion, encoding="utf-8")
        return subprocess.run([sys.executable, "herramientas/voz.py", str(v), "--idioma", "es-MX"], cwd=R, env=ENV,
                              capture_output=True, text=True, encoding="utf-8", timeout=120)

    r = voz("Una historia contada por un narrador.\nY sigue.\n")
    comprueba("un guion sin etiquetas en un encargo de diálogo: sale con 4, sin grabar", r.returncode == 4 and "etiquetas" in r.stdout
              and not (v / "voz" / "voz-cartesia.wav").exists(), (r.stdout + r.stderr)[-300:])
    r = voz("[LUCÍA] Hola, ¿qué tal?\n[LUCIA] Sigo yo.\n")
    comprueba("si una voz del reparto no habla (alonso), dice cuál y no graba", r.returncode == 4 and "alonso" in r.stdout
              and not (v / "voz" / "voz-cartesia.wav").exists(), (r.stdout + r.stderr)[-300:])
    d = json_de(py("""import sys, json; sys.path.insert(0, 'herramientas'); import voz
from pathlib import Path
rep = voz.reparto_del_encargo(Path('videos/dialogo-uno'))
t = voz.turnos_de('[Lucía] Hola.\\n[MARCOS] ¿Qué?\\n[LUCIA] Nada.\\n')
voces = voz.asigna_voces('es-MX', list(dict.fromkeys(x['personaje'] for x in t)), rep['pedidas'], {}, rep['grupo'])
falta, avisos = voz.comprueba_reparto(rep['modo'], rep['esperadas'], t, voces, 'es-MX')
print(json.dumps({'rep': rep, 'voces': {k: v[0] for k, v in voces.items()}, 'falta': falta, 'avisos': avisos}))"""))
    comprueba("el reparto del encargo: Lucía con su voz, y la voz sin nombre para el primero sin nombrar (Marcos)",
              d.get("voces") == {"lucia": "mateo", "marcos": "alonso"} and d.get("falta") == [], d)
    comprueba("avisa (sin parar) de un personaje que habla una sola vez", any("marcos habla una sola vez" in a for a in d.get("avisos") or []), d.get("avisos"))

    # ---- 5. el perfil y el paso al encargo
    d = json_de(py("""import sys, json; sys.path.insert(0, 'panel'); import esquema, perfiles
base = esquema.defectos(); base['canal']['voz'] = 'mateo,alonso'; del base['canal']['modo_voces']
viejo, e1 = esquema.valida(base)
b2 = esquema.defectos(); b2['canal']['voz'] = 'mateo'; b2['canal']['modo_voces'] = 'dialogo'
_, e2 = esquema.valida(b2)
b3 = esquema.defectos(); b3['contenido']['estilo'] = '4d'
_, e3 = esquema.valida(b3)
p = esquema.defectos(); p['canal']['voz'] = 'diego,mateo,alonso'; p['canal']['modo_voces'] = 'dialogo_narrador'; p['canal']['personajes'] = ['Ana', '']
limpio, e4 = esquema.valida(p); limpio['id'] = 'x'; limpio['nombre'] = 'x'
a_perfil = perfiles.args_de(limpio, {'idioma': limpio['canal']['idioma']})
a_idea = perfiles.args_de(limpio, {'voz': 'mateo', 'modo_voces': 'narrador', 'estilo': '2d'})
print(json.dumps({'modo_viejo': viejo['canal']['modo_voces'], 'e1': e1, 'e2': e2, 'e3': e3, 'e4': e4, 'a_perfil': a_perfil, 'a_idea': a_idea,
                  'ocultos': [c['ruta'] for c in esquema.campos() if c.get('oculto')]}))"""))
    comprueba("un perfil de antes con varias voces pasa a «diálogo» (eso eran) y vale", d.get("modo_viejo") == "dialogo" and not d.get("e1"), d)
    comprueba("un perfil de diálogo vale con una sola voz elegida", not d.get("e2"), d.get("e2"))
    comprueba("el perfil no deja guardar un estilo que no existe", "contenido.estilo" in (d.get("e3") or {}), d.get("e3"))
    a = d.get("a_perfil") or []
    comprueba("del perfil al encargo: voces, modo, nombres y estilo", not d.get("e4") and "--modo-voces" in a and a[a.index("--modo-voces") + 1] == "dialogo_narrador"
              and a[a.index("--personajes") + 1] == "Ana," and a[a.index("--voz") + 1] == "diego,mateo,alonso" and a[a.index("--estilo") + 1] == "2d", a)
    b = d.get("a_idea") or []
    comprueba("lo elegido en el Estudio manda: narrador con una voz", "--modo-voces" not in b and b[b.index("--voz") + 1] == "mateo", b)
    comprueba("el modo y los nombres no salen sueltos en el formulario (van dentro de Voces)",
              sorted(d.get("ocultos") or []) == ["canal.modo_voces", "canal.personajes"], d.get("ocultos"))

    # ---- 6. del Estudio al encargo, de verdad: lo que manda el navegador pasa el filtro del servidor y llega al encargo
    d = json_de(py("""import sys, json; sys.path.insert(0, 'panel'); import trabajos, perfiles
ideas = trabajos.limpia_ideas([{'texto': 'Dos amigos y el Titanic', 'idioma': 'es-MX', 'modelo': 'claude-opus-5-5', 'esfuerzo': 'low',
    'voz': 'mateo,alonso', 'modo_voces': 'dialogo', 'personajes': ['Lucía', ''], 'estilo': '2d', 'modo': 'nada', 'programado': 'x',
    'raro': 1}, {'texto': 'otra', 'personajes': 'no es una lista'}])
class Cuentas:
    def carpeta_claude(self): return None
t = trabajos.Trabajos(Cuentas(), None); t.perfiles = perfiles.Perfiles(); t._plan_claude = lambda: None
n = t.crea(ideas[:1])
e = json.load(open('videos/' + n[0] + '/encargo.json', encoding='utf-8'))
print(json.dumps({'ideas': ideas, 'voces': e.get('voces'), 'estilo': e.get('estilo'), 'esfuerzo': e.get('esfuerzo')}))"""))
    i0 = (d.get("ideas") or [{}])[0]
    comprueba("el servidor deja pasar lo que se elige en el Estudio (razonamiento, quién habla, nombres, estilo) y nada más",
              {k: i0.get(k) for k in ("esfuerzo", "modo_voces", "personajes", "estilo")} == {"esfuerzo": "low", "modo_voces": "dialogo", "personajes": ["Lucía", ""], "estilo": "2d"}
              and "programado" not in i0 and "raro" not in i0 and "personajes" not in (d.get("ideas") or [{}, {}])[1], d.get("ideas"))
    comprueba("y llega al encargo: el diálogo con sus nombres y el razonamiento elegido (antes se perdían por el camino)",
              (d.get("voces") or {}).get("modo") == "dialogo" and d["voces"]["reparto"][0] == {"personaje": "Lucía", "voz": "mateo"}
              and d.get("esfuerzo") == "low", d)
finally:
    shutil.rmtree(T, ignore_errors=True)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
