"""    python panel/pruebas/prueba_descripcion.py

Cualquier escena sale de describirla, sin nada hecho para ella (el «3D realista», sin Blender): el JSON de la playa tal como lo
escribiría el orquestador; los demás sitios, descritos por sus piezas; la gente, sus oficios, sus grupos y su ropa; las cosas, con
modelo o con su bulto; quien va de pie en algo que se mueve; y quien solo está, que charla en corros. Y que los nombres de los sitios
(«playa», «río», «lago», «desierto»…) solo están en las tablas de datos, nunca en el código que monta la escena."""
import ast
import json
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
try:
    import numpy as np
except ImportError:
    print("SIN NUMPY: no se puede probar (viene con Blender; aquí, python3-numpy)")
    sys.exit(0)

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from esqueletos import EST, talle  # noqa: E402
import agua as AL  # noqa: E402
import corros as CO  # noqa: E402
import equilibrio as EQ  # noqa: E402
import faena as FA  # noqa: E402
import libreria as LB  # noqa: E402
import lugares as LU  # noqa: E402
import pedido as PD  # noqa: E402
import reparto as RP  # noqa: E402
import tipos as TP  # noqa: E402
import valida as VA  # noqa: E402
import variacion as V  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def lee(frase, **mas):
    av = []
    return PD.lee({"escena_id": "x", "indicacion": frase, **mas}, av), av


def capa(quien, **ropa):
    av = []
    q = RP.Reparto(RP.ficha).quien({**({"descripcion": quien} if isinstance(quien, str) else quien), **({"ropa": ropa} if ropa else {})}, av, "p")
    return q["capa"], av


def prendas(c):
    """Lo que lleva puesto, por su nombre: {"arriba": …, "abajo": …}."""
    r = {}
    for x in V.piezas(c):
        p = x.split("|")
        if p[0] in ("entero", "cosido", "arriba", "abajo", "calzado"):
            r[p[0]] = p[2] if p[1] == "corte" else p[1]
    return r


# ---- la playa del encargo, sin una línea para ella
PLAYA = {"escena_id": "playa", "escenario": "playa", "clima": "soleado",
         "personajes": [{"personaje_id": "banista", "cantidad": 5, "sexo": "mujer", "edad": 34, "variacion": "dinamica", "prenda": "vestido_de_baño"},
                        {"personaje_id": "surfista", "cantidad": 2, "sexo": "hombre", "edad": 32, "variacion": "dinamica", "animacion": "surfear"}],
         "objetos": ["tabla_surf", "lancha", "barco"]}
print("La playa, con el JSON del orquestador y nada más")
D = VA.valida(PLAYA)
comprueba("sale solo con su descripción", D["cuentas"]["no"] == 0 and D["veredicto"].startswith("sale solo con su descripción"), [c for c in D["cosas"] if c["estado"] == "no"])
comprueba("la tabla, la lancha y el barco van con su bulto hasta que se modelen", sorted(D["por_modelar"]) == ["barco", "lancha", "tabla_surf"] and sum(c["estado"] == "pendiente" for c in D["cosas"]) == 4, D["por_modelar"])      # las tablas son dos, pero el modelo es uno
comprueba("el bulto de la lancha y del barco tiene forma de casco, y flota", sum("casco" in c["con"] and "flota" in c["con"] for c in D["cosas"] if c["clase"] == "objeto") == 2)
v = D["variacion"]["banista"]
comprueba("las cinco, con conjuntos de baño distintos y colores distintos", v == {"personas": 5, "conjuntos": 5, "colores": 5}, v)
comprueba("el equilibrio sobre la tabla lo hace un sistema, con su ola", sum(c["clase"] == "acción" and "equilibrio sobre la tabla" in c["con"] for c in D["cosas"]) == 2)
comprueba("y «playa» no tiene nada suyo: descrita por sus piezas sale lo mismo", [(a["palabra"], a["igual"]) for a in D["atajos"]] == [("playa", True)], D["atajos"])
comprueba("la misma escena da siempre lo mismo", json.dumps(VA.valida(PLAYA), sort_keys=True) == json.dumps(D, sort_keys=True))
J = PD.lee(PLAYA, [])
comprueba("cada surfista, encima de una tabla suya", len({p["_sobre"]["objeto"] for p in J["personajes"] if p.get("_sobre")}) == 2)
comprueba("lo que falta por decir (el mar, la arena) sale del sitio", J["superficie"]["tipo"] == "arena" and (J["mar"] if isinstance(J["mar"], str) else J["mar"].get("situacion")) in ("orilla", "playa"), J.get("mar"))
mal = []
for f in (lambda j: j | {"escenario": {"tipo": "playa", "clima": {"condicion": "soleado"}}}, lambda j: j | {"objetos": {"tabla_surf": 1, "lancha": 1, "barco": 1}}, lambda j: j | {"objetos": "tabla_surf, lancha, barco"}, lambda j: j | {"objetos": [{"objeto_id": o} for o in j["objetos"]]}):
    d = VA.valida(f(PLAYA))
    if (d["veredicto"], d["por_modelar"]) != (D["veredicto"], D["por_modelar"]):
        mal.append(d["veredicto"])
