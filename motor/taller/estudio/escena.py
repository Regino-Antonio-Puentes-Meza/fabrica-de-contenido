"""De un JSON de escena a un .blend listo para renderizar: el modo «3D realista».

    blender -b --python motor/taller/estudio/escena.py -- <escena.json> <carpeta de salida> --piezas <lo bajado de MakeHuman>
            [--libreria <carpeta>] [--reparto <fichero>] [--render [--acepta "por qué"]] [--previa] [--desde N --hasta N] [--solo-render]
            [--sin-memoria] [--sin-medir] [--sin-miniaturas]

1. Lee el JSON y rellena lo que falte. Lo que no entiende lo apunta en `informe.json` y sigue: una palabra rara no tira la escena.
2. Resuelve: escenario por módulos, objetos de la librería y personajes (se fabrican la primera vez y quedan guardados por su huella).
   Lo que no existe sale como un bulto rayado con su etiqueta y una línea en `pendientes.log`; `reemplaza.py` lo cambia luego.
3. Monta: clima, suelo, reparto con su barro/mojado/polvo, acción, herramienta en la mano y cámaras.
4. Mide lo montado (medidas.py), y lo apunta en la memoria de la fábrica (herramientas/memoria.py).
5. Antes de pintarla en final (`--render`), la revisa (revisor.py): con algo flotando, clavado o atravesado no se pinta. `--acepta`: quien la ve la da por buena.

Antes de generar mira esa memoria: una escena igual no se vuelve a montar; quien se aprobó con la misma petición vuelve a salir; la ropa que nadie ha
pedido se elige de la que ya está hecha; lo que el guion no dice del clima sale de una plantilla validada; y la primera vez que se renderiza una clase de
escena se mide con cuántas muestras basta. `--sin-memoria` (o `"memoria": false` en el JSON) no la mira, pero la sigue escribiendo. De cada personaje
dinámico nuevo queda la pregunta «¿guardar como personaje principal?» en la galería (herramientas/principales.py), con su miniatura.

`--previa`, pequeño y con pocas muestras. `--render` deja los fotogramas en `fotogramas/` (si se corta, al repetir sigue por donde iba)
y, al acabar, el vídeo. `--desde/--hasta` hacen solo un tramo: para repartirlo entre máquinas."""
import json
import os
import re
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
import agarrado as AD      # noqa: E402
import actuacion as AT      # noqa: E402
import agarre as G      # noqa: E402
import agua as AL      # noqa: E402
import agarres as AG      # noqa: E402
import asientos as AS      # noqa: E402
import camaras as K      # noqa: E402
import capa as CP      # noqa: E402
import cazo as CZ      # noqa: E402
import clima as CL      # noqa: E402
import corros as CO      # noqa: E402
import encuadre as EN      # noqa: E402
import equilibrio as EQ      # noqa: E402
import extras as EX      # noqa: E402
import faena as FA      # noqa: E402
import gentio as GT      # noqa: E402
import gotas as GO      # noqa: E402
import huellas as HU      # noqa: E402
import libreria as LB      # noqa: E402
import lugares as LU      # noqa: E402
import manejo as MJ      # noqa: E402
import medidas as MD      # noqa: E402
import modulos as MO      # noqa: E402
import movimiento as MV      # noqa: E402
import paisaje as PJ      # noqa: E402
import pedido as PD      # noqa: E402
import valida as VA      # noqa: E402
import parajes as PA      # noqa: E402
import reparto as RP      # noqa: E402
import retoques as RE      # noqa: E402
import ribera as RB      # noqa: E402
import tipos as TP      # noqa: E402
import trabajos as TR      # noqa: E402
import memoria as MM      # noqa: E402, de herramientas/: reparto.py la deja en el camino
import variacion as V      # noqa: E402
from comun import PERSONAJE, coleccion, conductor, corto, malla, nodos, objeto      # noqa: E402
from formas import bulto, material, pintada      # noqa: E402

POSTURAS = {"peso_izquierda", "peso_derecha", "mano_en_la_cadera", "relajado"}
SUPERFICIE = {"tierra_apisonada": "tierra_batida", "tierra_mojada": "tierra", "tierra_seca": "tierra", "lodo": "barro", "fango": "barro", "cesped": "hierba", "pasto": "hierba", "concreto": "hormigon", "cemento": "hormigon", "baldosas": "losas", "enlosado": "losas", "adoquinado": "adoquines", "empedrado": "adoquines", "pavimento": "asfalto", "calle": "asfalto", "arena_seca": "arena"}
HUESO = {"mano_derecha": ("R", None), "mano_izquierda": ("L", None), "las_dos_manos": ("RL", None), "dos_manos": ("RL", None), "ambas_manos": ("RL", None), "cabeza": (None, "DEF-spine.006"), "espalda": (None, "DEF-spine.003")}
FPS = 30
CODIGO = MM.huella(V.VERSION, *(f.read_text(encoding="utf-8") for f in sorted(AQUI.glob("*.py")) if not f.stem.startswith("comprueba") and f.stem not in ("revisor", "maestro", "medidas", "modela", "obra", "reemplaza", "rueda")), AT.LB.BOCA_JS.read_text(encoding="utf-8"))      # si cambia, las escenas guardadas no valen


def lo_aprendido(mira=True, J=None):
    """Los agarres que el revisor ha ido corrigiendo (memoria.py), para esta escena. Devuelve los que le tocan a `J`: si cambian, se vuelve a montar."""
    AG.AJUSTES = x = MM.agarres() if mira else {}; t = MM.slug(json.dumps(J or {}, ensure_ascii=False)); return [x.get("categorias"), {n: q for n, q in (x.get("objetos") or {}).items() if n in t}]


def pinta_en_final(F, sal, nombre, por_que=""):
    """La puerta del render final de una escena suelta: si el revisor no la aprueba, no se pinta (la de un vídeo está en herramientas/realista.py). `por_que`: lo que dice quien la da por buena de todos modos."""
    import revisor as RV
    f = sal / "revision.json"; sello = str(F.stat().st_mtime_ns); r = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    if r.get("sello") != sello or r.get("version") != RV.VERSION:
        r = {**RV.revisa(), "sello": sello}; bpy.ops.wm.open_mainfile(filepath=str(F))
        try: MM.aprende_agarres(r, nombre)
        except (OSError, TimeoutError) as e: print("  aviso: no se ha podido apuntar lo aprendido:", e)
    if por_que: r["aceptada"] = por_que
    f.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n"); [print("REVISOR ✗", x) for x in RV.frases(r)]; print("REVISOR", r["estado"])
    if r["estado"] != RV.BIEN and not r.get("aceptada"): raise SystemExit(f"La escena «{nombre}» {r['estado']}: no se pinta en final. Lo que falla está arriba y en {f}. Con --previa sí se puede pintar")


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
            cortadas = [c for c in faltan if c.partition("|")[2].startswith("corte|") and not c.startswith("par§")]; su = list(dict.fromkeys(c.split("|")[1].partition("+")[0] for c in faltan if c not in cortadas and c.startswith(("arriba|", "abajo|", "entero|", "calzado|")) and c.partition("+")[0] not in ya)); tmp = d / "prendas.blend"; tmp.unlink(missing_ok=True); resto = faltan
            if cortadas:                                       # primero, las que se cortan sobre el cuerpo (cortes.py): a las demás les hacen falta, para ir por dentro o por fuera
                bl("--python", AQUI / "cortes.py", "--", percha, tmp, *cortadas); bl(b, "--python", AQUI / "armario.py", "--", "--percha", percha, "--sueltas", tmp, *cortadas); tmp.unlink(missing_ok=True); resto = [c for c in faltan if c not in cortadas]
            if su: bl("--python", persona, "--", fj, "-", "--piezas", piezas, "--vestir", ",".join(su), "--blend", tmp)
            if resto: bl(b, "--python", AQUI / "costura.py", "--python", AQUI / "armario.py", "--", "--percha", percha, *(("--sueltas", tmp) if su else ()), *resto); tmp.unlink(missing_ok=True)
            ar.write_text(json.dumps(list(dict.fromkeys([*ya, *faltan, *(f"{p}|{n}" for c in faltan if c not in cortadas and c.startswith(("arriba|", "abajo|")) for n in [c.split("|")[1].partition("+")[0]] for p in ("arriba", "abajo"))])), ensure_ascii=False, indent=1), encoding="utf-8")      # un conjunto entra entero: su parte de arriba y la de abajo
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
def nombre_del_sitio(crudo, J): e = crudo.get("escenario"); return V.limpio(e if isinstance(e, str) else (e or {}).get("tipo") or (J.get("_lugar") or {}).get("dice") or J["escenario"].get("tipo") or "")[:60]      # como lo dice el guion: «playa», «por un bosque nevado»


def sitio_dicho(crudo, J):
    """Cómo se ha descrito el sitio, con lo que haga falta para repetirlo: es lo que se guarda si la escena se aprueba."""
    e = crudo.get("escenario"); e = {k: v for k, v in e.items() if k not in ("clima", "hora_dia")} if isinstance(e, dict) else e; d = (J.get("_lugar") or {}).get("dice"); r = {"escenario": e or (d and {"descripcion": d}), "agua": crudo.get("agua"), "mar": crudo.get("mar")}; r = {k: v for k, v in r.items() if v}; return {"sitio": r} if r else {}


def validado(crudo, J, avisos, inf):
    """Lo que el JSON no dice del clima y del suelo, de una plantilla que ya gustó. Devuelve cómo de sucia y mojada va la gente que no diga otra cosa."""
    cl, su = J["escenario"].get("clima") or {}, J["superficie"]; c, h, _ = CL.lee(cl, []); ts = V.limpio(su.get("tipo") or ""); es = {"condicion": cl.get("condicion") and c, "hora_dia": cl.get("hora_dia") and h, "escenario": nombre_del_sitio(crudo, J), "superficie": SUPERFICIE.get(ts, ts), "intensidad": cl.get("intensidad"), "charcos": su.get("charcos"), "barro_en_piso": su.get("barro_en_piso")}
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
    for o in inf["objetos"]: (de if o["estado"] == "librería" else hechos).append(f"objeto§{o['de']}" if o["estado"] == "librería" else f"bulto§{o['id']}") if o["estado"] in ("librería", "pendiente") else None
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
    def busca(s, x, y, r, lejos=9.0, vale=None):
        for d in np.arange(0, lejos, 0.35):
            for a in np.linspace(0, 2 * np.pi, max(1, int(d * 7)), endpoint=False):
                if s.libre(x + d * np.sin(a), y + d * np.cos(a), r) and (vale is None or vale(x + d * np.sin(a), y + d * np.cos(a))): return float(x + d * np.sin(a)), float(y + d * np.cos(a))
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


def bulto_pendiente(tag, tam, palabras, forma=None, cartel=True):
    """El sitio de algo que aún no está modelado: su tamaño aproximado, a rayas, y su nombre encima. `forma`: con qué bulto se marca (tipos.MIDEN); un casco, para que se vea que flota y hacia dónde va. Sin `cartel`, solo las rayas: lo que lleva a alguien encima se lo pondría en las piernas."""
    from formas import caja, cilindro, tubo
    c = bpy.data.collections.get(tag)
    if c: return c
    c = bpy.data.collections.new(tag); m = material("Pendiente de modelado", "#e8b21c", 0.6); t = m.node_tree; n = nodos(t); w = n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL", _ent={"Vector": n("ShaderNodeTexCoord").outputs["Object"], "Scale": 1.6}); r = n("ShaderNodeValToRGB", _ent={"Fac": w.outputs[1]}); r.color_ramp.interpolation = "CONSTANT"; r.color_ramp.elements[0].color = (0.75, 0.40, 0.01, 1); r.color_ramp.elements[1].position = 0.5; r.color_ramp.elements[1].color = (0.03, 0.03, 0.03, 1); t.links.new(r.outputs[0], t.nodes["Principled BSDF"].inputs["Base Color"]); x, y, z = tam
    if forma == "tabla":                                       # un contorno que se afila por delante, y los cantos levantados
        u = np.linspace(-1, 1, 25); an = x / 2 * np.clip(1 - np.abs(u) ** np.where(u < 0, 2.2, 3.6), 0.0, 1) ** 0.55; al = z * 0.9 * np.clip(-u - 0.35, 0, 1) ** 2 * 2; vs = [(s * a, v * y / 2, h * z + e) for h in (0, 1) for v, a, e in zip(u, an, al) for s in (-1, 1)]; k = 50; fs = [(k * h + 2 * i + a, k * h + 2 * i + b, k * h + 2 * i + c_, k * h + 2 * i + d) for i in range(24) for h, a, b, c_, d in ((0, 0, 2, 3, 1), (1, 0, 1, 3, 2))] + [q for i in range(24) for q in ((2 * i, k + 2 * i, k + 2 * i + 2, 2 * i + 2), (2 * i + 1, 2 * i + 3, k + 2 * i + 3, k + 2 * i + 1))]; malla(tag + "_malla", vs, fs, c, mats=[m])
    elif forma == "casco":
        H = min(0.62 * z, 0.42 * x + 0.35) if z < 9 else 0.45 * z; u = np.linspace(-1, 1, 19); an = x / 2 * np.where(u < 0.1, np.clip(1 - np.maximum(0, 0.1 - u) / 1.1, 0, 1) ** 0.62, 1 - 0.10 * (u - 0.1)); so = H * (1 + 0.28 * np.clip(-u, 0, 1) ** 2); t_ = np.linspace(-1, 1, 11); vs = [(s * a, v * y / 2 - 0.05 * y * max(0, -v) * abs(s), h * (0.06 * (v < -0.5) * (-v - 0.5) * 2 + abs(s) ** 2.4)) for v, a, h in zip(u, an, so) for s in t_]; n_ = 11
        malla(tag + "_malla", vs, [(i * n_ + j, i * n_ + j + 1, (i + 1) * n_ + j + 1, (i + 1) * n_ + j) for i in range(18) for j in range(10)] + [tuple(range(18 * n_, 19 * n_))] + [(i * n_, (i + 1) * n_, (i + 1) * n_ + 10, i * n_ + 10) for i in range(18)], c, mats=[m])
        if z > 9 and y < 40: tubo(tag + "_palo", c, [(0, -0.08 * y, 0.5 * H), (0, -0.08 * y, z)], 0.012 * z, m)      # lo alto de un velero es el palo; el de los demás, la cabina
        elif z > H * 1.25:                                     # la cabina, el puente encima si queda alto, y un palo hasta donde llegue
            h = min(z - 0.85 * H, 0.75 * H + 0.55); caja(tag + "_cabina", c, (0.60 * x, 0.27 * y, h), (0, 0.13 * y, 0.85 * H + h / 2), m, canto=0.04); s = z - 0.85 * H - h
            if s > 0.3: q = min(0.75 * h, 0.7 * s); caja(tag + "_puente", c, (0.44 * x, 0.13 * y, q), (0, 0.10 * y, 0.85 * H + h + q / 2), m, canto=0.04); tubo(tag + "_palo", c, [(0, 0.16 * y, 0.85 * H + h), (0, 0.16 * y, z)], 0.035 + 0.004 * y, m)
    elif forma == "asiento":                                   # hasta donde uno se sienta, y el respaldo (en unas gradas, el escalón siguiente)
        d = AS.ficha(" ".join(palabras), tam) or {"alto": 0.5 * z, "que": ""}; h = min(d["alto"], z); caja(tag + "_malla", c, (x, y, h), (0, 0, h / 2), m, canto=0.02); r = 0.5 * y if d["que"] == "gradas" else min(0.20, 0.25 * y)
        if z > h + 0.12: caja(tag + "_respaldo", c, (x, r, z - h), (0, 0.5 * (y - r), 0.5 * (z + h)), m, canto=0.02)
    elif forma == "sombrilla": tubo(tag + "_malla", c, [(0, 0, 0), (0, 0, z)], 0.025, m); tubo(tag + "_tela", c, [(0, 0, z - 0.42), (0, 0, z)], [x / 2, 0.03], m, 8)
    elif forma == "cilindro" or any(p in palabras for p in ("tubo", "tuberia", "cano", "cilindro", "tanque", "columna")): d = min(x, z); cilindro(tag + "_malla", c, d / 2, y, (0, 0, d / 2), m, (90, 0, 0), 40)
    else: caja(tag + "_malla", c, tam, (0, 0, z / 2), m, canto=0.02)
    if not cartel: return c
    f = bpy.data.curves.new(tag + "_texto", "FONT"); f.body = tag.replace("PENDIENTE_", "PENDIENTE\n").replace("_", " "); f.align_x = "CENTER"; f.size = min(0.22, max(x, y) / 8); f.extrude = 0.004; o = objeto(tag + "_texto", f, c); o.location = (0, 0, z + 0.38); o.rotation_euler = (np.radians(90), 0, 0); f.materials.append(material("Letra pendiente", "#fff3c4", 0.5, luz=0.8)); caja(tag + "_cartel", c, (f.size * 0.62 * max(len(l) for l in f.body.split("\n")) + 0.12, 0.02, f.size * 2.7), (0, 0.02, z + 0.38 - f.size * 0.35), material("Cartel", "#2a2620", 0.8)); q = objeto(tag + "_texto_detras", f, c); q.location = (0, 0.04, z + 0.38); q.rotation_euler = (np.radians(90), 0, np.pi); return c


