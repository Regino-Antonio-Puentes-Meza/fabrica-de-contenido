"""¿Sale esta escena solo con describirla? Antes de montarla, de cada cosa que pide un JSON (o una frase): con qué sale, qué va con lo más parecido, qué queda marcado hasta modelarlo, y qué no se entiende.

    python valida.py <escena.json | "una frase">… [--json] [--libreria <carpeta>] [--a <fichero>]

La lee como la va a leer `escena.py` (`pedido.py`), y pregunta a los mismos registros: no hay aquí una lista de escenas que se saben hacer. Los estados:
    sale        lo hace un sistema general, con sus medidas y su semilla (o un modelo que ya está en la librería)
    parecido    sale, pero no exactamente lo pedido: se dice en qué
    pendiente   no hay modelo: va su bulto, con su forma y su tamaño, y queda apuntado para modelarlo
    no          no se entiende, y la escena sale sin eso: hay que decirlo de otra manera

Y de las palabras que nombran un sitio entero («playa», «pueblo»), que no tienen nada suyo: que describiéndolo por sus piezas sale lo mismo (`equivale`). Sin Blender; necesita numpy."""
import ast
import json
import re
import sys
from pathlib import Path

try: import numpy as np      # noqa: F401
except ImportError: print("SIN NUMPY"); sys.exit(9)      # lo lleva Blender: herramientas/realista.py lo pasa entonces por él
AQUI = Path(__file__).resolve().parent
if str(AQUI) not in sys.path: sys.path.insert(0, str(AQUI))
import agarres as AG      # noqa: E402
import agua as AL      # noqa: E402
import equilibrio as EQ      # noqa: E402
import libreria as LB      # noqa: E402
import lugares as LU      # noqa: E402
import manejo as MJ      # noqa: E402
import movimiento as MV      # noqa: E402
import parajes as PA      # noqa: E402
import pedido as PD      # noqa: E402
import reparto as RP      # noqa: E402
import tiempo as TI      # noqa: E402
import tipos as TP      # noqa: E402
import trabajos as TR      # noqa: E402
import variacion as V      # noqa: E402

SIGNO = {"sale": "✓", "parecido": "≈", "pendiente": "▧", "no": "✗"}


def _literal(fichero, nombre):
    """Un diccionario de un módulo que necesita Blender, sin cargarlo. Lo que en él no sea un dato, se queda en su nombre."""
    n = next(n.value for n in ast.parse((AQUI / fichero).read_text(encoding="utf-8")).body if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == nombre for t in n.targets))
    return {ast.literal_eval(k): (ast.literal_eval(v) if isinstance(v, ast.Constant) else None) for k, v in zip(n.keys, n.values)}


def catalogo():
    """Los objetos que saben hacer los generadores (objetos.py), con sus otros nombres: {nombre: {"palabras": […]}}."""
    r = {}
    for f in ast.walk(ast.parse((AQUI / "objetos.py").read_text(encoding="utf-8"))):
        for d in getattr(f, "decorator_list", ()):
            if isinstance(d, ast.Call) and getattr(d.func, "id", "") == "objeto_de": q = [ast.literal_eval(a) for a in d.args if isinstance(a, ast.Constant)]; r[q[0]] = {"categoria": q[1], "palabras": q[2:]}
    return r


def equivale(palabra) -> tuple[bool, str]:
    """Si un sitio dicho con una palabra es lo mismo que descrito por sus piezas: (¿lo es?, la descripción)."""
    w = V.limpio(palabra); piezas = LU.ATAJOS.get(w)
    if piezas is None: return False, ""
    agua = next((q[1] for q in [LU.TABLA.get((w.replace("_", " "),))] if q and q[0] == "agua"), None); D_ = AL.AGUAS.get(agua); r = []      # un lago es otra agua con sus medidas: las de una laguna, cambiadas
    suya = {"agua": {"tipo": next(k for k, d in AL.AGUAS.items() if d["clase"] == D_["clase"] and k != agua), "altura": D_["ola"], **{k: v for k, v in D_.items() if k in PA.CAMPOS_AGUA | PA.CAMPOS_MAR}}} if D_ else {}; dice = ", ".join(x for x in (f"agua de {D_['ancho']:g} m con olas de {100 * D_['ola']:.0f} cm" if D_ else "mar" if agua else "", piezas) if x)
    def aguas(J): return [{k: v for k, v in W.items() if k not in ("tipo", "dicen", "altura")} for W in PA.lee(J, [])]
    limpia = lambda v: [limpia(x) for x in v] if isinstance(v, (list, tuple)) else {a: b for a, b in v.items() if a != "flojo"} if isinstance(v, dict) else v or None      # «flojo»: solo dice que lo puso el sitio y no la frase
    for e, mas in ((palabra, {}), ({"descripcion": piezas if D_ else dice}, suya)): J = {"escenario": e, "objetos": [], **json.loads(json.dumps(mas))}; D = LU.lee(J, []) or {}; r.append(json.dumps([{k: limpia(v) for k, v in D.items() if k != "dice"}, aguas(J), J.get("superficie"), [o["objeto_id"] for o in J["objetos"]]], sort_keys=True))
    return r[0] == r[1], dice