comprueba("dicho de otras maneras el mismo JSON, sale igual", not mal, mal)

print("Los demás sitios, por sus piezas")
hechos = [w for w in LU.ATAJOS if LU.lee({"escenario": w, "objetos": []}, []) is None]
mal = [w for w in LU.ATAJOS if w not in hechos and not VA.equivale(w)[0]]
comprueba(f"los {len(LU.ATAJOS) - len(hechos)} sitios que se dicen con una palabra son lo mismo que su descripción", not mal and len(hechos) < 4, (mal, hechos))      # los otros son módulos de siempre: una calle, un huerto
for f, si, no in (("Dos mujeres en una azotea con la ciudad al fondo", {"ciudad"}, {"edificio"}), ("Una playa con una montaña al fondo", {"montanas"}, {"pino"}), ("Un hombre en la ciudad, entre edificios altos", {"edificio"}, set()), ("Una mujer en una isla", set(), {"islas"}), ("Una playa con una isla a lo lejos", {"islas"}, set())):
    L = lee(f)[0].get("_lugar") or {}
    q = {p["que"] for k in ("plantas", "obras", "fondos") for p in L.get(k) or []}
    comprueba(f"«{f}»: lo que se ve no es donde están", si <= q and not no & q, q)
for f, si, no in (("Dos amigas charlan en un huerto de limoneros", {"limonero"}, {"frutal", "arbol"}), ("Una mujer pasea entre los naranjos de un huerto", {"naranjo"}, {"frutal"}), ("Un hombre corre por un bosque de robles", {"roble"}, {"arbol"}), ("Un bosque con robles y una cabaña", {"roble", "cabana"}, {"arbol"}), ("Una selva con palmeras altas", {"palmera", "arbol"}, set()), ("Un bosque con una palmera", {"palmera", "arbol"}, set())):
    q = {p["que"] for k in ("plantas", "obras") for p in (lee(f)[0].get("_lugar") or {}).get(k) or []}
    comprueba(f"«{f}»: los árboles, los que se nombran", si <= q and not no & q, q)
comprueba("«en la ciudad», y nada más: la calle de siempre", lee("Un hombre en la ciudad")[0]["escenario"]["tipo"] == "calle")
casos = {"Cinco excursionistas a la orilla de un lago rodeado de pinos, con montañas nevadas al fondo, y una canoa pasa": 5, "Tres arqueólogos en el desierto al atardecer, con dunas altas y una pirámide al fondo, y un todoterreno pasa": 3,
         "Seis vecinos en la plaza de un pueblo con una fuente en medio y farolas, por la mañana": 6, "Una pareja pasea por un bosque nevado con una cabaña a la izquierda, al amanecer": 2, "Un guía y cuatro turistas en unas ruinas con columnas": 5,
         "Una playa con un faro al fondo y dos pescadores": 2, "Dos mujeres charlan en una azotea con la ciudad al fondo": 2, "Un río con un puente de piedra y tres pescadores en la orilla": 3}
