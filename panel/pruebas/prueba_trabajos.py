"""    python panel/pruebas/prueba_trabajos.py

Trabajar con las manos en el «3D realista», sin Blender: que una frase se entiende (motor/taller/estudio/trabajos.py), que la tierra
que sale de un sitio aparece en otro (tierra.py), y que el cuerpo la mueve como es debido (faena.py): las manos en el mango, los pies
quietos, el mango por fuera del cuerpo, de la falda y de la tierra, y el hoyo abierto donde entra la hoja y no antes. Con dos esqueletos
de verdad, uno con vestido, de los que solo hay aquí sus medidas (`talles.json`), y a varias tallas. En Blender, lo mismo lo mide
`medidas.py`."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se puede probar el trabajo (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

AQUI = Path(__file__).resolve().parent
EST = AQUI.parents[1] / "motor" / "taller" / "estudio"
sys.path.insert(0, str(EST))
import faena as FA  # noqa: E402
import tierra as TI  # noqa: E402
import trabajos as TR  # noqa: E402

sys.path.insert(0, str(AQUI))
from esqueletos import talle  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def mide(D) -> SimpleNamespace:
    """Lo que hay que mirar de un trabajo ya calculado: lo que se mueven los pies apoyados, lo que se estira cada brazo, lo que se mete el mango en el cuerpo…"""
    r = SimpleNamespace(pie=0.0, brazo=0.0, cara=9.9, mango=0.0, muneca=0.0, codo=0.0, ante=0.0, pierna=0.0, tieso=999.0)
    for f0, f1, S in D.partes:
        q, t = S.huesos, D.t
        for l in "LR":
            r.brazo = max(r.brazo, float((np.linalg.norm(S.manos[l].muneca - q["hombro"][l], axis=1) / t.arm).max()))
            p = S.pies[l].P
            r.pierna = max(r.pierna, float((np.linalg.norm(p - q["cadera"][l], axis=1) / t.pierna).max()))
            for x in S.manos[l].como if D.nudillos else ():      # el corazón y el anular, que son los que aprietan: lo que se doblan en total
                r.tieso = min(r.tieso, *(sum(g for g, _ in D.nudillos[l][x[1]][d]) for d in ("f_middle", "f_ring")))
            quieto = (np.abs(p[1:, 2] - p[:-1, 2]) < 1e-4) & (p[1:, 2] < t.tobillo[l][2] + 0.02)
            r.pie = max(r.pie, float(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1)[quieto].max(initial=0)) * 1000)
            r.muneca = max(r.muneca, float(np.percentile(np.abs(S.manos[l].dobla), 98)))
            r.codo = max(r.codo, float(np.linalg.norm(np.diff(S.manos[l].codo, axis=0), axis=1).max()))
        r.mango = max(r.mango, float(FA.estorba(t, q, S.U, S.pies).max()))
        tobillos = {l: S.pies[l].P for l in "LR"}
        ante = FA.antebrazos(t, S.manos, q["cadera"], FA._rodillas(t, q, tobillos, {l: S.pies[l].rod for l in "LR"}), tobillos)
        r.ante = max(r.ante, *(float(v.max()) for v in ante.values()))
        r.cara = min(r.cara, float(np.linalg.norm(S.U.P + S.U.u * D.H["largo"] - (q["cabeza"] + (q["cabeza"] - q["cuello"]) * 0.5), axis=1).min()))
    return r


def cruza(D) -> float:
    """Lo más que el mango se mete en la tierra que hay en ese momento, en metros. Al hacer palanca se apoya en el borde del hoyo; no lo
    atraviesa."""
    s, peor = np.linspace(D.H["pisa"] + 0.03, D.H["largo"], 40), 0.0
    for f0, _, S in D.partes:
        for a in S.A:
            for i in range(max(0, int(a["dentro"] * 30)), min(S.U.n, int(a["arriba"] * 30)), 2):
                Z = D.Z0 + sum(dz * float(FA.suave(a0, a1, f0 + i + 1)) for _, dz, a0, a1 in D.claves)
                p, u = S.U.P[i] + S.U.u[i] * s[:, None], S.U.u[i]
                hondo = D.T.alto(p[:, 0], p[:, 1], Z) + D.H["radio"][0] - p[:, 2]
                peor = max(peor, float(hondo.max()) * np.sqrt(1 - u[2] ** 2))
    return peor


def carga(D) -> tuple:
    """De la tierra que va en la hoja: lo más alta que llega a quedar, y lo más que salta un terrón al arrancarlo, en metros."""
    alta, salta, m = 0.0, 0.0, np.diag([D.es, 1.0, 1.0])
    for d in D.trozos:
        f0, S = next(((f0, S) for f0, f1, S in D.partes if "t0" in d and f0 < d["t0"][0] <= f1 and d["t2"].min() > d["t0"][0] + 3), (0, None))
        if S:
            i = min(S.U.n - 1, int(round(float(d["t0"][0]))) - 1 - f0)
            p = S.U.P[i] @ m + d["q0"] @ (m @ S.U.R[i] @ m).T
            alta, salta = max(alta, float((0.7 * d["r"] - d["q1"][:, 1]).max())), max(salta, float(np.linalg.norm(p - d["p0"], axis=1).max()))
    return alta, salta


def como_se_mueve(D, alto: float) -> list:
    """Lo que tiene que cumplir cualquiera que trabaje, sea quien sea y cave lo que cave: [(qué, si va bien, lo medido)…]."""
    r, borde, (alta, salta) = mide(D), cruza(D), carga(D)
    palanca = min(a["vence"] - a["p"]["th"] for _, _, S in D.partes for a in S.A)
    punta = max(float(np.linalg.norm(np.diff(S.U.P, 2, axis=0), axis=1).max()) * 900 for _, _, S in D.partes)
    return [("los dos brazos llegan, sin estirarse de más", r.brazo < 1.12, round(r.brazo, 3)),
            ("y ninguna pierna, más de lo que mide", r.pierna < 1.015, round(r.pierna, 3)),
            ("los dedos cierran en lo que cogen, y ninguno se queda tieso", r.tieso > 40, f"{r.tieso:.0f}°"),
            ("los pies apoyados no resbalan", r.pie < 2.0, f"{r.pie:.1f} mm por fotograma"),
            ("el mango no le atraviesa el cuerpo ni la ropa", r.mango < 0.04 * alto / 1.7, f"{100 * r.mango:.1f} cm"),
            ("ni un antebrazo, una pierna", r.ante < 0.03 * alto / 1.7, f"{100 * r.ante:.1f} cm"),
            ("ni cruza el borde del hoyo, y aun así la palanca se nota", borde < 0.015 and palanca > 8, (f"{100 * borde:.1f} cm", f"{palanca:.0f}°")),
            ("y la hoja no da tirones", punta < 45, f"{punta:.0f} m/s²"),
            ("ni muñecas imposibles ni latigazos de codo", r.muneca < 78 and r.codo < 0.10 * alto / 1.7, (round(r.muneca), round(r.codo, 3))),
            ("la empuñadura no le da en la cara", r.cara > 0.14 * alto / 1.7, f"{r.cara:.2f} m"),
            ("la tierra se amontona en la hoja sin hacer torres, y ningún terrón salta a ella", alta < 0.17 * D.H["escala"] and salta < 0.03, (f"{100 * alta:.0f} cm de alto", f"{100 * salta:.0f} cm"))]


# otros cuerpos, otras tierras y otras semillas: lo que una frase no enseña. Cada uno tarda lo suyo, así que van en otros procesos, a la vez que lo demás
OTROS = [("alto", 1.75, "cava una zanja honda en tierra seca", 12, 2), ("baja", 1.55, "una mujer mayor cava un hoyo en el jardín, despacio", 12, 8), ("baja", 1.10, "una niña cava un hoyo en la arena", 9, 9),
         ("alto", 1.95, "cava rápido un pozo en grava", 10, 11), ("baja", 1.70, "cava un cimiento en tierra seca, y echa la tierra delante", 10, 12), ("alto", 1.68, "cava un hoyo muy hondo en tierra húmeda", 14, 13),
         ("baja", 1.634, "cava un hoyo hondo en tierra húmeda, cansada", 14, 14), ("baja", 1.634, "una mujer zurda cava una zanja en arena húmeda", 9, 16), ("baja", 1.634, "cava rápido un hoyo pequeño en el jardín", 9, 24)]
if "--otros" in sys.argv:
    k, de = (int(x) for x in sys.argv[sys.argv.index("--otros") + 1].split("/"))
    for cual, alto, frase, seg, semilla in OTROS[k::de]:
        D = FA.prepara(TR.lee(frase, None, semilla, alto), talle(cual, alto), seg)
        print(json.dumps([f"«{frase}», con {alto:.2f} m", [(q, bool(ok), str(x)) for q, ok, x in como_se_mueve(D, alto)]], ensure_ascii=False), flush=True)
    sys.exit(0)
aparte = [subprocess.Popen([sys.executable, "-B", __file__, "--otros", f"{k}/3"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8") for k in range(3)]

print("== una frase, entendida ==")
# lo que tiene que salir de cada una: solo lo que se dice; lo demás sale del contexto y de la semilla
FRASES = {
    "Regi cava un hoyo hondo en tierra húmeda, cansado, y deja el montón a su izquierda": dict(verbo="cavar", herramienta="pala", material="tierra_humeda", forma="hoyo", lado="izquierda", animo="cansado"),
    "cava rápido una zanja de dos metros en barro": dict(verbo="cavar", material="barro", forma="zanja", largo=2.0),
    "Dos hombres abren una zanja de tres metros bajo la lluvia": dict(verbo="cavar", forma="zanja", largo=3.0, material="tierra_humeda"),
    "Una mujer cava un hoyo de 80 cm de ancho y medio metro de hondo en la arena": dict(material="arena", largo=0.8, hondo=0.5),
    "Un niño cava despacio en la nieve hasta la rodilla": dict(material="nieve"),
    "Un hombre zurdo cava un hoyo pequeño": dict(mano="izquierda", lado="derecha"),
    "Cava una tumba en el cementerio, de noche": dict(forma="tumba", lugar="cementerio"),
}
for f, pide in FRASES.items():
    W = TR.lee(f, None, 3, 1.7)
    mal = {k: (W.get(k), v) for k, v in pide.items() if W.get(k) != v}
    comprueba(f"«{f}»", not mal, mal)
# las maneras corrientes de decirlo: quiénes salen, y lo que tiene que entenderse
DICHO = {
    "En la playa, Key cava un hoyo": ([("Key", 1)], dict(material="arena")),
    "De noche un hombre mayor cava una tumba": ([("un hombre mayor", 1)], dict(clima={"hora_dia": "noche"}, animo="mayor")),
    "Bajo la lluvia, dos hombres cavan una zanja": ([("hombre", 2)], dict(clima={"condicion": "lluvia"})),
    "Regi, cansado, cava un hoyo": ([("Regi", 1)], dict(animo="cansado")),
    "Agotado, Regi abre un hoyo de un metro": ([("Regi", 1)], dict(animo="agotado", largo=1.0)),
    "Vemos a Regi cavando en el barro": ([("Regi", 1)], dict(material="barro")),
    "Regi llega y cava una zanja": ([("Regi", 1)], dict(forma="zanja")),
    "Un hombre en la playa cava un hoyo": ([("Un hombre", 1)], dict(material="arena")),
    "Una tarde de sol, un anciano cava en la nieve": ([("un anciano", 1)], dict(material="nieve", clima={"condicion": "soleado", "hora_dia": "tarde"})),
    "Hombre joven con sombrero cavando un pozo": ([("Hombre joven con sombrero", 1)], dict(forma="pozo", avisos=[])),
    "En mitad del bosque, en plena tormenta, Regi termina de cavar un hoyo": ([("Regi", 1)], dict(lugar="bosque", clima={"condicion": "tormenta"}, empezado=0.75, avisos=[])),
    "Varios obreros cavan una zanja": ([("obrero", 3)], dict(forma="zanja")),
    "Key, Regi y una mujer mayor cavan un hoyo": ([("Key", 1), ("Regi", 1), ("una mujer mayor", 1)], dict(animo=None)),
    "Dos mujeres, una mayor y otra joven, cavan un hoyo": ([("mujer mayor", 1), ("mujer joven", 1)], dict(animo=None)),
    "Un hoyo de 80 cm de ancho y 40 de hondo, cavado por Regi": ([("Regi", 1)], dict(largo=0.8, hondo=0.4)),
    "Una mujer cava una zanja de dos metros por ochenta centímetros": ([("Una mujer", 1)], dict(largo=2.0, ancho=0.8)),
    "Cava un hoyo de treinta y cinco centímetros": ([], dict(largo=0.35)),
    "Cava un hoyo con una profundidad de medio metro y un ancho de 90 cm": ([], dict(hondo=0.5, largo=0.9)),
    "Key cava un hoyo cuadrado de un metro": ([("Key", 1)], dict(planta="rectangulo", largo=1.0, ancho=1.0)),
    "Regi cava un hoyo que le llega por la cintura, junto al mar": ([("Regi", 1)], dict(hondo=1.02, material="arena_humeda", avisos=[])),
    "Una excavadora abre una zanja": ([], dict(herramienta="excavadora", gesto="cazo", pendientes=[], avisos=[])),
    "Un perro cava un hoyo": ([("persona", 1)], dict(pendientes=[("trabajo", "cavar, un animal")])),
    "Un señor quita la nieve con una pala": ([("Un señor", 1)], dict(verbo="palear", material="nieve", pendientes=[], avisos=[])),
}
for f, (quien, pide) in DICHO.items():
    W = TR.lee(f, None, 3, 1.7)
    mal = {k: (W.get(k), v) for k, v in pide.items() if W.get(k) != v}
    salen = [(q["dice"], q["cuantos"]) for q in W["quien"]]
    comprueba(f"«{f}»", not mal and salen == quien, (salen, mal))
W = TR.lee("Regi le dice a Key: «cava más hondo»")
comprueba("lo que alguien dice entre comillas no es una orden", W["verbo"] is None, W)
W = TR.lee("cava rápido un hoyo hondo en barro", {"ritmo": 0.8, "material": "arena", "hondo": 0.3})
comprueba("los campos mandan sobre la frase", (W["ritmo"], W["material"], W["hondo"]) == (0.8, "arena", 0.3), (W["ritmo"], W["material"], W["hondo"]))
W = TR.lee("cava un hoyo en gelatina con una cuchara")
comprueba("lo que no entiende lo dice, y sigue con lo demás", W["verbo"] == "cavar" and any("gelatina" in x for x in W["avisos"]), W["avisos"])
W = TR.lee({"verbo": "cavar", "herramienta": "motosierra"})
comprueba("una herramienta que no está: la más parecida, con aviso y apuntada", W["herramienta"] in TR.HERRAMIENTAS and W["pendientes"] and W["avisos"], (W["pendientes"], W["avisos"]))
W = TR.lee("Key hace un hoyo en la orilla con las manos y se le llena de agua")
comprueba("con las manos, junto al mar: en arena húmeda y con el agua que mana del fondo", (W["herramienta"], W["gesto"], W["material"], W["agua"], W["pendientes"], W["avisos"]) == ("manos", "manos", "arena_humeda", "mana", [], []), W)
W = TR.lee("Regi abre un hoyo en la roca con las manos")
comprueba("lo que se entiende pero aún no se sabe hacer, lo dice y lo apunta", W["pendientes"] == [("material", "roca")] and any("roca" in x and "grava" in x for x in W["avisos"]), (W["pendientes"], W["avisos"]))
W = TR.lee("Regi mira el horizonte y suspira")
comprueba("si no hay ningún trabajo, lo dice y no inventa uno", W["verbo"] is None and W["avisos"], W["avisos"])
a, b = (TR.lee("cava un hoyo", semilla=q) for q in (7, 7))
comprueba("la misma frase y la misma semilla, lo mismo", json.dumps(a, default=str) == json.dumps(b, default=str))
comprueba("cansado va más despacio que con prisa", TR.lee("cava cansado un hoyo")["ritmo"] < 1 < TR.lee("cava a toda prisa un hoyo")["ritmo"])
J = TR.escena({"indicacion": "Regi cava un hoyo en la playa al atardecer"}, [])
comprueba("de una frase sale una escena entera", J["personajes"][0]["trabajo"]["indicacion"] and J["superficie"]["tipo"] == "arena" and J["escenario"]["clima"].get("hora_dia") == "atardecer" and J["salida"]["resolucion"] == "1080x1920", J)
comprueba("dura lo que diga la frase", TR.escena({"indicacion": "Regi cava un hoyo durante ocho segundos"}, [])["salida"]["duracion_segundos"] == 8 and TR.lee("cava un hoyo de 80 cm durante 6 segundos")["largo"] == 0.8)
r = subprocess.run([sys.executable, str(EST / "trabajos.py"), "cava una zanja en barro con una cuchara"], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
comprueba("desde la consola se ve cómo se entiende una frase", r.returncode == 0 and '"forma": "zanja"' in r.stdout and "cuchara" in r.stdout, r.stdout[-300:] + r.stderr[-300:])
J = TR.escena({"indicacion": "Regi cava un hoyo", "salida": {"duracion_segundos": 6}, "escenario": {"tipo": "obra"}}, [])
comprueba("y lo que el JSON ya dice se queda como está", J["salida"]["duracion_segundos"] == 6 and J["escenario"]["tipo"] == "obra", J)

J = TR.escena({"indicacion": "Una mujer mayor y un hombre joven cavan un hoyo, cansados"}, [])
comprueba("cada uno con su ánimo: el de ella no se lo lleva él", [p["trabajo"].get("animo") for p in J["personajes"]] == ["mayor y cansados", None] and all(p["trabajo"]["indicacion"] for p in J["personajes"]), J["personajes"])
J = TR.escena({"indicacion": "en la playa regi cava un hoyo"}, a := [], ["Key", "Regi"])
comprueba("si no queda claro quién, vale el nombre de alguien que ya existe", [p["descripcion"] for p in J["personajes"]] == ["Regi"] and not a, (J["personajes"], a))
J = TR.escena({"indicacion": "Regi, el granjero, cava un hoyo"}, a := [], ["Key", "Regi"])
comprueba("«Regi, el granjero» es Regi, y lo dice", (J["personajes"][0]["personaje_id"], J["personajes"][0]["descripcion"]) == ("Regi", "Regi") and "granjero" in " ".join(a), (J["personajes"], a))
lados = [[p["trabajo"].get("lado") for p in TR.escena({"indicacion": f}, [])["personajes"]] for f in ("Dos hombres cavan un hoyo", "Tres hombres cavan un hoyo", "Dos hombres cavan un hoyo y dejan el montón a su izquierda", "Regi cava un hoyo")]
comprueba("si son varios y cada uno abre el suyo, echan la tierra hacia fuera, salvo que la frase diga otra cosa", lados == [["derecha", "izquierda"], ["derecha", "izquierda", "izquierda"], [None, None], [None]], lados)
juntos = [[(p["trabajo"].get("con"), p["trabajo"].get("largo")) for p in TR.escena({"indicacion": f}, [])["personajes"]] for f in ("Dos hombres abren una zanja de tres metros", "Tres mujeres abren una zanja")]
comprueba("una zanja donde caben la abren entre todos: el trabajo lo lleva el primero; y si no dicen el largo, el que haga falta", juntos == [[(None, None), ("hombre_1", None)], [(None, 3.45), ("mujer_1", None), ("mujer_1", None)]], juntos)
J = TR.escena({"indicacion": "Regi mira el horizonte"}, [], ["Regi"])
suelo = {f: TR.escena({"indicacion": f}, [])["superficie"]["tipo"] for f in ("Un jardinero llena una carretilla de tierra en un jardín", "Un hombre llena un cubo de arena en el jardín", "Un hombre llena una carretilla de tierra", "Una mujer cava un hoyo en la arena del parque")}
comprueba("lo que se carga está en su montón, y el suelo del jardín sigue siendo de césped", [*suelo.values()] == ["hierba", "hierba", "tierra", "arena"], suelo)
comprueba("una frase sin trabajo no tira la escena", J["personajes"][0]["descripcion"] == "Regi" and J["superficie"]["tipo"], J)

print("== la tierra ==")
for m, M in TR.MATERIALES.items():
    T = TI.Terreno(-0.6, 0.6, -0.6, 0.6)
    TI.echa(T, (0, 0), 20.0, M, 5)
    p = np.degrees(np.arctan(np.abs(np.diff(T.Z, axis=1)).max() / T.paso))
    comprueba(f"{m.replace('_', ' ')}: 20 litros echados son 20 litros, y se quedan con su pendiente", abs(T.litros(T.Z) - 20) < 0.05 and p < M["pendiente"] + 14, (round(T.litros(T.Z), 2), round(p)))


print("== el trabajo entero ==")
CASOS = [("Regi, hondo y cansado", "alto", 1.823, "cava un hoyo hondo en tierra húmeda, cansado, y deja el montón a su izquierda", 14),
         ("Key, con vestido y deprisa en la arena", "baja", 1.634, "cava rápido un hoyo en la arena", 8),
         ("una niña con falda, en la nieve", "baja", 1.20, "cava un hoyo pequeño en la nieve", 8),
         ("un hombre muy alto y zurdo, en barro", "alto", 1.98, "un hombre zurdo cava un hoyo en barro", 9)]
hechos = {}
for que, cual, alto, frase, seg in CASOS:
    t0 = time.monotonic()
    W = TR.lee(frase, None, 5, alto)
    D = FA.prepara(W, talle(cual, alto), seg)
    hechos[que] = D
    c, M = D.cuentas, D.M
    print(f"  · {que}: {c['paladas']} paladas, se ven {c['se_ven']}; {time.monotonic() - t0:.1f} s")
    comprueba("    saca casi todo lo que se pide y lo amontona, más suelto", c["litros_sacados"] > 0.78 * c["litros_pedidos"] and abs(c["esponja"] / M["esponja"] - 1) < 0.04, c)
    for q, ok, x in como_se_mueve(D, alto):
        comprueba("    " + q, ok, x)
    hoyo = [(n, d, a, b) for n, d, a, b in D.claves if n.startswith("Hoyo")]
    mon = [(n, d, a, b) for n, d, a, b in D.claves if n.startswith("Montón")]
    comprueba("    cada palada baja el suelo donde entra la hoja, y no antes de que entre", len(hoyo) == c["se_ven"] and all(any(abs(a - de) < 1 and a > toca for toca, de, _ in D.van) for _, _, a, _ in hoyo), [(round(a), round(b)) for _, _, a, b in hoyo])
    comprueba("    y el montón crece después de que caiga", len(mon) == len(hoyo) and all(a2 > b1 - 1 for (_, _, _, b1), (_, _, a2, _) in zip(hoyo, mon)))
    vuela = [d for d in D.trozos if "t0" in d]
    comprueba("    los terrones no aparecen ni desaparecen: están bajo tierra, van en la hoja, vuelan y se quedan", all((d["t0"] <= d["t1"]).all() and (d["t1"] <= d["t2"] + 1e-6).all() and (d["t2"] <= d["t3"]).all() and (d["t3"] <= d["t4"]).all() for d in vuela) and all(np.isfinite(d["fin"]).all() for d in vuela), len(vuela))
    dentro = all((d["p0"][:, 2] + 0.9 * d["r"] < D.T.alto(d["p0"][:, 0], d["p0"][:, 1], D.T.Z0) + 0.001).all() for d in vuela)
    comprueba("    y al empezar no asoma ninguno", dentro)
    s = [q["s"] for q in D.sucesos]
    comprueba("    dice qué suena y cuándo, por orden", s == sorted(s) and {"clava", "arranca", "echa", "cae"} <= {q["que"] for q in D.sucesos} and max(s) <= seg, D.sucesos[-3:])

W = TR.lee("un hombre mayor cava un hoyo en tierra húmeda", None, 5, 1.76)
M = FA.prepara(W, talle("alto", 1.76), 9)
S = M.partes[-1][2]
d = next(d for d in M.trozos if "t0" in d)
comprueba("si en una sola toma sobra tiempo, empieza a media palada", len(M.partes) == 1 and M.cuentas["se_ven"] == 2 and S.U.lleva[0] > 0.9 and S.A[0]["suelta"] < 0 < S.A[0]["lanza"], (M.cuentas["se_ven"], S.U.lleva[0]))
comprueba("    con esa tierra ya en la hoja y su hueco ya abierto", (d["t1"] <= 1).all() and (d["t2"] > 0).all() and M.claves[0][3] <= 1, (float(d["t1"].max()), float(d["t2"].min()), M.claves[0][3]))
comprueba("    y al final descansa, sin quedarse medio plano parado", 0.6 < 9 - S.U.descansa < 3.2, round(9 - S.U.descansa, 2))
x = [[q[0] for q in FA.caras(o)] for o in (M, *hechos.values())]
comprueba("    y con una sola cara en cada momento, también en los demás", all(t[0] == 0 and all(b > a for a, b in zip(t, t[1:])) for t in x), [t[:5] for t in x])

for frase, cual, alto, pide in (("Un obrero pica el suelo seco con un pico", "alto", 1.80, ("picar", "pico", "tierra")), ("Una campesina labra la huerta con una azada", "baja", 1.64, ("labrar", "azada", "tierra_humeda")), ("Un anciano remueve la tierra del jardín con una pala", "alto", 1.70, ("labrar", "pala", "tierra"))):
    W = TR.lee(frase, None, 5, alto)
    D = FA.prepara(W, talle(cual, alto), 10)
    sube = D.T.Z - D.T.Z0
    en = TI.dentro(D.F, TI.Vista(D.T, D.es, D.en).X, D.T.Y)
    comprueba(f"«{frase}»: la tierra se rompe y se queda donde estaba, algo más alta", (W["verbo"], W["herramienta"], W["material"]) == pide and (np.abs(sube[en > 0]) > 0.004).mean() > 0.8 and np.abs(sube[en < -0.25]).max() < 0.03 and np.median(sube[en > 0]) > -0.01, (W["verbo"], W["herramienta"], W["material"], round(float((np.abs(sube[en > 0]) > 0.004).mean()), 2), round(float(np.abs(sube[en < -0.25]).max()), 3), round(float(np.median(sube[en > 0])), 3)))
    comprueba("    y engorda lo que esa tierra al romperse, una sola vez", abs(D.cuentas["litros_del_monton"] / D.cuentas["litros_sacados"] / D.M["esponja"] - 1) < 0.02 and abs(D.T.litros(sube) - D.cuentas["litros_sacados"] * (D.M["esponja"] - 1)) < 1.0, (D.cuentas, round(D.T.litros(sube), 1)))
    comprueba("    sin estirar los brazos de más", mide(D).brazo < 1.12, round(mide(D).brazo, 3))
comprueba("«pica un hoyo» sí saca la tierra; «remueve el café» no es cosa de la tierra", TR.lee("Un hombre pica un hoyo en tierra seca")["verbo"] == "cavar" and TR.lee("Un hombre pica un hoyo en tierra seca")["herramienta"] == "pico" and TR.lee("Una mujer remueve el café")["verbo"] is None)

D = hechos["Regi, hondo y cansado"]
comprueba("si no caben todas las paladas, salta el tiempo en los cortes y lo dice", D.saltos and any("saltos de tiempo" in x for x in D.avisos), (D.saltos, D.avisos))
W = TR.lee(CASOS[1][3], None, 5, 1.634)
E = FA.prepara(W, talle("baja", 1.634), 8)
F = hechos["Key, con vestido y deprisa en la arena"]
comprueba("la misma petición, exactamente lo mismo", all(np.array_equal(a[1], b[1]) for a, b in zip(E.claves, F.claves)) and all(np.array_equal(a["fin"], b["fin"]) for a, b in zip(E.trozos, F.trozos)))
W = TR.lee(CASOS[1][3], None, 6, 1.634)
G = FA.prepara(W, talle("baja", 1.634), 8)
comprueba("otra semilla, otras paladas", not all(np.array_equal(a[1], b[1]) for a, b in zip(G.claves, F.claves) if a[1].shape == b[1].shape))
z = hechos["un hombre muy alto y zurdo, en barro"]
comprueba("un zurdo echa la tierra a su derecha", z.es == -1 and z.monton[0] < 0 and F.monton[0] * F.es > 0, z.monton)
W = TR.lee("cava una zanja de tres metros", None, 5, 1.7)
Z = FA.prepara(W, talle("baja", 1.7), 6)
comprueba("lo que no alcanza sin moverse, lo hace a trozos, cambiando de sitio, y lo dice", any("cambia 2 veces de sitio" in x for x in Z.avisos) and len(Z.L.est) == 3 and Z.F["largo"] > 2.95, (Z.avisos, Z.F["largo"]))
L_ = FA.lugar(TR.lee("cava una zanja de treinta metros", None, 5, 1.7), 1.0)
comprueba("    y ni así, más de lo que cabe en un plano", len(L_.est) == FA.SITIOS and L_.F["largo"] < 5, L_.F["largo"])
C = FA.prepara(TR.lee("cava un hoyo hondo", None, 5, 1.7), talle("baja", 1.7), 16, None, [5.0, 10.0])
pozo = FA.prepara(TR.lee("cava un pozo de dos metros de hondo"), talle("baja", 1.20), 6)
comprueba("ni desde arriba llega al fondo de un pozo, y menos una niña", pozo.F["hondo"] < 0.6 and any("hondo de 2.0 m" in x for x in pozo.avisos), (pozo.F["hondo"], pozo.avisos))
comprueba("con los planos ya decididos, solo salta en sus cortes", set(C.saltos) <= {150, 300}, C.saltos)

print("== otros cuerpos, otras tierras ==")
for p in aparte:
    sale, mal = p.communicate(timeout=600)
    comprueba("se calculan aparte", p.returncode == 0, mal[-600:])
    for l in sale.splitlines():
        frase, dice = json.loads(l)
        comprueba(frase, all(ok for _, ok, _ in dice), [(q, x) for q, ok, x in dice if not ok])

print("== los planos, las manchas y la cara ==")
he, yo = FA.manchas(D)
comprueba("se ensucia poco a poco, y la herramienta antes", all((np.diff(v) > -1e-9).all() and v[0] == 0 for v in yo.values()) and he["barro"][60] > yo["barro"][60] > 0, (he["barro"][60], yo["barro"][60]))
x = FA.caras(D)
comprueba("aprieta al clavar y respira entre una palada y otra", {"esfuerzo", "cansado"} <= {q[1] for q in x} and [q[0] for q in x] == sorted(q[0] for q in x), x[:4])
for asp in (9 / 16, 16 / 9, 1.0):
    ok, bajo = True, 0.0
    for alt, foc in ((8, 40), (20, 35)):
        yo_ = np.array([(0, 0, 1.85), (0.3, 0, 1.0), (-0.3, 0, 1.0), (0.2, 0.1, 0), (-0.2, 0.1, 0), (0, -1.0, 0), (1.9, -0.6, 0), (1.1, -1.3, 0)])
        H, c = FA._cuadro(yo_, 35, alt, foc, asp)
        an, b = np.radians(35), np.radians(alt)
        d = np.array([np.sin(an) * np.cos(b), -np.cos(an) * np.cos(b), np.sin(b)])
        r_ = np.array([np.cos(an), np.sin(an), 0.0])
        L = H * foc / 36 * max(1.0, asp)
        q = yo_ - c
        k = L / (L - q @ d)
        y = q @ np.cross(d, r_) * k / H
        ok &= bool((np.abs(q @ r_ * k) < H * asp / 2).all() and (np.abs(y) < 0.5).all())
        bajo = max(bajo, 0.5 - y.min())
    comprueba(f"en un cuadro de {asp:.2f}, caben la persona, el hoyo y el montón", ok)
    if asp < 1:
        comprueba("    y lo de más abajo no queda debajo de los subtítulos", bajo < 0.74, round(float(bajo), 3))


def en_cuadro(p, puntos):
    """Dónde caen esos puntos en ese plano, vertical: (hacia la derecha, hacia arriba), de -0,5 a 0,5 del alto del cuadro."""
    an, b = np.radians(p["lado"]), np.radians(p["altura"])
    d, r_ = np.array([np.sin(an) * np.cos(b), -np.cos(an) * np.cos(b), np.sin(b)]), np.array([np.cos(an), np.sin(an), 0.0])
    q = puntos - (np.array(p["a"]) - [0, 0, 0.06 * p["alto"]])
    L = p["alto"] * p["focal"] / 36
    k = L / (L - q @ d) / p["alto"]
    return q @ r_ * k, q @ np.cross(d, r_) * k


D.matriz, D.giro = np.eye(4), 0.0
arriba = [round(float(en_cuadro(p, S.huesos["cabeza"] + [0, 0, 0.12])[1].max()), 3) for p, (f0, f1, S) in zip(FA.planos(D, "Regi"), D.partes)]
comprueba("en ningún plano se le sale la cabeza por arriba, ni al erguirse", len(arriba) == 3 and max(arriba) < 0.5, arriba)
xs = FA.en_fila([z.W, D.W])
suelo = [sorted(x + o.T.x[[0, -1]]) for x, o in zip(xs, (z, D))]
comprueba("dos que cavan a la vez: el suelo que abre uno no pisa el del otro, y no quedan lejos", suelo[0][1] < suelo[1][0] and xs[1] - xs[0] < 2.8 and abs(xs[0] + xs[1]) < 1e-6, (np.round(xs, 2), np.round(suelo, 2)))
for x, o in zip(xs, (z, D)):
    o.matriz, o.giro = np.eye(4), 0.0
    o.matriz[0, 3] = x
planos = FA.planos(D, "Regi", 9 / 16, [(z, "otro")])
fuera = [round(max(float(np.abs(u).max()) / (9 / 32), float(np.abs(v).max()) / 0.5), 3) for p in (planos[0], planos[-1]) for o in (D, z) for u, v in [en_cuadro(p, o.matriz[:3, 3] + np.concatenate([S.huesos["cabeza"] + [0, 0, 0.12] for *_, S in o.partes] + [[[0, 0.1, 0]]]))]]
comprueba("    al empezar y al acabar se ve a los dos, y de cerca, a uno", max(fuera) < 1 and planos[0]["con"] == ["Regi", "otro"] and planos[1]["con"] in ("Regi", "otro"), (fuera, [p["con"] for p in planos]))

print("\nTODO BIEN" if not fallos else f"\nFALLAN {len(fallos)}: " + "; ".join(fallos))
sys.exit(1 if fallos else 0)
