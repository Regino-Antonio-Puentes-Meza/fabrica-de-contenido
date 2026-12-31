"""    python panel/pruebas/prueba_revisor.py

El revisor del «3D realista» (motor/taller/estudio/revisor.py, sin Blender): fotogramas hechos a mano, con lo que se vio mal el 30-12-2026 en el vídeo de las
huellas (un frasco que flota junto a la mano, una ficha que cruza los dedos, un plato que no descansa en la mesa), y que lo que está bien no lo rechaza. Lo que
corrige de cada agarre (agarrado.py), lo que se aprende de ello (herramientas/memoria.py) y cómo se posan las manos y se gesticula al hablar (conversa.py).
Que un vídeo se para antes de su render final, en prueba_realista.py."""
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as N

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se puede probar (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(AQUI), str(RAIZ / "herramientas")]
from esqueletos import cuerpo, piel, talle  # noqa: E402
import agarrado as AD  # noqa: E402
import agarres as AG  # noqa: E402
import conversa as CV  # noqa: E402
import faena as FA  # noqa: E402
import manejo as MJ  # noqa: E402
import movimiento as MV  # noqa: E402
import revisor as RV  # noqa: E402
import solidos as SO  # noqa: E402

fallos = []
T = talle("alto", 1.75)
PIEL = {l: piel(T, l, 7) for l in "LR"}


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def junta(*trozos) -> SO.Forma:
    V, C, b = [], [], 0
    for v, c in trozos:
        V.append(np.asarray(v, float))
        C.append(np.asarray(SO.triangulos(c)) + b)
        b += len(V[-1])
    return SO.Forma(np.concatenate(V), np.concatenate(C))


def en(forma: SO.Forma, *p) -> SO.Forma:
    """Esa forma, en ese sitio."""
    M = np.eye(4)
    M[:3, 3] = p
    return SO.Forma(forma.V, forma.T, M)


FRASCO = junta(SO.torno([(0, 0), (.036, 0), (.036, .14), (.014, .17), (.014, .19), (0, .19)], 14, (0, 0, -.08)))
VARILLA, FINA = (junta(SO.torno([(0, 0), (r, 0), (r, .19), (0, .19)], 16, (0, 0, -.08))) for r in (.004, .012))
FICHA = junta(SO.caja((.30, .002, .18)))
HOJA = junta(SO.caja((.21, .0016, .297)))
REY = junta(SO.torno([(0, 0), (.017, 0), (.017, .012), (.009, .03), (.0075, .055), (.011, .062), (.010, .075), (.005, .08), (.005, .095), (0, .095)], 10, (0, 0, -.06)))
TAZA = junta(SO.torno([(0, 0), (.04, 0), (.04, .095), (.036, .095), (.034, .008), (0, .008)], 14, (0, 0, -.045)), *(SO.caja(t, p) for t, p in (((.034, .011, .011), (.056, 0, .037)), ((.034, .011, .011), (.056, 0, -.037)), ((.011, .011, .085), (.0725, 0, 0)))))
PLATO = junta(SO.torno([(0, 0), (.07, 0), (.13, .02), (.13, .024), (.07, .006), (0, .006)], 28))
MESA = junta(SO.caja((1.4, .8, .04), (0, 0, .73)), *(SO.caja((.05, .05, .71), (x, y, .355)) for x in (-.65, .65) for y in (-.35, .35)))
SUELO = junta(SO.caja((8, 8, .1), (0, 0, -.05)))


def coge(F: SO.Forma, l: str = "R", p=(0, 0, 0), margen=None):
    """Como lo hace agarrado.py: (la manera elegida, lo que medía sin corregir, el agarre corregido, la corrección, lo que mide)."""
    p = AD.borde(F, p, (0, 0, 1), (-1 if l == "R" else 1, 0, 0)) if isinstance(p, str) else p
    x = AD.por_donde(F, p, margen=margen)
    q, G, co, m, antes, _ = AD.coge(MJ.persona("a", T, None, (0, 0)), l, N(d=x["d"], e=1.0), np.array([(-1 if l == "R" else 1) * .23, -.34, 1.0]), np.eye(3), F, PIEL[l], x["V"])
    return x, q, antes, G, co, m