for f, n in casos.items():
    d = VA.valida(f)
    q = sum(c["clase"] == "persona" and c["estado"] == "sale" for c in d["cosas"])
    comprueba(f"«{f}»", d["cuentas"]["no"] == 0 and q == n, ([c for c in d["cosas"] if c["estado"] == "no"], q))
d = VA.valida("Un hombre vuela en alfombra por el laberinto de cristal")
comprueba("y lo que no se entiende, se dice", d["cuentas"]["no"] > 0 and "no se entiende" in d["veredicto"], d["veredicto"])
J, _ = lee("Tres arqueólogos en el desierto al atardecer, con dunas altas y una pirámide al fondo")
L = J["_lugar"]
comprueba("la pirámide, al fondo; las dunas, altas; y la arena, en el suelo", L["obras"][0]["que"] == "piramide" and L["obras"][0].get("donde") == "fondo" and L["relieve"]["que"] == "dunas" and J["superficie"]["tipo"] == "arena", L)
J, _ = lee("Al fondo hay una grúa y a la izquierda un camión, y dos obreros esperan")
comprueba("cada cosa, en la parte del cuadro que se dice", {o["objeto_id"]: o.get("donde") for o in J["objetos"]} == {"grua": "fondo", "camion": "izquierda"}, J["objetos"])


def sueltos_en(f):
    """Los nombres de sitios escritos dentro de una función: lo que está en una tabla del módulo es un dato."""
    t = ast.parse(f.read_text(encoding="utf-8"))
    no = {id(x) for n in ast.walk(t) if isinstance(n, ast.JoinedStr) for x in ast.walk(n)} | {id(x) for n in t.body if isinstance(n, (ast.Assign, ast.AnnAssign)) for x in ast.walk(n)}
    no |= {id(n.body[0].value) for n in ast.walk(t) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr)}
    return [(f.name, n.lineno, n.value) for n in ast.walk(t) if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value[:1].islower() and id(n) not in no and V.limpio(n.value) in SITIOS]      # con mayúscula es el nombre de una pieza ya hecha («Montaña», en el .blend), no una condición


SITIOS = {V.limpio(x) for x in ("playa", "cala", "costa", "isla", "río", "lago", "laguna", "desierto", "oasis", "sabana", "pueblo", "aldea", "granja", "montaña", "valle", "puerto", "plaza", "mercado", *(x for k in ("rio", "lago", "laguna") for x in AL.AGUAS[k]["dicen"]))} - {"estanque"}
hay = [x for f in sorted(EST.glob("*.py")) for x in sueltos_en(f)]
comprueba("ningún fichero del estudio nombra un sitio fuera de sus tablas de datos", not hay, hay[:8])
nadie = [f"{f.name}: {n.name}" for f in EST.glob("*.py") for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))) if isinstance(n, ast.FunctionDef) and SITIOS & set(V.limpio(n.name).split("_"))]
comprueba("ni hay una función para uno, quitando las de siempre", set(nadie) <= {"obra.py: rio", "generadores.py: rio", "generadores.py: suelo_de_montana"}, nadie)

print("Una calle, contada")


def de_calle(f):
    J = lee(f)[0]
    L = J.get("_lugar") or {}
    return J, L, LU.calle(L), {q["que"]: q.get("donde") for k in ("obras", "plantas", "fondos") for q in L.get(k) or []}