def tamano_de(o):
    """Lo que mide un objeto del JSON que no está modelado, y la forma de su bulto: lo que diga él, lo que suele medir una cosa con ese nombre, o lo de su categoría."""
    m = TP.mide(o.get("asset") or o.get("objeto_id") or ""); t = o.get("tamano"); return (tuple(float(v) for v in t) if isinstance(t, (list, tuple)) and len(t) == 3 else m[:3] if m else TAMANOS.get(V.limpio(o.get("categoria", "")), (1, 1, 1))), m[3] if m else None


TAMANOS = {"vehiculos": (1.9, 4.4, 1.7), "construccion": (1.4, 2.6, 1.4), "herramienta": (0.15, 0.15, 1.0), "naturaleza": (1.6, 1.6, 2.2), "urbano": (0.8, 0.8, 2.2), "interior": (1.0, 0.6, 0.9), "industria": (1.2, 1.2, 1.4)}


def donde_va(o, i, r, alto, S):
    """Dónde cae una cosa que no trae su sitio en números: donde diga (`"donde": "al fondo"`, «a la izquierda», «en medio») y, si no dice nada, a un lado de la gente. Cuanto más abulta, más lejos: que se vea entera y no tape a nadie. Junto al agua, en lo seco."""
    A_ = S.parajes[0] if S.parajes else None; s = -1 if i % 2 else 1; d = LU.donde(o.get("donde")); lej = min(max(10.0 + r, 1.9 * alto + r), 43.0); lado = {"izquierda": -1, "derecha": 1}.get(d)
    x, y = (lado * (2.4 + r), 0.6 + 0.6 * r) if lado else {"fondo": (s * 0.07 * (lej + 8), lej), "cerca": (s * (1.5 + r), 0.4 + 0.6 * r), "centro": (0.0, 2.0 + 1.2 * r)}.get(d, (s * max(4.2, 3.0 + r), max(0.6, 0.6 * r)))
    if d is None and not A_ and getattr(S, "raso", False): y = 3.0 + 1.6 * r + 2.4 * (i // 2) * (alto > 2.2 and r < 1.2); x = s * (0.9 + 0.075 * (y + 8.0) + 0.5 * r)      # al aire libre hay sitio: detrás de la gente y dentro del cuadro, que en vertical es estrecho; las farolas, en dos filas que se van
    if A_: x, y = x if d in ("cerca", "izquierda", "derecha") else s * max(4.2, 3.0 + r), -2.0 - 0.3 * max(0.0, r - 1)      # el agua está detrás: en tierra se está a este lado
    return S.sitios.busca(x, y, r, 9.0 + 2 * r, vale=A_ and (lambda x, y: A_.seco(x, y + r) and A_.seco(x, y)))


def resuelve_objetos(J, ind, S, col, avisos, inf, sal, estado0):
    """Cada objeto del JSON, puesto: el de la librería o su bulto pendiente. Devuelve {objeto_id: (empty, dato, nombre)}."""
    hechos, pend = {}, []
    for i, o in enumerate(J["objetos"]):
        oid = str(o.get("objeto_id") or f"objeto_{i + 1}"); n = LB.busca(o.get("asset") or oid, ind); tag = None; asig = o.get("asignado_a_personaje")
        if n and not o.get("existe_en_libreria", True): avisos.append(f"{oid}: el JSON lo da por no hecho, pero la librería ya tiene «{n}»; uso ese")
        crece = None if n and ind[n].get("propio") or o.get("_lleva") or asig else LU.planta(o.get("asset") or oid)      # un árbol no se saca de un cajón: crece aquí (arboles.py), con sus hojas; salvo que alguien haya dejado el suyo en la librería
        if crece: n = None; t_ = o.get("tamano"); c, q = PJ.suelta(crece, MV.semilla_de(f"{S.id}|{oid}") % 99991, t_[2] if isinstance(t_, (list, tuple)) and len(t_) == 3 else None, V.hexa(o["color"], None, avisos, oid) if o.get("color") else None)
        elif n: c = pintada(enlazada(ind[n]["blend"], n), V.hexa(o["color"], None, avisos, oid) if o.get("color") else None); q = np.array(ind[n].get("caja") or [[-0.5] * 3, [0.5] * 3])
        elif n := o.get("_modelo") or con_receta(o.get("asset") or oid, ind): c = del_catalogo(n, ind); q = np.array(LB._caja(c)); c = pintada(c, V.hexa(o["color"], None, avisos, oid) if o.get("color") else None)      # tiene receta, aunque esta librería sea de antes
        else:
            if o.get("accion_si_no_existe", "placeholder") in ("omitir", "ignorar", "skip"): avisos.append(f"{oid}: no existe y el JSON pide omitirlo"); inf["objetos"].append({"id": oid, "estado": "omitido"}); continue
            tag = o.get("placeholder_tag") or f"PENDIENTE_{V.limpio(oid)}"; tam, forma = tamano_de(o); c = bulto_pendiente(tag, tam, V.limpio(oid).split("_"), forma, not o.get("_lleva")); q = np.array([[-tam[0] / 2, -tam[1] / 2, 0], [tam[0] / 2, tam[1] / 2, tam[2]]]); pend.append((oid, tag, o.get("descripcion") or ", ".join(str(o[q]) for q in ("categoria", "color") if o.get(q))))
        gi = float(o.get("rotacion_z", o.get("rotacion_y", 0)) or 0); es = float(o.get("escala", 1)); r = float(np.hypot(*np.abs(q[:, :2]).max(axis=0)) * 0.72 * es); p = o.get("posicion")
        lleva = asig or o.get("_al_agua") or o.get("_lleva") or o.get("_va")      # su sitio lo dice quien la lleva: una mano, el agua, el apoyo de quien va encima o por dónde pasa
        if lleva: x, y, z = 0, 0, 0
        elif isinstance(p, list) and len(p) >= 2: x, y, z = (float(v) for v in (*p, 0)[:3])
        else: x, y = donde_va(o, i, r, float(np.ptp(q[:, 2])) * es, S); z = 0
        e = pon(oid, col, c, (x, y, z + (0 if lleva else S.alto(x, y))), gi, es); e["mide"] = [float(v * es) for v in np.ptp(q, axis=0)]; e["objeto_id"] = oid; e["categoria"] = str(o.get("categoria", "")); e["que"] = str(o.get("asset") or oid)
        for k in ("interactuable", "no_revisa"):               # para el revisor: si es algo con lo que se hace algo, y si flota o atraviesa a propósito (con su porqué)
            if o.get(k) is not None: e[k] = bool(o[k]) if k == "interactuable" else str(o[k])
        if tag: e["pendiente"] = tag
        if lleva: S.sin_sitio.append(e)
        if not lleva: centro = Matrix.Rotation(np.radians(gi), 2) @ Vector(q[:, :2].mean(axis=0) * es); S.sitios.c.append((x + centro.x, y + centro.y, float(np.hypot(*np.ptp(q[:, :2], axis=0)) * 0.42 * es))); S.sin_hierba.append(S.sitios.c[-1])
        for k, v in {**estado0, **(o.get("estado") or {})}.items(): e["estado_" + k] = float(v)
        hechos[oid] = (e, o, n); inf["objetos"].append({"id": oid, "estado": "pendiente" if tag else "crece" if crece else "librería", "de": tag or crece or n, "sitio": [round(v, 2) for v in e.location]})
    S.pendientes += pend; return hechos


def asienta(quienes, J, ind, S, col, avisos, inf, sal, estado0, T, seco=None, hablan=False, pone=None):
    """Quién se sienta dónde (asientos.py): los de una mesa, a su alrededor; los de una fogata, en corro; los demás, unos al lado de otros. Pone los asientos y lo que tengan en medio, y a cada uno en el suyo si ya está sentado, o a unos pasos si se va a sentar.
    Lo que el JSON trae con su `posicion` se queda donde está, y es la gente la que va. Devuelve los objetos puestos, como `resuelve_objetos` (o como `pone`, si lo da quien llama)."""
    van = {P.id: P for P in quienes}; orden = {P.id: AS.primera(P.hace) for P in quienes}; hechos = {}; fijo = lambda o: isinstance(o and o.get("posicion"), list) and len(o["posicion"]) > 1; de = lambda o: str(o.get("asset") or o.get("objeto_id")); az = np.random.default_rng(MV.semilla_de(S.id) + 53)
    def mide(o): n = LB.busca(de(o), ind); q = ind[n].get("caja") if n else None; return tuple(np.ptp(np.array(q), axis=0) * float(o.get("escala", 1))) if q else tamano_de(o)[0]
    def ficha(o):
        """Cómo se sienta uno en ese, y su escala respecto a esa ficha: la de la tabla o, si el modelo es otro, la que dé su malla."""
        if o is None: return AS.EN_EL_SUELO, 1.0
        d = AS.ficha(de(o), tamano_de(o)[0]); n = LB.busca(de(o), ind); e = float(o.get("escala", 1)); suyo = AS.ASIENTOS.get(d["que"], {}).get("modelo")
        if n and (n != suyo or ind[n].get("propio")): return AS.medido(d, ficha_de(de(o), ind)[2]), e
        return d, e / AS.ASIENTOS.get(d["que"], {}).get("escala", 1.0)
    gira = lambda g, x, y: np.array([x * np.cos(np.radians(g)) - y * np.sin(np.radians(g)), x * np.sin(np.radians(g)) + y * np.cos(np.radians(g))])
    for que, medio, us in AS.unidades(J["objetos"], {k: q for k, (q, _) in orden.items()}):
        fs = [ficha(o) for o, _ in us]; ps, r = AS.corrillo(que, tuple(mide(medio)[:2]) if medio else None, [{**d, "largo": d["largo"] * e, "borde": d["borde"] * e, "tras": d["tras"] * e} for d, e in fs]); ids = [k for _, v in us for k in v]; suyo = next((van[k] for k in ids if isinstance(van[k].pos, list) and len(van[k].pos) > 1), None); gi = 0.0
        if fijo(medio): c = np.array(medio["posicion"][:2], float); gi = float(medio.get("rotacion_z") or 0.0)
        elif suyo and len(us) == 1: c, gi = np.array(suyo.pos[:2], float), suyo.giro
        elif all(fijo(o) for o, _ in us): c = np.zeros(2)
        elif S.calle: gi = 90.0; c = np.array([-(S.calle["medio"] + 0.5 * S.calle["acera"] + 0.25), 0.6])      # en la acera, de cara a la calzada
        else: q = np.mean([van[k].sitio[:2] for k in ids], 0) if seco else np.zeros(2); c = np.array(S.sitios.busca(float(q[0]), float(q[1]) - 0.4 * bool(seco), r, 9.0, seco and (lambda x, y: seco(x, y) and seco(x, y + r))))
        if not all(fijo(o) for o, _ in us): S.sitios.c.append((*c, r)); S.llano.append((*c, r + 0.4)); any(o is None for o, _ in us) and S.hierba_baja.append((*c, r))
        nuevos = []
        if medio and not fijo(medio): medio["posicion"] = [round(float(v), 3) for v in c]; nuevos.append(medio)
        for i, ((o, quien), (x, y, g), (d, e)) in enumerate(zip(us, ps, fs)):
            if fijo(o): p, g = np.array(o["posicion"][:2], float), float(o.get("rotacion_z") or 0.0)
            else: p = c + gira(gi, x, y); g += gi
            if o is not None and not fijo(o): o["posicion"], o["rotacion_z"] = [round(float(v), 3) for v in p], round(g, 1); nuevos.append(o)
            A = None
            if o is not None: A = S.asientos[o["objeto_id"]] = AS.puesto(d["que"], p, g, S.alto(*p)); A.d, A.z, A.tras, A.borde, A.largo, A.cada = d, float(S.alto(*p)) + d["alto"] * e, d["tras"] * e, d["borde"] * e, d["largo"] * e, d["cada"] or 0.0; A.van = len(quien); A.mesa = float(mide(medio)[2]) if que == "mesa" else 0.0
            for j, k in enumerate(quien):
                P = van[k]; ya = orden[k][1] and orden[k][0].get("ya"); m = (j - (len(quien) - 1) / 2) * min(A.cada, A.largo / len(quien)) if A and len(quien) > 1 else 0.0; q = p + gira(g, m, -(A.borde + 0.14) if A else 0.0); h = g
                if not ya and A:                               # llega andando: los de un lado, por ese lado
                    lado = np.sign(x + m) or float(az.choice([-1, 1])); antes = P.hace[:P.hace.index(orden[k][0])]; q, h = AS.desde(A, q, lado, (AS.LEJOS if orden[k][0].get("lejos") or any(v in MV.VELOCIDAD for v, _ in MJ.lee(antes)) else AS.LLEGA) + 0.8 * (sum(np.sign(u) == lado for u, *_ in ps) - 1) * (abs(x) < max(abs(u) for u, *_ in ps) - 0.1))
                P.sitio, P.giro = (float(q[0]), float(q[1]), 0.0), float(h); S.sitios.c.append((*P.sitio[:2], 0.5)); S.llano.append((*P.sitio[:2], 1.6)); S.sentados.add(k)
        hechos |= pone(nuevos) if pone else resuelve_objetos({"objetos": nuevos}, ind, S, col, avisos, inf, sal, estado0)
        if len(ids) > 1 and not hablan:                        # si hablan, se miran por turnos, como todos
            mira = CO.se_ojean(sorted(ids, key=lambda k: van[k].sitio[0]), az, T); [setattr(van[k], "miradas", mira[k]) for k in ids if van[k].miradas is None]
    if S.asientos: inf["asientos"] = {k: {"sitio": [round(float(v), 2) for v in A.p], "alto": round(A.z, 3), "caben": A.van} for k, A in S.asientos.items()}
    return hechos


def sueltos(per, hablan=()):
    """Quienes vienen en grupo y no tienen nada que hacer: ni un sitio, ni una orden, ni un gesto, ni nadie a quien mirar. Uno solo no hace corro."""
    r = [P for P in per if P.grupo and P.accion == "esperar" and P.libre and P.miradas is None and not (P.ordenes or P.hace or P.lleva or P.trabajo or P.sobre or P.pos or P.en or P.gestos or P.dichos or P.hacia or P.postura or P.jefe or P.ayudan or P.maneja or P.id in hablan)]; return r if len(r) > 1 else []


def andan_juntos(per, hablan=()):
    """Los grupos que van andando a lo mismo («una pareja pasea», «cinco amigos caminan por la orilla»): [[los de uno], [los de otro]…]. A quien se le dice un sitio, una orden o hacia quién va, a su aire."""
    r = {}; anda = lambda v: v in MV.VELOCIDAD and v not in MV.RUMBO
    for P in per:
        que = P.accion if anda(P.accion) and not P.hace else json.dumps(P.hace, sort_keys=True, default=str) if P.accion == "esperar" and P.hace and all(anda(v) for v, _ in MJ.lee(P.hace)) else None
        if P.grupo and que and not (P.ordenes or P.pos or P.sobre or P.trabajo or P.hacia or P.jefe or P.id in hablan): r.setdefault((P.grupo, que, P.en, round(P.giro)), []).append(P)
    return [q for q in r.values() if len(q) > 1]


def rumbo_de(P, c, S):
    """Hacia dónde echa a andar, en grados: a donde le lleve lo que hace, si va a un sitio con nombre; si no, a donde mira."""
    a = next((o.get("a") for v, o in MJ.lee(P.hace or []) if v in MV.VELOCIDAD), None); a = (S.parajes[0].sitio(a, np.array(c, float)) if S.parajes else PJ.en_la_calle(S, a, c)) if isinstance(a, str) else a
    if a is None: return P.giro
    d = np.array(a, float)[..., :2].reshape(-1, 2) - np.array(c, float); return float(MV._grados(next((x for x in d if np.hypot(*x) > 2.0), d[-1])))      # por donde empieza el camino, no a donde acaba


def deja_paso(S, c, giro, verbo, T, r=0.55):
    """El camino de quien va andando por la escena, para que nadie ni nada se le ponga en medio; y el de la cámara, que va delante de él, para que no tropiece con un árbol."""
    L = MV.VELOCIDAD[verbo] * 0.55 * T; d = MV._hacia(giro + MV.RUMBO.get(verbo, 0)); k = 6.5 * MV._hacia(float(np.clip(((giro + 180) % 360 - 180) * 0.55, -52, 52)))
    for u in np.arange(-L, L + 0.01, 0.5): x, y = c[0] + d[0] * u, c[1] + d[1] * u; S.sitios.c.append((x, y, r)); S.mirada += [(x, y, 2.0), (x + k[0], y + k[1], 1.7)]


def pon_juntos(q, x, y, r, S, T, seco=None):
    """Un grupo que anda, alrededor de (x, y): cada uno en su sitio, al paso del más lento y mirándose de vez en cuando. False si ahí hay agua."""
    az = np.random.default_rng(MV.semilla_de(S.id + q[0].id) + 41); g = rumbo_de(q[0], (x, y), S); lleva = [AG.COSAS[AG.busca(n)]["tam"] if AG.busca(n) else (TP.mide(n) or (0,))[:3] for P in q for n in MJ.nombradas(P.hace, P.lleva)]; van = CO.juntos(len(q), g, az, max([max(x) for x in lleva] + [0.0])); y = next((y - 0.35 * i for i in range(8) if seco is None or all(seco(x + a, y - 0.35 * i + b) for a, b in van)), None)      # donde moje, más acá
    if y is None: return False
    mira = CO.se_ojean([P.id for P in q], az, T)
    for P, p in zip(q, van): P.sitio, P.desvio, P.con, P.giro = (float(x + p[0]), float(y + p[1]), 0.0), p, q, g; P.miradas = P.miradas if P.miradas is not None else mira[P.id]; S.llano.append((*P.sitio[:2], 1.6))
    deja_paso(S, (x, y), g, q[0].accion if q[0].accion in MV.VELOCIDAD else MJ.lee(q[0].hace)[0][0], T, r); return True


def en_corros(van, per, S, agua, asp, T):
    """Dónde se ponen y qué hacen (corros.py): queda puesto en cada uno. Devuelve sus papeles."""
    if not van: return {}
    A_ = S.parajes[0] if agua and S.parajes else None; c = np.mean([P.sitio[:2] for P in van], 0) if A_ else np.zeros(2); seco = lambda x, y, r: A_ is None or bool(A_.seco(x, y) and A_.seco(x, y + 0.6 * r))
    def busca(x, y, r):
        q = (x, y) if S.sitios.libre(x, y, r) and seco(x, y, r) else S.sitios.busca(x, y, r, 7.0, lambda u, v: seco(u, v, r))
        if not (S.sitios.libre(*q, r) and seco(*q, r)): return None
        S.sitios.c.append((*q, r)); return q
    o = next((P for P in per if P.sobre), None) or next((P for P in per if P.trabajo or P.hace), None); z = A_.mira("agua" if A_.clase != "mar" else "mar", c) if A_ else None; que = (o.id, *((0.0, 40.0, 1.0) if EQ.flota(o.sobre) else (*o.sitio[:2], 1.2))) if o else z      # se mira a quien hace algo; si no, al agua
    D = CO.reparte([P.id for P in van], np.random.default_rng(MV.semilla_de(S.id) + 23), T, 7.5 if asp >= 1 else 3.3, c, busca, lambda x, y, r: S.sitios.libre(x, y, r) and (A_ is None or float(A_.honda(x, y)) < 0.03), que, any(P.charla for P in van))
    for P in van:
        q = D[P.id]; P.sitio = (*q["sitio"], 0.0); P.giro = q["giro"]; P.gestos = list(q["gestos"]); P.miradas = list(q["mira"]); S.llano.append((*q["sitio"], 1.4))
        if q["papel"] == "pasea": P.accion = "pasea"; S.sitios.c.extend((q["sitio"][0] + u, q["sitio"][1], 0.5) for u in np.arange(-CO.PASO * T / 2, CO.PASO * T / 2, 0.5))
    return D


def se_mueven(cosas, obj, S, per, total):
    """Las cosas de tierra o de aire que se mueven: `velocidad`, en m/s, y `rumbo`, en grados desde +x, como las que van por el agua. En línea recta y pegadas al suelo. Sin `posicion`, cruzan por detrás de la gente y a mitad del plano pasan por el centro."""
    import vehiculos as VH
    for i, o in enumerate(o for o in cosas if o.get("_va")):
        e = obj[o["objeto_id"]][0]; W, L, _ = e["mide"]; v, r, p = float(o["velocidad"]), float(o["rumbo"] if o.get("rumbo") is not None else 180.0 * (i % 2)), o.get("posicion"); d = np.array([np.cos(np.radians(r)), np.sin(np.radians(r))]); aire = VH.VEHICULOS.get(VH.busca((o.get("asset") or o["objeto_id"]).split("_")[0]), {}).get("por") == "aire"; f = np.unique(np.append(np.arange(0, total, 5), total - 1)); s = v * (f - (0 if p else (total - 1) / 2)) / FPS
        if p: c = np.array([float(q) for q in p[:2]])
        else: y0 = max((P.sitio[1] for P in per), default=0.0) + 2.0 + 0.5 * W + 0.15 * L + (10.0 + 0.4 * L if LU.donde(o.get("donde")) == "fondo" else 0.0); c = np.array([0.0, 60.0 if aire else next((y for y in np.arange(y0, y0 + 18, 0.7) if all(abs(b - y) > q + 0.5 * W + 0.3 for a, b, q in S.sitios.c if abs(a) < v * total / FPS / 2 + L)), y0)])
        for k, m in zip(f, s):
            q = c + d * m; z = 14.0 if aire else S.alto(*q); cae = 0.0 if aire else np.arctan2(S.alto(*(q + d * 0.35 * L)) - S.alto(*(q - d * 0.35 * L)), 0.7 * L); e.location = (*q, z); e.rotation_euler = (-cae, 0.0, np.radians(r + 90.0)); [e.keyframe_insert(c_, frame=int(k) + 1) for c_ in ("location", "rotation_euler")]
        for u in e.animation_data.action.fcurves: [setattr(x, "interpolation", "LINEAR") for x in u.keyframe_points]


def va_al_agua(o, aguas, S):
    """Si ese objeto flota y aquí hay dónde: un casco (tipos.MIDEN), lo que vehiculos.py dice que va por agua, o lo que pida `"en": "agua"`. Con su sitio puesto, solo si ahí cubre."""
    import vehiculos as VH
    A_ = S.parajes[0] if S.parajes else None
    if o.get("asignado_a_personaje") or o.get("_lleva") and o.get("en") != "agua" or not (A_ or any(D["clase"] == "sube" for D in aguas)): return False
    n = o.get("asset") or o.get("objeto_id") or ""; m = TP.mide(n); w = [VH.busca(x) for x in V.limpio(n).split("_")]; en = V.limpio(o.get("en") or "")
    if en and en.replace("_", " ") not in {"agua", "mar", *(x for d in AL.AGUAS.values() for x in d["dicen"])}: return False
    if not (en or m and m[3] == "casco" or any(x and VH.VEHICULOS[x]["por"] == "agua" for x in w)): return False
    p = o.get("posicion"); return PA.cabe_a_flote(A_, *(float(v) for v in p[:2]), PA.calado(m[0] if m else 1.6)) if A_ and isinstance(p, list) and len(p) >= 2 else True


def echa_al_agua(flotan, obj, S, ind, avisos):
    """Lo que flota, al agua (parajes.atraca); lo que no cabe, a la orilla."""
    c = []
    for o in flotan:
        e, _, n = obj[o["objeto_id"]]; W, L, _ = e["mide"]; p = o.get("posicion"); c.append(dict(nombre=o["objeto_id"], eslora=max(L, W), manga=min(L, W), calado=min(PA.calado(min(L, W), ind.get(n)), 0.45 * e["mide"][2]), objeto=e, p=p if isinstance(p, list) and len(p) >= 2 else None, rumbo=float(o["rumbo"]) if o.get("rumbo") is not None else float(o["rotacion_z"]) - 90.0 if o.get("rotacion_z") is not None else None, va=o.get("velocidad")))
    for b in PA.atraca(S.parajes[0], c, avisos): x, y = S.sitios.busca(5.0, -4.0, 0.5 * b["eslora"], 22.0); b["objeto"].location = (x, y, S.alto(x, y)); S.sitios.c.append((x, y, 0.5 * b["eslora"]))


def reparto(per, col, total, tapados=None):
    """Los personajes, enlazados y con library override: se posan y animan aquí sin copiar su malla. Con una lista en `tapados`, su piel, su ropa y
    su pelo se quedan ocultos y apuntados en ella: montar la escena no necesita deformarlos, y así va más rápido y con la mitad de memoria."""
    esc, vl = bpy.context.scene, bpy.context.view_layer
    for P in per:
        antes = set(bpy.data.objects); c = enlazada(P.blend, PERSONAJE); e = objeto(P.id, None, col); c.override_hierarchy_create(esc, vl, reference=e, do_fully_editable=True); vl.update()      # sin instanciar antes la colección: Blender calcularía entero el armario de ese cuerpo, también lo que no lleva puesto (4 GB con trece melenas)
        nuevos = [o for o in bpy.data.objects if o not in antes and o.library is None]
        P.rig = next(o for o in nuevos if o.type == "ARMATURE" and "alto" in o); P.cosas = {o.name.split(".")[0]: o for o in nuevos if o.type == "EMPTY"}; P.lib = P.rig.override_library.reference.library; P.rig.location = P.sitio; P.rig.rotation_euler.z = np.radians(P.giro); CP.aplica(P.rig, nuevos, P.capa, P.cosas["Cara_mandos"]); RE.retoca(P.rig, nuevos, P.capa, P.blend, P.estado); P.alto = P.rig["alto"] * P.rig.scale[0]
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
    """Cuánto hay libre desde `sitio` hacia `d` antes de topar con una pared, en metros (hasta `largo`), dejando sitio para el cuerpo. Lo que aún espera su sitio (lo que flota, lo que se lleva, lo que pasa) está en el centro
    de la escena hasta que se lo den, y no cuenta."""
    for e in S.sin_sitio: e.hide_viewport = True
    hay, donde, *_ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((sitio[0], sitio[1], S.alto(*sitio[:2]) + 1.0)), Vector((*d, 0)).normalized(), distance=largo + 0.8)
    for e in S.sin_sitio: e.hide_viewport = False
    return min(largo, max(0.0, np.hypot(donde.x - sitio[0], donde.y - sitio[1]) - 0.8)) if hay else largo