def mano(G, l: str = "R", va=(0, 0, 0), quien: str = "ana"):
    """Esa mano ya cerrada, como la lee el revisor de Blender; corrida `va` metros."""
    P = AD.posa(T, l, G, G.nu, PIEL[l]) + np.asarray(va, float)
    return N(quien=quien, lado=l, partes={n: P[i] for n, i in PIEL[l].partes.items()}, forma=RV._parcial(P, PIEL[l].C), centro=G.W + G.F * 0.045 + np.asarray(va, float), F=G.F, N=G.N, Z=np.cross(G.F, G.N), k=1.0)


def cosa(n: str, forma: SO.Forma, **mas):
    lo, hi = forma.caja()
    t = hi - lo
    suelo = bool(t[0] > 3 and t[1] > 3)
    return N(**{**dict(objeto_id=n, forma=forma, quieta=True, fija=True, propia=True, suelo=suelo, llano=False, suelta=bool(max(t) < 1.2), asiento=False), **mas})


def cuadro(cosas=(), manos=(), cuerpos=(), sostenidos=(), apoyan=(), frame: int = 42):
    return N(frame=frame, cosas=list(cosas), manos=list(manos), cuerpos=list(cuerpos), sostenidos=list(sostenidos), memo={}, apoyan=set(apoyan))


def lleva(n: str, forma, m, **mas):
    return N(**{**dict(objeto_id=n, forma=forma, manos=[m] if not isinstance(m, list) else m, categoria="cilindrico", gira=0.0, corre=0.0, eje=None, muneca=0.0), **mas})


def ve(C) -> dict:
    """{tipo: lo peor}, de un fotograma."""
    r: dict = {}
    for f in RV.revisa_cuadro(C):
        r.setdefault(f["tipo"], f)
    return r


print("1. Lo que alguien sostiene: ni flota, ni se clava, ni va por su cuenta")
_, q, _, G, _, _ = coge(FRASCO)
bien = mano(G)
con = lambda m, F=FRASCO, n="botella_01", **k: ve(cuadro([cosa(n, F, fija=False)], [m], sostenidos=[lleva(n, F, m, **k)]))      # noqa: E731
comprueba("un frasco bien cogido, aprobado", not con(bien), con(bien))
r = con(bien, VARILLA)
f = r.get("objeto_flotante", {})
comprueba("la mano cerrada para un frasco y dentro una varilla: «objeto_flotante», con su fotograma, su objeto y a cuánto le queda la mano", {"frame": 42, "objeto_id": "botella_01", "mano": "derecha", "personaje_id": "ana"}.items() <= f.items() and 1.0 < f["distancia_mano"] < 4.0 and f["arreglo"], r)
r = con(mano(G, va=G.N * 0.02))
comprueba("la mano dos centímetros dentro del frasco: «objeto_incrustado»", r.get("objeto_incrustado", {}).get("hondo", 0) > 0.7, r)
comprueba("un frasco que se inclina solo en una mano quieta: «orientacion_incoherente»", con(bien, gira=40.0).get("orientacion_incoherente", {}).get("giro_suelto") == 40.0)
comprueba("y si se corre por ella, también", con(bien, corre=0.05).get("orientacion_incoherente", {}).get("se_corre") == 5.0)
comprueba("si va cruzado respecto a los nudillos, los dedos no lo rodean", "cruzado" in con(bien, eje=G.F).get("orientacion_incoherente", {}) and not con(bien, eje=np.cross(G.F, G.N)))
comprueba("una muñeca doblada más de lo que da", con(bien, muneca=130.0).get("orientacion_incoherente", {}).get("muneca") == 130.0)
r = con(bien, en(FICHA, *(G.W + G.F * 0.06 + G.N * 0.012)), "ficha", categoria="pinza")
comprueba("una ficha que cruza los dedos: se clava, y no se da por cogida", "objeto_incrustado" in r and r["objeto_incrustado"]["hondo"] > 0.7, r)

