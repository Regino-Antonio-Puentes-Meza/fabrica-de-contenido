"""    python panel/pruebas/prueba_memoria.py

La memoria del «3D realista» (herramientas/memoria.py) y lo que hace con ella quien reparte los papeles: que la misma escena da la
misma persona y lo rechazado no vuelve; que quien pide lo mismo con otras palabras encuentra a la persona ya aprobada; que la ropa
que nadie pide sale de la que ya está cosida; que una escena igual se encuentra hecha y deja de valer si algo ha cambiado; las
plantillas de clima; los trabajos aprobados (cavar un hoyo…), que se repiten, y lo que se pide y aún no se sabe hacer; la cuenta de
los objetos que faltan; y la pantalla del panel. Sin Blender, sin red y sin Claude."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding="utf-8")
fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


T = Path(tempfile.mkdtemp(prefix="fabrica-memoria-"))
LIB, DATOS = T / "lib", T / "datos"
(T / "home").mkdir()
os.environ.update(NOCTURNO_DATOS=str(DATOS), HOME=str(T / "home"), USERPROFILE=str(T / "home"), FABRICA_SIN_MAQUINAS="1")
sys.path.insert(0, str(RAIZ / "motor" / "taller" / "estudio"))
import variacion as V  # noqa: E402
import reparto as RP  # noqa: E402
import memoria as MM  # noqa: E402
import trabajos as TR  # noqa: E402
import pedido as PD  # noqa: E402


def sale(escena: str, pide: dict, con_memoria: bool = True) -> dict:
    return RP.Reparto(RP.ficha, None, escena, MM.DeEscena(escena, LIB) if con_memoria else None).quien(pide, [])


def anota(escena: str, r: dict, gid: str | None, **mas) -> str:
    """Lo que apunta escena.py de cada persona al acabar de montar."""
    return MM.apunta("personaje", r["id"], {}, 30, clave=MM.huella(MM.dicho(r["pide"])), persona=MM.guarda_persona(r["cuerpo"], r["capa"]), en=escena,
                     escena=gid, lleva=V.piezas(r["capa"]), **mas)


def cose(r: dict) -> None:
    """Como si se hubiera fabricado: su ropa queda en el armario de su cuerpo."""
    f = V.sitio(LIB, r["cuerpo"]) / "armario.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    ya = json.loads(f.read_text()) if f.exists() else []
    f.write_text(json.dumps(list(dict.fromkeys([*ya, *V.piezas(r["capa"]), *V.parejas(r["capa"])]))))


panel = None
try:
    # -- las personas
    ana = {"personaje_id": "ana", "descripcion": "mujer de 40 años, piel morena, pelo rizado largo, jeans"}
    otra = {"personaje_id": "eva", "descripcion": "mujer de 42 años con vaqueros, pelo largo rizado y piel morena"}
    a, b = sale("uno", ana), sale("uno", ana, False)
    comprueba("sin nada en la memoria, sale lo mismo que sin ella", (a["cuerpo"], a["capa"]) == (b["cuerpo"], b["capa"]))
    g1 = MM.apunta("escena", "uno", {}, 60)
    p1 = anota("uno", a, g1)
    cose(a)
    r = sale("uno", ana)
    comprueba("la misma escena da la misma persona", r["capa"] == a["capa"] and r["memoria"] == p1)
    r = sale("dos", {**ana, "personaje_id": "eva"})
    comprueba("en otra escena, sin aprobar, sale otra cara", r["capa"]["rasgos"] != a["capa"]["rasgos"] and r["memoria"] is None)
    MM.opina(g1, True)
    comprueba("aprobada, quien pida lo mismo con otras palabras la encuentra", sale("dos", otra)["capa"] == a["capa"])
    comprueba("pedir poca cosa no trae a nadie", sale("dos", {"personaje_id": "eva", "descripcion": "mujer con vaqueros"})["memoria"] is None)
    r2 = RP.Reparto(RP.ficha, None, "tres", MM.DeEscena("tres", LIB))
    x, y = (r2.quien({**ana, "personaje_id": n}, []) for n in ("eva", "sol"))
    comprueba("dos iguales en una escena: la segunda, con otra cara", x["capa"] == a["capa"] and y["capa"]["rasgos"] != a["capa"]["rasgos"])
    comprueba("con semilla, siempre la de su semilla", sale("dos", {**ana, "seed": 5})["capa"] == sale("dos", {**ana, "seed": 5}, False)["capa"])
    MM.opina(p1, False, "no me gusta")
    r = sale("uno", ana)
    comprueba("rechazada ella, en su escena sale otra", r["capa"]["rasgos"] != a["capa"]["rasgos"] and r["memoria"] is None)
    comprueba("y en las demás tampoco vuelve", sale("dos", {**ana, "personaje_id": "eva"})["memoria"] is None)
    r = sale("bar", ana)
    g = MM.apunta("escena", "bar", {}, 60)
    anota("bar", r, g)
    MM.opina(g, False)
    comprueba("rechazar una escena no cambia a su gente: la coloca de otra manera", sale("bar", ana)["capa"] == r["capa"] and MM.DeEscena("bar").otra_vez() == 1)
    fijo = sale("bar", {"personaje_id": "Key", "tipo_personaje": "fijo"})
    comprueba("a los personajes principales no los toca", fijo["capa"]["piel"] == "#8d5e4c" and fijo["cuerpo"]["maestro"] == "key_v1", fijo["cuerpo"].get("maestro"))

    # -- la ropa que nadie pide
    h = {"descripcion": "hombre de 40 años"}
    for i in range(6):
        r = sale(f"e{i}", {**h, "personaje_id": f"h{i}"})
        cose(r)
    antes = [sale(f"n{i}", {**h, "personaje_id": f"k{i}"}, False) for i in range(40)]
    ahora = [sale(f"n{i}", {**h, "personaje_id": f"k{i}"}) for i in range(40)]
    hay = set(json.loads((V.sitio(LIB, r["cuerpo"]) / "armario.json").read_text()))
    listo = [i for i, x in enumerate(ahora) if not ({*V.piezas(x["capa"]), *V.parejas(x["capa"])} - hay)]
    conjuntos = {tuple(V.piezas(x["capa"])) for x in ahora}
    comprueba("la mayoría de la gente nueva se viste con lo que ya está cosido, y no todos igual", len(listo) >= 26 and len(conjuntos) >= 3, (len(listo), len(conjuntos)))
    comprueba("con la cara y la piel que le tocaban", all(x["capa"]["rasgos"] == y["capa"]["rasgos"] and x["capa"]["piel"] == y["capa"]["piel"] for x, y in zip(antes, ahora)))
    i, h = listo[0], {**h, "personaje_id": f"k{listo[0]}"}
    anota(f"n{i}", ahora[i], None, medidas={"ropa": 5}, fallos=["la piel asoma"])
    r = sale(f"n{i}", h)
    comprueba("si a su ropa le asomaba la piel, la misma persona con otra ropa", V.piezas(r["capa"]) != V.piezas(ahora[i]["capa"]) and r["capa"]["rasgos"] == ahora[i]["capa"]["rasgos"])
    comprueba("la ropa pedida manda", sale(f"n{i}", {**h, "ropa": {"prenda": "traje", "color": "negro"}})["capa"]["ropa"]["arriba"] == "male_elegantsuit01")

    # -- la escena entera
    f, o = T / "x.blend", T / "objeto.blend"
    f.write_bytes(b"1")
    o.write_bytes(b"1")
    s = MM.apunta("escena", "x", {}, 80, clave="K", blend=str(f), blend_t=f.stat().st_mtime_ns, usa=[str(o)], objetos={str(o): o.stat().st_mtime_ns})
    comprueba("la misma escena se encuentra hecha", MM.escena_igual("K")["id"] == s and MM.escena_igual("J") is None)
    os.utime(o, ns=(1, 1))
    comprueba("si un objeto de la librería ha cambiado, no vale", MM.escena_igual("K") is None)

    # -- el clima
    amb = {"condicion": "lluvia", "hora_dia": "tarde", "escenario": "obra", "superficie": "barro", "intensidad": 0.8, "charcos": 0.6, "barro_en_piso": 0.7,
           "barro": 0.5, "mojado": 0.7, "polvo": 0.0}
    llu = MM.apunta("escena", "llu", {}, 60, ambiente=amb)
    MM.opina(llu, True)

    def escena(clima: dict, **mas) -> dict:
        return {"escenario": {"tipo": "obra", "clima": clima}, "superficie": {}, **mas}
    j = escena({"condicion": "lluvia"})
    c = MM.completa(j, {"condicion": "lluvia", "escenario": "obra"})
    comprueba("lo que el guion no dice del clima sale de lo aprobado", c["nombre"] == "lluvia_tarde_obra" and j["superficie"] == {"tipo": "barro", "charcos": 0.6, "barro_en_piso": 0.7}
              and j["escenario"]["clima"]["intensidad"] == 0.8, j)
    j = escena({"condicion": "lluvia", "intensidad": 0.1})
    comprueba("si lo que dice no cuadra, no se usa", MM.completa(j, {"condicion": "lluvia", "escenario": "obra", "intensidad": 0.1}) is None and j["superficie"] == {})
    comprueba("ni si el guion no la quiere", MM.completa(escena({"condicion": "lluvia"}, plantilla=False), {"condicion": "lluvia"}) is None)
    MM.opina(llu, False)
    comprueba("si la escena se rechaza después, su plantilla se va", MM.plantillas() == {})
    cala = {"escenario": {"descripcion": "una cala con palmeras y chozas de paja", "fondo": ["colinas"]}, "mar": {"estado": "marejadilla"}}
    cal = MM.apunta("escena", "cala", {}, 60, ambiente={**amb, "condicion": "soleado", "escenario": "playa", "sitio": cala})
    n = MM.plantilla_de(cal, "la cala")
    pide = lambda **m: PD.lee({"escena_id": "otra", "plantilla": "la cala", "personajes": [{"descripcion": "un pescador de 60 años"}], **m}, [], sitios=MM.sitio_aprobado)      # noqa: E731
    j = pide()
    comprueba("el sitio de una escena aprobada se puede pedir por el nombre de su plantilla", MM.sitio_aprobado(n) == cala and {x["que"] for k in ("plantas", "obras", "fondos") for x in j["_lugar"].get(k, [])} >= {"palmera", "choza", "colinas"} and j["mar"]["estado"] == "marejadilla", j)
    j = pide(escenario="un bosque de pinos")
    comprueba("si el guion dice otro sitio, manda el guion", "pino" in str(j["_lugar"]) and not j.get("mar"), j.get("_lugar"))
    MM.olvida(n)
    comprueba("y olvidada, no hay sitio que valga", MM.sitio_aprobado("la cala") is None and not pide().get("_lugar"))

    # -- los trabajos: lo que gustó se repite, y lo que no se sabe hacer se apunta
    def cava(dice: str, **mas) -> dict:
        return TR.lee({"indicacion": dice, **mas}, aprobado=MM.trabajo_aprobado)
    una, sin = "un hombre cava un hoyo en barro", TR.lee("un hombre cava un hoyo en barro")
    hecho = {**{k: sin[k] for k in ("verbo", "herramienta", "material", "forma", "ancho")}, "largo": 0.9, "hondo": 0.5, "ritmo": 0.8, "fuerza": 1.0, "indicacion": una}
    comprueba("sin ninguno aprobado, sale con lo de siempre", cava(una)["largo"] == sin["largo"] and cava(una)["plantilla"] is None)
    hoy = MM.apunta("escena", "hoyo", {}, 60, trabajos={"h": hecho})
    comprueba("montado pero sin aprobar, no cuenta", MM.trabajos() == {} and cava(una)["plantilla"] is None)
    MM.opina(hoy, True)
    cual = next(iter(MM.trabajos()), "")
    r = cava("una mujer abre un hoyo en el barro")
    comprueba("aprobado, la siguiente vez que se pide ese trabajo sale con sus medidas y su ritmo", (r["plantilla"], r["largo"], r["hondo"], r["ritmo"]) == (cual, 0.9, 0.5, 0.8), r)
    r = cava("un hombre cava rápido un hoyo de 1,2 m en barro")
    comprueba("lo que dice la frase manda; el resto, del aprobado", (r["largo"], r["hondo"]) == (1.2, 0.5) and r["ritmo"] > 1.1, r)
    comprueba("en otro material no se mete", cava("un hombre cava un hoyo en la arena")["plantilla"] is None)
    comprueba("ni si el guion no lo quiere", cava(una, plantilla=False)["largo"] == sin["largo"])
    r = cava("un hombre trabaja", plantilla=cual)
    comprueba("se puede pedir por su nombre", (r["plantilla"], r["material"], r["hondo"]) == (cual, sin["material"], 0.5), r)
    r = cava(una, plantilla="el_que_no_existe")
    comprueba("si ese nombre no está, lo dice y sigue", any("el_que_no_existe" in x for x in r["avisos"]) and r["verbo"] == "cavar", r["avisos"])
    otra_vez = MM.apunta("escena", "hoyo2", {}, 60, trabajos={"h": {**hecho, "hondo": 0.54}})
    MM.opina(otra_vez, True)
    comprueba("otro parecido cuenta como el mismo, y se promedia", list(MM.trabajos()) == [cual] and len(MM.trabajos()[cual]["escenas"]) == 2 and MM.trabajos()[cual]["pon"]["hondo"] == 0.52, MM.trabajos())
    MM.opina(hoy, False)
    MM.opina(otra_vez, False)
    comprueba("si sus escenas se rechazan, se olvida", MM.trabajos() == {})
    for e in ("a", "a", "b", "c"):
        MM.no_sabe("herramienta", "taladro", e)
    x = MM.por_aprender()
    comprueba("lo que se pide y no se sabe hacer queda apuntado, contando escenas", [(q["que"], q["nombre"], q["veces"], q["toca"]) for q in x] == [("herramienta", "taladro", 3, True)], x)
    comprueba("y no aparece entre los objetos por modelar", MM.por_modelar() == [])
    MM.apunta("escena", "d", {}, 60, trabajos={"h": {**hecho, "herramienta": "taladro"}})
    comprueba("cuando una escena ya lo hace, deja de contar", MM.por_aprender() == [])

    # -- los objetos que faltan
    for n in ("a", "a", "b"):
        x = MM.falta("Semáforo_01", n, "urbano")
    comprueba("cuenta escenas, no veces", x["veces"] == 2 and not x["toca"], x)
    x = MM.falta("semaforo", "c")
    comprueba("a la tercera escena, toca modelarlo", x["toca"] and MM.resumen()["tocan"] == ["semaforo"] and "semaforo" in MM.encargo("semáforo"), x)
    MM.modelado("semaforo")
    comprueba("modelado, deja de estar pendiente", MM.por_modelar() == [])

    # -- la pantalla
    MM.falta("grua", "a", "obra")
    MM.no_sabe("trabajo", "soldar", "a")
    MM.opina(llu, True)
    MM.opina(hoy, True)
    with socket.socket() as z:
        z.bind(("127.0.0.1", 0))
        puerto = z.getsockname()[1]
    panel = subprocess.Popen([sys.executable, str(RAIZ / "panel" / "servidor.py"), "--puerto", str(puerto), "--datos", str(DATOS)], env={**os.environ, "PYTHONUTF8": "1"},
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    galleta = ""

    def pide(ruta: str, cuerpo: dict | None = None) -> tuple[int, dict]:
        global galleta
        cab = {"X-Nocturno": "1", "Content-Type": "application/json", **({"Cookie": galleta} if galleta else {})}
        q = urllib.request.Request(f"http://127.0.0.1:{puerto}{ruta}", data=json.dumps(cuerpo).encode() if cuerpo is not None else None, headers=cab)
        try:
            with urllib.request.urlopen(q, timeout=60) as x:
                galleta = (x.headers.get("Set-Cookie") or "").split(";")[0] or galleta
                return x.status, json.loads(x.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or "{}")
    for _ in range(150):
        try:
            pide("/api/sesion")
            break
        except Exception:
            time.sleep(0.2)
    comprueba("la memoria no se enseña sin entrar", pide("/api/generaciones")[0] == 401)
    pide("/api/alta", {"clave": "clave-de-prueba-local"})
    c, d = pide("/api/generaciones")
    comprueba("la pantalla trae las escenas, lo que falta por modelar con su encargo y los climas y trabajos validados", c == 200 and any(x["id"] == llu and x["estado"] == "aprobada" for x in d["escenas"])
              and [x["objeto"] for x in d["por_modelar"]] == ["grua"] and "Modelar «grua»" in d["por_modelar"][0]["encargo"] and [x["nombre"] for x in d["plantillas"]] == ["lluvia_tarde_obra", cual], d)
    comprueba("y lo que aún no sabe hacer", [x["dice"] for x in d.get("por_aprender", [])] == ["soldar"], d.get("por_aprender"))
    c, d = pide("/api/generaciones", {"accion": "rechazar", "id": llu, "nota": "demasiado barro"})
    x = next((x for x in d.get("escenas", []) if x["id"] == llu), {})
    comprueba("rechazar una escena desde ella guarda la nota y quita su clima", c == 200 and x.get("estado") == "rechazada" and x.get("nota") == "demasiado barro" and [q["nombre"] for q in d["plantillas"]] == [cual], d if c != 200 else x)
    c, d = pide("/api/generaciones", {"accion": "aprobar", "id": "e-nada"})
    comprueba("opinar de algo que no está lo dice", c == 400 and d["error"], d)
    # eliminar: se va la escena con lo suyo, y nada más
    (MM.carpeta() / "fotos").mkdir(exist_ok=True)
    tren, otra_ = (MM.apunta("escena", n, {}, 60, ambiente={**amb, "escenario": "anden"}) for n in ("tren", "tren2"))
    copia = MM.apunta("escena", "tren_bis", {}, 1, copia_de=tren)
    MM.opina(tren, True)
    gusta, suelto = (MM.apunta("personaje", n, {}, 5, escena=tren) for n in ("gusta", "suelto"))
    MM.opina(gusta, True)
    (MM.carpeta() / "fotos" / f"{tren}.jpg").write_bytes(b"\xff\xd8foto")
    habia = len(MM.todas())
    c, d = pide("/api/generaciones", {"accion": "eliminar", "ids": [tren, "e-nada"]})
    comprueba("eliminar varias es todo o nada", c == 400 and d["error"] and len(MM.todas()) == habia, d)
    comprueba("y solo elimina escenas", pide("/api/generaciones", {"accion": "eliminar", "ids": [gusta]})[0] == 400 and pide("/api/generaciones", {"accion": "eliminar", "ids": []})[0] == 400 and len(MM.todas()) == habia)
    c, d = pide("/api/generaciones", {"accion": "eliminar", "ids": [tren]})
    comprueba("eliminar una escena se lleva su foto, su copia, su clima y la gente que nadie aprobó", c == 200 and not {tren, copia, suelto} & set(MM.todas()) and not (MM.carpeta() / "fotos" / f"{tren}.jpg").exists()
              and not any("anden" in n for n in MM.plantillas()) and not any(x["id"] == tren for x in d["escenas"]), d if c != 200 else MM.plantillas())
    comprueba("las demás escenas y el personaje aprobado siguen", {otra_, gusta, hoy, llu} <= set(MM.todas()) and len(MM.todas()) == habia - 3)
    c, d = pide("/api/generaciones", {"accion": "rechazar", "ids": [otra_, hoy]})
    comprueba("se puede opinar de varias a la vez", c == 200 and {x["estado"] for x in d["escenas"] if x["id"] in (otra_, hoy)} == {"rechazada"}, d)
    muchas = [MM.apunta("escena", f"muchas{i}", {}, 1) for i in range(150)]
    c, d = pide("/api/generaciones")
    comprueba("la pantalla trae todas las escenas, para verlas por páginas", c == 200 and set(muchas) <= {x["id"] for x in d["escenas"]}, len(d.get("escenas", [])))
    c, d = pide("/api/generaciones", {"accion": "eliminar", "ids": ["e-nada"] * 501})
    c2, d2 = pide("/api/aprendizaje", {"accion": "eliminar", "que": "leccion", "ids": ["l-00000000"] * 501})
    comprueba("más de 500 de una vez lo dice, en vez de dejarse algunas en silencio", (c, c2) == (400, 400) and "500" in d["error"] and "500" in d2["error"], (d, d2))
    comprueba("y 150 a la vez se eliminan todas", pide("/api/generaciones", {"accion": "eliminar", "ids": muchas})[0] == 200 and not set(muchas) & set(MM.todas()))
    c, d = pide("/api/generaciones", {"accion": "olvidar_falta", "objeto": "grua"})
    comprueba("un objeto que no interesa se quita de los que faltan", c == 200 and d["por_modelar"] == [] and pide("/api/generaciones", {"accion": "olvidar_falta", "objeto": "grua"})[0] == 400, d)
    c, d = pide("/api/generaciones", {"accion": "olvidar_por_aprender", "que": "trabajo", "nombre": "soldar"})
    comprueba("y lo que no sabe hacer, de su lista", c == 200 and d["por_aprender"] == [], d)
    c, d = pide("/api/aprendizaje")
    comprueba("Aprendizaje sabe cuántas escenas hay y qué foto lleva cada estilo", c == 200 and d["escenas"]["hay"] == MM.resumen()["tipos"]["escena"]["veces"] and d["portadas"]["3d"].startswith("/api/escenarios/foto/"), d.get("portadas"))
    comprueba("y no elimina lo que no existe ni una ruta", [pide("/api/aprendizaje", {"accion": "eliminar", "que": q, "ids": i})[0] for q, i in (("leccion", ["l-00000000"]), ("pieza", ["../generaciones"]), ("carpeta", ["x"]), ("leccion", []))] == [400] * 4)
    comprueba("las fotos no dejan salir de su carpeta", pide("/api/generaciones/foto/..%2F..%2Fajustes")[0] == 404)
finally:
    if panel:
        panel.terminate()
        panel.wait(10)
    shutil.rmtree(T, ignore_errors=True)
print("\nTODO BIEN" if not fallos else f"\n{len(fallos)} FALLOS")
sys.exit(1 if fallos else 0)