def planea(P, hechos, col, S, total, avisos, inf):
    """La acción, con su herramienta, o por dónde va y cuándo (`P.plan`). Antes que `actua`: quien mira a otro tiene que saber dónde va a estar."""
    rig = P.rig; suyas = {k: v for k, v in hechos.items() if v[1].get("asignado_a_personaje") == P.id}; P.fija = []; P.plan = None; P.gestos = [(n, t, d or max(1.0, min(2.4, total / FPS - t)), *q) for n, t, d, *q in P.gestos]
    for g in P.gestos:                                         # «apoya» en la mesa: a su altura
        if g[3:] and isinstance(g[3], dict) and isinstance(g[3].get("en"), str) and (o := hechos.get(g[3]["en"])): g[3]["en"] = float(o[0].location.z + (o[0].get("mide") or (0, 0, 0.75))[2])
    if P.accion in AC.HERRAMIENTA:
        d = json.loads(rig.override_library.reference["accion_" + P.accion]); her = next(((k, v) for k, v in suyas.items() if v[2] == d["objeto"]), None) or next(((k, v) for k, v in suyas.items() if V.limpio(v[1].get("constraint", "")).startswith("mano")), None); pista(rig, P.lib, "accion_" + P.accion, total); g = P.cosas["Guia_herramienta"]; pista(g, P.lib, "guia_" + P.accion, total)
        for n, v in (("alcance", 1), ("alcance_izq", 1), ("agarre", 1), ("agarre_izq", 1), ("herramienta", 1), ("radio_objeto", d["radio"]), ("radio_objeto_izq", d["radio"])): rig[n] = float(v)
        if not her: e = pon(f"{d['objeto']}_{P.id}", col, enlazada(S.ind[d["objeto"]]["blend"], d["objeto"]), (0, 0, 0)); avisos.append(f"{P.id}: «{P.accion}» pide una herramienta y el JSON no le da ninguna; le pongo «{d['objeto']}»")
        else: e = her[1][0]; suyas.pop(her[0])
        P.fija.append([e.name, rig.name, "R", None, g.name]); P.carga = d.get("carga")
    elif P.accion != "esperar" or P.ordenes or P.gestos or P.miradas or P.trabajo or P.sobre or (P.dichos or P.animo or S.pisa and S.pisa(*P.sitio[:2])) and not P.postura:                  # se mueve: el plan sale de lo que pide, con el suelo que hay
        c = MV.Cuerpo.de(rig); giro = P.giro
        if P.sobre: P.plan = (MV.plan([("espera", {"animo": P.animo if not isinstance(P.animo, list) else None})], c, (0.0, 0.0), giro, segundos=total / FPS, semilla=MV.semilla_de(P.id)), c)      # el sitio y los pies se los da su apoyo
        elif P.ordenes: Q = MV.plan(P.ordenes, c, P.sitio[:2], giro, segundos=total / FPS, semilla=MV.semilla_de(P.id), medio=S.honda, corriente=S.corriente)
        else:                                                  # una sola cosa, con un modo de hacerla; o varios seguidos: [[0, "caminar confiado"], [3, "correr asustado"]]
            T = total / FPS; de = "espera" if P.accion == "esperar" else P.accion; tr = [(t, v or de, a) for t, v, a in P.animo] if isinstance(P.animo, list) else [(0, de, P.animo)]; hasta = [q[0] for q in tr[1:]] + [T]; anda = lambda v: v in MV.VELOCIDAD; ha = giro + MV.RUMBO.get(tr[0][1], 0)
            a_la_par = min(MV.vel_de(P.accion, None if isinstance(o.animo, list) else o.animo, MV.Cuerpo.de(o.rig).k) for o in P.con) if P.con else None      # los que van juntos, al paso del más lento
            ords = [(v, {"animo": a, **({"seg": z - t} if anda(v) or len(tr) > 1 else {}), **({"vel": a_la_par} if a_la_par and anda(v) else {})}) for (t, v, a), z in zip(tr, hasta) if z > t]; d = np.array(MV._hacia(ha)); L = sum((o.get("vel") or MV.vel_de(v, o["animo"], c.k)) * o["seg"] for v, o in ords if anda(v)); sigue = anda(ords[-1][0]); atras = L / 2
            if L:                                              # pasa por su sitio a mitad del plano, salvo que ahí detrás (o delante) haya una pared
                ha_, ad = cabe(P.sitio, -d, L, S), cabe(P.sitio, d, L, S); atras = max(min(atras, ha_), min(ha_, L - ad))
                if ha_ + ad < L - 0.05: ords = [(v, {**o, "seg": o["seg"] * (ha_ + ad) / L} if anda(v) else o) for v, o in ords]; sigue = False; avisos.append(f"{P.id}: hacia donde va solo hay {ha_ + ad:.1f} m libres y su recorrido son {L:.1f}; se para al llegar")
            Q = MV.plan(ords, c, np.array(P.sitio[:2]) - d * atras, giro, anda(ords[0][0]), sigue, T, MV.semilla_de(P.id), S.honda, S.corriente)
        for l in "LR": rig.pose.bones["thigh_parent." + l]["IK_Stretch"] = 0.0
        P.plan = P.plan or (Q, c)
    elif P.postura: pista(rig, P.lib, "postura_" + P.postura, total)
    P.suyas = suyas