def _ropa(capa):
    """Lo que lleva puesto, y de dónde sale: de los cortes, a la medida de su cuerpo, o del armario."""
    return [(x.split("|")[2 if x.split("|")[1] == "corte" else 1], "corte" if x.split("|")[1] == "corte" else "armario") for x in V.piezas(capa) if x.split("|")[0] in ("entero", "cosido", "arriba", "abajo", "calzado")]


def _aprobados():
    """Los sitios de las escenas que ya gustaron, para la que pide uno por su nombre; None, si la memoria de la fábrica no está a mano."""
    p = str(AQUI.parents[2] / "herramientas"); p in sys.path or sys.path.insert(0, p)
    try: import memoria
    except ImportError: return None
    return memoria.sitio_aprobado


def valida(que, lib=None, nombre="escena"):
    """Todo lo que pide, cosa a cosa: {"cosas": [{"clase", "que", "estado", "con"}…], "avisos", "atajos", "veredicto"}. `que`: el fichero, el JSON ya leído o una frase."""
    if isinstance(que, str) and not que.strip().endswith(".json"): que = {"escena_id": nombre, "indicacion": que}
    av, partes, C = [], {}, []; crudo = json.loads(Path(que).read_text(encoding="utf-8")) if not isinstance(que, dict) else que; J = PD.lee(que, av, partes, sitios=_aprobados() if isinstance(crudo.get("plantilla"), str) else None); ind = {**catalogo(), **(LB.indice(Path(lib)) if lib and Path(lib).is_dir() else {})}
    def pon(clase, que, estado, con, **mas): C.append({"clase": clase, "que": str(que), "estado": estado, "con": con, **mas})
    def dudas(clase, que, avisos):
        for a in avisos: "por su semilla" in a or pon(clase, que, "parecido" if re.search(r"[Uu]so |[Qq]ueda |[Ss]ale (?!sin)|se pone|va de pie|más parecido|no se dice qué ropa|se respeta", a) else "no", a.split(": ", 1)[-1])
    # el sitio
    E, D = J["escenario"], J.get("_lugar"); t = V.limpio(E.get("tipo") or ""); at = []; crudo_e = crudo.get("escenario"); dice = crudo_e if isinstance(crudo_e, str) else " ".join(str((crudo_e or {}).get(k) or "") for k in ("tipo", "descripcion")) if isinstance(crudo_e, dict) else ""
    if D:
        for clase, q, con in (("suelo", [D["suelo"]], "un suelo con su material y su relieve"), ("camino", [D.get("camino")], "pasa por donde anda la gente"), ("relieve", [D["relieve"]], "terreno levantado por medidas"), ("planta", D["plantas"], "crece aquí, de su especie y a su altura"), ("construcción", D["obras"], "muros, tejado y huecos por medidas"), ("al fondo", D["fondos"], "perfil en el horizonte")):
            for p in q: p and pon("escenario", f"{clase}: {p.get('nombre') or p['que']}", "sale", con if clase != "planta" or LU.PLANTAS[p["que"]].get("especie") else "hecha por su forma y su altura")
        for w in dict.fromkeys(V.limpio(dice).split("_")):
            if w in LU.ATAJOS: ok, des = equivale(w); at.append({"palabra": w, "es": des, "igual": ok})
    elif t and not J.get("_pendientes"): s = TP.SINONIMOS.get(t, t); pon("escenario", E.get("tipo"), "parecido" if t in TP.INTERIORES else "sale" if s in TP.TIPOS else "no", "una habitación corriente: lo suyo, que lo digan los objetos" if t in TP.INTERIORES else f"módulos: {', '.join(TP.TIPOS[s][0]) or 'solo el suelo'}" if s in TP.TIPOS else "no se conoce: descríbelo por lo que tiene")
    dudas("escenario", dice or "el sitio", partes.get("escenario", ())); dudas("escena", "el JSON", partes.get("json", ())); dudas("indicación", str(crudo.get("indicacion") or "")[:70], partes.get("indicacion", ()))
    a2 = []; c, h, _ = TI.lee(E.get("clima") or {}, a2); a2 and dudas("clima", (E.get("clima") or {}).get("condicion"), a2) or pon("clima", f"{c}, {h}", "sale", "cielo, sol y suelo a esa hora y con ese tiempo")
    a3 = []
    for W in PA.lee(J, a3): pon("agua", " ".join(str(W[k]) for k in ("tipo", "estado", "situacion") if W.get(k)), "sale", {"mar": "olas y corriente calculadas, que notan a la gente", "corre": "corriente calculada, que sigue el terreno", "quieta": "agua quieta, con las ondas de quien la toca", "sube": "agua calculada, que va subiendo", "mana": "el chorro, dónde cae y por dónde corre, calculados"}[W["clase"]])
    dudas("agua", "el agua", a3)
    # la gente: quién es, qué lleva puesto y qué hace
    R = RP.Reparto(RP.ficha, None, J["escena_id"], None, J["acto"].get("principales")); quienes, viste = [], {}; HERR, SINO = _literal("acciones.py", "HERRAMIENTA"), _literal("acciones.py", "SINONIMOS")
    for i, p in enumerate(J["personajes"]):
        pid = str(p.get("personaje_id") or f"personaje_{i + 1}"); a4 = []
        try: q = R.quien(p, a4, pid)
        except ValueError as e: pon("persona", pid, "no", str(e)); continue
        ro = _ropa(q["capa"]); viste[pid] = (tuple(x for x, _ in ro), tuple(q["capa"]["colores"].get(k) for k in ("arriba", "abajo", "segundo"))); quienes.append(pid); pon("persona", pid, "sale", ("personaje principal" if q["tipo"] == "fijo" else f"cuerpo y cara de su semilla ({q['seed']})")); de = {x for _, x in ro}; pon("ropa", f"{pid}: {', '.join(x for x, _ in ro)}", "sale", " y ".join(filter(None, ("cortada a la medida de su cuerpo" if "corte" in de else "", "del armario" if "armario" in de else "")))); dudas("persona", pid, a4)
        if s := p.get("_sobre"): pon("acción", f"{pid} va sobre «{s['que']}»", "sale" if s["clase"] or TP.mide(s["que"]) else "parecido", {"ola": "equilibrio sobre la tabla, con su ola", "agua": "de pie en ello, con el agua que lo mueve", "suelo": "de pie en ello, por el suelo"}[s["sobre"]] + ("" if s["clase"] or TP.mide(s["que"]) else "; no sé cómo se va en eso: de frente y con los pies separados"))
        for x in [p["animacion"]] if isinstance(p.get("animacion"), str) else []: k = V.limpio(x); k = SINO.get(k, k); ok = k in HERR or k in ("esperar", "peso_izquierda", "peso_derecha", "mano_en_la_cadera", "relajado") or k in MV.VELOCIDAD or k in MV.QUIETO or k in MV.GESTO_DE or MV.entiende(k)[0]; pon("acción", f"{pid}: {x}", "sale" if ok else "no", "movimiento calculado para su cuerpo" if ok else "no sé hacer ese movimiento; se queda de pie. Dilo con lo que hace: anda, corre, coge, cava, se sienta…")
        for g in p.get("gestos") or []: n = g if isinstance(g, str) else g[0]; ok = isinstance(n, dict) or n in MV.GESTOS or n in MV.GESTO_DE; pon("acción", f"{pid}: {n}", "sale" if ok else "no", "un gesto, a su ritmo" if ok else f"no conozco ese gesto; hay: {', '.join(MV.GESTOS)}")
        if p.get("trabajo"):
            W = TR.lee(p["trabajo"], None, 1); que_ = p["trabajo"] if isinstance(p["trabajo"], str) else p["trabajo"].get("indicacion") or p["trabajo"].get("verbo"); pon("acción", f"{pid}: {que_}", "no" if not W["verbo"] else "parecido" if W["avisos"] else "sale", "; ".join(W["avisos"]) or "el suelo se abre y se amontona de verdad")
        for o in ([p["hace"]] if isinstance(p.get("hace"), (str, dict)) else p.get("hace") or []):
            try: (v, x), = MJ.lee([o]); pon("acción", f"{pid}: {v} {x.get('que') or x.get('a') or x.get('cual') or ''}".strip(), "sale", "coge por sus puntos de agarre" if x.get("que") else "un gesto, cuando le toca" if v == "gesto" else "anda por donde pisa")
            except (ValueError, IndexError, TypeError) as e: pon("acción", f"{pid}: {o}", "no", str(e))
    dudas("persona", "la gente", partes.get("personajes", ()))
    if (M := J["multitud"]).get("activa"): a5 = []; RP.de_la_multitud(M, a5); pon("multitud", f"{M.get('cantidad', 30)} {M.get('descripcion') or 'personas'}", "sale", "copias ligeras de ocho cuerpos distintos, detrás de los protagonistas: se mecen, pero no andan"); dudas("multitud", M.get("descripcion") or M.get("ropa"), a5)
    for m in J["maquinas"]: pon("acción", m if isinstance(m, str) else m.get("que") or "máquina", "sale", "una máquina que trabaja sola")
    # las cosas
    manos = {AG._llano(n) for p in J["personajes"] for n in MJ.nombradas(MJ.lee(p.get("hace") or []) and p.get("hace") or [], p.get("lleva"))} if any(p.get("hace") or p.get("lleva") for p in J["personajes"]) else set()
    for o in [*J["objetos"], *({"objeto_id": n, "de_mano": True} for n in sorted(manos))]:
        n = o.get("asset") or o.get("objeto_id") or "objeto"; m = TP.mide(n); k = LB.busca(n, ind); tam = o.get("tamano") or (m[:3] if m else None)
        if o.get("de_mano") and (AG.busca(n) or k): pon("objeto", n, "sale", "se coge por sus puntos de agarre"); continue
        if LU.planta(n) and not (n in ind and ind[n].get("propio")): pon("objeto", n, "sale", "una planta: crece aquí, de su especie y a su altura"); continue
        if not k and o.get("_modelo"): pon("objeto", n, "sale", f"lo hace el generador «{o['_modelo']}»"); continue
        if k: pon("objeto", n, "sale", f"modelo «{k}»" if k in ind and ind[k].get("blend") else f"lo hace el generador «{k}»"); continue
        pon("objeto", o.get("objeto_id") or n, "pendiente", (f"bulto de {' × '.join(f'{float(v):.2g}' for v in tam)} m" + (f" con forma de {m[3]}" if m and m[3] != "caja" else "") if tam else "bulto de un metro: no sé cuánto mide, dilo con «tamano»") + ("; flota" if o.get("en") == "agua" or m and m[3] == "casco" and (J.get("mar") or J.get("agua")) else ""), modelo=V.limpio(n))
    dudas("objeto", "las cosas", partes.get("objetos", ()))
    n = {s: sum(c["estado"] == s for c in C) for s in SIGNO}; faltan = list(dict.fromkeys(c.get("modelo") or c["que"] for c in C if c["estado"] == "pendiente"));      # dos tablas son un modelo
    no = [c for c in C if c["estado"] == "no"]
    ver = "sale solo con su descripción" if not no else f"hay {len(no)} {'cosa que no se entiende' if len(no) == 1 else 'cosas que no se entienden'}"; ver += f"; {len(faltan)} {'cosa va' if len(faltan) == 1 else 'cosas van'} de momento con su bulto, hasta que haya modelo: {', '.join(faltan)}" if faltan else ""
    grupos = {}; [grupos.setdefault(re.sub(r"_\d+$", "", k), []).append(v) for k, v in viste.items()]
    return {"escena": J["escena_id"], "cosas": C, "cuentas": n, "atajos": at, "veredicto": ver, "por_modelar": faltan, "variacion": {k: {"personas": len(v), "conjuntos": len({x for x, _ in v}), "colores": len({c for _, c in v})} for k, v in grupos.items() if len(v) > 1}}


