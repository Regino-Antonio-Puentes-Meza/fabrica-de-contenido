"""    python panel/pruebas/prueba_lenguaje.py

Cómo se dicen las cosas en una frase del «3D realista» (motor/taller/estudio/indicacion.py, sin Blender): lo que se dice con varias palabras y es
un solo verbo («da un paseo», «echa a correr»), el que solo ayuda a otro («se ponen a caminar», «intenta levantar»), lo que se niega, los gestos y
las caras en su momento, lo que «vuelve» o «ayuda a», cómo es cada cosa que se coge («una gran maleta de color rojo oscuro»), y las palabras de
los dos lados del Atlántico. Cómo va vestido alguien («un vestido de flores», «vestida de rojo», «camisa de verano»). Y que quien hace un gesto en medio de lo demás lo haga cuando le toca, y con la mano que tiene libre."""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se puede probar (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from esqueletos import cuerpo, talle  # noqa: E402
import agarres as AG  # noqa: E402
import indicacion as IN  # noqa: E402
import pedido as PD  # noqa: E402
import manejo as MJ  # noqa: E402
import reparto as RP  # noqa: E402
import trabajos as TR  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def lee(frase: str, **mas) -> tuple:
    avisos = []
    return IN.escena({"indicacion": frase, **mas}, avisos, ("Key", "Regi")), avisos


def que_hacen(J: dict) -> list:
    """Lo de cada uno, en corto: «camina», «pasea por la orilla», «coge caja», «saluda», «cara sonrisa»…; y aparte lo que va a la vez."""
    def orden(o):
        if isinstance(o, str):
            return o
        v = o.get("verbo")
        return v if v else " ".join(str(x) for k, x in list(o.items())[:1] for x in (k, x) if x)
    r = []
    for p in J.get("personajes", []):
        a_la_vez = [g[0] for g in p.get("gestos") or []] + [f"cara {c}" for _, c in p.get("expresion") or [] if c != "neutro"]
        r.append(([p["animacion"]] if "animacion" in p else ["trabaja"] if "trabajo" in p else [orden(o) for o in p.get("hace") or []], a_la_vez))
    return r


# lo que hace cada uno, en orden, y lo que hace a la vez
FRASES = {
    "lo que se da, se echa o se hace y no es una cosa": {
        "Una pareja da un paseo por la playa": [(["pasea por la orilla"], []), (["pasea por la orilla"], [])],
        "Dos ancianos dan una vuelta por el parque": [(["pasea"], []), (["pasea"], [])],
        "Una pareja está dando un paseo por la orilla": [(["pasea por la orilla"], []), (["pasea por la orilla"], [])],
        "Un hombre da saltos": [(["salta"], [])],
        "Un anciano se toma un descanso": [(["espera"], [])],
        "Una profesora da una clase en la plaza": [([], ["explica"])],
        "Un cartero da los buenos días": [([], ["saluda"])],
        "Un hombre le da una caja a una mujer": [(["da caja"], []), ([], [])],
    },
    "el verbo que solo ayuda a otro": {
        "Una niña echa a correr por la orilla": [(["corre por la orilla"], [])],
        "Dos amigos se ponen a caminar por el bosque": [(["camina"], []), (["camina"], [])],
        "Un chico va corriendo por la calle": [(["corre"], [])],
        "Un hombre sale corriendo de su casa": [(["corre"], [])],
        "Una mujer intenta levantar una caja": [(["coge caja"], [])],
        "Un hombre vuelve a coger la pala": [(["coge pala"], [])],
        "Un hombre se vuelve a sentar": [(["sienta"], [])],
        "Un hombre empieza a cavar un hoyo": [(["trabaja"], [])],
        "Un hombre no para de correr": [(["corre"], [])],
    },
    "cada gesto y cada cara, cuando toca": {
        "Un hombre da unos pasos y saluda": [(["camina", "saluda"], [])],
        "Un hombre se da la vuelta y saluda": [(["gira", "saluda"], [])],
        "Un hombre saluda y se va andando": [(["saluda", "camina"], [])],
        "Una mujer saluda mientras camina por la playa": [(["camina por la orilla"], ["saluda"])],
        "Un hombre camina saludando": [(["camina"], ["saluda"])],
        "Una chica coge una cesta, sonríe y se va": [(["coge cesta", "cara sonrisa", "camina"], [])],
        "Una mujer llora": [([], ["cara llorando"])],
        "Un hombre se ríe mientras camina": [(["camina"], ["cara risa"])],
        "Una mujer va a la orilla y vuelve corriendo": [(["camina orilla", "corre donde estaba"], [])],
    },
    "lo mismo, dicho a los dos lados del Atlántico": {
        "Un vaquero agarra un balde y se va": [(["coge cubo", "camina"], [])],
        "Una muchacha se voltea y sonríe": [(["gira", "cara sonrisa"], [])],
        "Un campesino siembra un árbol": [(["trabaja"], [])],
        "Un niño ayuda a su padre a cavar un hoyo": [(["trabaja"], []), (["trabaja"], [])],
    },
}
for que, casos in FRASES.items():
    print(que[0].upper() + que[1:])
    for frase, pide in casos.items():
        J, avisos = lee(frase)
        hay = que_hacen(J)
        comprueba(f"«{frase}»", hay == pide, hay)
        if any(o[1] == "paseo" or o[1] == "vuelta" for o in J.get("_pendientes") or []):
            comprueba("  y no pide que nadie modele un paseo", False, J["_pendientes"])

print("Lo que se niega, y lo que aún no se sabe hacer")
for frase, dice, pendiente in (("Un hombre no puede levantar la caja", "no puede levantar", False), ("Una madre le da un abrazo a su hija", "da un abrazo", True), ("Dos niñas se dan la mano", "se dan la mano", True), ("Una mujer toma el sol en la playa", "toma el sol", True), ("Un turista se hace una foto en la plaza", "se hace una foto", True)):
    J, avisos = lee(frase)
    comprueba(f"«{frase}»: sale, no lo hace y lo dice", all(not h for h, _ in que_hacen(J)) and any(dice in a for a in avisos), (que_hacen(J), avisos))
    comprueba("  y " + ("queda apuntado para aprenderlo" if pendiente else "no es algo que haya que aprender"), bool(J.get("_pendientes")) == pendiente and not any(t == "objeto" for t, _ in J.get("_pendientes") or []), J.get("_pendientes"))
J, avisos = lee("Una mujer no se mueve")
comprueba("«Una mujer no se mueve»: se queda quieta, sin aviso", que_hacen(J) in ([(["espera"], [])], [([], [])]) and not avisos, (que_hacen(J), avisos))

print("Cómo es lo que se coge")
COSAS = {
    "Una niña coge una pelota roja": [{"objeto_id": "pelota", "color": "rojo"}],
    "Un hombre con una gran maleta de color rojo oscuro camina por la calle": [{"objeto_id": "maleta", "color": "rojo oscuro", "escala": 1.35}],
    "Una mujer lleva un cubo azul lleno de agua": [{"objeto_id": "cubo", "color": "azul", "lleno": 1.0}],
    "Un hombre lleva un saco sucio al hombro": [{"objeto_id": "saco", "estado": {"barro": 0.5, "polvo": 0.4}}],
    "Una niña con una pelota roja y un niño con una pelota azul corren por la playa": [{"objeto_id": "pelota", "color": "rojo"}, {"objeto_id": "pelota 2", "color": "azul"}],
    "Una mujer lleva una botella de vino": [],
    "Una niña coge un cubo y lo llena en el mar": [],
}
for frase, pide in COSAS.items():
    J, avisos = lee(frase)
    comprueba(f"«{frase}»", (J.get("objetos") or []) == pide, J.get("objetos"))
J, _ = lee("Un hombre levanta una caja muy pesada")
comprueba("«una caja muy pesada» pesa más que una caja", J["objetos"][0]["agarre"]["peso"] > 1.8 * AG.COSAS["caja"]["peso"], J["objetos"])
J, _ = lee("Una niña con una pelota roja y un niño con una pelota azul corren por la playa")
comprueba("cada uno lleva la suya", [p["lleva"] for p in J["personajes"]] == ["pelota", "pelota 2"], [p.get("lleva") for p in J["personajes"]])
J, _ = lee("Una lancha roja pasa por el mar")
comprueba("«una lancha roja» que pasa también lleva su color", J["objetos"][0].get("color") == "rojo", J["objetos"])

print("La frase dice lo que pasa, y el JSON quién es cada uno")


def puestos(frase, *gente):
    J, avisos = lee(frase, personajes=[{"personaje_id": n, "descripcion": d} for n, d in gente])
    return {p["personaje_id"]: p.get("hace") for p in J["personajes"]}, avisos


sale, _ = puestos("Una niña da la pelota a su padre", ("papa", "un hombre de 40 años"), ("lia", "una niña con trenzas"))
comprueba("a cada uno lo suyo, estén en el orden que estén", sale == {"papa": None, "lia": [{"da": "pelota", "a": "papa"}]}, sale)
sale, _ = puestos("Un anciano coge una caja y se la da a un muchacho", ("leo", "un joven de 20 años"), ("abel", "un hombre de 80 años"))
comprueba("  también por la edad", sale == {"leo": None, "abel": [{"coge": "caja"}, {"da": "caja", "a": "leo"}]}, sale)
sale, _ = puestos("Ana coge un cubo y se lo da a Luis", ("Luis", "un hombre calvo"), ("Ana", "una mujer pelirroja"))
comprueba("  y si se llaman igual, por el nombre", sale == {"Luis": None, "Ana": [{"coge": "cubo"}, {"da": "cubo", "a": "Luis"}]}, sale)
sale, avisos = puestos("Ana llena un cubo y se lo da a su hijo", ("Ana", "una mujer pelirroja"))
comprueba("quien solo sale en la frase se añade, y se avisa", list(sale) == ["Ana", "hijo"] and sale["Ana"][-1] == {"da": "cubo", "a": "hijo"} and any("no está en «personajes»" in a for a in avisos), (sale, avisos))
sale, avisos = puestos("Dos hombres cavan una zanja", ("p1", "un obrero"), ("p2", "un obrero mayor"))
comprueba("y si están todos, no se añade a nadie", list(sale) == ["p1", "p2"] and not any("no está en" in a for a in avisos), (sale, avisos))

print("De una mano a otra")
MANO = {      # la frase, lo que hace cada uno y lo que ya lleva
    "Una mujer coge una pala del suelo, se la cambia de mano y la deja en el suelo": ([[{"coge": "pala"}, {"cambia": "pala"}, {"deja": "pala"}]], [None]),
    "Un hombre cambia la maleta de mano y saluda": ([[{"cambia": "maleta"}, "saluda"]], ["maleta"]),
    "Un cartero pasa el paquete a la otra mano": ([[{"cambia": "caja"}]], ["caja"]),
    "Una niña le pasa la pelota a su hermano": ([[{"da": "pelota", "a": "hermano"}], None], [None, None]),
    "Dos hombres se pasan una caja": ([[{"da": "caja", "a": "hombre_2"}], None], ["caja", None]),
}
for frase, (hacen, llevan) in MANO.items():
    J, _ = lee(frase)
    comprueba(f"«{frase}»", [p.get("hace") for p in J["personajes"]] == hacen and [p.get("lleva") for p in J["personajes"]] == llevan, [(p["personaje_id"], p.get("hace"), p.get("lleva")) for p in J["personajes"]])

print("Lo que aún no se sabe hacer")
# quién sale y qué tiene en la mano; siempre se dice que eso no lo hace, y queda apuntado
AUN_NO = {
    "Una niña come una manzana": ["manzana"],
    "Un hombre dibuja un mapa": ["mapa"],
    "Un hombre corta leña con un hacha": ["hacha"],
    "Un grupo de amigos baila en la plaza": [None, None, None],
    "Un hombre pinta una pared": [None],
    "Un niño se esconde detrás de un árbol": [None],
    "Una anciana riega las flores con una regadera": ["regadera"],
}
for frase, manos in AUN_NO.items():
    J, avisos = lee(frase)
    comprueba(f"«{frase}»", [p.get("lleva") for p in J["personajes"]] == manos and any("todavía no sé hacer eso" in a for a in avisos) and all(p["descripcion"].split()[-1] not in ("se", "un", "lee", "corta") for p in J["personajes"]), (J["personajes"], avisos))
J, _ = lee("Una mujer riega las plantas")
comprueba("«riega las plantas»: con un cubo lleno, y no planta nada", J["personajes"][0].get("lleva") == {"que": "cubo", "lleno": 1.0} and "trabajo" not in J["personajes"][0], J["personajes"])
J, _ = lee("Una mujer con falda corta camina por la playa")
comprueba("una falda corta no corta nada", [next(iter(h)) for h in J["personajes"][0]["hace"]] == ["camina"], J["personajes"])

print("Un gesto en medio de lo demás")
T = talle("alto", 1.80)
QUE = {**AG.COSAS["cubo"], "nombre": "cubo"}


def hace(ordenes, cosas=None, segundos=9, **k):
    g = MJ.persona("hombre", T, cuerpo(T), (0, 1.5), 0, ordenes, **k)
    return MJ.prepara([g], cosas or {}, MJ.mundo(), segundos)


D = hace([{"verbo": "camina", "metros": 2.6}, "saluda", {"cara": "sonrisa"}])
g = D.gente["hombre"]
v = np.linalg.norm(np.diff(g.S.raiz[:, :2], axis=0), axis=1) * 30
(gesto, desde, dura), = g.a_su_hora
para = max(np.nonzero(v > 0.25)[0]) / 30
comprueba("«da unos pasos y saluda»: saluda cuando ya se ha parado", gesto == "saluda" and desde > para - 0.35 and abs(float(np.ptp(g.S.raiz[:, 1])) - 2.6) < 0.35, (desde, para, float(np.ptp(g.S.raiz[:, 1]))))
comprueba("  y sonríe después", [c for _, c in g.pone_cara] == ["sonrisa"] and g.pone_cara[0][0] >= desde + dura - 0.2, g.pone_cara)
D = hace([{"coge": "cubo"}, "saluda"], {"cubo": MJ.cosa("cubo", QUE, (-0.3, 0.5, 0))}, mano="R")
g = D.gente["hombre"]
i = int((g.a_su_hora[0][1] + 1.0) * 30)
brazo = g.S.info["brazos"]
comprueba("con el cubo en la derecha, saluda con la izquierda", brazo["L"][1][i][2] > 0.6 > brazo["R"][1][i][2], (brazo["L"][1][i], brazo["R"][1][i]))
CAJA = {**AG.COSAS["caja"], "nombre": "caja"}
D = hace([{"coge": "caja"}, "saluda"], {"caja": MJ.cosa("caja", CAJA, (0, 0.4, 0))})
comprueba("y con las dos ocupadas no saluda, y lo dice", not D.gente["hombre"].a_su_hora and any("dos manos ocupadas" in a for a in D.avisos), D.avisos)

print("Las palabras que son dos cosas")
def entera(frase: str) -> tuple:
    """Con el sitio y sus cosas, tal como la va a montar escena.py."""
    av = []
    return PD.lee({"escena_id": "x", "indicacion": frase}, av), av


# «una vieja» es alguien, y «una vieja maleta», una maleta; «gran» es cómo es una fuente, y no una cosa; «saca» no es un saco, ni «descargan» el nombre de unas cajas
DOBLES = {
    "Una mujer coge una vieja maleta": (1, ["coge maleta"], {"maleta"}),
    "Una mujer camina junto a un viejo molino": (1, ["camina"], {"molino"}),
    "Un viejo camión pasa por la carretera": (0, [], {"camion"}),
    "Una vieja barca flota en el lago": (0, [], set()),
    "Una plaza con una gran fuente y una hermosa estatua": (0, [], {"fuente", "estatua"}),
    "Un parque con un gran tobogán rojo": (0, [], {"tobogan"}),
    "Un viejo pescador saca una red del agua": (1, ["coge red"], set()),
    "Una vieja planta un árbol": (1, ["trabaja"], set()),
    "Dos obreros descargan cajas de un camión": (2, ["coge caja"], {"camion"}),
    "Dos hombres apilan cajas en una plaza": (2, [], {"caja_1", "caja_2", "caja_3"}),
    "Un hombre saca la tierra de una zanja": (1, ["trabaja"], set()),
    "Un hombre y una vieja miran el mar": (2, [], set()),
}
for f, (cuantos, primero, cosas) in DOBLES.items():
    J, av = entera(f)
    h = que_hacen(J)
    hay = {o["objeto_id"] for o in J.get("objetos") or []}
    comprueba(f"«{f}»", (len(J.get("personajes") or []), h[0][0] if h else [], hay) == (cuantos, primero, cosas), (h, hay, av))
q = {o["objeto_id"]: o for f in ("Una plaza con una gran fuente", "Un parque con un gran tobogán rojo", "Una mujer coge una vieja maleta") for o in entera(f)[0]["objetos"]}
comprueba("y lo que dicen de la cosa es de ella: la fuente, grande; el tobogán, grande y rojo; la maleta, con polvo", q["fuente"]["escala"] > 1.2 and q["tobogan"]["escala"] > 1.2 and "rojo" in q["tobogan"]["descripcion"] and q["maleta"]["estado"]["polvo"] > 0.2, q)
comprueba("lo que aún no se sabe hacer se dice, también si va delante de una cosa sin artículo", all(any("todavía no sé hacer eso" in a for a in entera(f)[1]) for f in ("Dos hombres apilan cajas en una plaza", "Dos niños persiguen palomas en una plaza", "Una turista saca una foto de la iglesia")))

print("Lo que no es alguien, y lo que es de varios")
gente = lambda J: [p.get("descripcion") for p in J.get("personajes") or []]
mal = {}
for f in ("Una ola gigante se acerca a un faro", "El sol se pone detrás de las montañas", "Las nubes avanzan sobre el pueblo", "El humo sube de una chimenea", "La luna ilumina el bosque", "Las hojas caen en el bosque", "El viento sopla fuerte en la playa",
          "Una barca se acerca a la orilla", "Un barco de papel baja por un arroyo", "La nieve cae sobre el pueblo", "Una ventisca azota la montaña"):
    J, av = entera(f)
    if gente(J):
        mal[f] = gente(J)
comprueba("ni las olas, ni el sol, ni las nubes, ni una barca salen como personas", not mal, mal)
J, av = entera("El viento sopla fuerte en la playa")
comprueba("y que el viento sople fuerte no pone un fuerte en la playa", not (J.get("_lugar") or {}).get("obras"), J.get("_lugar"))
J, av = entera("Nieva sobre un pueblo y un hombre camina con un paraguas")
comprueba("«Nieva» no es el nombre de nadie", len(gente(J)) == 1 and J["personajes"][0].get("lleva") == "paraguas" and J["escenario"]["clima"]["condicion"] == "nevada", (gente(J), J["escenario"]))
J, av = entera("Una familia pone una mesa en el jardín")
p = J["personajes"]
comprueba("una familia pone una mesa, y no cuatro: la llevan dos y los demás los miran", len(p) == 4 and p[0]["hace"][0].get("con") == p[1]["personaje_id"] and p[0]["hace"][-1] == {"deja": "mesa"} and not any(q.get("hace") or q.get("lleva") for q in p[1:]) and all(q.get("mira") == p[0]["personaje_id"] for q in p[2:]), p)
J, av = entera("Tres hombres cargan un piano")
p = J["personajes"]
comprueba("tres hombres cargan un piano, y no tres", sum("piano" in str(q) for q in p) == 1 and p[0]["hace"][0].get("con") == p[1]["personaje_id"] and p[2].get("hace") or p[2].get("animacion"), p)
J, av = entera("Dos hombres dejan una mesa junto a un árbol")
comprueba("lo que dejan entre dos lo deja uno por los dos", [("hace" in q) for q in J["personajes"]] == [True, False], J["personajes"])
J, av = entera("Un hombre mayor camina con un bastón y una bolsa")
comprueba("«con un bastón y una bolsa»: las dos cosas", J["personajes"][0].get("lleva") == ["baston", "bolsa"] and not J.get("objetos"), J["personajes"])
J, av = entera("Un abuelo le enseña a su nieto a plantar tomates")
nieto = RP.campos(J["personajes"][-1], [], "x")["rasgos"]["edad"] if len(J["personajes"]) == 2 else None
comprueba("«le enseña a su nieto a plantar»: lo hacen los dos, y el nieto es un niño", nieto == 10 and all(q.get("trabajo") for q in J["personajes"]) and not J.get("objetos"), (J["personajes"], J.get("objetos")))
J, av = entera("Un cartero en bicicleta recorre las calles del pueblo")
comprueba("ir montado aún no se sabe, y se dice; y las calles de un pueblo son una calle", any("en bicicleta" in a for a in av) and len(gente(J)) == 1 and any(q.get("donde") == "calle" for q in J["_lugar"]["obras"]), (av, J["_lugar"]))
J, av = entera("Un perro corre por la playa con su dueño")
comprueba("«con su dueño»: corre alguien con él", len(gente(J)) == 1 and J["personajes"][0].get("animacion", J["personajes"][0].get("hace")) and [o["objeto_id"] for o in J["objetos"]] == ["perro"], J["personajes"])
mal = {}
for f, (cosa, cuantas) in {"Un camión descarga arena en la obra": ("camion", 1), "Un gato duerme sobre una mesa": ("gato", 1), "Una caravana de camellos cruza el desierto": ("camello", 5), "Un rebaño de ovejas camina por la montaña": ("oveja", 8), "Un caballo salta una valla": ("caballo", 1), "Una manada de caballos corre por la pradera": ("caballo", 6)}.items():
    J, av = entera(f)
    hay = [o for o in J["objetos"] if o["objeto_id"].split("_")[0] == cosa]
    if gente(J) or len(hay) != cuantas or ("cruza" in f or "corre" in f) != bool(hay[0].get("velocidad")) and "camina" not in f:
        mal[f] = (gente(J), J["objetos"])
comprueba("lo que hace un camión o un gato lo hace él, y no una persona; y una manada son varios", not mal, mal)
J, av = entera("Un hombre y un perro corren por la playa")
comprueba("«un hombre y un perro corren»: los dos", len(gente(J)) == 1 and "corre" in str(J["personajes"][0].get("hace")) and J["objetos"][0]["objeto_id"] == "perro" and J["objetos"][0].get("velocidad", 0) > 3, (J["personajes"], J["objetos"]))
J, av = entera("Un hombre junto a un camión descarga cajas")
comprueba("«un hombre junto a un camión»: el camión también sale", gente(J) == ["Un hombre"] and J["personajes"][0]["hace"] == [{"coge": "caja"}] and [o["objeto_id"] for o in J["objetos"]] == ["camion"], (J["personajes"], J["objetos"]))
J, av = entera("Una mujer mira a un hombre sentado en una banca")
comprueba("«mira a un hombre sentado»: el sentado es él, y es uno solo", len(gente(J)) == 2 and [bool(p.get("hace")) for p in J["personajes"]] == [False, True] and J["personajes"][0].get("mira") == J["personajes"][1]["personaje_id"], J["personajes"])
J, av = entera("Una maestra lee un cuento a cinco niños sentados en el suelo")
comprueba("y «a cinco niños sentados», los cinco niños", len(gente(J)) == 6 and [("sienta" in str(p.get("hace"))) for p in J["personajes"]] == [False] + [True] * 5, J["personajes"])
J, av = entera("Dos hombres con cascos blancos revisan un plano junto a una grúa")
c = [o for o in J["objetos"] if o.get("constraint") == "cabeza"]
comprueba("los cascos van en la cabeza de cada uno, de su color; y el plano, en las manos", len(c) == 2 and {o["asignado_a_personaje"] for o in c} == {p["personaje_id"] for p in J["personajes"]} and all(o["color"].startswith("blanc") and o["asset"] == "casco" for o in c) and all(p["lleva"].startswith("mapa") and "casco" not in p["descripcion"] for p in J["personajes"]) and not av, (c, J["personajes"], av))
J, av = entera("Una campesina carga leña a la espalda")
comprueba("«carga leña a la espalda»: la lleva, aunque no diga «una»", J["personajes"][0].get("lleva") == {"que": "lena", "modo": "hombro"} and not any("no entiendo" in a or "no dice qué" in a for a in av), (J["personajes"], av))
J, av = entera("El agua inunda la calle y la gente corre")
comprueba("«la gente corre» son varios", len(gente(J)) >= 6 and all("corre" in str(p) for p in J["personajes"]), J["personajes"])
J, av = entera("Un terremoto agrieta la calle")
comprueba("lo que no se entiende se dice, también si solo se conoce el sitio", any("terremoto" in a for a in av), av)
mal = {}
for f, (tipo, hace, en) in {"Un hombre cruza un puente": ("rio", "cruza", None), "Una mujer cruza el río por un puente de madera": ("rio", "cruza", None), "Una niña camina por un puente sobre un arroyo": ("arroyo", "cruza", None), "Un hombre corre por el puente": ("rio", "corre", None), "Una mujer mira el río desde el puente": ("rio", None, "puente"), "Dos amigos charlan en un puente": ("rio", None, "puente")}.items():
    J, av = entera(f); p = J["personajes"][0]; h = p.get("hace") or []
    if J["agua"] != {"tipo": tipo, "puente": True} or (next(iter(h[0])) if h else None) != hace or p.get("en") != en or any(o["objeto_id"] == "puente" for o in J["objetos"]) or av:
        mal[f] = (J.get("agua"), p, J["objetos"], av)
comprueba("un puente es el del río: se cruza por él, o se está en él", not mal, mal)
comprueba("de lo que no sale como se pide, se avisa: un puente de piedra sale de tablas", any("de tablas" in a for a in entera("Un hombre cruza un puente de piedra")[1]))
J, av = entera("Un vendedor de frutas camina por la plaza")
comprueba("lo que vende un vendedor de frutas no es una cosa de la escena", gente(J) == ["Un vendedor de frutas"] and not J.get("objetos") and not any("frutas" in a for a in av), (gente(J), J.get("objetos"), av))
J, av = entera("Una casa abandonada en el campo")
comprueba("una casa en el campo se ve desde fuera; y en su casa se está dentro", [q["que"] for q in J["_lugar"]["obras"]] == ["casa"] and entera("Una mujer camina por su casa")[0]["escenario"]["tipo"] == "interior", J["_lugar"])
J, av = entera("Un obrero rompe el asfalto con un pico")
W = TR.lee(J["personajes"][0].get("trabajo") or J["personajes"][0].get("trabajo", {}))
comprueba("romper el asfalto es picarlo, y en una calle", W.get("verbo") == "picar" and W.get("herramienta") == "pico" and J["escenario"]["tipo"] == "calle", (J["personajes"], J["escenario"]))
comprueba("los diminutivos y los parientes son alguien", all(IN._persona(x) for x in ("abuelita", "viejito", "nieto", "suegra", "duena", "bailarina", "jueza", "hermanito")) and RP.campos({"descripcion": "una viejita"}, [], "x")["rasgos"]["edad"] == 74, RP.campos({"descripcion": "una viejita"}, [], "x"))
av = []; RP.frase("un payaso", av, "x"); a2 = []; RP.frase("un payaso con camisa roja", a2, "x")
comprueba("de quien se conoce por un traje que no hay, se dice; salvo que la frase lo vista", any("traje de payaso" in a for a in av) and not a2, (av, a2))

print("El tiempo que hace, y por dónde se anda")
mal = {}
for f, (con, hora) in {"Una anciana camina bajo la nieve": ("nevada", None), "Un hombre abre un paraguas porque empieza a llover": ("lluvia", None), "Un hombre camina por la nieve": (None, None), "El sol se pone detrás de las montañas": (None, "atardecer"), "Una mujer camina por el bosque en la mañana": (None, "manana"), "Un pastor camina a la luz de la luna": (None, "noche")}.items():
    J, av = entera(f); c = J["escenario"]["clima"]
    if (c.get("condicion"), c.get("hora_dia")) != (con, hora):
        mal[f] = c
comprueba("bajo la nieve nieva, y no llueve; por la nieve, ni una cosa ni la otra", not mal, mal)
J, av = entera("Dos niños corren por la calle bajo una ventisca")
comprueba("si nieva, lo que se pisa es la nieve, y se va de abrigo; y una ventisca es mucha", J["superficie"].get("tipo") == "nieve" and J["escenario"]["clima"].get("intensidad") == 1.0 and any("de abrigo" in a for a in av), (J["superficie"], J["escenario"], av))
mal = {}
for f, (que, de) in {"Una niña camina por un sendero del bosque": ("sendero", None), "Un campesino anda por un camino de tierra": ("camino", None), "Dos amigos charlan junto a un camino de grava": ("camino", "grava"), "Una mujer camina por la calle de un pueblo": (None, None)}.items():
    c = (entera(f)[0].get("_lugar") or {}).get("camino") or {}
    if (c.get("que"), c.get("de")) != (que, de):
        mal[f] = c
comprueba("un sendero es un sendero, y un camino puede ser de grava", not mal, mal)

print("Cómo va vestido alguien")
VESTIDOS = {
    "mujer de 35 años, vestido de verano": {"prenda": "vestido", "estilo": "verano"},
    "mujer con un vestido de verano amarillo": {"prenda": "vestido", "estilo": "verano", "color": "amarillo"},
    "una mujer con vestido de flores": {"prenda": "vestido", "patron": "flores"},
    "mujer con vestido azul con flores blancas": {"prenda": "vestido", "patron": "flores", "color": "azul", "color2": "blancas"},
    "mujer con vestido de flores rojas": {"prenda": "vestido", "patron": "flores", "color": "blanco", "color2": "rojas"},
    "mujer con vestido de noche negro": {"prenda": "vestido_largo", "tela": "raso", "color": "negro"},
    "mujer con vestido de novia": {"prenda": "vestido_largo", "tela": "raso", "color": "blanco"},
    "mujer, vestido de lino blanco": {"prenda": "vestido", "tela": "lana", "color": "blanco"},
    "mujer con vestido de tirantes": {"prenda": "vestido_tirantes"},
    "mujer con vestido, sin mangas y hasta la rodilla": {"prenda": "vestido", "manga": 0.0, "pierna": 1.0},
    "mujer con camisa blanca y falda de flores": {"prenda": "camisa", "color": "blanca", "abajo": "falda", "patron_abajo": "flores"},
    "hombre con camisa hawaiana verde": {"prenda": "camisa", "patron": "hojas", "color": "verde"},
    "hombre con camiseta blanca y pantaloneta de flores": {"prenda": "camiseta", "color": "blanca", "abajo": "bermuda_bano", "patron_abajo": "flores"},
    "camiseta de rayas rojas y blancas": {"prenda": "camiseta", "patron": "rayas", "color": "rojas", "color2": "blancas"},
    "mujer vestida de rojo": {"prenda": "vestido", "color": "rojo"},
    "un hombre vestido de negro": {"color": "negro", "color_abajo": "negro"},
    "un hombre vestido de traje": {"prenda": "traje"},
    "mujer vestida de gala": {"estilo": "formal"},
    "hombre con ropa de verano": {"estilo": "verano"},
    "mujer con vestido de baño azul": {"estilo": "bano", "color": "azul"},
}
mal = {}
for f, x in VESTIDOS.items():
    avisos = []
    q = RP.frase(f, avisos)
    if q.get("ropa") != x or avisos:
        mal[f] = (q.get("ropa"), avisos)
comprueba(f"{len(VESTIDOS)} maneras de decirlo, y sin avisos", not mal, mal)
comprueba("«un hombre vestido de negro» no dice nada de su piel", "tono_piel" not in RP.frase("un hombre vestido de negro").get("rasgos", {}), RP.frase("un hombre vestido de negro"))

print("\nTODO BIEN" if not fallos else f"\nFALLAN {len(fallos)}: " + "; ".join(fallos))
sys.exit(1 if fallos else 0)