def en_la_mano(P, suyas, S, total):
    """Lo que el JSON le da en una mano, medido y cogido por donde pida su forma (agarrado.py). `delante`, `baja` (metros desde el hombro), `inclina` [[segundo, grados]…], `hasta`, `por` (dónde se coge), `margen` y `pulgar`, como en `lleva` de obra.py; con `"constraint": "las_dos_manos"`, una a cada lado."""
    r = []; t = None
    for k, (e, o, n) in suyas.items():
        lados = HUESO.get(V.limpio(o.get("constraint") or "mano_derecha"), HUESO["mano_derecha"])[0] or ""
        for l in lados: t = t or FA.Talle.de(P.rig); e.rotation_euler = (0, 0, 0); r.append(AD.Sostiene(P, l, e, total, gestos=P.gestos, dice=AT.palabras_de(P.dichos), p=o.get("por") or (S.ind.get(n, {}).get("agarre") or {}).get("abajo", [0, 0, 0] if len(lados) > 1 or AG.busca(e["que"]) else [0, 0, 0.05]), t=t, dos=(next((x for x in r if x.cosa is e), None) or True) if len(lados) > 1 else None, **{q: o[q] for q in ("delante", "baja", "hasta", "inclina", "margen", "pulgar") if o.get(q) is not None}))
    return r


def actua(P, per, S, total, avisos):
    """Lo que hace, claves en su esqueleto y en su cara; y lo que lleva en la mano o en la cabeza. Lo que va por Child Of se fija al reabrir (`fija_todo`)."""
    rig, suyas, mira = P.rig, P.suyas, []
    for t, a, *x in P.miradas or ():                           # a otra persona, a donde esté en ese momento
        o = next((o for o in per if isinstance(a, str) and V.limpio(o.id) == V.limpio(a)), None)
        if isinstance(a, str) and not o and S.parajes and (q := S.parajes[0].mira(a, P.sitio)): a = q      # al mar, a la barca, al río
        isinstance(a, str) and not o and avisos.append(f"{P.id}: mira a «{a}», que no está en la escena")
        if o: q = o.plan[0]["p"][min(o.plan[0]["n0"] + int(t * FPS), len(o.plan[0]["p"]) - 1)] if o.plan else o.sitio[:2]; a = (float(q[0]), float(q[1]), S.alto(*q) + 0.93 * o.alto) if not o.apoyo else tuple(float(v) for v in o.apoyo.p[min(int(t * FPS) + EQ.MARGEN * (len(o.apoyo.p) > total), len(o.apoyo.p) - 1)] + [0, 0, 0.8 * o.alto])
        if a is None or not isinstance(a, str): mira.append((t, a, *x))
    manos = {l for _, o, _ in suyas.values() for l in HUESO.get(V.limpio(o.get("constraint") or "mano_derecha"), HUESO["mano_derecha"])[0] or ""}
    if P.trabajo and not P.jefe:                               # lo que hace con las manos sale de su frase (trabajos.py) y se calcula entero antes de moverlo (faena.py); y con él, el de quienes le ayudan
        q = {"indicacion": P.trabajo} if isinstance(P.trabajo, str) else dict(P.trabajo); suyo = lambda P: (P.trabajo.get("animo") if isinstance(P.trabajo, dict) else None) or (P.animo if isinstance(P.animo, str) else None); q["animo"] = q.get("animo") or TR.frase(str(q.get("indicacion") or ""), []).get("animo") or suyo(P)
        P.faena, av, pend = FA.de_indicacion(q, None, rig, P.sitio, P.giro, total / FPS, None, MV.semilla_de(P.id), [c for c in S.cortes if c > 0] if S.cortes else None, S.aprobado, [(o.rig, suyo(o), MV.semilla_de(o.id)) for o in P.ayudan], S.suelo_del_agua, S.calidad, pisa=S.pisa); avisos += [f"{P.id}: {x}" for x in av]; S.no_sabe += pend
        if P.faena:
            for o, d in zip(P.ayudan, P.faena.otros): o.faena = d
        if P.faena and not S.cortes: S.cortes = [f0 / FPS for f0, *_ in P.faena.partes]      # los demás, a los mismos cortes
    if P.faena and not P.caras: P.caras = FA.caras(P.faena)
    Q, c = P.plan or (None, None); P.llevan = en_la_mano(P, suyas, S, total); reposan = AD.las_que_reposan(P, Q if not P.faena else None, P.gestos, total, None, set(manos) | {x.l for x in P.llevan} | set(MJ.ocupadas(S.manejo, P.id) if P.maneja else ())); info = AT.interpreta(P.id, rig, P.cosas["Cara_mandos"], total, Q, c, HU.Blando(S.alto, None if P.faena or P.sobre else S.pisa, c) if c else None, mira, P.gestos, P.caras, P.dichos, lleva=manos, idioma=P.idioma, cortes=S.cortes, faena=P.faena, manejo=S.manejo if P.maneja else None, apoyo=EQ.sube(P.apoyo, rig) if P.apoyo else None, sostiene=[*P.llevan, *reposan]); P.info = info; [x.monta(info) for x in (*P.llevan, *reposan)]; avisos += [f"{P.id}: {a}" for x in P.llevan for a in x.avisos]
    if info: avisos += [f"{P.id}: {x}" for x in info["avisos"]]
    if suyas: bpy.context.view_layer.update()                  # el casco se pone donde está ahora su cabeza, no donde estaba antes de colocarlo
    for k, (e, o, n) in suyas.items():                       # lo demás, a la cabeza o a la espalda
        q = V.limpio(o.get("constraint") or "mano_derecha"); lado, hueso = HUESO.get(q, HUESO["mano_derecha"]); q in HUESO or avisos.append(f"{k}: no conozco el sitio «{q}»; va a la mano derecha")
        if lado: continue
        elif hueso.endswith("006"): k = rig["escala"]; e.scale = (k * 0.98 * rig.scale[0],) * 3; e.location = rig.matrix_world @ Vector((0, rig.data.bones["DEF-spine.006"].head_local.y - 0.010 * k, rig["alto"] - 0.098 * k)); e.rotation_euler = (np.radians(-6), 0, np.radians(P.giro)); P.fija.append([e.name, rig.name, None, hueso, None])
        else: e.location = rig.matrix_world @ (rig.data.bones[hueso].head_local + Vector((0, 0.16, -0.2))); P.fija.append([e.name, rig.name, None, hueso, None])


def en_grupo(per, avisos):
    """Los que hacen el mismo trabajo entre varios («con»: con quién): cada uno, con su jefe, que es quien lo trae."""
    for P in per: P.jefe, P.ayudan = None, []
    for P in per:
        if not isinstance(P.trabajo, dict) or not P.trabajo.get("con"): continue
        o = next((o for o in per if o is not P and V.limpio(o.id) == V.limpio(str(P.trabajo["con"]))), None)
        if o and o.trabajo and not (isinstance(o.trabajo, dict) and o.trabajo.get("con")): P.jefe = o; o.ayudan.append(P); P.pos = None
        else: avisos.append(f"{P.id}: trabaja con «{P.trabajo['con']}», que no está o no hace nada; va por su cuenta"); P.trabajo = {k: v for k, v in P.trabajo.items() if k != "con"}; P.trabajo = P.trabajo if P.trabajo.keys() - {"animo", "mano"} else None


def se_junta(P, S):
    """Dónde se ponen los que ayudan a `P`: a su lado, cada uno delante de su trozo y mirando como él."""
    W = TR.lee(P.trabajo, None, MV.semilla_de(P.id), aprobado=S.aprobado); a = np.radians(P.giro)
    for o, x in zip(P.ayudan, FA.juntos(W, [q.alto if q.rig else 1.75 for q in (P, *P.ayudan)])[1:]): o.sitio = (float(P.sitio[0] + x * np.cos(a)), float(P.sitio[1] + x * np.sin(a)), P.sitio[2]); o.giro = P.giro


# ---- las máquinas que trabajan solas
MAQUINAS = {"excavadora": CZ}      # quién sabe moverlas: prepara, zona, monta, planos y dicho


def maquinas_de(J, per, S, avisos):
    """Las del JSON (`maquinas`), leídas y con su sitio: [SimpleNamespace(id, que, W, sitio, giro)…]."""
    r = []
    for i, q in enumerate(J["maquinas"]):
        q = {"que": "excavadora", "trabajo": q} if isinstance(q, str) else dict(q); que = next((k for k in MAQUINAS if k in V.limpio(str(q.get("que") or "excavadora"))), None)
        if not que: avisos.append(f"máquina «{q.get('que')}»: todavía no se sabe mover; se queda fuera"); S.no_sabe.append(("trabajo", f"mover {q.get('que')}")); continue
        t = q.get("trabajo") or "abre una zanja"; W = TR.lee(t, {"herramienta": que}, MV.semilla_de(f"{S.id}·{que}{i}"), aprobado=S.aprobado); avisos += [f"{que}: {x}" for x in W["avisos"]]; S.no_sabe += W["pendientes"]
        if not W["verbo"]: continue
        g = float(q.get("rotacion_z") or 0); p = q.get("posicion"); z = MAQUINAS[que].zona(W); a = np.radians(g); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); c = R @ np.mean([z[0][:2], z[-1][:2]], 0); x, y = p[:2] if isinstance(p, (list, tuple)) and len(p) >= 2 else np.array([1.6 * bool(per) + 4.5 * i, 1.4 * bool(per)]) - c; r.append(SimpleNamespace(id=f"{que}_{i + 1}" if len(J["maquinas"]) > 1 else que, que=que, W=W, sitio=(float(x), float(y), 0.0), giro=g, D=None)); S.sitios.c.extend((*(R @ [u, v] + [x, y]), w) for u, v, w in z); S.llano.extend((*(R @ [u, v] + [x, y]), w) for u, v, w in z)
    return r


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


# ---- el agua, y lo que se coge
def hace_de(p, avisos, quien):
    """Lo que hace con las manos y por dónde anda, orden a orden; la que no se entiende se queda fuera, y se avisa."""
    q = p.get("hace"); r = []
    for o in [q] if isinstance(q, (str, dict)) else q or []:
        try: MJ.lee([o]); r.append(o)
        except (ValueError, IndexError, TypeError) as e: avisos.append(f"{quien}: en «hace», {o}: {e}")
    return r