for f, suelo, alta, si in (("Una mujer camina por una calle de adoquines", "adoquines", True, "casa"), ("Un cartero cruza la calle de un pueblo", None, None, "casa"), ("Dos amigas cruzan una avenida con palmeras", "asfalto", True, "edificio"), ("Una mujer pasea por una calle de tierra", "tierra_batida", False, "casa")):
    J, L, c, q = de_calle(f)
    comprueba(f"«{f}»: a los lados, {si}s a lo largo de ella", c is not None and q.get(si) == "calle", (c, q))
    if suelo:
        comprueba(f"  el suelo es de {suelo}, {'con' if alta else 'sin'} aceras", (L.get("suelo") or {}).get("que") == suelo and bool(c and c["alta"]) == alta, (L.get("suelo"), c))
_, L, c, q = de_calle("Dos amigas cruzan una avenida con palmeras")
comprueba("los árboles de la avenida son los que se nombran, y no otros encima", "palmera" in q and "arbol" not in q, q)
comprueba("una avenida es más ancha que una calle de pueblo", c["medio"] > LU.calle(de_calle("Un cartero cruza la calle de un pueblo")[1])["medio"])
h = [next(iter(lee(f)[0]["personajes"]))["hace"][0] for f in ("Un cartero cruza la calle de un pueblo", "Una niña cruza corriendo una calle de adoquines")]
comprueba("cruzarla es ir de una acera a la otra, andando o corriendo", h[0].get("cruza") == "calle" and h[1].get("corre") == "otra acera", h)
comprueba("una plaza no es una calle", LU.calle(de_calle("Seis vecinos en la plaza de un pueblo")[1]) is None)

print("Un sitio, dicho a solas")
for f, tipo in (("La calle de una ciudad, de noche", "calle"), ("El interior de una casa", "interior"), ("Un pueblo al atardecer", "vacio"), ("Un bosque nevado", "vacio"), ("Una plaza vacía de madrugada", "vacio"), ("Llueve", "vacio")):
    J, av = lee(f)
    comprueba(f"«{f}»: el sitio, y nadie que no se haya dicho", J["escenario"]["tipo"] == tipo and not J.get("personajes") and not av, (J["escenario"], J.get("personajes"), av))
comprueba("de madrugada es de noche", lee("Una plaza vacía de madrugada")[0]["escenario"]["clima"].get("hora_dia") == "noche")
comprueba("y «una mujer vacía un cubo» sigue siendo hacer algo", lee("Una mujer vacía un cubo")[0]["personajes"][0]["hace"] == [{"vacia": "cubo"}])

print("Lo que llevan")
J, av = lee("Dos mujeres llevan un cofre entre las dos por la orilla de un lago al atardecer")
a = J["personajes"][0].get("hace")
comprueba("«llevan un cofre entre las dos»: el plano empieza con ellas llevándolo", a and a[0].get("coge") == "cofre" and a[0].get("con") == J["personajes"][1]["personaje_id"] and a[0].get("ya") is True and "orilla" in str(a[0].get("a")), a)
a = lee("Dos hombres levantan un cofre y lo llevan hasta la orilla del mar")[0]["personajes"][0]["hace"]
comprueba("«lo levantan y lo llevan»: primero lo cogen, luego van y lo dejan", [next(iter(x)) for x in a] == ["coge", "camina", "deja"] and not a[0].get("ya"), a)
for f, n in (("Dos hombres llevan un sofá", 1), ("Dos hombres llevan una mesa por la calle", 1), ("Dos amigos cargan una canoa hasta el río", 1), ("Dos mujeres llevan una caja entre las dos", 1), ("Dos hombres llevan un cubo", 2), ("Dos mujeres llevan una silla", 2)):
    q = lee(f)[0]["personajes"]
    cosas = {str(x) for p in q for x in ([h["coge"] for h in p.get("hace") or [] if isinstance(h, dict) and "coge" in h] + ([p["lleva"]] if p.get("lleva") else []))}
    comprueba(f"«{f}»: {'uno entre los dos' if n == 1 else 'cada uno el suyo'}", len(cosas) == n, cosas)
