"""De un JSON de escena a un .blend listo para renderizar: el modo «3D realista».

    blender -b --python motor/taller/estudio/escena.py -- <escena.json> <carpeta de salida> --piezas <lo bajado de MakeHuman>
            [--libreria <carpeta>] [--reparto <fichero>] [--render] [--previa] [--desde N --hasta N] [--solo-render]
            [--sin-memoria] [--sin-medir] [--sin-miniaturas]

1. Lee el JSON y rellena lo que falte. Lo que no entiende lo apunta en `informe.json` y sigue: una palabra rara no tira la escena.
2. Resuelve: escenario por módulos, objetos de la librería y personajes (se fabrican la primera vez y quedan guardados por su huella).
   Lo que no existe sale como un bulto rayado con su etiqueta y una línea en `pendientes.log`; `reemplaza.py` lo cambia luego.
3. Monta: clima, suelo, reparto con su barro/mojado/polvo, acción, herramienta en la mano y cámaras.
4. Mide lo montado (medidas.py), y lo apunta en la memoria de la fábrica (herramientas/memoria.py).

Antes de generar mira esa memoria: una escena igual no se vuelve a montar; quien se aprobó con la misma petición vuelve a salir; la ropa que nadie ha
pedido se elige de la que ya está hecha; lo que el guion no dice del clima sale de una plantilla validada; y la primera vez que se renderiza una clase de
escena se mide con cuántas muestras basta. `--sin-memoria` (o `"memoria": false` en el JSON) no la mira, pero la sigue escribiendo. De cada personaje
dinámico nuevo queda la pregunta «¿guardar como personaje principal?» en la galería (herramientas/principales.py), con su miniatura.

`--previa`, pequeño y con pocas muestras. `--render` deja los fotogramas en `fotogramas/` (si se corta, al repetir sigue por donde iba)
y, al acabar, el vídeo. `--desde/--hasta` hacen solo un tramo: para repartirlo entre máquinas."""
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Matrix, Vector

AQUI = Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI))
import acciones as AC      # noqa: E402
import actuacion as AT      # noqa: E402
import agarre as G      # noqa: E402
import camaras as K      # noqa: E402
import capa as CP      # noqa: E402
import clima as CL      # noqa: E402
import encuadre as EN      # noqa: E402
import extras as EX      # noqa: E402
import faena as FA      # noqa: E402
import libreria as LB      # noqa: E402
import medidas as MD      # noqa: E402
import modulos as MO      # noqa: E402
import movimiento as MV      # noqa: E402
import reparto as RP      # noqa: E402
import trabajos as TR      # noqa: E402
import memoria as MM      # noqa: E402, de herramientas/: reparto.py la deja en el camino
import variacion as V      # noqa: E402
from comun import PERSONAJE, coleccion, conductor, corto, malla, nodos, objeto      # noqa: E402
from formas import bulto, material      # noqa: E402

POSTURAS = {"peso_izquierda", "peso_derecha", "mano_en_la_cadera", "relajado"}
SUPERFICIE = {"tierra_mojada": "tierra", "tierra_seca": "tierra", "lodo": "barro", "fango": "barro", "cesped": "hierba", "pasto": "hierba", "concreto": "hormigon", "cemento": "hormigon", "pavimento": "asfalto", "calle": "asfalto", "arena_seca": "arena"}
HUESO = {"mano_derecha": ("R", None), "mano_izquierda": ("L", None), "cabeza": (None, "DEF-spine.006"), "espalda": (None, "DEF-spine.003")}
CLAVES = {"escena_id", "indicacion", "trabajo", "acto", "idioma", "voz", "escenario", "camara", "personajes", "multitud", "objetos", "superficie", "salida", "reparto", "plantilla", "memoria"}
FPS = 30
CODIGO = MM.huella(V.VERSION, *(f.read_text(encoding="utf-8") for f in sorted(AQUI.glob("*.py")) if not f.stem.startswith("comprueba") and f.stem not in ("maestro", "medidas", "modela", "obra", "reemplaza", "rueda")), AT.LB.BOCA_JS.read_text(encoding="utf-8"))      # si cambia, las escenas guardadas no valen


def lee(ruta, avisos):
    J = json.loads(Path(ruta).read_text(encoding="utf-8"))
    if not isinstance(J, dict): raise SystemExit("el JSON de la escena tiene que ser un objeto { … }")
    for k in J.keys() - CLAVES: avisos.append(f"«{k}»: no sé qué es; no se usa")
    for k, v in (("escenario", {}), ("camara", {}), ("multitud", {}), ("superficie", {}), ("salida", {}), ("personajes", []), ("objetos", []), ("voz", {}), ("acto", {})):
        if not isinstance(J.get(k), type(v)): J.get(k) is not None and avisos.append(f"«{k}» no tiene la forma esperada; queda vacío"); J[k] = v
    if isinstance(J["camara"].get("secuencia"), str): J["camara"]["secuencia"] = [J["camara"]["secuencia"]]
    if J.get("indicacion"):                                    # la escena entera, de una frase: lo que el JSON ya dice se queda como está
        solo = J["acto"].get("principales"); salen = [x["nombre"] for x in RP.PR.todos() if solo is None or x["id"] in solo]; J = TR.escena(J, avisos, salen)
        for p in (p for p in J["personajes"] if isinstance(p, dict) and p.get("descripcion")):
            if (x := RP.PR.busca(p["descripcion"])) and x["nombre"] in salen: p["principal"] = p.pop("descripcion")      # «Regi», «Key»: son ellos, no alguien que se describe
    if (v := J["voz"].get("audio")) and not Path(v).is_absolute() and (Path(ruta).resolve().parent / v).is_file(): J["voz"]["audio"] = str(Path(ruta).resolve().parent / v)      # el sonido, junto al JSON
    J["escena_id"] = V.limpio(J.get("escena_id") or Path(ruta).stem); return RP.une_2d(J)


def miradas(p):
    """A dónde mira: [(segundo, alguien | [x, y, z] | [giro, sube] | None, cuánto de la mirada hace la cabeza)…]. None si no lo dice; [] si es al frente todo el rato."""
    q = p.get("mira")
    if q is None: return None
    if q is False or V.limpio(str(q)) == "frente": return []
    if isinstance(q, str) or all(isinstance(x, (int, float)) for x in q): q = [[0, q]]
    return [(float(x[0]), None if len(x) < 2 or V.limpio(str(x[1])) in ("none", "frente") else x[1], *x[2:3]) for x in q]


# ---- los personajes: cada cuerpo, una vez; su carpeta se llama como su huella. La ropa y el pelo que pidan sus capas se añaden a su armario
def a_la_vez():
    """Cuántos Blender caben ahora en la memoria libre, de uno a tres: cada uno pide algo más de 1 GB."""
    try: return int(np.clip(int(next(l for l in open("/proc/meminfo") if l.startswith("MemAvailable")).split()[1]) / 1.3e6, 1, 3))
    except (OSError, StopIteration): return 3