def quienes_manejan(per):
    """Los que cogen o llevan algo, y también a quien se lo dan o con quien lo llevan: todos se calculan a la vez."""
    ellos = [P for P in per if P.hace or P.lleva]; nombra = {AG._llano(str(q[k])) for P in ellos for _, q in MJ.lee(P.hace) for k in ("a", "con") if isinstance(q.get(k), str)}
    for P in per: P.maneja = bool(P in ellos or AG._llano(P.id) in nombra) and not P.trabajo
    return [P for P in per if P.maneja]


def la_pieza(o):
    """Dónde está una pieza dentro de su objeto. De lo que se acaba de enlazar, `matrix_world` aún no está calculada: daba todas las piezas en el origen, y una mesa se cogía por media pata (30-12-2026)."""
    return la_pieza(o.parent) @ o.matrix_parent_inverse @ o.matrix_basis if o.parent else o.matrix_basis.copy()


def al_dia(c):
    """Pone en su sitio, también para quien los mida, los objetos de una colección que no está en la escena: Blender solo calcula dónde está lo que pinta."""
    for o, M in [(o, la_pieza(o)) for o in c.all_objects]: o.matrix_world = M
    return c


def del_catalogo(nombre, ind, tam=None, forma=None):
    """La colección de un objeto: la de la librería o, si aún no está en ella, hecho aquí mismo con su receta (objetos.py). Lo que nadie ha modelado, si se dice lo que mide, con su bulto rayado."""
    if nombre in ind: return enlazada(ind[nombre]["blend"], nombre)
    if c := bpy.data.collections.get("Objeto · " + nombre) or nombre.startswith("PENDIENTE_") and bpy.data.collections.get(nombre): return c
    import estados
    import objetos
    if nombre not in objetos.CATALOGO and tam:
        if n := LB.busca(nombre, ind): return enlazada(ind[n]["blend"], n)
        return al_dia(bulto_pendiente(f"PENDIENTE_{V.limpio(nombre)}", tam, V.limpio(nombre).split("_"), forma, False))
    c = bpy.data.collections.new("Objeto · " + nombre); objetos.CATALOGO[nombre]["monta"](c); al_dia(c); estados.en_objeto(list(c.objects)); return c


def con_receta(que, ind):
    """El objeto del catálogo (objetos.py) que es eso, si la librería, que es de antes, aún no lo tiene. Lo dice igual que `valida.py`: ahí una botella «salía», y al montar era una caja a rayas, que además no se revisa (31-12-2026)."""
    import objetos
    n = LB.busca(que, {k: d for k, d in objetos.CATALOGO.items() if k not in ind}); return n if n and (V.limpio(que) == n or LB._cuadra(V.limpio(que), {"caja": LB._caja(del_catalogo(n, ind))})) else None


def ficha_de(nombre, ind):
    """Lo que se sabe de un objeto que alguien va a coger y no está en agarres.py: (cómo se llama, su ficha, los puntos de su malla). Si aún no está modelado, el bulto rayado de su tamaño: se coge igual."""
    import objetos
    n = LB.busca(nombre, ind) or next((k for k, d in objetos.CATALOGO.items() if V.limpio(nombre) in (k, *map(V.limpio, d["palabras"]))), None)
    if not n:
        nombre = re.sub(r"[ _]\d+$", "", nombre); tam, forma = tamano_de({"objeto_id": nombre}); tam = (0.42, 0.32, 0.30) if not TP.mide(nombre) else (tam[2], *sorted(tam[:2])[::-1]) if tam[2] > 1.5 and tam[2] > 1.6 * max(tam[:2]) else tam; n = f"PENDIENTE_{V.limpio(nombre)}"; al_dia(bulto_pendiente(n, tam, V.limpio(nombre).split("_"), forma, False))      # lo alto y estrecho (una escalera, una nevera) se lleva tumbado
    from comun import coords
    c = del_catalogo(n, ind); q = [np.c_[coords(o.data.vertices), np.ones(len(o.data.vertices))] @ np.array(la_pieza(o)).T for o in c.all_objects if o.type == "MESH" and len(o.data.vertices)]; return n, ind.get(n) or objetos.CATALOGO.get(n), np.concatenate(q)[:, :3] if q else None


def suyas(J, manejan):
    """De los objetos del JSON, los que coge alguien: esos los pone manejo.py, que van de unas manos a otras. Devuelve (los demás, ellos)."""
    pide = [n for P in manejan for n in MJ.nombradas(P.hace, P.lleva)]; es = lambda o: any(AG._llano(n) in (AG._llano(o.get("nombre") or ""), AG._llano(o.get("objeto_id") or "")) or AG.busca(n) and AG.busca(n) == AG.busca(o.get("asset") or o.get("objeto_id") or "") for n in pide); return [o for o in J["objetos"] if not es(o)], [o for o in J["objetos"] if es(o)]


def al_bordillo(per, calle):
    """Quién cruza la calle, puesto al borde de una acera y de cara a la otra; y por dónde va a pasar, que tiene que quedar libre: la calzada y luego la otra acera. El de detrás, visto desde la cámara, va un poco por delante: así no lo tapa el otro. (ellos, [(x, y, radio)…])"""
    van = [P for P in per if calle and not P.pos and any(v in MV.VELOCIDAD and "otra" in str(q.get("a")) for v, q in MJ.lee(P.hace or []))]; por = []
    for i, P in enumerate(van): P.sitio, P.giro = (-(calle["medio"] - 0.35) + 0.6 * i, (i - (len(van) - 1) / 2) * 1.1, 0.0), 90.0; por += [(float(u), P.sitio[1], 0.6) for u in np.arange(-calle["medio"], calle["medio"] + 1.2, 0.6)] + [(calle["medio"] + max(0.95, 0.5 * calle["acera"]), P.sitio[1] - float(u), 0.5) for u in np.arange(0, 12, 0.6)]
    return van, por


CRUZANDO = {"lado": 52.0, "gira": -44.0}      # quien cruza una calle: la cámara va con ellos por delante, sin salirse de la calzada, y acaba mirando a lo largo de ella