q = [p.get("lleva") for p in lee("Dos surfistas caminan por la orilla de la playa con sus tablas de surf bajo el brazo")[0]["personajes"]]
comprueba("sus tablas de surf bajo el brazo: cada uno la suya, y no son tablas de obra", [x["modo"] for x in q] == ["costado"] * 2 and len({x["que"] for x in q}) == 2 and all("surf" in x["que"] for x in q), q)
comprueba("«un surfista coge su tabla»: la de surf", lee("Un surfista coge su tabla y corre hacia el mar")[0]["personajes"][0]["hace"][0] == {"coge": "tabla de surf"})
comprueba("«un carpintero coge una tabla»: la de obra", lee("Un carpintero coge una tabla")[0]["personajes"][0]["hace"][0] == {"coge": "tablon"})
for f, si in (("Un hombre camina con una guitarra", "guitarra"), ("Un hombre mayor con un bastón cruza una plaza", "baston"), ("Una mujer espera en una habitación con una lámpara", None), ("Una niña pasea con su perro", None)):
    p = lee(f)[0]["personajes"]
    comprueba(f"«{f}»: " + (f"la lleva quien anda ({si})" if si else "eso no lo lleva en las manos"), len(p) == 1 and p[0].get("lleva") == si, [(x["personaje_id"], x.get("lleva")) for x in p])
for que, kg in (("tabla de surf 2", 3.5), ("canoa", 26.0), ("PENDIENTE_tabla_surf", 3.5)):
    comprueba(f"«{que}» pesa lo suyo, no lo que diría su tamaño", TP.kilos(que) == kg, TP.kilos(que))
az = lambda: np.random.default_rng(4)
junto = [abs(np.subtract(*CO.juntos(2, 0, az(), largo))[0]) for largo in (0.0, 2.1)]
comprueba("dos que llevan tablas largas andan más separados, para que no se crucen", 0.6 < junto[0] < 1.0 and junto[1] > 1.2, junto)

print("La gente")
iguales = []
for e in range(24):
    for f in ("Dos mujeres caminan", "Tres hombres caminan", "Dos mujeres rubias charlan"):
        J, R = PD.lee({"escena_id": f"e{e}", "indicacion": f}, []), RP.Reparto(RP.ficha, None, f"e{e}")
        q = [R.quien(p, [], p["personaje_id"]) for p in J["personajes"]]
        v = [(x["capa"]["piel"], x["capa"]["pelo"]["color"]) for x in q]
        len(set(v)) < len(v) and iguales.append((e, f, v))
comprueba("en una misma escena, dos desconocidos no salen con la misma piel y el mismo pelo", not iguales, iguales[:3])
R = [RP.Reparto(RP.ficha, None, "e3") for _ in range(2)]
q = [[r.quien(p, [], p["personaje_id"])["seed"] for p in PD.lee({"escena_id": "e3", "indicacion": "Tres hombres caminan"}, [])["personajes"]] for r in R]
comprueba("y la misma escena vuelve a dar la misma gente", q[0] == q[1], q)
comprueba("un oficio que no está en la lista se conoce por cómo acaba", [RP.oficio(x) for x in ("arqueologo", "geologa", "periodista", "revista", "mesa")] == ["hombre", "mujer", "", None, None], [RP.oficio(x) for x in ("arqueologo", "geologa", "periodista", "revista", "mesa")])
for f, n, sexos in (("Seis vecinos charlan en la plaza", 6, {"hombre", "mujer"}), ("Tres camareras esperan en la calle", 3, {"mujer"}), ("Cuatro bomberos corren", 4, {"hombre"}), ("Tres hermanas caminan", 3, {"mujer"})):
    J, _ = lee(f)
    s = [RP.campos(p, [], p["personaje_id"]).get("sexo") for p in J["personajes"]]
    comprueba(f"«{f}»: {n}, y {' y '.join(sorted(sexos, reverse=True))}", len(s) == n and set(s) == sexos, s)