print("2. Lo que se atraviesa")
sobre = lambda F, z: cosa("mesa", F, fija=True) if z is None else cosa("plato", en(F, 0, 0, z))      # noqa: E731
mesa = sobre(MESA, None)
palma = G.W + G.F * 0.09
hundida = mano(G, va=np.array([0, 0, 0.735]) - palma)
r = ve(cuadro([mesa], [hundida]))
comprueba("una mano metida en la mesa", r.get("solapamiento", {}).get("objeto_id") == "mesa", r)
comprueba("la misma, por encima: bien", not ve(cuadro([mesa], [mano(G, va=np.array([0, 0, 0.95]) - palma)])))
tronco = lambda x, q="ana": N(quien=q, k=1.0, forma=SO.Forma(*SO.caja((.34, .24, .6), (x, 0, 1.1)), maciza=True))      # noqa: E731
r = ve(cuadro([mesa], [mano(G, va=np.array([0, 0, 1.1]) - palma, quien="luis")], [tronco(0)]))
comprueba("una mano dentro del cuerpo de otro", r.get("solapamiento", {}).get("objeto_id") == "ana", r)
r = ve(cuadro([], [mano(G, va=np.array([0, 0, 1.1]) - palma)], [tronco(0)]))
comprueba("y dentro del suyo", "propio cuerpo" in r.get("solapamiento", {}).get("arreglo", ""), r)
r = ve(cuadro([cosa("armario", junta(SO.caja((.6, .5, 1.9), (.35, 0, .95))), suelta=False)], [], [tronco(0)]))
comprueba("un cuerpo metido en un armario", r.get("solapamiento", {}).get("con") == "ana", r)
bloque = lambda l, x: N(**{**vars(bien), "lado": l, "forma": SO.Forma(*SO.caja((.08, .05, .1), (x, 0, 1)), maciza=True), "partes": {"palma": np.array([[x, 0, 1.0]])}})      # noqa: E731
r = ve(cuadro([], [bloque("R", 0), bloque("L", 0.03)]))
comprueba("las dos manos de alguien, una dentro de la otra", "manos" in r.get("solapamiento", {}).get("arreglo", ""), r)
r = ve(cuadro([mesa, cosa("botella", en(FRASCO, 0, 0, .83)), cosa("jarra", en(FRASCO, .045, 0, .83))]))
comprueba("dos cosas en el mismo sitio", {r.get("solapamiento", {}).get("con"), r.get("solapamiento", {}).get("objeto_id")} == {"botella", "jarra"}, r)
r = ve(cuadro([mesa, cosa("Sábana", en(HOJA, 0, 0, .9)), cosa("Faldón", en(HOJA, 0, 0.0005, .9))]))
comprueba("una tela encima de otra no es un fallo", "solapamiento" not in r, r)

C = cuadro([cosa("caja", junta(SO.caja((.1, .1, .1), (.075, 0, 1))), fija=False)], [bloque("R", 0)])
r = ve(C)
C.casi = {("ana", "R"): {"caja"}}
comprueba("mientras la mano se cierra sobre lo que va a coger se le permite un roce de 1,5 cm; a la que pasa por ahí, no", "solapamiento" in r and not ve(C), (r, ve(C)))

print("3. Lo que descansa en algo")
comprueba("un plato puesto en la mesa: bien", not (r := ve(cuadro([mesa, sobre(PLATO, .75)]))), r)
r = ve(cuadro([mesa, sobre(PLATO, .79)]))
comprueba("a 4 cm de ella: «apoyo_flotante», y cuánto hay que bajarlo", r.get("apoyo_flotante", {}).get("distancia_superficie") == 4.0 and "z - 0.040" in r["apoyo_flotante"]["arreglo"], r)
r = ve(cuadro([mesa, sobre(PLATO, .735)]))
comprueba("hundido en ella: «apoyo_hundido»", r.get("apoyo_hundido", {}).get("hundido") == 1.5, r)
r = ve(cuadro([mesa, cosa("plato", en(PLATO, .74, 0, .75))]))
comprueba("con más de medio plato fuera: «apoyo_inestable»", "apoyo_inestable" in r, r)
comprueba("si alguien lo sujeta, no se cae", "apoyo_inestable" not in ve(cuadro([mesa, cosa("plato", en(PLATO, .74, 0, .75)), cosa("soporte", junta(SO.caja((.05, .05, .76), (.85, 0, .38))))])))
comprueba("lo que se mueve no se mira aquí", not ve(cuadro([mesa, cosa("plato", en(PLATO, 0, 0, .9), quieta=False)])))
r = ve(cuadro([mesa], [mano(G, va=np.array([0, 0, 0.90]) - palma)], apoyan={("ana", "R")}))
comprueba("una mano que dice que descansa y está en el aire", r.get("apoyo_flotante", {}).get("objeto_id") == "mano derecha", r)