def en_su_sitio(D, per, S):
    """Dónde empieza cada uno en un sitio con agua, si el JSON no lo dice: quien la cruza, en la otra orilla y de cara; quien está en el muelle, en él; los demás, en seco y de este lado."""
    a = float(D.get("ancho") or 0) / 2; n = len(per); cruza = lambda P: any(v in MV.VELOCIDAD and "otra" in str(q.get("a")) for v, q in MJ.lee(P.hace or [])); van = [P for P in per if cruza(P)]
    for i, P in enumerate(per):
        x = (i - (n - 1) / 2) * 1.55; de = 1.0 if P in van else -1.0
        if D["clase"] == "corre" and D.get("puente") and not D.get("hasta"): k = van.index(P) if P in van else 0; P.sitio = (((0.0 if len(van) < 2 else 0.40 * (-1) ** k) if P in van else x + (2.6 if van else 0)) + float((D["puente"] if isinstance(D["puente"], dict) else {}).get("x") or 0), de * (1.14 * a + (1.45 + 0.95 * (k // 2) if P in van else 0.4)), 0.0)      # por el puente, de dos en dos
        elif D["clase"] == "corre": P.sitio = ((van.index(P) - (len(van) - 1) / 2) * 1.3 if P in van else x + (1.5 if van else 0), de * (a + 1.25), 0.0)
        elif D["clase"] == "quieta": P.sitio = (x, -(1.12 * a + 0.9), 0.0)
        elif D["clase"] == "mar" and D["situacion"] == "rocas": P.sitio = (x * 0.6, 0.0, 0.0)
        else: P.sitio = (x, -1.7 - 0.35 * (i % 2), 0.0)
        if any("por la orilla" in str(q.get("a")) for v, q in MJ.lee(P.hace or [])): P.sitio = (P.sitio[0] - 2.3, P.sitio[1], 0.0)      # para que el camino quede delante de la cámara
        if P.pos: P.sitio = (float(P.pos[0]), float(P.pos[1]), 0.0)
    return [(P.sitio[0], y, 0.62) for P in van for y in np.arange(-a - 1.4, a + 1.5, 0.35)]


def suelo_del(S, sitio):
    """El objeto en que se cava en ese sitio: el del agua, si el sitio es suyo, o el suelo de la escena."""
    return next((o for n in ("Arena", "Rocas", "Orilla") if S.suelo_del_agua and (o := bpy.data.objects.get(n))), None) or FA.suelo_de(sitio)


def suelo_con_agua(D, per, S, avisos):
    """El sitio de un agua que trae su suelo (un arroyo, la orilla…): lo que se pisa pasa a ser el suyo."""
    libre = en_su_sitio(D, per, S); quien = max((P.alto for P in per if P.hace), default=1.7); P = PA.prepara(D, MV.semilla_de(S.id), libre, D.get("calidad") or S.calidad, quien); S.alto, S.honda, S.corriente, S.suelo_propio = P.alto, P.cubre, lambda x, y: P.corriente, True; S.sitios.c += PA.ocupa(P)
    if P.muelle:                                               # con muelle, la gente va en él, salvo que esté dentro del agua o tenga su sitio
        X0, X1, Y0, Y1, _ = P.muelle["caja"]
        for i, q in enumerate(x for x in per if not x.pos and P.clase == "mar" and D["situacion"] == "rocas"): q.sitio = ((X0 + X1) / 2 + 0.45 * (-1) ** i, Y0 + 1.2 + 1.3 * i, 0.0)
    situa(P, D, per, avisos); return P


def situa(A_, D, per, avisos):
    """Quien dice dónde está (`en`: «muelle», «agua», «orilla»), allí; si son varios en lo mismo, uno al lado del otro."""
    van = {}
    for P in per:
        if not P.en or P.pos: continue
        q = A_.sitio(P.en, P.sitio[:2], MJ._hondo(D.get("hasta"), P.alto) if AG._llano(P.en) == "agua" else None)
        if q is None: avisos.append(f"{P.id}: aquí no hay «{P.en}»; se queda donde le toca"); continue
        i = van[P.en] = van.get(P.en, -1) + 1; P.sitio = (float(q[0] + 0.5 * (-1) ** i * (i > 0) * ((i + 1) // 2) * (0.9 if A_.muelle else 1.6)), float(q[1] - (0.9 * i if A_.muelle else 0)), 0.0)
def piernas_de(P, S, total):
    """Las piernas de quien no coge nada, para que el agua las note: lo mismo que se va a mover, antes de moverlo."""
    if not P.plan: return []
    Q, c = P.plan; return PA.piernas_de(MV.cuerpo_entero(Q, c, suelo=HU.Blando(S.alto, S.pisa, c))[1], c, P.id)


def descalzo(P): return not any(x.startswith("calzado|") for x in V.piezas(P.capa))


def huellas_de(per, S, total):
    """Las de todos los que pisan un suelo blando. Devuelve cuántas y lo que suenan."""
    A_ = S.parajes[0] if S.suelo_propio and S.parajes else None; agua = (lambda x, y, f: float(A_.superficie_en(np.array(float(x)), np.array(float(y)), (f - 1) / FPS)) - float(A_.suelo(np.array(float(x)), np.array(float(y))))) if A_ else None; n, s = HU.en_escena([(P.id, *P.plan, descalzo(P)) for P in per if not P.faena], total, S.pisa, agua, [(P.id, P.faena, descalzo(P)) for P in per if P.faena]); n and print("HUELLAS", n); return n, s


def moja(S, per, total, col, esc, avisos, inf):
    """El agua, con todos dentro: la que corre, empuja y salpica, y la ropa hasta donde les llega. Devuelve lo que la cámara no tiene que esquivar."""
    quita, van = [], {}
    for A_ in S.parajes:
        ca = A_.D.get("calidad") or S.calidad; RB_ = RB.monta(A_, coleccion("Agua", col), S, esc, total, ca, None); quita += RB_[0]; van |= RB_[1]
        for P in per:
            if P.rig and (li := A_.lineas.get(P.id)): RB.moja_gente(P.rig, P.id, li, total)
        inf.setdefault("aguas", []).append({"tipo": A_.D["tipo"], "honda": round(float(A_.media.max()), 2) if A_.D.get("situacion") != "abierto" else None, "moja": {k: {l: round(float(v[-1]), 2) for l, v in q.items()} for k, q in A_.lineas.items() if k in {P.id for P in per}}, **({k: A_.D[k] for k in ("estado", "situacion", "ola") if k in A_.D})})
    return quita, van


def se_ve(esc, per, total, asp):
    """Lo que ve cada plano, en tres momentos: (dónde está la cámara, hacia dónde mira, cuánto abre a cada lado por metro, a qué distancia queda el último de los protagonistas); y por dónde anda cada uno de ellos."""
    m = sorted((m for m in esc.timeline_markers if m.camera), key=lambda m: m.frame); m = [(x.frame, x.camera) for x in m] or [(1, esc.camera)] * bool(esc.camera); r, va = [], {P.id: [] for P in per}
    for i, (f, c) in enumerate(m):
        for k in sorted({f, (f + (g := m[i + 1][0] - 1 if i + 1 < len(m) else total)) // 2, g}):
            esc.frame_set(k); dg = bpy.context.evaluated_depsgraph_get(); W = c.evaluated_get(dg).matrix_world; o, d = W.translation, W.to_3x3() @ Vector((0, 0, -1)); lejos = [3.0]
            if np.hypot(d.x, d.y) < 0.2: continue              # desde arriba, a nadie se le tapa
            for P in per: e = P.rig.evaluated_get(dg); q = (e.matrix_world @ e.pose.bones["DEF-spine"].matrix).translation; va[P.id].append((q.x, q.y)); lejos.append(((q.x - o.x) * d.x + (q.y - o.y) * d.y) / np.hypot(d.x, d.y))
            r.append(((o.x, o.y), (d.x, d.y), 18.0 / c.data.lens * min(1.0, asp), max(lejos)))
    return r, [(a, b) for q in va.values() for a, b in zip(q, q[1:])]


def de_fondo(M, avisos):
    """Los ocho cuerpos de la multitud, tal como los pide `fabrica`; y si van de baño."""
    como = RP.de_la_multitud(M, avisos); return [(*V.personaje(x, base(x["libreria_base"], avisos, "extra")[0], avisos if n < 2 else []), [], True) for n in range(V.ARQUETIPOS) for x in [V.arquetipo(n, como[n])]], any((q or {}).get("ropa", {}).get("estilo") in ("bano", "bikini", "surf") for q in como)


def multitud(J, lib, extras_, col, S, avisos, inf, estado0, vistas=(), pasan=(), de_bano=False):
    """Los extras: un punto por persona, con lo que dicta su semilla (cuerpo, postura, altura, giro, tono), y Geometry Nodes los pone y los mece un poco sobre los pies: nadie se está del todo quieto."""
    M = J["multitud"]; n = int(np.clip(M.get("cantidad", 30), 1, 400)); a, b = (list(M.get("rango_seeds") or [1000, 2000]) + [2000])[:2]; az = np.random.default_rng(int(a)); sem = az.choice(np.arange(a, max(b, a + n)), n, replace=False); va = coleccion("Extras_variantes", col); k = 0
    for ruta in extras_:
        for i in range(len(EX.POSTURAS)): c = enlazada(ruta, f"x{ruta.stem}_{i}"); h = bpy.data.collections.new(f"v{k:03d}"); h.children.link(c); va.children.link(h); k += 1
    P, A = [], {q: [] for q in ("variante", "giro_z", "altura", "semilla", "estado_barro", "estado_mojado", "estado_polvo")}; zona = M.get("zona") or ([-8, 8, -7.5, 1.8] if S.techo and S.techo >= 0 else None); A_ = S.parajes[0] if S.parajes else None; hasta = 0.45 if de_bano else 0.0
    def libre(x, y): h = float(S.honda(x, y)) if S.honda else 0.0; return S.sitios.libre(x, y, 0.34) and (0.02 < h <= hasta or A_ is None or bool(A_.seco(x, y))) and (S.calle is None or not J["maquinas"] or abs(x) > S.calle["medio"] + 0.3)
    van = GT.sitios(n, az, vistas, libre, zona, pasan); perd = n - len(van); miran = np.mean([q for c in pasan for q in c], 0) if pasan and M.get("miran") == "a ellos" else None
    for s, (x, y) in zip(sem, van):
        e = V.extra(int(s), len(EX.POSTURAS)); P.append((x, y, S.alto(x, y) - (0.9 * HU.SUELOS[q]["hondo"] if S.pisa and (q := S.pisa(x, y)) else 0.0))); A["variante"].append(e["cuerpo"] * len(EX.POSTURAS) + e["postura"]); A["giro_z"].append(np.radians(20) * e["giro"] + np.arctan2(miran[0] - x, y - miran[1]) if miran is not None else np.radians(60 if zona else 170) * e["giro"] + np.arctan2(x, y + 9) * -0.6); A["altura"].append(e["altura"]); A["semilla"].append(e["tono"])
        for q in ("barro", "mojado", "polvo"): v = estado0.get(q, 0); A["estado_" + q].append(min(1, v * e["estado"]))
    if perd: avisos.append(f"multitud: {perd} de {n} no caben {'en la zona' if zona else 'donde se ven'} sin pisarse ni ponerse delante")
    o = malla("Multitud", P, [], col); [o.data.attributes.new(q, "FLOAT", "POINT").data.foreach_set("value", np.array(v, np.float32)) for q, v in A.items()]; g = bpy.data.node_groups.new("Extras", "GeometryNodeTree"); g.is_modifier = True; g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); q = nodos(g); at = lambda x: q("GeometryNodeInputNamedAttribute", data_type="FLOAT", _ent={"Name": x}).outputs[0]; mt = lambda op, a, b=0.0: q("ShaderNodeMath", operation=op, _ent={0: a, 1: b}).outputs[0]
    mece = lambda cuanto, hz, k: mt("MULTIPLY", mt("SINE", mt("MULTIPLY", mt("ADD", mt("MULTIPLY", q("GeometryNodeInputSceneTime").outputs["Seconds"], hz), mt("MULTIPLY", at("semilla"), k)), 2 * np.pi)), cuanto)      # cada uno a su aire: su fase sale de su semilla
    i = q("GeometryNodeInstanceOnPoints", _ent={"Points": q("GeometryNodeMeshToPoints", _ent={"Mesh": q("NodeGroupInput").outputs[0]}).outputs[0], "Instance": q("GeometryNodeCollectionInfo", _ent={"Collection": va, "Separate Children": True, "Reset Children": True}).outputs[0], "Pick Instance": True, "Instance Index": q("FunctionNodeFloatToInt", _ent={0: at("variante")}).outputs[0], "Rotation": q("ShaderNodeCombineXYZ", _ent={"X": mece(0.011, 0.19, 7.0), "Y": mece(0.014, 0.13, 11.0), "Z": at("giro_z")}).outputs[0], "Scale": at("altura")}); x = q("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="INSTANCE", _ent={"Geometry": i.outputs[0], "Name": "en_multitud", "Value": 1.0}).outputs[0]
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
    t0 = time.monotonic(); avisos, inf = [], {"objetos": [], "personajes": [], "nuevos": [], "acciones": {}}; crudo = json.loads(Path(ruta).read_text(encoding="utf-8")); J = PD.lee(ruta, avisos, sitios=MM.sitio_aprobado); va = VA.valida(str(ruta), lib); inf["validacion"] = {k: va[k] for k in ("veredicto", "cuentas", "por_modelar", "atajos", "variacion")} | {"no": [f"{c['que']}: {c['con']}" for c in va["cosas"] if c["estado"] == "no"]}; print("VALIDACIÓN", va["veredicto"]); no_sabe = [tuple(x) for x in J.pop("_pendientes", None) or []]; mira = J.pop("memoria", None) is not False and mira; M = MM.DeEscena(J["escena_id"], lib); inf["escena_id"] = J["escena_id"]; ind = LB.indice(lib)
    if not ind: print("LIBRERÍA vacía: hago los objetos"); subprocess.run([bpy.app.binary_path, "-b", "--python-exit-code", "3", "--python", str(AQUI / "libreria.py"), "--", str(lib)], check=True, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL); ind = LB.indice(lib)
    sucio = validado(crudo, J, avisos, inf) if mira or isinstance(J.get("plantilla"), str) else {}; con, hora, fuerza = CL.lee(J["escenario"].get("clima") or {}, avisos); llueve = fuerza if con in ("lluvia", "tormenta") else 0.0; su = J["superficie"]; barro, charcos = (float(np.clip(su.get(k, 0) or 0, 0, 1)) for k in ("barro_en_piso", "charcos")); estado0 = {"barro": 0.75 * barro, "mojado": 0.85 * llueve, "polvo": 0.0 if llueve or J.get("_lugar") else 0.25 * (barro == 0 and V.limpio(su.get("tipo", "")).startswith("tierra")), **sucio}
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
        if (p.get("_sobre") or {}).get("sobre") == "ola" and "mojado" not in (p.get("estado") or {}): est["mojado"] = 0.7      # quien surfea viene del agua
        ex, di = p.get("expresion") or [], p.get("dice") or []; ex = [(0, ex)] if isinstance(ex, str) else list(ex)
        for x in list(ex):
            try: AT.expresion(x[1])
            except ValueError as e: avisos.append(f"{pid}: {e}"); ex.remove(x)      # una expresión rara no tira la escena
        di = [(0.5, di)] if isinstance(di, str) else [(0, di)] if di and isinstance(di[0], dict) else di      # un texto, las palabras de la voz (palabras.json) o varias cosas, cada una con su segundo
        P = SimpleNamespace(id=pid, capa=q["capa"], animo=animo, ordenes=orden, gestos=ges, caras=ex, dichos=di if p.get("habla", True) is not False else [], miradas=miradas(p), hacia=p.get("hacia"), libre=not {"rotacion_z", "rotacion_y", "hacia"} & p.keys(), idioma=str(p.get("idioma") or J.get("idioma") or ""), accion=ac, postura=po, trabajo=p.get("trabajo") if ac == "esperar" else None, faena=None, jefe=None, ayudan=[], rig=None, hace=hace_de(p, avisos, pid), lleva=p.get("lleva"), mano=p.get("mano"), en=p.get("en"), maneja=False, grupo=p.get("_grupo"), charla=bool(p.get("_charla")), con=None, desvio=(0.0, 0.0), sobre=p.get("_sobre"), apoyo=None, objeto=None, info=None, giro=float(p.get("rotacion_z", p.get("rotacion_y", 0)) or 0), pos=p.get("posicion"), estado=est, carga=None); per.append(P); pedidos.append((q["cuerpo"], q["capa"], [ac] if ac in AC.HERRAMIENTA else [], False)); inf["personajes"].append({"id": pid, "tipo": q["tipo"], "base": q["base"], "cuerpo": V.huella(q["cuerpo"]), "seed": q["seed"], "recurrente": q["recurrente"], "lleva": V.piezas(q["capa"]), "capa": q["capa"], "accion": ac, "actuacion": animo, "estado": est, **({"principal": q["principal"]} if q["tipo"] == "fijo" else {"de_memoria": True} if q["memoria"] else {})}); inf["acciones"][pid] = pedidos[-1][2]
    en_grupo(per, avisos); clave = MM.huella(J, [[q["cuerpo"], q["capa"]] for _, q in gente], [LB.busca(o.get("asset") or o.get("objeto_id") or "", ind) for o in J["objetos"]], M.otra_vez(), CODIGO, lo_aprendido(mira, J))
    if mira and (r := MM.escena_igual(clave)) and (F := recupera(r, sal, J["escena_id"], t0)): Rep.guarda(); return F
    mul = bool(J["multitud"].get("activa")); print(f"PERSONAJES {len(per)}" + (f" y {V.ARQUETIPOS} cuerpos de extras" if mul else "")); Rep.guarda(); arq, de_bano = de_fondo(J["multitud"], avisos) if mul else ([], False); hizo = {}; hechos = fabrica(pedidos + arq, lib, piezas, hizo); inf["segundos_personajes"] = round(time.monotonic() - t0, 1)
    for P, b in zip(per, hechos): P.blend = b
    # 2. la escena, guardada antes de enlazar: así las rutas quedan relativas
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; esc = bpy.context.scene; F = sal / f"{J['escena_id']}.blend"; bpy.ops.wm.save_as_mainfile(filepath=str(F)); w, h, total = salida(esc, J, J["camara"].get("duracion_segundos"), avisos, False); libre = not (J["salida"].get("duracion_segundos") or J["camara"].get("duracion_segundos")); esc.frame_start, esc.frame_end = 1, total; az = np.random.default_rng(int.from_bytes(J["escena_id"].encode()[-6:], "little") + 7919 * M.otra_vez()); C = {n: coleccion(n) for n in ("Escenario", "Objetos", "Reparto", "Clima", "Camaras")}
    S = SimpleNamespace(az=az, sol=CL.HORAS[hora][0], suelo_del_agua=None, no_sabe=no_sabe, aprobado=aprobados() if mira else None, ocupa=[], mirada=[], sin_sitio=[], pasos=[], sin_hierba=[], hierba_baja=[], nevado=False, que_suelo=None, descrito=False, calle=None, pendientes=[], asientos={}, sentados=set(), raso=bool(J.get("_lugar")), alto=lambda x, y: 0.0, pisa=None, techo=None, suelo_propio=False, ind=ind, sitios=Sitios(), llano=[], cortes=[float(q["de"]) for q in J["camara"].get("planos") or [] if isinstance(q, dict) and isinstance(q.get("de"), (int, float))]); van, su0, faltan = MO.elige(J["escenario"].get("tipo", "obra"), J["escenario"].get("modulos"), avisos); inf["modulos"] = van
    for q in faltan: J["objetos"].append({"objeto_id": q, "categoria": "escenario"}); avisos.append(f"módulo «{q}»: no existe; lo busco como objeto o lo dejo pendiente")
    aguas = PA.lee(J, avisos); manejan = quienes_manejan(per); S.id, S.calidad, S.parajes, S.manejo, S.honda, S.corriente = J["escena_id"], V.limpio(J["salida"].get("calidad") or "normal"), [], None, None, None; S.calidad = S.calidad if S.calidad in PA.CALIDAD else "normal"; J["objetos"], cogidos = suyas(J, manejan) if manejan else (J["objetos"], []); tapados = []
    if suya := next((D for D in aguas if PA.trae_suelo(D)), None):      # un arroyo, el mar…: el sitio lo pone el agua, y hay que saber cuánto mide quien se mete
        if van and J["escenario"].get("modulos"): avisos.append(f"con «{suya['tipo']}», el suelo y lo de alrededor son los suyos: {', '.join(van)} se queda fuera")
        ts = V.limpio(su.get("tipo") or ""); ts and suya.setdefault("alrededor", SUPERFICIE.get(ts, ts)); S.descrito = bool(J.get("_lugar") and (J["_lugar"]["plantas"] or J["_lugar"]["obras"]))
        [avisos.append(f"«{D['tipo']}» y «{suya['tipo']}» traen cada uno su suelo: solo sale «{suya['tipo']}»") for D in aguas if D is not suya and PA.trae_suelo(D)]; van = inf["modulos"] = []; [setattr(P, "sitio", (0.0, 0.0, 0.0)) for P in per]; reparto(per, C["Reparto"], total, tapados); S.parajes.append(suelo_con_agua(suya, [P for P in per if not EQ.flota(P.sobre)], S, avisos))
    flotan = [{**o, "_al_agua": True} for o in J["objetos"] if va_al_agua(o, aguas, S)]; ya = {o["objeto_id"] for o in flotan if o.get("objeto_id")}; J["objetos"] = flotan + [{**o, "_va": True} if o.get("velocidad") and not o.get("_lleva") and not o.get("asignado_a_personaje") else o for o in J["objetos"] if o.get("objeto_id") not in ya]
    # primero, lo que el JSON coloca con números; luego los personajes, y el decorado se aparta de todos
    obj = resuelve_objetos({"objetos": [o for o in J["objetos"] if o.get("posicion") or o.get("asignado_a_personaje")]}, ind, S, C["Objetos"], avisos, inf, sal, estado0)
    turnos = [(float(t), str(k)) for t, k in J["acto"].get("turnos") or []]; charla = len(per) > 1 and sum(P.id in {k for _, k in turnos} for P in per) > 0      # hablan entre ellos: juntos, y de cara
    cavan = [(P.id, W) for P in per if P.trabajo and not P.jefe and not P.pos and not P.giro and (W := TR.lee(P.trabajo, None, MV.semilla_de(P.id), aprobado=S.aprobado))["verbo"]]; fila = dict(zip([k for k, _ in cavan], FA.en_fila([W for _, W in cavan]))) if len(cavan) > 1 else {}; maq = maquinas_de(J, per, S, avisos)      # a cada uno, su trozo de suelo
    S.calle = LU.calle(J.get("_lugar")) if not suya else None; S.giro_sol = CL.por_la_calle(S.calle, S.sol) if S.calle else CL.GIRO; cruzan, por = al_bordillo(per, S.calle); S.sitios.c += por
    van_ = sueltos(per, {k for _, k in turnos}); sientan = [P for P in per if not EQ.flota(P.sobre) and P.hace and AS.primera(P.hace)[0]]; tierra = [P for P in per if not EQ.flota(P.sobre) and P.id not in {q.id for q in (*van_, *sientan)}]      # a quien lleva el agua, su sitio se lo da ella; y quien no tiene nada que hacer se pone después, alrededor
    pandas = {id(P): q for q in andan_juntos(tierra, {k for _, k in turnos}) for P in q}; caja = (getattr(S.parajes[0], "muelle", None) or {}).get("caja") if S.parajes else None; seco = lambda x, y: bool(S.parajes[0].seco(x, y)) or bool(caja) and caja[0] + 0.25 < x < caja[1] - 0.25 and caja[2] < y < caja[3]
    sienta = lambda: obj.update(asienta(sientan, J, ind, S, C["Objetos"], avisos, inf, sal, estado0, total / FPS, seco if suya else None, charla)); antes = not any(P.trabajo for P in tierra); sientan and antes and sienta()      # quien se sienta, en medio; salvo que otro esté trabajando el suelo
    for i, P in enumerate(tierra):
        if P.jefe or P.con: continue
        if q := pandas.get(id(P)):                             # quien va con otros, con ellos
            r = 0.40 * min(3, len(q)) + 0.25; c = np.mean([o.sitio[:2] for o in q], 0) if suya or P in cruzan else S.sitios.busca((i + (len(q) - 1) / 2 - (len(tierra) - 1) / 2) * 1.7 if len(q) < len(tierra) else 0.0, 0.0, r)
            if pon_juntos(q, float(c[0]), float(c[1]), r, S, total / FPS, seco if suya else None): continue
        x, y = P.sitio[:2] if suya or P in cruzan else P.pos[:2] if isinstance(P.pos, list) and len(P.pos) >= 2 else S.sitios.busca(fila.get(P.id, (i - (len(tierra) - 1) / 2) * (1.0 if charla else 1.7)), 0.0, 1.9 if len(tierra) == 1 else 0.45 if charla else 0.95); P.sitio = (float(x), float(y), 0.0); S.sitios.c.append((x, y, 0.5 if charla else 1.0)); S.llano.append((x, y, 1.6)); P.accion in MV.VELOCIDAD and deja_paso(S, (x, y), P.giro, P.accion, total / FPS)
    sientan and not antes and sienta()
    S.corros = en_corros(van_, per, S, bool(suya), w / h, total / FPS)
    for P in per:                                              # si son varios en lo mismo, todos juntos, y el grupo en medio
        if P.ayudan and TR.lee(P.trabajo, None, MV.semilla_de(P.id), aprobado=S.aprobado)["verbo"]:
            se_junta(P, S); xs = np.array([o.sitio[:2] for o in (P, *P.ayudan)]); c = (xs.min(0) + xs.max(0)) / 2 - P.sitio[:2]
            if not P.pos and not suya: P.sitio = (float(P.sitio[0] - c[0]), float(P.sitio[1] - c[1]), 0.0); se_junta(P, S)
            S.sitios.c += [(*o.sitio[:2], 1.0) for o in P.ayudan]; S.llano += [(*o.sitio[:2], 1.6) for o in P.ayudan]
    for P in per:                                              # hacia quién tiene el cuerpo: de tres cuartos, para que se le vea la cara
        o = next((o for o in per if P.hacia and o is not P and V.limpio(o.id) == V.limpio(str(P.hacia))), None) or (min((o for o in per if o is not P), key=lambda o: np.hypot(o.sitio[0] - P.sitio[0], o.sitio[1] - P.sitio[1])) if charla and P.libre and P.accion == "esperar" and not P.ordenes else None)
        if P.id in S.sentados: o = None                        # mira a donde su asiento
        elif o: P.giro = float(np.clip(MV._grados(np.subtract(o.sitio[:2], P.sitio[:2])), -145, 145) * 0.46)
        elif P.hacia: avisos.append(f"{P.id}: «{P.hacia}» no está en la escena; no se gira")
        if P.trabajo:                                          # el suelo que va a levantar y donde lo va a echar, libre
            a = np.radians(P.giro); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); W = TR.lee(P.trabajo, None, MV.semilla_de(P.id), aprobado=S.aprobado); cava = [(*(R @ [x, y] + P.sitio[:2]), r) for x, y, r in FA.zona(W, n=1 + len(P.ayudan))] if W["verbo"] and not P.jefe else []; S.sitios.c += cava; S.hierba_baja += cava
        if P.miradas is None: P.miradas = AT.se_miran(P.id, turnos, {o.id: o.sitio[:2] for o in per}) if charla else []
    def pon_decorado(n, p, giro=0, escala=1):
        if (k := LU.planta(n)) and not (n in ind and ind[n].get("propio")): x, y = S.sitios.busca(*p, 0.8 * escala); S.sitios.c.append((x, y, 0.8 * escala)); S.vivero = getattr(S, "vivero", None) or PJ.Vivero(C["Escenario"], MV.semilla_de(S.id)); return S.vivero.planta(k, x, y, S.alto(x, y), escala * float(np.mean(LU.PLANTAS[k]["alto"])), giro)
        q = np.array(ind[n]["caja"]) if n in ind and ind[n].get("caja") else np.array([[-0.5] * 3, [0.5] * 3]); r = float(np.hypot(*np.ptp(q[:, :2], axis=0)) * 0.40 * escala); x, y = S.sitios.busca(*p, r)
        if n not in ind: return avisos.append(f"decorado «{n}»: falta en la librería")
        S.sitios.c.append((x, y, r)); S.llano.append((x, y, r * 0.8)); e = pon("Decorado_" + n, C["Escenario"], enlazada(ind[n]["blend"], n), (x, y, S.alto(x, y)), giro, escala); [e.__setitem__("estado_" + k, float(v)) for k, v in estado0.items()]
    if (q := tierra or sientan or [P for P in per if P.id in S.corros]): S.sitios.c.append((q[0].sitio[0], q[0].sitio[1], 2.3))
    if S.suelo_propio and S.parajes and (tierra or sientan) and not S.calle: S.giro_sol = CL.sin_sombra(S.parajes[0].alto, [P.sitio for P in tierra + sientan], S.sol)      # junto a una cascada, su ribazo les quitaba el sol
    S.pon = pon_decorado
    for m in van: MO.MODULOS[m][0](coleccion("Modulo_" + m, C["Escenario"]), S)
    sin = {"objetos": [o for o in J["objetos"] if not (o.get("posicion") or o.get("asignado_a_personaje"))]}; obj |= resuelve_objetos(sin, ind, S, C["Objetos"], avisos, inf, sal, estado0); apunta_pendientes(sal, S.pendientes)
    sitio, mar_ = J.get("_lugar"), bool(suya and suya["clase"] == "mar" and S.parajes[0].otra is None); alta = mar_ and suya["situacion"] == "abierto"; ts = V.limpio(su.get("tipo") or su0); ts = SUPERFICIE.get(ts, ts); S.que_suelo, S.nevado = ts, ts == "nieve" and "interior" not in van
    if sitio and sitio.get("camino"):                          # antes que nada: donde hay camino no crece nada
        rumbo = lambda P: P.giro + MV.RUMBO.get(P.accion, 0) if P.accion in MV.VELOCIDAD else P.giro if P.id in {q.id for q in manejan} and any(v in MV.VELOCIDAD for v, _ in MJ.lee(P.hace or [])) else None
        if S.suelo_propio or S.calle: avisos.append("el camino no sale: aquí el suelo lo trae el agua" if S.suelo_propio else "en una calle no hay otro camino que la calle")
        else: S.camino = PJ.camino(sitio, S, [(*P.sitio[:2], rumbo(P), MV.vel_de(P.accion, None if isinstance(P.animo, list) else P.animo, 1.0) if P.accion in MV.VELOCIDAD else 0.6) for P in per], total / FPS)
    plan = PJ.piensa(sitio, S, MV.semilla_de(S.id), mar_) if sitio and not alta else []      # lo que se describe del sitio: dónde va cada cosa, antes de que haya suelo
    if sitio and alta and (sitio["obras"] or sitio["plantas"]): avisos.append("en mar abierto no hay dónde poner lo que se describe del sitio; queda el mar")
    rodea = sitio or (PJ.CAMPO if "huerto" in van and not suya and not S.suelo_propio else None)
    if S.suelo_propio:
        if (llueve or charcos) and "interior" not in van: [CL.moja(bpy.data.materials[n], charcos or 0.4 * llueve, max(llueve, 0.5 * charcos)) for n in {"Losa", "Asfalto", "Piedra", "Tierra", *(m.name for m in CL.a_la_intemperie() if CL.es_madera(m))} if n in bpy.data.materials]
    else:
        if ts not in CL.SUELOS: avisos.append(f"superficie «{su.get('tipo')}»: no la conozco; queda {su0}"); ts = su0
        S.llano += [(x, y, r) for x, y, r in S.sitios.c]; o, S.alto = CL.suelo(C["Escenario"], ts, charcos or 0.5 * llueve, barro, llueve, az, S.llano, PJ.relieve(rodea, MV.semilla_de(S.id)) if rodea else None, S.sol if rodea else None, S.giro_sol, getattr(S, "camino", None))
        if S.calle: PJ.aceras(sitio, C["Escenario"], S, llueve); m = S.calle["medio"] + 0.30; [S.pon("poste", (s * m, y), -90 * s) for s, y in ((-1, 5.5), (1, 15.0), (-1, 25.0), (1, 36.0)) if S.calle["alta"]]
    S.pisa = HU.que_se_pisa(ts, charcos or 0.5 * llueve, barro, S.parajes[0] if S.suelo_propio and S.parajes else None, RB.de_que) if "interior" not in van else None      # dónde se hunden los pies
    CL.cielo(esc, C["Clima"], con, hora, fuerza, (J["escenario"].get("clima") or {}).get("hdri"), lib, avisos, inf, S.giro_sol); esc.view_settings.exposure += CL.abre(con, hora, fuerza); suya and suya["clase"] == "mar" and [bpy.data.objects.remove(o, do_unlink=True) for o in list(C["Clima"].objects) if o.name.startswith("Bruma")]; quita = [o for o in C["Clima"].objects if o.type == "MESH"]      # la del mar la pone él, que llega al horizonte
    cae = None if "interior" in van else CL.lluvia(esc, C["Clima"], fuerza, S.techo, az) if llueve else CL.nevada(esc, C["Clima"], fuerza, S.techo, az) if con == "nevada" else None; quita += [cae] * bool(cae)
    # 3. el reparto, lo que hace, y las cámaras
    if not suya: reparto(per, C["Reparto"], total, tapados)
    anda_ = any(P.accion in MV.VELOCIDAD or any(v in MV.VELOCIDAD for v, _ in MJ.lee(P.hace or [])) for P in per)
    for D in (D for D in aguas if D["clase"] == "sube"): S.calle and not D.get("hacia") and D.__setitem__("hacia", "camara"); D.get("hasta") and anda_ and D.get("ya") is None and D.__setitem__("ya", 0.8)      # por una calle, el agua baja por ella; y quien va «con el agua por los tobillos» ya la tiene cuando echa a andar
    fijas = []; S.parajes += [PA.prepara(D, MV.semilla_de(S.id) + 7 * i, (), D.get("calidad") or S.calidad, max((P.alto for P in per), default=1.7), S.alto) for i, D in enumerate(aguas) if not PA.trae_suelo(D)]
    if S.parajes and not suya: A_ = S.parajes[0]; S.honda, S.corriente = A_.cubre, lambda x, y: A_.corriente; situa(A_, A_.D, per, avisos)
    for P in per: P.sitio = (*P.sitio[:2], S.alto(*P.sitio[:2]))
    for P in per: P.ayudan and P.faena is None and TR.lee(P.trabajo, None, MV.semilla_de(P.id), aprobado=S.aprobado)["verbo"] and se_junta(P, S)      # ahora que se sabe lo que miden
    for P in per: P.rig.location = P.sitio; P.rig.rotation_euler.z = np.radians(P.giro)
    if suya and S.parajes: S.suelo_del_agua = lambda x, y, s=S.parajes[0].suelo: s(np.asarray(x, float), np.asarray(y, float))
    if manejan:                                                # los que cogen, llevan, llenan o dan: todos a la vez, y si nadie dice cuánto dura, lo que haga falta
        el_mundo = PA.mundo(S.parajes[0]) if S.parajes else MJ.mundo(S.alto); el_mundo.pisa, el_mundo.asientos, el_mundo.minimo = S.pisa, S.asientos, 5.5 if len(per) > len(manejan) else 4.0      # con alguien mirando, que dé tiempo a que se le vea
        sabe = el_mundo.sitios; el_mundo.sitios = lambda n, p, ho=None: r if (r := sabe(n, p, ho)) is not None else PJ.en_la_calle(S, n, p, el_mundo.tramo)
        D = S.manejo = MJ.de_escena(manejan, cogidos, el_mundo, None if libre else total / FPS, avisos, lambda n: ficha_de(n, ind)); S.no_sabe += [("objeto", n) for n, c in D.cosas.items() if c.d.get("calculado")]
        if libre: total = D.n; esc.frame_end = total
        for P in manejan: P.plan, P.suyas, P.fija = (D.gente[P.id].Q, D.gente[P.id].c), {k: v for k, v in obj.items() if v[1].get("asignado_a_personaje") == P.id and HUESO.get(V.limpio(v[1].get("constraint") or ""), ("R",))[0] is None}, []; [P.rig.pose.bones["thigh_parent." + l].__setitem__("IK_Stretch", 0.0) for l in "LR"]
    for P in per: P.maneja or planea(P, obj, C["Objetos"], S, total, avisos, inf)
    if flotan and S.parajes: echa_al_agua(flotan, obj, S, ind, avisos)
    if S.parajes:
        pi = [x for P in per for x in (PA.piernas_de(S.manejo.gente[P.id].S.info, P.plan[1], P.id) if P.maneja else [] if EQ.flota(P.sobre) else piernas_de(P, S, total))] + (MJ.en_el_agua(S.manejo) if S.manejo else []); [(setattr(A_, "llueve", llueve), PA.vive(A_, total, pi, PA.sueltas_de(A_, avisos), A_.D.get("calidad") or S.calidad)) for A_ in S.parajes]
        if S.manejo: MJ.a_nivel(S.manejo, lambda x, y, f: AL.altura(S.parajes[0].A, x, y, f))
    EQ.de_escena(per, obj, S, total, MV.semilla_de(S.id), avisos, cabe); se_mueven(J["objetos"], obj, S, per, total)      # quien va encima de algo: por dónde lo lleva; y las cosas que pasan
    for P in sorted(per, key=lambda P: P.jefe is not None): actua(P, per, S, total, avisos); fijas += P.fija
    if S.manejo: [MJ.monta(S.manejo, P.id, P.rig, P.cosas, P.info["bolsa"]) for P in manejan]; cosas = MJ.pon_cosas(S.manejo, lambda n: del_catalogo(n, ind), C["Objetos"]); ["estado_" + k in e or e.__setitem__("estado_" + k, float(v)) for e in cosas.values() for k, v in estado0.items()]; inf["manejo"] = MJ.dicho(S.manejo)
    if S.parajes: q, flotan = moja(S, per, total, C["Escenario"], esc, avisos, inf); quita += q; obj |= {n: (o, {}, None) for n, o in flotan.items()}
    if S.corros: inf["corros"] = CO.dicho(S.corros)
    if any(P.apoyo for P in per): quita += EQ.monta(per, S, C["Escenario"], total, esc); inf["apoyos"] = json.loads(esc["apoyos"])
    if rodea and not alta: quita += PJ.monta(rodea, plan, C["Escenario"], S, MV.semilla_de(S.id), mar_, enlazada, bool(sitio) and ts == "hierba" and not S.suelo_propio)
    if sitio and not alta: inf["lugar"] = PJ.dicho(sitio, plan, avisos)
    if S.nevado: CL.nieva_en(C["Escenario"])
    for m in maq:                                              # las máquinas: su terreno, y sus piezas moviéndose
        m.sitio = (*m.sitio[:2], S.alto(*m.sitio[:2])); suelo_ = suelo_del(S, m.sitio); m.D = MAQUINAS[m.que].prepara(m.W, total / FPS, FA.altura_en(S.suelo_del_agua, suelo_, m.sitio, m.giro), [c for c in S.cortes if c > 0] if S.cortes else None, S.calidad); avisos += [f"{m.id}: {x}" for x in m.D.avisos]; MAQUINAS[m.que].monta(m.D, coleccion("Trabajo"), m.id, m.sitio, m.giro, suelo_); inf.setdefault("trabajos", {})[m.id] = MAQUINAS[m.que].dicho(m.D); print("TRABAJA", m.id, json.dumps(m.D.cuentas, ensure_ascii=False))
    for P in sorted((P for P in per if P.faena), key=lambda P: P.jefe is not None):                      # la herramienta, el hoyo, el montón y los terrones
        P.faena.suelo = P.faena.suelo or suelo_del(S, P.sitio); FA.monta(P.faena, P.rig, P.cosas, lambda n, *a: del_catalogo(n, ind, *a), coleccion("Trabajo"), P.id, P.info["bolsa"]); inf.setdefault("trabajos", {})[P.id] = FA.dicho(P.faena); getattr(P.faena, "falta", None) and (inf["objetos"].append({"id": P.faena.falta, "estado": "pendiente"}), avisos.append(f"{P.id}: «{P.faena.falta}» aún no está modelado: lo que desentierra es su bulto rayado")); P.faena.W["plantilla"] and print(f"MEMORIA trabajo «{P.faena.W['plantilla']}», ya validado"); print("TRABAJA", P.id, json.dumps(P.faena.cuentas, ensure_ascii=False))
    if S.pisa: inf["huellas"], S.pasos = huellas_de([P for P in per if P.plan and not P.sobre], S, total)
    if q := RE.peina(esc, [(P.id, P.rig) for P in per], total, S.alto): inf["melenas"] = q      # el pelo suelto, con su peso y su inercia
    if cae and (J["escenario"].get("clima") or {}).get("gotas", True):      # la ropa, mojada gota a gota; a quien el JSON le dice cuánto lo está, se le suma. Quien va seco, seco
        dicho = {P.id: P.estado["mojado"] for P, (p, _) in zip(per, gente) if "mojado" in (p.get("estado") or (p["ropa"].get("estado") if isinstance(p.get("ropa"), dict) else None) or {})}
        hechas, inf["gotas"] = GO.en_ropa(esc, C["Clima"], [(P.id, P.rig) for P in per if dicho.get(P.id, 1) not in (0, 0.0)], np.full(total, llueve), semilla=MV.semilla_de(J["escena_id"]), base={k: None if isinstance(v, list) else float(v) for k, v in dicho.items()}, quita=[cae]); quita += hechas
    bpy.ops.wm.save_as_mainfile(filepath=str(F)); mias = []
    for P in per:
        if P.carga: mias += tierra_en_la_pala(P, C["Objetos"], total, az, S)
    modos = []
    for q in J["camara"].get("secuencia") or ["orbital_360" if V.limpio(J["camara"].get("modo", "")) == "dinamica" else "estatica"]:
        n = V.limpio(q); n = K.SINONIMOS.get(n, n)
        if n in K.MODOS: modos.append(n)
        else: avisos.append(f"cámara «{q}»: no la conozco; va una estática"); modos.append("estatica")
    if per: foco, alto, gi = per[0].rig, per[0].alto, np.radians(per[0].giro)
    else: foco, alto, gi = objeto("Foco", None, C["Camaras"]), 1.7, 0.0
    ocultos = [o for o in C["Reparto"].all_objects if o not in quita and o.type != "ARMATURE"] + [bpy.data.objects[f[0]] for f in fijas] + [x.cosa for P in per for x in getattr(P, "llevan", ())] + [P.objeto for P in per if P.apoyo] + [o for o in C["Objetos"].objects if o.name.startswith(("Terron", "Tierra_removida", "Monton_")) or S.manejo and o.name.split(" · ")[0] in S.manejo.cosas] + (list(bpy.data.collections["Trabajo"].objects) if "Trabajo" in bpy.data.collections else []); tra = sorted((P for P in per if P.faena), key=lambda P: P.jefe is not None)
    al_ras = (lambda x, y: max([float(S.alto(x, y)) + 0.22] + [z for A_ in S.parajes if (z := A_.sobre_el_agua(x, y)) is not None])) if S.parajes or sitio else None      # la cámara, nunca debajo del agua ni dentro de una ladera
    if maq and not J["camara"].get("planos") and not J["camara"].get("secuencia") and not J["camara"].get("modo") and not tra: J["camara"]["planos"] = MAQUINAS[maq[0].que].planos(maq[0].D, maq[0].id, w / h, maq[0].sitio, maq[0].giro)      # se mira a la máquina
    if (per or maq) and (J["camara"].get("planos") or J["acto"] or (tra or S.manejo or S.corros or any(P.apoyo or P.con for P in per) or crudo.get("indicacion") and any(P.accion in MV.VELOCIDAD for P in per)) and not J["camara"].get("secuencia") and not J["camara"].get("modo")):       # los de un vídeo, corte a corte (encuadre.py); si nadie los pide, a quien trabaja o a quien habla
        G = {P.id: P for P in per}; pl = J["camara"].get("planos")
        if not pl and tra:
            with EN.despejado(esc, G, quita + ocultos) as libre: pl = FA.planos(tra[0].faena, tra[0].id, w / h, [(P.faena, P.id) for P in tra[1:]], libre)
        if not pl and not S.manejo and not turnos and (van_a := [P.id for P in max((q for q in [next((P.con for P in per if P.con), []), [P for P in per if P.accion in MV.VELOCIDAD and not P.apoyo]]), key=len)]) and not any(P.apoyo for P in per) and (2 * len(van_a) > len(per) or not S.corros): pl = CO.planos_andando(van_a, total / FPS)      # si solo pasea uno del grupo, se mira al grupo
        if not pl and S.manejo and not turnos: pl = MJ.con_todos(MJ.planos(S.manejo, total, w / h, S.parajes[0] if S.parajes else None), [P.id for P in per if not P.apoyo][:6], total / FPS)
        if pl and cruzan and not J["camara"].get("planos"): pl[0] = {**pl[0], **CRUZANDO}
        if not pl and not turnos:                              # los que están, y luego a quien va encima de algo
            P, T = next((P for P in per if P.apoyo), None), total / FPS; estan = [P.id for P in per if not P.apoyo]; hasta = T if not P else 0.42 * T * bool(estan); pl = CO.planos(S.corros, 0.0, hasta) if S.corros else [{"de": 0, "plano": "general", "a": estan}] if P and estan else []; pl += EQ.planos(P, total, hasta) if P else []
        if pl and plan and not turnos and not J["camara"].get("planos") and per: en = [P for P in per if not P.apoyo] or per; pl = CO.situa(pl, *PJ.a_la_vista(sitio, plan, mar_), {P.id: P.giro for P in en}, np.mean([P.sitio[:2] for P in en], 0), w / h, total / FPS, bool(tra or S.manejo), tuple(-CL.hacia_el_sol(S.giro_sol)))      # y, si no se ve algo de lo que se ha descrito, uno delante que lo enseñe
        if not pl: avisos.append("no pide sus planos: se corta a quien habla"); pl = EN.por_turnos(turnos, G, total)
        inf["planos"], inf["camaras"] = EN.planos(esc, C["Camaras"], pl, G, total, quita + ocultos, {k: x[0] for k, x in obj.items()}, al_ras); avisos += inf["camaras"]
    elif S.parajes and (J["camara"].get("planos") or not per and not J["camara"].get("secuencia") and not J["camara"].get("modo")): inf["planos"], inf["camaras"] = EN.planos(esc, C["Camaras"], J["camara"].get("planos") or PA.planos(S.parajes[0], total, w / h), {}, total, quita + ocultos, {k: x[0] for k, x in obj.items()}, al_ras); avisos += inf["camaras"]      # un sitio con agua y nadie en él
    else: inf["camaras"] = K.secuencia(esc, C["Camaras"], foco, alto, modos, total, gi, w / h, quita + ocultos, al_ras)
    if mul: multitud(J, lib, hechos[len(per):], C["Reparto"], S, avisos, inf, estado0, *se_ve(esc, per, total, w / h), de_bano)      # cuando ya se sabe lo que ve cada plano: detrás de los protagonistas, y donde no estorbe
    if not per:
        for c in bpy.data.cameras: c.dof.focus_subtarget = ""
    quienes = [(P.id, P.rig.name) for P in per]; esc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=str(F)); bpy.ops.wm.open_mainfile(filepath=str(F)); bpy.context.preferences.filepaths.save_version = 0; fija_todo(fijas)
    for n in tapados: bpy.data.objects[n].hide_viewport = False
    esc = bpy.context.scene; esc["voz"] = json.dumps(J.get("voz") or {}); esc["fijas"] = json.dumps(fijas); esc["personajes"] = json.dumps({P_id: n for P_id, n in quienes});      # en la escena: un personaje enlazado no guarda propiedades nuevas
    if S.parajes:                                              # lo que se ha medido del agua al echarla a correr
        va = {}; [va.__setitem__(f"{A_.D['tipo']}" + (f" {i + 1}" if A_.D["tipo"] in va else ""), PA.comprueba(A_)) for i, A_ in enumerate(S.parajes)]; esc["aguas"] = json.dumps(va, ensure_ascii=False)
    if S.parajes or S.manejo or S.pasos: inf["sucesos"] = sorted(S.pasos + [{"s": x["seg"], "que": x["que"], "fuerza": x["fuerza"], **{k: x[k] for k in ("quien", "hasta") if k in x}} for A_ in S.parajes for x in A_.sucesos] + [{k: x[k] for k in ("s", "que", "fuerza")} for x in (S.manejo.sucesos if S.manejo else [])], key=lambda x: x["s"]); esc["sucesos"] = json.dumps(inf["sucesos"], ensure_ascii=False)      # qué suena y cuándo, para quien pone el sonido
    if mide: MD.apunta_movidos(esc)
    bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_as_mainfile(filepath=str(F), compress=True)
    inf["fotogramas"] = total; inf["segundos"] = round(time.monotonic() - t0, 1); inf["clase"] = f"{con}|{hora}|{'+'.join(van)}|{w}x{h}"; est = [x["estado"] for x in inf["personajes"]] or [estado0]; abre = {}; med = MD.mide(esc, abre=abre) if mide else {}; J["acto"] and EN.escribe(esc, abre, sal / "bocas.json", huella=J["acto"].get("huella"), calla=[str(p.get("personaje_id")) for p in J["personajes"] if p.get("habla") is False and p.get("dice")]); inf["medidas"] = med; [avisos.append(f"medido: {k} {f}") for k, m in med.items() for f in m["fallos"]]
    amb = {"condicion": con, "hora_dia": hora, "intensidad": fuerza, "hdri": (J["escenario"].get("clima") or {}).get("hdri"), "escenario": nombre_del_sitio(crudo, J) or "obra", **sitio_dicho(crudo, J), "superficie": ts, "charcos": round(charcos or 0.5 * llueve, 2), "barro_en_piso": barro, **{k: round(float(np.mean([np.mean(e.get(k, 0)) for e in est])), 2) for k in ("barro", "mojado", "polvo")}}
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


def renderiza(F, sal, previa, desde, hasta, cada=1, mira=True, acepta=""):
    if bpy.data.filepath != str(F): bpy.ops.wm.open_mainfile(filepath=str(F))
    if not previa: pinta_en_final(F, sal, F.stem, acepta)
    esc = bpy.context.scene; r = esc.render; print("RENDER con", gpu(esc)); d = sal / ("previa" if previa else "fotogramas"); d.mkdir(exist_ok=True); inf = json.loads((sal / "informe.json").read_text(encoding="utf-8")); gid, clase = inf.get("generacion"), inf.get("clase"); a, b = desde or esc.frame_start, hasta or esc.frame_end; de_antes = [f for f in d.glob("f*.png") if f.stat().st_mtime < F.stat().st_mtime]; [f.unlink() for f in de_antes]; de_antes and print(f"  {len(de_antes)} fotogramas eran de otro montaje de esta escena: se rehacen")
    if previa: r.resolution_percentage = max(10, round(100 * 854 / max(r.resolution_x, r.resolution_y))); esc.cycles.samples = 24; esc.cycles.adaptive_threshold = 0.08; r.use_motion_blur = False; r.use_simplify = True; r.simplify_subdivision_render = 1; r.simplify_child_particles_render = 0.5
    r.image_settings.file_format = "PNG"; hay = len(list(d.glob("f*.png"))); x = None
    if not previa and mira and clase and r.engine == "CYCLES":      # la primera vez que sale una clase de escena, se mide; después ya se sabe. Con menos de dos segundos de vídeo no compensa
        x = MM.muestras(clase); f = (a + b) // 2
        if x: esc.cycles.samples, esc.cycles.adaptive_threshold = x["muestras"], x["umbral"]; print(f"MEMORIA con {x['muestras']} muestras basta en esta clase de escena")
        elif (b - a + 1) // cada >= 60 and not (d / f"f{f:04d}.png").exists(): x = MD.basta(esc, f, d / f"f{f:04d}.png"); MM.aprende_muestras(clase, {**x, "de": inf["escena_id"]}); hay += 1; print(f"MEDIDO con {x['muestras']} muestras se ve igual que con todas: {x['segundos']} s por fotograma en vez de {x['completo']}")
    esc.frame_start, esc.frame_end, esc.frame_step = a, b, cada; t0 = time.monotonic(); import rueda as RU; list(RU.uno_a_uno(esc, range(a, b + 1, cada), lambda k: d / f"f{k:04d}.png")); s = time.monotonic() - t0; n = len(list(d.glob("f*.png"))); print(f"FOTOGRAMAS {n} · {s:.0f} s")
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
    if "--render" in a or "--previa" in a: renderiza(FF, SAL, "--previa" in a, int(arg("--desde", 0)), int(arg("--hasta", 0)), int(arg("--cada", 1)), "--sin-memoria" not in a, arg("--acepta", ""))
    if "--sin-miniaturas" not in a and "--solo-render" not in a: miniaturas(FF.stem, LIB)