def dice(D) -> str:
    """El informe, para leerlo."""
    r = [f"«{D['escena']}»: {D['veredicto']}"]; clase = None
    for c in D["cosas"]: r.append(f"  {c['clase'] if c['clase'] != clase else '':<12}{SIGNO[c['estado']]} {c['que']}  ·  {c['con']}"); clase = c["clase"]
    for a in D["atajos"]: r.append(f"  «{a['palabra']}» no tiene nada suyo: es «{a['es']}», y " + ("descrito así sale lo mismo" if a["igual"] else "descrito así NO sale lo mismo"))
    for k, v in D["variacion"].items(): r.append(f"  {k}: {v['personas']} personas, {v['conjuntos']} conjuntos distintos y {v['colores']} combinaciones de color")
    return "\n".join(r)


def main(a) -> int:
    lib, a_ = (a[a.index(k) + 1] if k in a else None for k in ("--libreria", "--a")); q = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--libreria", "--a"))]
    if not q: print(__doc__); return 2
    r = [valida(x, lib, "escena") for x in q]; [x.update(dice=dice(x)) for x in r]
    if a_: Path(a_).write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    else: print(json.dumps(r, ensure_ascii=False, indent=1) if "--json" in a else "\n\n".join(x["dice"] for x in r))
    return int(any(x["cuentas"]["no"] for x in r))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); sys.exit(main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]))