J, av = lee("Tres arqueólogos esperan")
[RP.campos(p, av, p["personaje_id"]) for p in J["personajes"]]
comprueba("de quien no se sabe cómo viste, se avisa", any("no sé cómo viste" in a for a in av), av)
J, _ = lee("Seis vecinos en la plaza")
R = RP.Reparto(RP.ficha)
van = [R.quien(p, [], p["personaje_id"]) for p in J["personajes"]]
comprueba("en un grupo nadie repite conjunto con los mismos colores", len({(tuple(V.piezas(q["capa"])), json.dumps(q["capa"]["colores"], sort_keys=True)) for q in van}) == 6)
J, _ = lee("Tres enfermeras esperan")
R = RP.Reparto(RP.ficha)
van = [prendas(R.quien(p, [], p["personaje_id"])["capa"]) for p in J["personajes"]]
comprueba("y de uniforme, todas iguales", all(q == van[0] for q in van), van)

print("La ropa de baño y la de verano, de las tablas")
mujer, hombre = {"personaje_id": "p", "sexo": "mujer", "rasgos": {"edad": 34}}, {"personaje_id": "p", "sexo": "hombre", "rasgos": {"edad": 34}}
for quien, que, sale in ((mujer, "bikini", ("arriba", "abajo")), (mujer, "top", ("arriba",)), (mujer, "brasier", ("arriba",)), (mujer, "panti de baño", ("abajo",)), (mujer, "vestido de baño", ()), (hombre, "pantaloneta", ("abajo",)), (hombre, "bermuda de baño", ("abajo",)), (hombre, "neopreno", ())):
    c, av = capa(quien, prenda=que)
    q = prendas(c)
    comprueba(f"«{que}», {quien['sexo']}: se corta a su medida", any(x.split("|")[1] == "corte" for x in V.piezas(c)) and all(k in q for k in sale) and not [a for a in av if "no " in a and "semilla" not in a], (q, av))
c = {json.dumps(prendas(capa({**mujer, "personaje_id": f"p{i}", "seed": i}, prenda="vestido de baño")[0]), sort_keys=True) for i in range(12)}
comprueba("con la semilla cambia el corte", len(c) >= 5, len(c))
c, _ = capa(mujer, prenda="bikini rojo a rayas")
comprueba("«bikini rojo a rayas»: con su color y su dibujo", c["colores"].get("arriba") == V.hexa("rojo", None, [], "x") and any("dibujo=rayas" in x for x in V.piezas(c)), (c["colores"], V.piezas(c)))
mal = []
for edad in (6, 9, 13, 17):
    for s in ("mujer", "hombre"):
        for que in ("bikini", "traje de baño", "panti de baño", "brasier", "slip de baño", "tanga", "bañador", None):
            c, _ = capa({"personaje_id": "p", "sexo": s, "rasgos": {"edad": edad}}, **({"prenda": que} if que else {"estilo": "bano"}))
            suyo = {x.split("|")[2] for x in V.piezas(c) if x.split("|")[1:2] == ["corte"]}
            q = c["ropa"]
            if suyo or not (q["entero"] or q["arriba"] and q["abajo"]) or que != "tanga" and (q["arriba"], q["abajo"], q["calzado"]) != (V.ARRIBA["camiseta"][0], V.ABAJO["corto"][0], None):      # lo que no hay («tanga») no se le pone a nadie: su ropa de calle
                mal.append((edad, s, que, q))
        for suelta in ({"arriba": "top de baño"}, {"abajo": "panti de baño"}, {"arriba": {"manga": 0, "baja": 2.6}}, {"abajo": {"sube": 1.2, "pierna": -0.4}}, {"entero": {"pierna": -0.4}}):
            c, _ = capa({"personaje_id": "p", "sexo": s, "rasgos": {"edad": edad}}, **suelta)
            if any(x.split("|")[1:2] == ["corte"] for x in V.piezas(c)) or not (c["ropa"]["arriba"] and c["ropa"]["abajo"]):
                mal.append((edad, s, suelta, c["ropa"]))