def fabrica(lista, lib, piezas, hizo=None):
    """`lista`: (cuerpo, capa, acciones, ¿extra?). Varios Blender a la vez, si caben. Devuelve sus .blend en el mismo orden. Si dos escenas necesitan al mismo a la
    vez, la segunda espera. En `hizo` deja, de cada cuerpo, qué ha habido que hacer: {huella: {"nuevo", "faltaban", "acciones", "segundos"}}."""
    hizo = {} if hizo is None else hizo
    def uno(h, *q):
        with MM.candado(V.sitio(lib, q[0]) / "cerrojo"): t0 = time.monotonic(); hizo[h] = {**de_uno(h, *q), "segundos": round(time.monotonic() - t0, 1)}
    def de_uno(h, cuerpo, capas, acc, extras):
        d = V.sitio(lib, cuerpo); b = d / f"{h}.blend"; d.mkdir(parents=True, exist_ok=True); fj = d / f"{h}.json"; log = d / "hazlo.log"; percha = d / "percha.blend"; persona = AQUI.parent / "persona.py"
        def bl(*a):
            with log.open("a", encoding="utf-8") as f: r = subprocess.run([bpy.app.binary_path, "-b", "--python-exit-code", "3", *map(str, a)], stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
            if r.returncode: raise RuntimeError(f"no salió el personaje {h}: mira {log}")
        if nuevo := not b.exists(): fj.write_text(json.dumps(cuerpo, indent=1, ensure_ascii=False), encoding="utf-8"); (d / "armario.json").unlink(missing_ok=True); (d / "acciones.json").unlink(missing_ok=True); bl("--python", persona, "--", fj, "-", "--piezas", piezas, "--estudio", "--blend", percha); bl(percha, "--python", AQUI / "hazlo.py", "--", fj, d)
        ar = d / "armario.json"; ya = json.loads(ar.read_text(encoding="utf-8")) if ar.exists() else []; faltan = list(dict.fromkeys(c for k in capas for c in [*V.piezas(k), *V.parejas(k)] if c not in ya and c not in ("gafas", "bigote")))
        if faltan:
            su = list(dict.fromkeys(c.split("|")[1].partition("+")[0] for c in faltan if c.startswith(("arriba|", "abajo|", "entero|", "calzado|")) and c.partition("+")[0] not in ya)); tmp = d / "prendas.blend"; tmp.unlink(missing_ok=True)
            if su: bl("--python", persona, "--", fj, "-", "--piezas", piezas, "--vestir", ",".join(su), "--blend", tmp)
            bl(b, "--python", AQUI / "armario.py", "--", "--percha", percha, *(("--sueltas", tmp) if su else ()), *faltan); tmp.unlink(missing_ok=True)
            ar.write_text(json.dumps(list(dict.fromkeys([*ya, *faltan, *(f"{p}|{n}" for c in faltan if c.startswith(("arriba|", "abajo|")) for n in [c.split("|")[1].partition("+")[0]] for p in ("arriba", "abajo"))])), ensure_ascii=False, indent=1), encoding="utf-8")      # un conjunto entra entero: su parte de arriba y la de abajo
        he = d / "acciones.json"; hechas = json.loads(he.read_text()) if he.exists() else []; nuevas = [a for a in acc if a not in hechas]
        if nuevas: bl(b, "--python", AQUI / "acciones.py", "--", *nuevas); he.write_text(json.dumps(hechas + nuevas))
        for k in extras:
            e = de_extra(h, k)
            if not e.exists(): e.parent.mkdir(parents=True, exist_ok=True); kj = e.with_suffix(".json"); kj.write_text(json.dumps(k, ensure_ascii=False), encoding="utf-8"); bl(b, "--python", AQUI / "extras.py", "--", e, "x" + e.stem, kj)
        return {"nuevo": nuevo, "faltaban": faltan, "acciones": nuevas}
    de_extra = lambda h, k: lib / "extras" / f"{h}{corto(json.dumps(k, sort_keys=True))}.blend"; juntos = {}
    for c, k, a, ligero in lista: q = juntos.setdefault(V.huella(c), (c, [], [], [])); q[1].append(k); q[2].extend(x for x in a if x not in q[2]); ligero and k not in q[3] and q[3].append(k)
    with ThreadPoolExecutor(a_la_vez()) as ex: list(ex.map(lambda x: uno(x[0], *x[1]), juntos.items()))
    return [de_extra(V.huella(c), k) if l else V.sitio(lib, c) / f"{V.huella(c)}.blend" for c, k, _, l in lista]


base = RP.ficha


# ---- la memoria (herramientas/memoria.py): qué se mira antes de generar y qué se apunta después
def validado(J, avisos, inf):
    """Lo que el JSON no dice del clima y del suelo, de una plantilla que ya gustó. Devuelve cómo de sucia y mojada va la gente que no diga otra cosa."""
    cl, su = J["escenario"].get("clima") or {}, J["superficie"]; c, h, _ = CL.lee(cl, []); ts = V.limpio(su.get("tipo") or ""); es = {"condicion": cl.get("condicion") and c, "hora_dia": cl.get("hora_dia") and h, "escenario": V.limpio(J["escenario"].get("tipo") or ""), "superficie": SUPERFICIE.get(ts, ts), "intensidad": cl.get("intensidad"), "charcos": su.get("charcos"), "barro_en_piso": su.get("barro_en_piso")}
    try: x = MM.completa(J, es)
    except KeyError: avisos.append(f"plantilla «{J['plantilla']}»: no existe; hay: {', '.join(MM.plantillas()) or 'ninguna todavía'}"); return {}
    if not x: return {}
    inf["plantilla"] = {k: x[k] for k in ("nombre", "puso")}; print(f"MEMORIA clima «{x['nombre']}», ya validado: {', '.join(x['puso']) or 'lo mismo que pide'}"); return x["estado"]


def recupera(r, sal, eid, t0):
    """La misma escena, ya montada (el mismo JSON, la misma gente, el mismo código): vale tal cual; o se trae de su carpeta, con los fotogramas que ya tenga."""
    de = Path(r["blend"]); F = sal / f"{eid}.blend"
    try: inf = json.loads((de.parent / "informe.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): return None
    if inf.get("generacion") != r["id"]: return None
    if de != F:
        bpy.ops.wm.open_mainfile(filepath=str(de)); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(F), compress=True, relative_remap=True); os.utime(F, ns=(de.stat().st_mtime_ns,) * 2)      # con su fecha: sus fotogramas siguen siendo de después
        (sal / "pendientes.log").unlink(missing_ok=True); (de.parent / "pendientes.log").exists() and shutil.copy2(de.parent / "pendientes.log", sal)
        for n in ("fotogramas", "previa"):
            for f in (de.parent / n).glob("f*.png"):
                if f.stat().st_mtime >= de.stat().st_mtime: (sal / n).mkdir(exist_ok=True); shutil.copy2(f, sal / n)
        (sal / "informe.json").write_text(json.dumps({**inf, "traida_de": str(de.parent)}, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    s = time.monotonic() - t0; MM.apunta("escena", eid, r["pide"], s, reutiliza=["escena§" + r["id"]], copia_de=r["id"], en=eid, blend=str(F), ahorra=max(0.0, (r.get("segundos") or 0) - s)); [print("  aviso:", a) for a in inf["avisos"]]; print(f"MEMORIA esta escena ya estaba montada ({r['id']})" + ("" if de == F else f" en {de.parent}") + f"\nESCENA {F} {s:.1f} s"); return F


def cuentas(gente, hizo, acciones, med):
    """De cada personaje, qué ya estaba y qué hubo que hacer: [(lo que se pidió, quién es, reutiliza, genera, segundos, ahorrados, lo que lleva, sus medidas)…]."""
    ya, quienes = set(), []
    for p, q in gente:
        h = V.huella(q["cuerpo"]); z = hizo[h]; k = q["capa"]; lleva = [x for x in [*V.piezas(k), *V.parejas(k)] if x not in ("gafas", "bigote")]; ac = acciones.get(q["id"], []); ge = [f"cuerpo§{h}"] * z["nuevo"] + [f"pieza§{h}§{x}" for x in lleva if x in z["faltaban"]] + [f"accion§{h}§{x}" for x in ac if x in z["acciones"]]; re_ = [f"cuerpo§{h}"] * (not z["nuevo"]) + [f"pieza§{h}§{x}" for x in lleva if x not in z["faltaban"]] + [f"accion§{h}§{x}" for x in ac if x not in z["acciones"]] + [f"persona§{q['memoria']}"] * bool(q.get("memoria"))
        if h in ya: re_, ge = re_ + ge, []                     # dos con el mismo cuerpo: se hizo una vez
        a = 0.0 if h in ya or z["nuevo"] else MM.cuesta("personaje", genera="cuerpo§") or 0.0; s = 0.0 if h in ya else z["segundos"]; ya.add(h); quienes.append((p, q, re_, ge, s, a, lleva, med.get(q["id"], {"medidas": {}, "fallos": []})))
    return quienes


def apunta_escena(eid, pide, F, quienes, med, segundos, de=(), hechos=(), **mas):
    """La escena entera, en la memoria. Devuelve su id."""
    re_, ge = [x for q in quienes for x in q[2]] + list(de), [x for q in quienes for x in q[3]] + list(hechos); tope = lambda n: max((m["medidas"][n] for m in med.values() if n in m["medidas"]), default=None)
    return MM.apunta("escena", eid, pide, segundos, list(dict.fromkeys(re_)), list(dict.fromkeys(ge)), en=eid, blend=str(F), blend_t=F.stat().st_mtime_ns, ahorra=round(sum(q[5] for q in quienes), 1), **mas, **({"medidas": {n: v for n in ("pies_mm", "choques", "ropa") if (v := tope(n)) is not None}, "fallos": [f"{k}: {f}" for k, m in med.items() for f in m["fallos"]]} if med else {}))


def apunta_gente(quienes, eid, gid):
    """Cada personaje y lo que hace. De los dinámicos nuevos queda la pregunta «¿guardar como personaje principal?»: devuelve cuáles son."""
    nuevos = []
    for p, q, re_, ge, s, a, lleva, m in quienes:
        ro = m["medidas"].get("ropa"); MM.apunta("personaje", q["id"], p, s, re_, ge, en=eid, escena=gid, lleva=V.piezas(q["capa"]), tipo_personaje=q["tipo"], ahorra=round(a, 1), **({"principal": q["principal"]} if q["tipo"] == "fijo" else {}), **({"clave": MM.huella(MM.dicho(q["pide"])), "persona": MM.guarda_persona(q["cuerpo"], q["capa"])} if q["pide"] else {}), **({"medidas": {"ropa": ro}, "fallos": [f for f in m["fallos"] if "asoma" in f]} if ro is not None else {}))
        mu = {n: v for n, v in m["medidas"].items() if n != "ropa"}; pi = {n: p[n] for n in ("animacion", "pose", "ordenes", "actuacion", "animo", "gestos", "expresion", "dice") if p.get(n)}
        if pi: MM.apunta("animacion", q["id"], pi, None, [x for x in re_ if x.startswith("accion§")], [x for x in ge if x.startswith("accion§")] or ["locomocion"], en=eid, escena=gid, **({"medidas": mu, "fallos": [f for f in m["fallos"] if "asoma" not in f]} if mu else {}))
        if q["tipo"] == "dinamico" and not q["recurrente"] and (x := RP.PR.propone(q, "escena", eid)): nuevos.append(x["id"])
    return nuevos


def aprobados():
    """De dónde salen los trabajos que ya gustaron. Una escena pregunta por el mismo varias veces, y cuenta como una."""
    ya = {}
    def q(si, nombre=None): k = json.dumps([si, nombre], sort_keys=True); k in ya or ya.update({k: MM.trabajo_aprobado(si, nombre)}); return ya[k]
    return q


def sin_sucesos(trabajos): return {"trabajos": {k: {c: v for c, v in t.items() if c != "sucesos"} for k, t in trabajos.items()}} if trabajos else {}


def anota(crudo, J, F, lib, gente, hizo, med, inf, clave, amb, ind, avisos, no_sabe=()):
    """Lo que se acaba de generar: qué se pidió, cuánto tardó, qué ya estaba y qué hubo que hacer, y sus medidas. Devuelve su id."""
    eid = J["escena_id"]; de, hechos = [], []; quienes = cuentas(gente, hizo, inf["acciones"], med)
    for o in inf["objetos"]: (de if o["estado"] == "librería" else hechos).append(f"objeto§{o['de']}" if o["estado"] == "librería" else f"bulto§{o['id']}") if o["estado"] != "omitido" else None
    if inf.get("plantilla"): de.append(f"clima§{inf['plantilla']['nombre']}")
    libs = [Path(bpy.path.abspath(l.filepath)).resolve() for l in bpy.data.libraries]
    gid = apunta_escena(eid, crudo, F, quienes, med, inf["segundos"], de, hechos, clave=clave, usa=[str(l) for l in libs if l.parent.name != "objetos"], objetos={str(l): l.stat().st_mtime_ns for l in libs if l.parent.name == "objetos"}, ambiente=amb, **sin_sucesos(inf.get("trabajos"))); [MM.no_sabe(q, n, eid, gid) for q, n in dict.fromkeys(no_sabe)]; inf["nuevos"] += apunta_gente(quienes, eid, gid)
    for o in inf["objetos"]:
        if o["estado"] != "pendiente": continue
        d = next((x for x in J["objetos"] if x.get("objeto_id") == o["id"]), {}); x = MM.falta(d.get("asset") or o["id"], eid, V.limpio(d.get("categoria") or ""), d.get("tamano"), gid)
        if x["toca"]: avisos.append(f"«{x['objeto']}» ya lo han pedido {x['veces']} escenas y no está modelado: toca hacerlo (python herramientas/memoria.py encargo {x['objeto']})")
    return gid


def miniaturas(eid, lib, tope=4):
    """Un retrato de cada personaje nuevo de esta escena que aún no lo tenga: es lo que se ve al preguntar «¿guardar como personaje principal?»."""
    import maestro
    for x in [x for x in RP.PR.nuevos() if eid in x["escenas"] and not RP.PR.foto(x["id"])][:tope]:
        if (b := V.sitio(lib, x["cuerpo"]) / f"{V.huella(x['cuerpo'])}.blend").exists(): maestro.retrata(b, x["capa"], RP.PR.carpeta() / "nuevos" / f"{x['id']}.jpg")


# ---- cosas en la escena
class Sitios:
    """Qué suelo está ocupado (círculos), para no poner una cosa encima de otra."""
    def __init__(s): s.c = []
    def libre(s, x, y, r): return all(np.hypot(x - a, y - b) >= r + q for a, b, q in s.c)
    def busca(s, x, y, r, lejos=9.0):
        for d in np.arange(0, lejos, 0.35):
            for a in np.linspace(0, 2 * np.pi, max(1, int(d * 7)), endpoint=False):
                if s.libre(x + d * np.sin(a), y + d * np.cos(a), r): return float(x + d * np.sin(a)), float(y + d * np.cos(a))
        return float(x), float(y)


def enlazada(ruta, nombre):
    with bpy.data.libraries.load(str(ruta), link=True, relative=True) as (hay, trae):
        if nombre not in hay.collections: raise SystemExit(f"{ruta} no tiene una colección «{nombre}»")
        trae.collections = [nombre]
    return trae.collections[0]


def pon(nombre, col, cole, sitio, giro=0.0, escala=1.0):
    e = objeto(nombre, None, col); e.instance_type = "COLLECTION"; e.instance_collection = cole; e.location = sitio; e.rotation_euler.z = np.radians(giro); e.scale = (escala,) * 3; e.empty_display_size = 0.3; return e


def apunta_pendientes(sal, pend):
    """Lo que ha salido como un bulto, a `pendientes.log`: (cómo se llama su Empty, su colección, su categoría)…"""
    if not pend: (sal / "pendientes.log").unlink(missing_ok=True); return
    with (sal / "pendientes.log").open("w", encoding="utf-8", newline="\n") as f:
        for oid, tag, cat in pend: l = f"pendiente de modelado: {oid} (categoría: {cat or 'sin decir'}) · en la escena, el Empty «{oid}» con la colección «{tag}»"; f.write(l + "\n"); print("  " + l)


def bulto_pendiente(tag, tam, palabras):
    """El sitio de algo que aún no está modelado: su tamaño aproximado, a rayas, y su nombre encima."""
    from formas import caja, cilindro
    c = bpy.data.collections.get(tag)
    if c: return c
    c = bpy.data.collections.new(tag); m = material("Pendiente de modelado", "#e8b21c", 0.6); t = m.node_tree; n = nodos(t); w = n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL", _ent={"Vector": n("ShaderNodeTexCoord").outputs["Object"], "Scale": 1.6}); r = n("ShaderNodeValToRGB", _ent={"Fac": w.outputs[1]}); r.color_ramp.interpolation = "CONSTANT"; r.color_ramp.elements[0].color = (0.75, 0.40, 0.01, 1); r.color_ramp.elements[1].position = 0.5; r.color_ramp.elements[1].color = (0.03, 0.03, 0.03, 1); t.links.new(r.outputs[0], t.nodes["Principled BSDF"].inputs["Base Color"]); x, y, z = tam
    if any(p in palabras for p in ("tubo", "tuberia", "cano", "cilindro", "tanque", "columna")): d = min(x, z); cilindro(tag + "_malla", c, d / 2, y, (0, 0, d / 2), m, (90, 0, 0), 40)
    else: caja(tag + "_malla", c, tam, (0, 0, z / 2), m, canto=0.02)
    f = bpy.data.curves.new(tag + "_texto", "FONT"); f.body = tag.replace("PENDIENTE_", "PENDIENTE\n").replace("_", " "); f.align_x = "CENTER"; f.size = min(0.22, max(x, y) / 8); f.extrude = 0.004; o = objeto(tag + "_texto", f, c); o.location = (0, 0, z + 0.38); o.rotation_euler = (np.radians(90), 0, 0); f.materials.append(material("Letra pendiente", "#fff3c4", 0.5, luz=0.8)); caja(tag + "_cartel", c, (f.size * 0.62 * max(len(l) for l in f.body.split("\n")) + 0.12, 0.02, f.size * 2.7), (0, 0.02, z + 0.38 - f.size * 0.35), material("Cartel", "#2a2620", 0.8)); q = objeto(tag + "_texto_detras", f, c); q.location = (0, 0.04, z + 0.38); q.rotation_euler = (np.radians(90), 0, np.pi); return c


TAMANOS = {"vehiculos": (1.9, 4.4, 1.7), "construccion": (1.4, 2.6, 1.4), "herramienta": (0.15, 0.15, 1.0), "naturaleza": (1.6, 1.6, 2.2), "urbano": (0.8, 0.8, 2.2), "interior": (1.0, 0.6, 0.9), "industria": (1.2, 1.2, 1.4)}


def resuelve_objetos(J, ind, S, col, avisos, inf, sal, estado0):
    """Cada objeto del JSON, puesto: el de la librería o su bulto pendiente. Devuelve {objeto_id: (empty, dato, nombre)}."""
    hechos, pend = {}, []
    for i, o in enumerate(J["objetos"]):
        oid = str(o.get("objeto_id") or f"objeto_{i + 1}"); n = LB.busca(o.get("asset") or oid, ind); tag = None; asig = o.get("asignado_a_personaje")
        if n and not o.get("existe_en_libreria", True): avisos.append(f"{oid}: el JSON lo da por no hecho, pero la librería ya tiene «{n}»; uso ese")
        if n: c = enlazada(ind[n]["blend"], n); q = np.array(ind[n].get("caja") or [[-0.5] * 3, [0.5] * 3])
        else:
            if o.get("accion_si_no_existe", "placeholder") in ("omitir", "ignorar", "skip"): avisos.append(f"{oid}: no existe y el JSON pide omitirlo"); inf["objetos"].append({"id": oid, "estado": "omitido"}); continue
            tag = o.get("placeholder_tag") or f"PENDIENTE_{V.limpio(oid)}"; cat = V.limpio(o.get("categoria", "")); tam = o.get("tamano") or TAMANOS.get(cat, (1, 1, 1)); c = bulto_pendiente(tag, tam, V.limpio(oid).split("_")); q = np.array([[-tam[0] / 2, -tam[1] / 2, 0], [tam[0] / 2, tam[1] / 2, tam[2]]]); pend.append((oid, tag, o.get("categoria", "")))
        gi = float(o.get("rotacion_z", o.get("rotacion_y", 0)) or 0); es = float(o.get("escala", 1)); r = float(np.hypot(*np.abs(q[:, :2]).max(axis=0)) * 0.72 * es); p = o.get("posicion")
        if asig: x, y, z = 0, 0, 0
        elif isinstance(p, list) and len(p) >= 2: x, y, z = (float(v) for v in (*p, 0)[:3])
        else: x, y = S.sitios.busca(-4.2 if i % 2 else 4.2, 0.6, r); z = 0
        e = pon(oid, col, c, (x, y, z + (0 if asig else S.alto(x, y))), gi, es); e["objeto_id"] = oid; e["categoria"] = str(o.get("categoria", ""))
        if tag: e["pendiente"] = tag
        if not asig: centro = Matrix.Rotation(np.radians(gi), 2) @ Vector(q[:, :2].mean(axis=0) * es); S.sitios.c.append((x + centro.x, y + centro.y, float(np.hypot(*np.ptp(q[:, :2], axis=0)) * 0.42 * es)))
        for k, v in {**estado0, **(o.get("estado") or {})}.items(): e["estado_" + k] = float(v)
        hechos[oid] = (e, o, n); inf["objetos"].append({"id": oid, "estado": "pendiente" if tag else "librería", "de": tag or n, "sitio": [round(v, 2) for v in e.location]})
    apunta_pendientes(sal, pend); return hechos


def reparto(per, col, total, tapados=None):
    """Los personajes, enlazados y con library override: se posan y animan aquí sin copiar su malla. Con una lista en `tapados`, su piel, su ropa y
    su pelo se quedan ocultos y apuntados en ella: montar la escena no necesita deformarlos, y así va más rápido y con la mitad de memoria."""
    esc, vl = bpy.context.scene, bpy.context.view_layer
    for P in per:
        antes = set(bpy.data.objects); c = enlazada(P.blend, PERSONAJE); e = objeto(P.id, None, col); e.instance_type = "COLLECTION"; e.instance_collection = c; vl.update(); c.override_hierarchy_create(esc, vl, reference=e, do_fully_editable=True); e.instance_type = "NONE"; e.instance_collection = None; vl.update(); nuevos = [o for o in bpy.data.objects if o not in antes and o.library is None]
        P.rig = next(o for o in nuevos if o.type == "ARMATURE" and "alto" in o); P.cosas = {o.name.split(".")[0]: o for o in nuevos if o.type == "EMPTY"}; P.lib = P.rig.override_library.reference.library; P.rig.location = P.sitio; P.rig.rotation_euler.z = np.radians(P.giro); CP.aplica(P.rig, nuevos, P.capa, P.cosas["Cara_mandos"]); P.alto = P.rig["alto"] * P.rig.scale[0]
        for o in nuevos if tapados is not None else ():
            if o.type in ("MESH", "CURVES", "CURVE") and not o.hide_viewport: o.hide_viewport = True; tapados.append(o.name)
        for k, v in P.estado.items():
            if isinstance(v, list): G.anima(P.rig, f'["estado_{k}"]', (1, v[0]), (total, v[-1]))      # de… a…: se va ensuciando durante el plano
            else: P.rig["estado_" + k] = float(v)


def pista(o, lib, nombre, total):
    """Una acción de su .blend, en una pista NLA nueva de esta escena, repetida hasta el final."""
    a = next((a for a in bpy.data.actions if a.name == nombre and a.library == lib), None)
    if not a: raise SystemExit(f"falta la acción {nombre} en {lib.filepath}")
    if not o.animation_data: o.animation_data_create()
    t = o.animation_data.nla_tracks.new(); t.name = "escena · " + nombre; s = t.strips.new(nombre, 1, a); s.action_slot = a.slots[0]; s.extrapolation = "HOLD"; largo = max(1.0, s.action_frame_end - s.action_frame_start); s.repeat = max(1.0, total / largo + 1) if largo > 1 else 1.0


def cabe(sitio, d, largo, S):
    """Cuánto hay libre desde `sitio` hacia `d` antes de topar con una pared, en metros (hasta `largo`), dejando sitio para el cuerpo."""
    hay, donde, *_ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((sitio[0], sitio[1], S.alto(*sitio[:2]) + 1.0)), Vector((*d, 0)).normalized(), distance=largo + 0.8); return min(largo, max(0.0, np.hypot(donde.x - sitio[0], donde.y - sitio[1]) - 0.8)) if hay else largo


def planea(P, hechos, col, S, total, avisos, inf):
    """La acción, con su herramienta, o por dónde va y cuándo (`P.plan`). Antes que `actua`: quien mira a otro tiene que saber dónde va a estar."""
    rig = P.rig; suyas = {k: v for k, v in hechos.items() if v[1].get("asignado_a_personaje") == P.id}; P.fija = []; P.plan = None; P.gestos = [(n, t, d or max(1.0, min(2.4, total / FPS - t)), *q) for n, t, d, *q in P.gestos]
    if P.accion in AC.HERRAMIENTA:
        d = json.loads(rig.override_library.reference["accion_" + P.accion]); her = next(((k, v) for k, v in suyas.items() if v[2] == d["objeto"]), None) or next(((k, v) for k, v in suyas.items() if V.limpio(v[1].get("constraint", "")).startswith("mano")), None); pista(rig, P.lib, "accion_" + P.accion, total); g = P.cosas["Guia_herramienta"]; pista(g, P.lib, "guia_" + P.accion, total)
        for n, v in (("alcance", 1), ("alcance_izq", 1), ("agarre", 1), ("agarre_izq", 1), ("herramienta", 1), ("radio_objeto", d["radio"]), ("radio_objeto_izq", d["radio"])): rig[n] = float(v)
        if not her: e = pon(f"{d['objeto']}_{P.id}", col, enlazada(S.ind[d["objeto"]]["blend"], d["objeto"]), (0, 0, 0)); avisos.append(f"{P.id}: «{P.accion}» pide una herramienta y el JSON no le da ninguna; le pongo «{d['objeto']}»")
        else: e = her[1][0]; suyas.pop(her[0])
        P.fija.append([e.name, rig.name, "R", None, g.name]); P.carga = d.get("carga")
    elif P.accion != "esperar" or P.ordenes or P.gestos or P.miradas or P.trabajo or (P.dichos or P.animo) and not P.postura:                  # se mueve: el plan sale de lo que pide, con el suelo que hay
        c = MV.Cuerpo.de(rig); giro = P.giro
        if P.ordenes: Q = MV.plan(P.ordenes, c, P.sitio[:2], giro, segundos=total / FPS, semilla=MV.semilla_de(P.id))
        else:                                                  # una sola cosa, con un modo de hacerla; o varios seguidos: [[0, "caminar confiado"], [3, "correr asustado"]]
            T = total / FPS; de = "espera" if P.accion == "esperar" else P.accion; tr = [(t, v or de, a) for t, v, a in P.animo] if isinstance(P.animo, list) else [(0, de, P.animo)]; hasta = [q[0] for q in tr[1:]] + [T]; anda = lambda v: v in MV.VELOCIDAD; ha = giro + MV.RUMBO.get(tr[0][1], 0)
            ords = [(v, {"animo": a, **({"seg": z - t} if anda(v) or len(tr) > 1 else {})}) for (t, v, a), z in zip(tr, hasta) if z > t]; d = np.array(MV._hacia(ha)); L = sum(MV.vel_de(v, o["animo"], c.k) * o["seg"] for v, o in ords if anda(v)); sigue = anda(ords[-1][0]); atras = L / 2
            if L:                                              # pasa por su sitio a mitad del plano, salvo que ahí detrás (o delante) haya una pared
                ha_, ad = cabe(P.sitio, -d, L, S), cabe(P.sitio, d, L, S); atras = max(min(atras, ha_), min(ha_, L - ad))
                if ha_ + ad < L - 0.05: ords = [(v, {**o, "seg": o["seg"] * (ha_ + ad) / L} if anda(v) else o) for v, o in ords]; sigue = False; avisos.append(f"{P.id}: hacia donde va solo hay {ha_ + ad:.1f} m libres y su recorrido son {L:.1f}; se para al llegar")
            Q = MV.plan(ords, c, np.array(P.sitio[:2]) - d * atras, giro, anda(ords[0][0]), sigue, T, MV.semilla_de(P.id))
        for l in "LR": rig.pose.bones["thigh_parent." + l]["IK_Stretch"] = 0.0
        P.plan = (Q, c)
    elif P.postura: pista(rig, P.lib, "postura_" + P.postura, total)
    P.suyas = suyas


def a_la_mano(P, lado, info=None, delante=0.34, baja=0.42, grosor=0.018):
    """El sitio de la mano que lleva algo, respecto a su hombro (metros, para alguien de 1,70): ahí va el Empty «Agarre_objeto», y la mano detrás, por IK. Si anda, va con el cuerpo, sin mecerse con el brazo."""
    rig = P.rig; z = "" if lado == "R" else "_izq"; a = P.cosas["Agarre_objeto" + z]; s = rig["alto"] / 1.7; B = rig.data.bones["ORG-upper_arm." + lado].head_local; p = Vector((B.x * 1.25, B.y - delante * s, B.z - baja * s)); a.location = rig.matrix_world @ p; a.rotation_euler.z = np.radians(P.giro)
    if info:
        g = info["h"]; A = bpy.data.actions.new(f"obra · {P.id} · {a.name}"); ra, bo = MV.canal(A, a); ad = a.animation_data or a.animation_data_create(); ad.action = A; ad.action_slot = ra; W = info["raiz"] + np.einsum("nij,j->ni", MV._rot("z", g), np.array(p) * rig.scale[0]); [MV.curva(bo, "location", x, W[:, x]) for x in range(3)]; MV.curva(bo, "rotation_euler", 2, np.radians(g)); a.location = W[0]; a.rotation_euler.z = np.radians(g[0])
    for m, v in (("alcance", 1), ("agarre", 1), ("radio_objeto", grosor)): rig[m + z] = float(v)
    return a


def actua(P, per, S, total, avisos):
    """Lo que hace, claves en su esqueleto y en su cara; y lo que lleva en la mano o en la cabeza. Lo que va por Child Of se fija al reabrir (`fija_todo`)."""
    rig, suyas, mira = P.rig, P.suyas, []
    for t, a, *x in P.miradas or ():                           # a otra persona, a donde esté en ese momento
        o = next((o for o in per if isinstance(a, str) and V.limpio(o.id) == V.limpio(a)), None); isinstance(a, str) and not o and avisos.append(f"{P.id}: mira a «{a}», que no está en la escena")
        if o: q = o.plan[0]["p"][min(o.plan[0]["n0"] + int(t * FPS), len(o.plan[0]["p"]) - 1)] if o.plan else o.sitio[:2]; a = (float(q[0]), float(q[1]), S.alto(*q) + 0.93 * o.alto)
        if a is None or not isinstance(a, str): mira.append((t, a, *x))
    manos = {HUESO.get(V.limpio(o.get("constraint") or "mano_derecha"), HUESO["mano_derecha"])[0] for _, o, _ in suyas.values()} - {None}
    if P.trabajo:                                              # lo que hace con las manos sale de su frase (trabajos.py) y se calcula entero antes de moverlo (faena.py)
        q = {"indicacion": P.trabajo} if isinstance(P.trabajo, str) else dict(P.trabajo); q["animo"] = q.get("animo") or TR.frase(str(q.get("indicacion") or ""), []).get("animo") or (P.animo if isinstance(P.animo, str) else None); P.faena, av, pend = FA.de_indicacion(q, None, rig, P.sitio, P.giro, total / FPS, None, MV.semilla_de(P.id), [c for c in S.cortes if c > 0] if S.cortes else None, S.aprobado); avisos += [f"{P.id}: {x}" for x in av]; S.no_sabe += pend
        if P.faena and not P.caras: P.caras = FA.caras(P.faena)
        if P.faena and not S.cortes: S.cortes = [f0 / FPS for f0, *_ in P.faena.partes]      # los demás, a los mismos cortes
    Q, c = P.plan or (None, None); info = AT.interpreta(P.id, rig, P.cosas["Cara_mandos"], total, Q, c, lambda t, x, y: S.alto(x, y), mira, P.gestos, P.caras, P.dichos, lleva=manos, idioma=P.idioma, cortes=S.cortes, faena=P.faena); P.info = info
    if info: avisos += [f"{P.id}: {x}" for x in info["avisos"]]
    for k, (e, o, n) in suyas.items():                       # lo demás: a la mano que diga, a la cabeza o a la espalda
        q = V.limpio(o.get("constraint") or "mano_derecha"); lado, hueso = HUESO.get(q, HUESO["mano_derecha"]); q in HUESO or avisos.append(f"{k}: no conozco el sitio «{q}»; va a la mano derecha")
        if lado:
            a = a_la_mano(P, lado, info); ag = (S.ind.get(n, {}).get("agarre") or {}).get("abajo", [0, 0, 0.05])
            e.matrix_world = Matrix.LocRotScale(a.location - Vector((0, 0, ag[2])), a.rotation_euler, e.scale); P.fija.append([e.name, rig.name, lado, None, None])
        elif hueso.endswith("006"): k = rig["escala"]; e.scale = (k * 0.98 * rig.scale[0],) * 3; e.location = rig.matrix_world @ Vector((0, rig.data.bones["DEF-spine.006"].head_local.y - 0.010 * k, rig["alto"] - 0.098 * k)); e.rotation_euler = (np.radians(-6), 0, np.radians(P.giro)); P.fija.append([e.name, rig.name, None, hueso, None])
        else: e.location = rig.matrix_world @ (rig.data.bones[hueso].head_local + Vector((0, 0.16, -0.2))); P.fija.append([e.name, rig.name, None, hueso, None])


def tierra_en_la_pala(P, col, total, az, S):
    """El terrón: sale con la hoja, viaja en ella, y cae de lado hasta el montón. Sus claves salen de la guía, fotograma a fotograma."""
    esc = bpy.context.scene; g = P.cosas["Guia_herramienta"]; s = P.rig["alto"] / 1.7; m = material("Tierra suelta", "#5d432e", 0.95, relieve=0.6, escala=14); D = AC.HERRAMIENTA[P.accion]; T = D["dura"] * FPS; a, b = (x * FPS for x in P.carga); G0 = P.rig.matrix_world.copy(); pa = [P.rig]; te = [bulto(f"Terron_{P.id}_{i}", col, r, (0, 0, 0), m, az, 0.16, (1, 1.2, 0.7), 3) for i, r in enumerate((0.075, 0.045, 0.04, 0.03, 0.03))]; off = [Vector(v) for v in ((0, -0.045, 0.15), (0.05, -0.04, 0.10), (-0.05, -0.04, 0.12), (0.03, -0.07, 0.20), (-0.03, -0.07, 0.08))]; sale = {}; fin = None
    for f in range(1, total + 1):
        t = (f - 1) % T; ci = int((f - 1) // T); esc.frame_set(f); M = g.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world
        for i, o in enumerate(te):
            q = M @ off[i]; e = 0.0
            if a <= t < b: e = min(1.0, (t - a) / 5 + 0.05); sale[i] = (q, q - sale.get((i, "antes"), q), t); p = q
            elif t >= b and i in sale:
                p0, v, t0 = sale[i]; u = (t - t0) / FPS; v = v * FPS * 0.8 + Vector((0, 0, 0.35)); p = p0 + v * u + Vector((0, 0, -4.9 * u * u)); e = 1.0
                if p.z < 0.10: e = 0.0; p.z = 0.10; fin = fin or p.copy()
            else: p = q
            sale[(i, "antes")] = q; o.location = p; o.scale = (max(e, 1e-3),) * 3; o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
    hoyo = G0 @ (Vector(D["claves"][2][5]) * s); c = bulto(f"Tierra_removida_{P.id}", col, 0.34, (hoyo.x, hoyo.y - 0.05, -0.035), m, az, 0.12, (1.1, 0.9, 0.36), 5)      # donde entra la hoja
    fin = fin or (G0 @ Vector((-1.2, -0.6, 0))); mo = bulto(f"Monton_{P.id}", col, 0.42, (fin.x, fin.y, -0.04), m, az, 0.10, (1.1, 1.0, 0.55), 5); mo.scale = (0.75,) * 3; mo.keyframe_insert("scale", frame=1); mo.scale = (1.15,) * 3; mo.keyframe_insert("scale", frame=total); return c, mo


def multitud(J, lib, extras_, col, S, avisos, inf, estado0):
    """Los extras: un punto por persona, con lo que dicta su semilla (cuerpo, postura, altura, giro, tono), y Geometry Nodes los pone."""
    M = J["multitud"]; n = int(np.clip(M.get("cantidad", 30), 1, 400)); a, b = (list(M.get("rango_seeds") or [1000, 2000]) + [2000])[:2]; az = np.random.default_rng(int(a)); sem = az.choice(np.arange(a, max(b, a + n)), n, replace=False); va = coleccion("Extras_variantes", col); k = 0
    for ruta in extras_:
        for i in range(len(EX.POSTURAS)): c = enlazada(ruta, f"x{ruta.stem}_{i}"); h = bpy.data.collections.new(f"v{k:03d}"); h.children.link(c); va.children.link(h); k += 1
    P, A = [], {q: [] for q in ("variante", "giro_z", "altura", "semilla", "estado_barro", "estado_mojado", "estado_polvo")}; zona = M.get("zona") or [-7, 7, 1.6, 7.5] if not S.techo or S.techo < 0 else M.get("zona") or [-8, 8, -7.5, 1.8]; sitios = Sitios(); sitios.c = list(S.sitios.c); perd = 0
    for s in sem:
        e = V.extra(int(s), len(EX.POSTURAS))
        for _ in range(60):
            x, y = az.uniform(zona[0], zona[1]), az.uniform(zona[2], zona[3])
            if sitios.libre(x, y, 0.34): break
        else: perd += 1; continue
        sitios.c.append((x, y, 0.34)); P.append((x, y, S.alto(x, y))); A["variante"].append(e["cuerpo"] * len(EX.POSTURAS) + e["postura"]); A["giro_z"].append(np.radians(60) * e["giro"] + np.arctan2(x, y + 9) * -0.6); A["altura"].append(e["altura"]); A["semilla"].append(e["tono"])
        for q in ("barro", "mojado", "polvo"): v = estado0.get(q, 0); A["estado_" + q].append(min(1, v * e["estado"]))
    if perd: avisos.append(f"multitud: {perd} de {n} no caben en la zona sin pisarse")
    o = malla("Multitud", P, [], col); [o.data.attributes.new(q, "FLOAT", "POINT").data.foreach_set("value", np.array(v, np.float32)) for q, v in A.items()]; g = bpy.data.node_groups.new("Extras", "GeometryNodeTree"); g.is_modifier = True; g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); q = nodos(g); at = lambda x: q("GeometryNodeInputNamedAttribute", data_type="FLOAT", _ent={"Name": x}).outputs[0]
    i = q("GeometryNodeInstanceOnPoints", _ent={"Points": q("GeometryNodeMeshToPoints", _ent={"Mesh": q("NodeGroupInput").outputs[0]}).outputs[0], "Instance": q("GeometryNodeCollectionInfo", _ent={"Collection": va, "Separate Children": True, "Reset Children": True}).outputs[0], "Pick Instance": True, "Instance Index": q("FunctionNodeFloatToInt", _ent={0: at("variante")}).outputs[0], "Rotation": q("ShaderNodeCombineXYZ", _ent={"Z": at("giro_z")}).outputs[0], "Scale": at("altura")}); x = q("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="INSTANCE", _ent={"Geometry": i.outputs[0], "Name": "en_multitud", "Value": 1.0}).outputs[0]
    g.links.new(x, q("NodeGroupOutput").inputs[0]); from comun import coloca; coloca(g); o.modifiers.new("Extras", "NODES").node_group = g; bpy.context.view_layer.update(); oculta(va); inf["multitud"] = {"personas": len(P), "cuerpos_distintos": len(set(A["variante"])), "seeds": [int(s) for s in sem[:len(P)]]}; return o


def oculta(col):
    def baja(l):
        for h in l.children:
            if h.collection == col: h.exclude = True
            else: baja(h)
    baja(bpy.context.view_layer.layer_collection)


def fija_todo(fijas):
    """Con la escena reabierta (así la animación ya llega a los drivers del personaje enlazado), cada cosa en su mano por Child Of."""
    esc = bpy.context.scene; esc.frame_set(2); esc.frame_set(1); O = bpy.data.objects
    for ob, rig, lado, hueso, gu in fijas:
        e, r = O[ob], O[rig]; dg = bpy.context.evaluated_depsgraph_get()
        if gu: e.matrix_world = O[gu].evaluated_get(dg).matrix_world.copy(); bpy.context.view_layer.update()
        if lado: G.fija(e, r, lado); continue
        q = r.evaluated_get(dg); rep = r.data.bones[hueso].matrix_local; c = e.constraints.new("CHILD_OF"); c.name = "Puesto en " + hueso; c.target = r; c.subtarget = hueso; c.inverse_matrix = (r.matrix_world @ rep).inverted()      # colocado sobre la cabeza en reposo


def salida(esc, J, cam_s, avisos, previa):
    O = J["salida"]; r = esc.render; m = V.limpio(O.get("motor_render") or "cycles")
    try: w, h = (int(x) for x in str(O.get("resolucion") or "1920x1080").lower().split("x"))
    except ValueError: avisos.append(f"resolución «{O.get('resolucion')}»: no la entiendo; queda 1920x1080"); w, h = 1920, 1080
    r.resolution_x, r.resolution_y, r.fps, r.resolution_percentage = w, h, FPS, 100; r.engine = "BLENDER_EEVEE_NEXT" if m.startswith("eevee") else "CYCLES"; esc.cycles.samples = 128; esc.cycles.use_adaptive_sampling = True; esc.cycles.adaptive_threshold = 0.02; esc.cycles.use_denoising = True; esc.cycles.denoising_use_gpu = True; esc.cycles.max_bounces = 8; esc.cycles.transparent_max_bounces = 24; esc.cycles.volume_bounces = 0; esc.cycles.volume_step_rate = 4; esc.cycles.debug_use_hair_bvh = False; r.use_motion_blur = True; r.motion_blur_shutter = 0.35; r.use_persistent_data = True; esc.view_settings.look = "AgX - Medium High Contrast"; esc.view_settings.exposure = 0.35
    d, d2 = O.get("duracion_segundos"), cam_s
    if d and d2 and d != d2: avisos.append(f"la cámara dura {d2} s y la salida {d} s; manda la salida")
    return w, h, int(round(float(d or d2 or 8) * FPS))


def monta(ruta, sal, lib, piezas, quienes_=None, mira=True, mide=True):
    t0 = time.monotonic(); avisos, inf = [], {"objetos": [], "personajes": [], "nuevos": [], "acciones": {}}; crudo = json.loads(Path(ruta).read_text(encoding="utf-8")); J = lee(ruta, avisos); mira = J.pop("memoria", None) is not False and mira; M = MM.DeEscena(J["escena_id"], lib); inf["escena_id"] = J["escena_id"]; ind = LB.indice(lib)
    if not ind: print("LIBRERÍA vacía: hago los objetos"); subprocess.run([bpy.app.binary_path, "-b", "--python-exit-code", "3", "--python", str(AQUI / "libreria.py"), "--", str(lib)], check=True, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL); ind = LB.indice(lib)
    sucio = validado(J, avisos, inf) if mira or isinstance(J.get("plantilla"), str) else {}; con, hora, fuerza = CL.lee(J["escenario"].get("clima") or {}, avisos); llueve = fuerza if con in ("lluvia", "tormenta") else 0.0; su = J["superficie"]; barro, charcos = (float(np.clip(su.get(k, 0) or 0, 0, 1)) for k in ("barro_en_piso", "charcos")); estado0 = {"barro": 0.75 * barro, "mojado": 0.85 * llueve, "polvo": 0.0 if llueve else 0.25 * (barro == 0 and V.limpio(su.get("tipo", "")).startswith("tierra")), **sucio}
    # 1. los personajes (y los extras), que es lo que más tarda la primera vez
    per, pedidos, gente = [], [], []; Rep = RP.Reparto(base, quienes_ or sal.parent / "reparto.json", J["escena_id"], M if mira else None, J["acto"].get("principales"))
    for i, p in enumerate(J["personajes"]):
        pid = str(p.get("personaje_id") or f"personaje_{i + 1}"); q = Rep.quien(p, avisos, pid); gente.append((p, q)); ac = V.limpio(p.get("animacion") or p.get("pose") or "esperar"); de_frase = MV.entiende(q["frase"]) if q["frase"] else (None, None); ac = de_frase[0] or ac if ac == "esperar" else ac; ac = AC.SINONIMOS.get(ac, ac); po = V.limpio(p.get("pose") or ""); po = po if po in POSTURAS else None
        if ac in POSTURAS: po, ac = ac, "esperar"
        animo = None; ges = [(g[0], *(list(g[1:]) + [0.4, None][len(g) - 1:])) if not isinstance(g, str) else (g, 0.4, None) for g in p.get("gestos") or []]; orden = p.get("ordenes") or []; MV.lee(orden)
        if ac in MV.GESTO_DE: ges.append((MV.GESTO_DE[ac], 0.4, None)); ac = "esperar"
        elif ac not in AC.HERRAMIENTA and ac != "esperar" and MV.entiende(ac)[0]: ac, animo = MV.entiende(ac); ac = "esperar" if ac == "espera" else ac
        v, m = RP.actuacion(p.get("actuacion") or p.get("animo"), avisos, pid); ac = v if v and ac == "esperar" and v != "espera" else ac; animo = m or animo or de_frase[1]; orden = [(v, {"animo": animo, **(o or {})}) for v, o in MV.lee(orden)] if animo and not isinstance(animo, list) else orden
        if ac not in AC.HERRAMIENTA and ac != "esperar" and ac not in MV.VELOCIDAD and ac not in MV.QUIETO: q = AC.SINONIMOS.get(V.limpio(p.get("pose") or ""), "esperar"); avisos.append(f"{pid}: no hay animación «{ac}»; queda en «{q}»"); ac = q
        est = {**estado0, **{k: v for k, v in (p.get("estado") or (p["ropa"].get("estado") if isinstance(p.get("ropa"), dict) else None) or {}).items() if k in ("barro", "mojado", "polvo")}}
        if llueve and not isinstance(est["mojado"], list) and est["mojado"] < 0.15: avisos.append(f"{pid}: llueve y el JSON lo pide seco; se respeta")
        ex, di = p.get("expresion") or [], p.get("dice") or []; ex = [(0, ex)] if isinstance(ex, str) else list(ex)
        for x in list(ex):
            try: AT.expresion(x[1])
            except ValueError as e: avisos.append(f"{pid}: {e}"); ex.remove(x)      # una expresión rara no tira la escena
        di = [(0.5, di)] if isinstance(di, str) else [(0, di)] if di and isinstance(di[0], dict) else di      # un texto, las palabras de la voz (palabras.json) o varias cosas, cada una con su segundo
        P = SimpleNamespace(id=pid, capa=q["capa"], animo=animo, ordenes=orden, gestos=ges, caras=ex, dichos=di if p.get("habla", True) is not False else [], miradas=miradas(p), hacia=p.get("hacia"), libre=not {"rotacion_z", "rotacion_y", "hacia"} & p.keys(), idioma=str(p.get("idioma") or J.get("idioma") or ""), accion=ac, postura=po, trabajo=p.get("trabajo") if ac == "esperar" else None, faena=None, info=None, giro=float(p.get("rotacion_z", p.get("rotacion_y", 0)) or 0), pos=p.get("posicion"), estado=est, carga=None); per.append(P); pedidos.append((q["cuerpo"], q["capa"], [ac] if ac in AC.HERRAMIENTA else [], False)); inf["personajes"].append({"id": pid, "tipo": q["tipo"], "base": q["base"], "cuerpo": V.huella(q["cuerpo"]), "seed": q["seed"], "recurrente": q["recurrente"], "lleva": V.piezas(q["capa"]), "capa": q["capa"], "accion": ac, "actuacion": animo, "estado": est, **({"principal": q["principal"]} if q["tipo"] == "fijo" else {"de_memoria": True} if q["memoria"] else {})}); inf["acciones"][pid] = pedidos[-1][2]
    clave = MM.huella(J, [[q["cuerpo"], q["capa"]] for _, q in gente], [LB.busca(o.get("asset") or o.get("objeto_id") or "", ind) for o in J["objetos"]], M.otra_vez(), CODIGO)
    if mira and (r := MM.escena_igual(clave)) and (F := recupera(r, sal, J["escena_id"], t0)): Rep.guarda(); return F
    mul = bool(J["multitud"].get("activa")); print(f"PERSONAJES {len(per)}" + (f" y {V.ARQUETIPOS} cuerpos de extras" if mul else "")); Rep.guarda(); arq = [(*V.personaje(V.arquetipo(n), base(V.arquetipo(n)["libreria_base"], avisos, "extra")[0], avisos), [], True) for n in range(V.ARQUETIPOS)] if mul else []; hizo = {}; hechos = fabrica(pedidos + arq, lib, piezas, hizo); inf["segundos_personajes"] = round(time.monotonic() - t0, 1)
    for P, b in zip(per, hechos): P.blend = b
    # 2. la escena, guardada antes de enlazar: así las rutas quedan relativas
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; esc = bpy.context.scene; F = sal / f"{J['escena_id']}.blend"; bpy.ops.wm.save_as_mainfile(filepath=str(F)); w, h, total = salida(esc, J, J["camara"].get("duracion_segundos"), avisos, False); esc.frame_start, esc.frame_end = 1, total; az = np.random.default_rng(int.from_bytes(J["escena_id"].encode()[-6:], "little") + 7919 * M.otra_vez()); C = {n: coleccion(n) for n in ("Escenario", "Objetos", "Reparto", "Clima", "Camaras")}
    S = SimpleNamespace(az=az, no_sabe=[], aprobado=aprobados() if mira else None, ocupa=[], alto=lambda x, y: 0.0, techo=None, suelo_propio=False, ind=ind, sitios=Sitios(), llano=[], cortes=[float(q["de"]) for q in J["camara"].get("planos") or [] if isinstance(q, dict) and isinstance(q.get("de"), (int, float))]); van, su0, faltan = MO.elige(J["escenario"].get("tipo", "obra"), J["escenario"].get("modulos"), avisos); inf["modulos"] = van
    for q in faltan: J["objetos"].append({"objeto_id": q, "categoria": "escenario"}); avisos.append(f"módulo «{q}»: no existe; lo busco como objeto o lo dejo pendiente")
    # primero, lo que el JSON coloca con números; luego los personajes, y el decorado se aparta de todos
    obj = resuelve_objetos({"objetos": [o for o in J["objetos"] if o.get("posicion") or o.get("asignado_a_personaje")]}, ind, S, C["Objetos"], avisos, inf, sal, estado0)
    turnos = [(float(t), str(k)) for t, k in J["acto"].get("turnos") or []]; charla = len(per) > 1 and sum(P.id in {k for _, k in turnos} for P in per) > 0      # hablan entre ellos: juntos, y de cara
    cavan = [(P.id, W) for P in per if P.trabajo and not P.pos and not P.giro and (W := TR.lee(P.trabajo, None, MV.semilla_de(P.id), aprobado=S.aprobado))["verbo"]]; fila = dict(zip([k for k, _ in cavan], FA.en_fila([W for _, W in cavan]))) if len(cavan) > 1 else {}      # a cada uno, su trozo de suelo
    for i, P in enumerate(per): x, y = P.pos[:2] if isinstance(P.pos, list) and len(P.pos) >= 2 else S.sitios.busca(fila.get(P.id, (i - (len(per) - 1) / 2) * (1.0 if charla else 1.7)), 0.0, 1.9 if len(per) == 1 else 0.45 if charla else 0.95); P.sitio = (float(x), float(y), 0.0); S.sitios.c.append((x, y, 0.5 if charla else 1.0)); S.llano.append((x, y, 1.6)); P.accion in MV.VELOCIDAD and S.sitios.c.extend((x + d[0] * q, y + d[1] * q, 0.55) for d in [MV._hacia(P.giro + MV.RUMBO.get(P.accion, 0))] for q in np.arange(*(MV.VELOCIDAD[P.accion] * 0.55 * total / FPS * np.array([-1, 1])), 0.5))      # su camino, libre
    for P in per:                                              # hacia quién tiene el cuerpo: de tres cuartos, para que se le vea la cara
        o = next((o for o in per if P.hacia and o is not P and V.limpio(o.id) == V.limpio(str(P.hacia))), None) or (min((o for o in per if o is not P), key=lambda o: np.hypot(o.sitio[0] - P.sitio[0], o.sitio[1] - P.sitio[1])) if charla and P.libre and P.accion == "esperar" and not P.ordenes else None)
        if o: P.giro = float(np.clip(MV._grados(np.subtract(o.sitio[:2], P.sitio[:2])), -145, 145) * 0.46)
        elif P.hacia: avisos.append(f"{P.id}: «{P.hacia}» no está en la escena; no se gira")
        if P.trabajo:                                          # el suelo que va a levantar y donde lo va a echar, libre
            a = np.radians(P.giro); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); W = TR.lee(P.trabajo, None, MV.semilla_de(P.id), aprobado=S.aprobado); W["verbo"] and S.sitios.c.extend((*(R @ [x, y] + P.sitio[:2]), r) for x, y, r in FA.zona(W))
        if P.miradas is None: P.miradas = AT.se_miran(P.id, turnos, {o.id: o.sitio[:2] for o in per}) if charla else []
    def pon_decorado(n, p, giro=0, escala=1):
        q = np.array(ind[n]["caja"]) if n in ind and ind[n].get("caja") else np.array([[-0.5] * 3, [0.5] * 3]); r = float(np.hypot(*np.ptp(q[:, :2], axis=0)) * 0.40 * escala); x, y = S.sitios.busca(*p, r)
        if n not in ind: return avisos.append(f"decorado «{n}»: falta en la librería")
        S.sitios.c.append((x, y, r)); S.llano.append((x, y, r * 0.8)); e = pon("Decorado_" + n, C["Escenario"], enlazada(ind[n]["blend"], n), (x, y, S.alto(x, y)), giro, escala); [e.__setitem__("estado_" + k, float(v)) for k, v in estado0.items()]
    if per: S.sitios.c.append((per[0].sitio[0], per[0].sitio[1], 2.3))
    S.pon = pon_decorado
    for m in van: MO.MODULOS[m][0](coleccion("Modulo_" + m, C["Escenario"]), S)
    sin = {"objetos": [o for o in J["objetos"] if not (o.get("posicion") or o.get("asignado_a_personaje"))]}; pl = (sal / "pendientes.log").read_text(encoding="utf-8") if (sal / "pendientes.log").exists() else ""; obj |= resuelve_objetos(sin, ind, S, C["Objetos"], avisos, inf, sal, estado0)
    if pl: pl2 = (sal / "pendientes.log").read_text(encoding="utf-8") if (sal / "pendientes.log").exists() else ""; (sal / "pendientes.log").write_text(pl + pl2, encoding="utf-8", newline="\n")
    ts = V.limpio(su.get("tipo") or su0); ts = SUPERFICIE.get(ts, ts)
    if S.suelo_propio:
        if (llueve or charcos) and "interior" not in van: [CL.moja(bpy.data.materials[n], charcos or 0.4 * llueve, max(llueve, 0.5 * charcos)) for n in ("Losa", "Asfalto", "Piedra", "Tierra") if n in bpy.data.materials]
    else:
        if ts not in CL.SUELOS: avisos.append(f"superficie «{su.get('tipo')}»: no la conozco; queda {su0}"); ts = su0
        S.llano += [(x, y, r) for x, y, r in S.sitios.c]; o, S.alto = CL.suelo(C["Escenario"], ts, charcos or 0.5 * llueve, barro, llueve, az, S.llano)
    CL.cielo(esc, C["Clima"], con, hora, fuerza, (J["escenario"].get("clima") or {}).get("hdri"), lib, avisos, inf); quita = [o for o in C["Clima"].objects if o.type == "MESH"]
    if llueve and "interior" not in van: quita.append(CL.lluvia(esc, C["Clima"], fuerza, S.techo, az))
    # 3. el reparto, lo que hace, y las cámaras
    tapados = []; reparto(per, C["Reparto"], total, tapados); fijas = []
    for P in per: P.sitio = (*P.sitio[:2], S.alto(*P.sitio[:2])); P.rig.location = P.sitio; planea(P, obj, C["Objetos"], S, total, avisos, inf)
    for P in per: actua(P, per, S, total, avisos); fijas += P.fija
    for P in (P for P in per if P.faena):                      # la herramienta, el hoyo, el montón y los terrones
        FA.monta(P.faena, P.rig, P.cosas, lambda n: enlazada(ind[n]["blend"], n), coleccion("Trabajo"), P.id, P.info["bolsa"]); inf.setdefault("trabajos", {})[P.id] = FA.dicho(P.faena); P.faena.W["plantilla"] and print(f"MEMORIA trabajo «{P.faena.W['plantilla']}», ya validado"); print("TRABAJA", P.id, json.dumps(P.faena.cuentas, ensure_ascii=False))
    bpy.ops.wm.save_as_mainfile(filepath=str(F)); mias = []
    for P in per:
        if P.carga: mias += tierra_en_la_pala(P, C["Objetos"], total, az, S)
    if mul: quita.append(multitud(J, lib, hechos[len(per):], C["Reparto"], S, avisos, inf, estado0))
    modos = []
    for q in J["camara"].get("secuencia") or ["orbital_360" if V.limpio(J["camara"].get("modo", "")) == "dinamica" else "estatica"]:
        n = V.limpio(q); n = K.SINONIMOS.get(n, n)
        if n in K.MODOS: modos.append(n)
        else: avisos.append(f"cámara «{q}»: no la conozco; va una estática"); modos.append("estatica")
    if per: foco, alto, gi = per[0].rig, per[0].alto, np.radians(per[0].giro)
    else: foco, alto, gi = objeto("Foco", None, C["Camaras"]), 1.7, 0.0
    ocultos = [o for o in C["Reparto"].all_objects if o not in quita and o.type != "ARMATURE"] + [bpy.data.objects[f[0]] for f in fijas] + [o for o in C["Objetos"].objects if o.name.startswith(("Terron", "Tierra_removida", "Monton_"))] + (list(bpy.data.collections["Trabajo"].objects) if "Trabajo" in bpy.data.collections else []); tra = [P for P in per if P.faena]
    if per and (J["camara"].get("planos") or J["acto"] or tra and not J["camara"].get("secuencia") and not J["camara"].get("modo")):       # los de un vídeo, corte a corte (encuadre.py); si nadie los pide, a quien trabaja o a quien habla
        G = {P.id: P for P in per}; pl = J["camara"].get("planos")
        if not pl and tra:
            with EN.despejado(esc, G, quita + ocultos) as libre: pl = FA.planos(tra[0].faena, tra[0].id, w / h, [(P.faena, P.id) for P in tra[1:]], libre)
        if not pl: avisos.append("no pide sus planos: se corta a quien habla"); pl = EN.por_turnos(turnos, G, total)
        inf["planos"], inf["camaras"] = EN.planos(esc, C["Camaras"], pl, G, total, quita + ocultos, {k: x[0] for k, x in obj.items()}); avisos += inf["camaras"]
    else: inf["camaras"] = K.secuencia(esc, C["Camaras"], foco, alto, modos, total, gi, w / h, quita + ocultos)
    if not per:
        for c in bpy.data.cameras: c.dof.focus_subtarget = ""
    quienes = [(P.id, P.rig.name) for P in per]; esc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=str(F)); bpy.ops.wm.open_mainfile(filepath=str(F)); bpy.context.preferences.filepaths.save_version = 0; fija_todo(fijas)
    for n in tapados: bpy.data.objects[n].hide_viewport = False
    esc = bpy.context.scene; esc["voz"] = json.dumps(J.get("voz") or {}); esc["fijas"] = json.dumps(fijas); esc["personajes"] = json.dumps({P_id: n for P_id, n in quienes});      # en la escena: un personaje enlazado no guarda propiedades nuevas
    if mide: MD.apunta_movidos(esc)
    bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_as_mainfile(filepath=str(F), compress=True)
    inf["fotogramas"] = total; inf["segundos"] = round(time.monotonic() - t0, 1); inf["clase"] = f"{con}|{hora}|{'+'.join(van)}|{w}x{h}"; est = [x["estado"] for x in inf["personajes"]] or [estado0]; abre = {}; med = MD.mide(esc, abre=abre) if mide else {}; J["acto"] and EN.escribe(esc, abre, sal / "bocas.json", huella=J["acto"].get("huella"), calla=[str(p.get("personaje_id")) for p in J["personajes"] if p.get("habla") is False and p.get("dice")]); inf["medidas"] = med; [avisos.append(f"medido: {k} {f}") for k, m in med.items() for f in m["fallos"]]
    amb = {"condicion": con, "hora_dia": hora, "intensidad": fuerza, "hdri": (J["escenario"].get("clima") or {}).get("hdri"), "escenario": V.limpio(J["escenario"].get("tipo") or "obra"), "superficie": ts, "charcos": round(charcos or 0.5 * llueve, 2), "barro_en_piso": barro, **{k: round(float(np.mean([np.mean(e.get(k, 0)) for e in est])), 2) for k in ("barro", "mojado", "polvo")}}
    try: inf["generacion"] = anota(crudo, J, F, lib, gente, hizo, med, inf, clave, amb, ind, avisos, S.no_sabe)
    except (OSError, TimeoutError) as e: avisos.append(f"no se ha podido apuntar en la memoria: {e}")
    inf.pop("acciones"); inf["avisos"] = list(dict.fromkeys(avisos)); (sal / "informe.json").write_text(json.dumps(inf, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    for a in inf["avisos"]: print("  aviso:", a)
    for k, m in med.items(): print("MEDIDAS", k, json.dumps(m["medidas"]), "·", "; ".join(m["fallos"]) or "bien")
    print("ESCENA", F, f"{inf['segundos']} s"); return F


def gpu(esc):
    p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try: p.compute_device_type = t
        except TypeError: continue
        p.get_devices(); q = [d for d in p.devices if d.type == t]
        if q:
            for d in p.devices: d.use = d.type == t
            esc.cycles.device = "GPU"; return t
    return "CPU"


def foto(gid, d):
    """El fotograma de en medio, en pequeño, a la memoria: para poder decir si gusta sin abrir el vídeo."""
    fs = sorted(d.glob("f*.png")); im = bpy.data.images.load(str(fs[len(fs) // 2])); w, h = im.size; k = 640 / max(w, h); im.scale(max(1, round(w * k)), max(1, round(h * k))); im.file_format = "JPEG"; tmp = d / "foto.jpg"; im.save(filepath=str(tmp), quality=85); bpy.data.images.remove(im); MM.pon_foto(gid, tmp); tmp.unlink()


def renderiza(F, sal, previa, desde, hasta, cada=1, mira=True):
    if bpy.data.filepath != str(F): bpy.ops.wm.open_mainfile(filepath=str(F))
    esc = bpy.context.scene; r = esc.render; print("RENDER con", gpu(esc)); d = sal / ("previa" if previa else "fotogramas"); d.mkdir(exist_ok=True); inf = json.loads((sal / "informe.json").read_text(encoding="utf-8")); gid, clase = inf.get("generacion"), inf.get("clase"); a, b = desde or esc.frame_start, hasta or esc.frame_end; de_antes = [f for f in d.glob("f*.png") if f.stat().st_mtime < F.stat().st_mtime]; [f.unlink() for f in de_antes]; de_antes and print(f"  {len(de_antes)} fotogramas eran de otro montaje de esta escena: se rehacen")
    if previa: r.resolution_percentage = max(10, round(100 * 854 / max(r.resolution_x, r.resolution_y))); esc.cycles.samples = 24; esc.cycles.adaptive_threshold = 0.08; r.use_motion_blur = False; r.use_simplify = True; r.simplify_subdivision_render = 1; r.simplify_child_particles_render = 0.5
    r.image_settings.file_format = "PNG"; hay = len(list(d.glob("f*.png"))); x = None
    if not previa and mira and clase and r.engine == "CYCLES":      # la primera vez que sale una clase de escena, se mide; después ya se sabe. Con menos de dos segundos de vídeo no compensa
        x = MM.muestras(clase); f = (a + b) // 2
        if x: esc.cycles.samples, esc.cycles.adaptive_threshold = x["muestras"], x["umbral"]; print(f"MEMORIA con {x['muestras']} muestras basta en esta clase de escena")
        elif (b - a + 1) // cada >= 60 and not (d / f"f{f:04d}.png").exists(): x = MD.basta(esc, f, d / f"f{f:04d}.png"); MM.aprende_muestras(clase, {**x, "de": inf["escena_id"]}); hay += 1; print(f"MEDIDO con {x['muestras']} muestras se ve igual que con todas: {x['segundos']} s por fotograma en vez de {x['completo']}")
    esc.frame_start, esc.frame_end, esc.frame_step = a, b, cada; r.filepath = str(d) + "/f"; r.use_overwrite = False; r.use_placeholder = False; t0 = time.monotonic(); bpy.ops.render.render(animation=True); s = time.monotonic() - t0; n = len(list(d.glob("f*.png"))); print(f"FOTOGRAMAS {n} · {s:.0f} s")
    try:
        if gid and n > hay: por = s / (n - hay); MM.apunta("render", inf["escena_id"], {"clase": clase, "de": a, "a": b, "previa": previa}, s, [f"fotogramas§{hay}"] * bool(hay), [f"fotogramas§{n - hay}"], clase=clase, en=inf["escena_id"], escena=gid, fotogramas=n - hay, por_fotograma=round(por, 2), muestras=esc.cycles.samples, previa=previa, ahorra=round(max(0.0, (x["completo"] - por) * (n - hay))) if x else 0)
        if gid and n: foto(gid, d)
    except (OSError, TimeoutError, ValueError, RuntimeError) as e: print("  aviso: no se ha podido apuntar el render en la memoria:", e)
    total = inf["fotogramas"]
    if n >= total // cada and shutil.which("ffmpeg"): v = sal / f"{F.stem}{'_previa' if previa else ''}.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS / cada), "-pattern_type", "glob", "-i", str(d / "f*.png"), "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", str(v)], check=True, stdin=subprocess.DEVNULL); print("VIDEO", v)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; arg = lambda n, d=None: a[a.index(n) + 1] if n in a else d; SAL = Path(a[1]).resolve(); SAL.mkdir(parents=True, exist_ok=True); LIB = Path(arg("--libreria", str(Path.home() / "estudio3d/libreria"))).expanduser().resolve(); LIB.mkdir(parents=True, exist_ok=True)
    if "--solo-render" in a: FF = SAL / f"{V.limpio(json.loads(Path(a[0]).read_text(encoding='utf-8')).get('escena_id') or Path(a[0]).stem)}.blend"
    else: FF = monta(a[0], SAL, LIB, Path(arg("--piezas", str(Path.home() / "taller-3d/bajadas"))).expanduser().resolve(), arg("--reparto"), "--sin-memoria" not in a, "--sin-medir" not in a)
    if "--render" in a or "--previa" in a: renderiza(FF, SAL, "--previa" in a, int(arg("--desde", 0)), int(arg("--hasta", 0)), int(arg("--cada", 1)), "--sin-memoria" not in a)
    if "--sin-miniaturas" not in a and "--solo-render" not in a: miniaturas(FF.stem, LIB)