print("4. El registro, y cuándo se para")
dos: list = []
for f, F in ((40, FINA), (42, VARILLA), (44, FINA)):
    dos += RV.revisa_cuadro(cuadro([cosa("botella_01", F, fija=False)], [bien], sostenidos=[lleva("botella_01", F, bien)], frame=f))
rev = RV.informe(dos)
x = (rev["fallas"].get("objeto_flotante") or [{}])
comprueba("de lo mismo en varios fotogramas, un fallo: el peor, con desde y hasta cuándo", rev["estado"] == "requiere corrección" and len(x) == 1 and (x[0]["frame"], x[0]["desde"], x[0]["hasta"]) == (42, 40, 44), rev)
comprueba("se puede guardar tal cual en un JSON, sin nada de dentro", json.loads(json.dumps(rev)) == rev and not any(k.startswith("_") for k in x[0]))
rev = RV.informe(dos, ve=lambda f: False)
comprueba("lo que no se ve en cámara se apunta y no para nada", rev["estado"] == "aprobada" and not rev["fallas"] and rev["avisos"]["objeto_flotante"], rev)
comprueba("sin fallos, aprobada", RV.informe([])["estado"] == "aprobada")
comprueba("y se dice en una línea por fallo, con su arreglo", len(l := RV.frases(RV.informe(dos))) == 1 and "del 40 al 44" in l[0] and "botella_01" in l[0], l)


class Vacia:
    """Una escena sin gente ni cosas: lo que se ve cuando el .blend no se ha abierto."""
    def __init__(s, *_): s.gente, s.cosas, s.esc = {}, {}, N(camera=None)
    def cierra(s): s.cerrada = True


antes, RV.Lector = RV.Lector, Vacia
try:
    comprueba("una escena vacía no se aprueba: se dice que no hay nada que revisar", False, RV.revisa())
except RV.SinEscena as e:
    comprueba("una escena vacía no se aprueba: se dice que no hay nada que revisar", "nada que revisar" in str(e))
RV.Lector = antes

try:
    RV._estan([40, 90], 30)
    comprueba("pedir fotogramas que la escena no tiene no la aprueba", False)
except RV.SinEscena as e:
    comprueba("pedir fotogramas que la escena no tiene no la aprueba: se dice hasta cuál llega", "30" in str(e) and RV._estan([10, 90], 30) == [10])

print("5. Cómo se coge cada cosa, por su forma")
CLASES = {"frasco": (FRASCO, (0, 0, 0), "puno", "cilindrico"), "taza por su asa": (TAZA, (.0725, 0, 0), None, "asa"), "ficha": (FICHA, "el lado", "canto", "pinza"), "hoja por arriba": (HOJA, "arriba", "canto", "pinza"), "carta por la esquina": (FICHA, "la esquina", "canto", "pinza"), "rey de ajedrez": (REY, (0, 0, 0), "pinza", "pinza")}
hechos = {}
for n, (F, p, tipo, clase) in CLASES.items():
    x, q, antes_, G2, c, m = hechos[n] = coge(F, "R", p)
    m2 = mano(G2)
    r = ve(cuadro([cosa(n, F, fija=False)], [m2], sostenidos=[lleva(n, F, m2, categoria=q.get("clase") or AG.CLASE[q["tipo"]])]))
    comprueba(f"{n}: {q['tipo']}, y el revisor lo aprueba", (tipo is None or q["tipo"] == tipo) and (q.get("clase") or AG.CLASE[q["tipo"]]) == clase and not r, (q["tipo"], q.get("clase"), r, c))