comprueba("con menos de 18 años, digan lo que digan, ropa de calle: camiseta y pantalón corto, sueltos", not mal, mal[:3])

print("La ropa que nadie ha dicho")
de_quien = lambda f: lee(f)[0]["personajes"][0]
comprueba("en la orilla y al sol, de baño, también si solo se dice que va descalza", (de_quien("Una mujer descalza camina por la orilla del mar").get("ropa") or {}).get("estilo") == "bano" and de_quien("Una mujer con un vestido blanco camina por la orilla del mar").get("ropa") is None)
comprueba("en la nieve, de abrigo; en un bosque, lo que diga su semilla", (de_quien("Una mujer camina por un bosque nevado").get("ropa") or {}).get("estilo") == "invierno" and de_quien("Una mujer camina por un bosque").get("ropa") is None)
for f, nombre in (("Un pirata camina", "pirata"), ("Una pirata camina", "pirata"), ("Una campesina camina", "campo"), ("Un campesino camina", "campo")):
    c = RP.Reparto(RP.ficha).quien(de_quien(f), [], "p")["capa"]
    q, tonos = prendas(c), {V.hexa(x, None, [], "x") for x in V.ESTILO[nombre]["arriba"]}
    comprueba(f"«{f}»: de los suyo, con botas de cuero", {"arriba", "abajo", "calzado"} <= q.keys() and "boots" in q["calzado"] and c["colores"]["calzado"] == V.DE_CUERO["botas"] and c["colores"]["arriba"] in tonos, (q, c["colores"]))
escote = lambda edad, **r: [float(x.split("escote=")[1].split("|")[0]) for x in V.piezas(capa({"personaje_id": "p", "sexo": "mujer", "rasgos": {"edad": edad}}, **r)[0]) if x.startswith("cosido|") and "escote=" in x]
comprueba("el vestido de una niña va cerrado hasta el cuello y no sube de la rodilla, se pida como se pida", all(escote(e, prenda=q) and max(escote(e, prenda=q)) <= 0.08 for e in (6, 9, 13) for q in ("vestido", "vestido corto", "vestido largo")) and max(escote(34, prenda="vestido")) > 0.2, [escote(e, prenda="vestido") for e in (6, 9, 13, 34)])
largo = [float(x.split("largo=")[1].split("|")[0]) for x in V.piezas(capa({"personaje_id": "p", "sexo": "mujer", "rasgos": {"edad": 9}}, prenda="vestido corto")[0]) if x.startswith("cosido|")]
comprueba("    ni el corto", min(largo) >= 0.4, largo)

print("Dónde está cada uno")
for f, sitio in (("Un anciano espera delante de su casa", "vacio"), ("Un anciano espera en su casa", "interior"), ("Una mujer lee en su habitación", "interior")):
    J = lee(f)[0]
    comprueba(f"«{f}»: {'fuera, con su casa detrás' if sitio == 'vacio' else 'dentro'}", J["escenario"]["tipo"] == sitio and (sitio == "interior") == (not any(q["que"] == "casa" for q in (J.get("_lugar") or {}).get("obras") or [])), J["escenario"])
for f in ("por una calle de tierra con casas a los lados", "por una calle de tierra", "por la calle de tierra de un pueblo", "por un callejón de adoquines", "por una calle de adoquines con casas de colores a lo largo", "por una avenida con palmeras a los lados"):
    D = lee(f"Un hombre camina {f}")[0]["_lugar"]
    comprueba(f"«{f}»: una calle, con {'su acera' if LU.calle(D) and LU.calle(D)['alta'] else 'el suelo llano, sin acera'}", bool(LU.calle(D)) and bool(LU.calle(D)["alta"]) == ("tierra" not in f), D)