x, q, _, G2, _, _ = hechos["ficha"]
P = AD.posa(T, "R", G2, G2.nu, PIEL["R"])
lado = np.sign(q["p"][0])
entra = {d: round(float((0.15 - P[PIEL["R"].partes[d]][:, 0] * lado).max()), 3) for d in AG.DEDOS[:4]}      # los cuatro que rodean el borde; el pulgar va por la otra cara, por donde viene la mano
comprueba("lo impreso no se tapa: los dedos no entran más de 3 cm desde el borde", max(entra.values()) < 0.030, entra)
caras = {d: float(np.median((P[PIEL["R"].partes[d]] @ np.array(q["palma"])))) for d in ("thumb", "f_index", "f_middle")}
comprueba("el pulgar va por una cara, y el índice y el corazón por la otra", caras["thumb"] * caras["f_index"] < 0 and caras["f_index"] * caras["f_middle"] > 0, caras)
nu = hechos["rey de ajedrez"][3].nu
comprueba("lo menudo, con tres dedos y desde arriba: el anular y el meñique, sueltos y sin tocarlo", hechos["rey de ajedrez"][3].F[2] < -0.3 and all(REY.lejos(AD.posa(T, "R", hechos["rey de ajedrez"][3], nu, PIEL["R"])[PIEL["R"].partes[d]]).min() > 0 for d in ("f_ring", "f_pinky")), str(hechos["rey de ajedrez"][3].F))
x = AD.por_donde(FICHA, AD.borde(FICHA, "el lado", (0, 0, 1), (-1, 0, 0)))
mal = next(v for v in x["V"] if abs(v["dedos"][2]) > 0.7 and AD.malo(AD.mide(T, "R", AG.mano(T, "R", x["d"], v, crudo=True), FICHA, PIEL["R"])) > 0)
Gm = AG.mano(T, "R", x["d"], mal, crudo=True)
r = ve(cuadro([cosa("ficha", FICHA, fija=False)], [mano(Gm)], sostenidos=[lleva("ficha", FICHA, mano(Gm), categoria="pinza")]))
comprueba("cogida en diagonal, el anular la atraviesa: aunque dentro de un dedo nada llegue a 7 mm de su piel, el revisor lo ve", list(r) == ["objeto_incrustado"], r)
try:
    AD.borde(HOJA, "por ahí", (0, 0, 1), (1, 0, 0))
    comprueba("un sitio que no se entiende se dice", False)
except ValueError as e:
    comprueba("un sitio que no se entiende se dice", "por arriba" in str(e))
M = AG.guia("R", G.F, G.N)
F_, f_, n_, w_ = FA._sitio(T, "R", M, 0.02)
comprueba("la mano queda donde se ha calculado, sin los 1,3 cm que se quedaba atrás", np.allclose(AG.del_empty(T, "R", M, 0.02), w_ - F_ * FA.HUNDE * T.k) and 0.008 < np.linalg.norm(AG.muneca(T, "R", M, 0.02) - AG.del_empty(T, "R", M, 0.02)) < 0.02)

print("6. Lo que se aprende de cada corrección")
with tempfile.TemporaryDirectory() as d:
    os.environ["NOCTURNO_DATOS"] = d
    import memoria as MM  # noqa: E402
    corr = lambda n, c, a="cilindrico", **k: {"objeto": n, "objeto_id": n.title(), "personaje_id": "ana", "agarre": a, "tipo": "puno", "corrige": c, "antes": {"falta": 0.0, "hondo": 1.6}, "despues": {"falta": 0.0, "hondo": 0.3}, **k}      # noqa: E731
    coge_ = lambda n: {"objeto_id": n.title(), "personaje_id": "ana", "lado": "R", "categoria": "cilindrico"}      # noqa: E731
    ok = lambda *a, malos=(), cog=(): {"estado": "requiere corrección" if malos else "aprobada", "fallas": {"objeto_incrustado": [{"objeto_id": m.title(), "personaje_id": "ana", "frame": 3} for m in malos]} if malos else {}, "avisos": {}, "sostenidos": [coge_(n) for n in cog], "agarres": list(a)}      # noqa: E731
    comprueba("al principio no se sabe nada", MM.agarres() == {"objetos": {}, "categorias": {}})
    r = MM.aprende_agarres(ok(corr("Frasco.001", {"palma_mm": 12.0, "cierre": {"thumb": -10.0}, "mueve": [0, 7.0, 0, 0, 0, 0]})), "v/uno")
    comprueba("lo que se corrigió y ha salido bien, se aprende de ese objeto", r["aprende"] == ["frasco"] and MM.agarres()["objetos"]["frasco"]["cilindrico"] == {"palma_mm": 12.0, "cierre": {"thumb": -10.0}, "mueve": [0, 7.0, 0, 0, 0, 0]}, (r, MM.agarres()))
    comprueba("con uno solo no se cambia cómo se cogen todos los de su clase", MM.agarres()["categorias"] == {})
    r = MM.aprende_agarres(ok(corr("vaso", {"palma_mm": 6.0}), malos=["vaso"]), "v/uno")
    comprueba("lo que sigue mal no se aprende", "vaso" not in MM.agarres()["objetos"], r)
    MM.aprende_agarres(ok(corr("lata", {"palma_mm": 8.0, "cierre": {"thumb": 6.0, "f_index": 4.0}})), "v/dos")
    c = MM.agarres()["categorias"]
    comprueba("con dos, lo que tienen en común vale para los que se cogen igual; en lo que se contradicen, nada", c == {"cilindrico": {"palma_mm": 10.0}}, c)
    AG.AJUSTES = MM.agarres()
    pun = {"tipo": "puno", "p": (0, 0, 0), "palma": (0, -1, 0), "eje": (0, 0, 1), "dedos": None, "radio": 0.03, "mano": None}
    comprueba("y así se coge: lo suyo, si es conocido; lo de su clase, si nadie lo ha cogido aún; y lo que la casa ya sabe coger no se toca", AG.ajuste("Frasco 2", pun)["palma_mm"] == 12.0 and AG.ajuste("tarro raro", pun) == {"palma_mm": 10.0} and AG.ajuste("caja", pun) is None and AG.ajuste("tarro raro", {**pun, "tipo": "gancho"}) is None)
    d_ = {"tam": (.07, .07, .19), "forma_de_verdad": FRASCO, "nombre": "frasco", "puntos": [pun]}
    a_, b_ = AG.mano(T, "R", d_, {**pun, "radio": 0.036}), AG.mano(T, "R", d_, {**pun, "radio": 0.036}, crudo=True)
    comprueba("la mano se separa y el pulgar se abre lo aprendido", 0.003 < float((b_.W - a_.W) @ b_.N) < 0.02 and a_.nu["thumb"][1][0] < b_.nu["thumb"][1][0] - 5, (a_.W - b_.W, a_.nu["thumb"], b_.nu["thumb"]))
    AG.AJUSTES = {}
    r = MM.aprende_agarres(ok(corr("lupa", {"palma_mm": 9.0}, a_prueba=True), malos=["lupa"], cog=["lupa"]), "v/tres")
    comprueba("lo que propone el revisor, a prueba: se usa al volver a montar, y aún no cuenta para los demás", r["prueba"] == ["lupa"] and "lupa" in MM.agarres()["objetos"] and MM.agarres()["categorias"]["cilindrico"] == {"palma_mm": 10.0}, r)
    r = MM.aprende_agarres(ok(cog=["lupa"]), "v/otra")
    comprueba("y no lo decide otra escena", r["aprende"] == [])
    r = MM.aprende_agarres(ok(cog=["lupa"]), "v/tres")
    comprueba("si así pasa, se aprende", r["aprende"] == ["lupa"] and MM.agarres()["categorias"]["cilindrico"] == {"palma_mm": 9.0}, (r, MM.agarres()["categorias"]))
    MM.aprende_agarres(ok(corr("sello", {"palma_mm": 9.0}, a_prueba=True), malos=["sello"], cog=["sello"]), "v/tres")
    r = MM.aprende_agarres(ok(corr("sello", {"palma_mm": 4.0}, a_prueba=True), malos=["sello"], cog=["sello"]), "v/tres")
    comprueba("y si no pasa, se olvida y no se prueba sin fin", r["olvida"] == ["sello"] and not r["prueba"] and "sello" not in MM.agarres()["objetos"], r)
    MM.aprende_agarres(ok(corr("cosa", {"palma_mm": 400.0}), corr("cosa", {"palma_mm": float("nan")}), corr("cosa", {"cierre": {"nariz": 3}}), corr("cosa", {"palma_mm": 3.0}, "tentaculo")), "v/x")
    comprueba("un disparate no se guarda", "cosa" not in MM.agarres()["objetos"])
    MM.olvida_agarre("Lupa")
    comprueba("se puede olvidar", "lupa" not in MM.agarres()["objetos"])
    comprueba("si el fichero está roto, se empieza de cero en vez de caerse", (MM.carpeta() / "agarres.json").write_text("{", encoding="utf-8") and MM.agarres() == {"objetos": {}, "categorias": {}})