print("Quien solo está: en corros")
mal, cerca = [], 9.0
for n in range(2, 13):
    for s in range(12):
        ids = [f"p{i}" for i in range(n)]
        D = CO.reparte(ids, np.random.default_rng(s), 8, 7.5 if s % 2 else 3.2, que=("quien surfea", 2, 40, 1))
        q = [np.array(v["sitio"]) for v in D.values() if v["papel"] != "pasea"]
        cerca = min([cerca, *(float(np.linalg.norm(a - b)) for i, a in enumerate(q) for b in q[i + 1:])])
        if set(D) != set(ids) or repr(D) != repr(CO.reparte(ids, np.random.default_rng(s), 8, 7.5 if s % 2 else 3.2, que=("quien surfea", 2, 40, 1))) or any(Counter(v["corro"] for v in D.values())[c] < 2 for c in {v["corro"] for v in D.values()} - {None}):
            mal.append((n, s))
comprueba("cada uno con su papel, nadie charla solo, y siempre igual con la misma semilla", not mal, mal)
comprueba("y nadie encima de otro", cerca > 0.8, round(cerca, 2))
D = {k: dict(papel="charla", corro=c, sitio=p, giro=0, gestos=[], mira=[]) for k, c, p in (("a", 0, (-1.2, -2.0)), ("b", 0, (-0.2, -2.0)), ("c", 1, (0.6, 0.0)), ("d", 1, (1.2, 0.4)), ("e", 1, (1.8, 0.0)))}
comprueba("el plano de cerca es del corro de delante: a los de detrás se les cruzan los otros", CO.planos(D, 0, 8)[1]["a"] == ["a", "b"], CO.planos(D, 0, 8))

print("Las cosas")
mal = [q for q in ("tabla_surf", "lancha", "barco", "canoa", "fuente", "todoterreno", "trono", "ancla", "campana", "telescopio", "piano", "bicicleta") if not TP.mide(q)]
comprueba("se sabe lo que miden, para que su bulto sea del tamaño de verdad", not mal, mal)
comprueba("«fuente» en una plaza no es una bandeja de cocina, por mucho que se llamen igual", LB.busca("fuente", VA.catalogo()) is None and LB.busca("fuente_de_servir", VA.catalogo()) is not None, (LB.busca("fuente", VA.catalogo()), LB.busca("fuente_de_servir", VA.catalogo())))

print("De pie en algo que se mueve")
for f, que in (("un hombre surfeando", "tabla_surf"), ("mujer de pie en una lancha", "lancha"), ("patinando en monopatín", "monopatin"), ("remando de pie", "tabla_remo"), ("mujer de pie sobre la arena", None), ("un hombre con una tabla de surf bajo el brazo", None)):
    k = EQ.entiende(f)
    comprueba(f"«{f}»: {que or 'no va encima de nada'}", (EQ.busca(k)[0] or V.limpio(k) if k else None) in (que, EQ.busca(que)[0] if que else None), k)
import mar as MR  # noqa: E402
oleaje = MR.Oleaje(0.5, 278, None, 3)
for alto in (1.62, 1.80):
    t = talle("alto", alto)
    for que in ("tabla de surf", "tabla de paddle", "monopatín", "snowboard", "lancha"):
        d = EQ.lee({"que": que}, [])
        E = EQ.apoyo(d, 180, (0, 5), 90.0 if d["sobre"] != "suelo" else 30.0, lambda x, y: 0.0, lambda x, y, s: oleaje.altura(x, y, s), EQ.Ola(sitio=(-17, 50)) if d["sobre"] == "ola" else None, TP.mide(que)[:3], 5, 0.02)
        E.talle = t
        EQ.postura(E, t)
        r = EQ.comprueba(E)
        comprueba(f"en {que}, de {alto} m: el peso entre los pies, las piernas llegan y no da tirones", not r["fallos"], r)
comprueba("FAENA y EQUILIBRIO comparten los fotogramas por segundo", FA.FPS == EQ.FPS)

print(f"\n{'TODO BIEN' if not fallos else 'FALLOS: ' + '; '.join(fallos)}")
sys.exit(bool(fallos))