dicho = [{"que": n, "objeto": n, "personaje": "b", "lado": "R", "categoria": "cilindrico", "tipo": "puno", "corrige": {"palma_mm": 9.0}, "falta": 0.0, "hondo": 0.1} for n in ("frasco", "botella")]
r = RV._corregidos(N(esc={"sostiene": json.dumps(dicho)}), [{"objeto_id": "frasco", "personaje_id": "b"}, {"objeto_id": "botella", "personaje_id": "a"}])
comprueba("solo se aprende de lo que se ha mirado: de una botella sin modelar, que es un bulto a rayas, nada", [x["objeto"] for x in r] == ["frasco"], r)

print("7. Las manos de quien conversa")
c = cuerpo(T)
for n in CV.EN_LA_MESA:
    for s in (1, 2, 3):
        nombre, M_ = CV.en_la_mesa(n, s)
        # la piel de mentira es más gorda en la palma que la de verdad: aquí solo se mira que las dos manos estén sobre la mesa y sean distintas
        z = [M_[l][0][2] for l in "LR"]
        if not (nombre == n and all(0.01 < v < 0.09 for v in z) and M_["L"][0][0] > 0 > M_["R"][0][0]):
            comprueba(f"manos «{n}» (semilla {s})", False, (nombre, z))
comprueba("cuatro maneras de posar las manos en la mesa, sobre ella y cada mano a su lado", len(CV.EN_LA_MESA) == 4)
comprueba("cada uno tiene la suya, y siempre la misma", len({CV.en_la_mesa(None, s)[0] for s in range(30)}) >= 3 and CV.en_la_mesa(None, 5)[0] == CV.en_la_mesa(None, 5)[0])
comprueba("quien coge algo o gesticula no las tiene cogidas una con otra", {CV.en_la_mesa(None, s, True)[0] for s in range(40)} <= {"sueltas", "planas"})
comprueba("dicho de otra manera, también", CV.en_la_mesa("cruzadas")[0] == "juntas" and CV.en_la_mesa("entrecruzadas")[0] == "entrelazadas")
try:
    CV.en_la_mesa("del revés")
    comprueba("y lo que no existe se dice", False)
except ValueError as e:
    comprueba("y lo que no existe se dice", "entrelazadas" in str(e))
comprueba("los gestos de una conversación son órdenes como las demás", set(CV.CONVERSA) <= set(MV.GESTOS) and MV.GESTO_DE["encogerse_de_hombros"] == "encoge_los_hombros")

import indicacion as IN  # noqa: E402


def frase(t: str) -> dict:
    av: list = []
    J = IN.escena({"indicacion": t}, av)
    return {p["personaje_id"]: p for p in J["personajes"]} | {"·": av}


g = lambda p: [x[0] for x in p.get("gestos") or []]      # noqa: E731
r = frase("Un médico habla con una mujer; ella se encoge de hombros y él cuenta con los dedos.")
comprueba("se piden con una frase, y a cada uno lo suyo", g(r["mujer"]) == ["encoge_los_hombros"] and g(r["médico"]) == ["cuenta_con_los_dedos"] and not r["·"], r)
r = frase("Un hombre abre las manos y luego se lleva la mano al pecho.")
comprueba("uno detrás de otro", g(r["hombre"]) == ["abre_las_manos", "mano_al_pecho"], r)
r = frase("Dos hombres charlan sentados a la mesa con las manos entrelazadas.")
comprueba("y cómo tienen las manos en la mesa", [r[k]["hace"][0].get("manos") for k in ("hombre_1", "hombre_2")] == ["entrelazadas"] * 2, r)
r = frase("Una niña cuenta un cuento.")
comprueba("contar un cuento sigue siendo hablar", g(r["niña"]) == ["explica"], r)

print("TODO BIEN" if not fallos else f"FALLAN {len(fallos)}: " + "; ".join(fallos))
sys.exit(1 if fallos else 0)
