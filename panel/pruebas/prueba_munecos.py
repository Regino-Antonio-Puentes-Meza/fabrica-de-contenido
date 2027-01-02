"""    python panel/pruebas/prueba_munecos.py

Los muñecos de la casa (herramientas/munecos.py), los personajes de dibujo del estilo «3D»:

  - los nueve de la fábrica están enteros: ficha, volumen y foto al día, cada uno con su humor y ninguno parecido a un personaje conocido ni a otro de ellos;
  - una frase da un muñeco: lo que pide, y lo que no se sabe hacer se dice; si sale parecido a alguien, se cambia solo, sin tocar lo que pide la frase;
  - los de «Semillas»: gente, robots y animales con ropa; se les cambia la ropa y el pelo, y siguen siendo ellos; a los de fieltro, no;
  - quien es de un país suena a él en todos los vídeos de ese idioma;
  - crear, corregir, deshacer, guardar, renombrar, quitar y recuperar; y lo guardado, congelado: ni el diseño ni la voz se tocan sin querer;
  - la voz fija: la misma, con su velocidad, su tono y su pausa, en dos vídeos distintos, aunque se pida otra o vaya con otra gente;
  - el maullido de Catalejo es el de un gato (y el ladrido, el rebuzno y el graznido, de un perro, un burro y una guacamaya): ni lo dice la voz, ni se paga, ni se le cambia
    nada, y su boca lo sigue;
  - en un vídeo: los elegidos y los que nombra la idea van en su encargo y su cuerpo en la escena; en 2D y en «3D realista» no salen, y se dice.

El panel (la galería, el Estudio y el perfil), en prueba_munecos_panel.py.

Con un Cartesia de mentira (cartesia_falso.py): sin red, sin gastar, sin Claude y sin navegador."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

ORIGEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")
from cartesia_falso import CartesiaFalso, catalogo, ficha  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def falla(hace, *a, **k) -> str:
    """Lo que dice el ValueError de una llamada que tiene que fallar («» si no falla)."""
    try:
        hace(*a, **k)
    except ValueError as e:
        return str(e)
    return ""


lee = lambda f: json.loads(Path(f).read_text(encoding="utf-8"))      # noqa: E731
T = Path(tempfile.mkdtemp(prefix="fabrica-munecos-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca", "claves.env"))
(T / "home").mkdir()
SERIE = {f.stem: lee(f) for f in (R / "motor/munecos/fichas").glob("*.json")}
LETRA = {"mujer": "F", "hombre": "M"}
C = CartesiaFalso(catalogo() + [ficha(v["nombre"].title(), LETRA[f["sexo"]], {"en": "en-US"}.get(i, i), "Voz de un muñeco", v["ficha"], v["id"]) for f in SERIE.values() for i, v in f["voces"].items()])
os.environ.update(NOCTURNO_DATOS=str(T / "sueltos"), HOME=str(T / "home"), USERPROFILE=str(T / "home"), FABRICA_SIN_MAQUINAS="1", PYTHONUTF8="1", **C.entorno(T / "cache"))
sys.path.insert(0, str(R / "herramientas"))
import idiomas as I  # noqa: E402
import munecos as M  # noqa: E402
import principales as P  # noqa: E402
import voces as V  # noqa: E402
C.solo_yo(I)
CINCO, LISOS = ["catalejo", "ocurrencio", "yavoy", "farandula", "edredona"], ["tulipa", "bellotti", "hojarasco", "guisandra"]
NUEVE = CINCO + LISOS

# la cara, con el mismo código que la pone en los vídeos (motor/src/caras3d.js), en node: no hace falta navegador
CARA = r"""import { pathToFileURL } from 'node:url'; import { readFileSync } from 'node:fs';
const raiz = process.argv[2], { Cara, EXPRESIONES_3D, caraEn } = await import(pathToFileURL(raiz + '/motor/src/caras3d.js')), sale = {}, HABLA = { habla: 1, abre: 0.8, ancho: 0.9 };
for (const id of process.argv.slice(3)) {
  const f = `${raiz}/motor/munecos/modelos/${id}`, d = JSON.parse(readFileSync(f + '.json', 'utf8')), t = readFileSync(f + '.bin'), b = t.buffer.slice(t.byteOffset, t.byteOffset + t.length);
  const mapa = (m) => m && { medio: m.medio, n: m.n, z: Float32Array.from(new Int16Array(b, m.z[0], m.z[1]), (x) => x / 1e4) }, cara = new Cara(d.cara, mapa(d.mapa), () => '#888888', mapa(d.mapa_ojos)), sobre = new Cara(d.cara, mapa(d.mapa), () => '#888888');
  const P = (n) => cara.p[n].geometry.attributes.position.array, alto = (n) => { let s = 0; if (cara.p[n].visible) for (let i = 1, p = P(n); i < 30; i++) s = Math.max(s, p[(i * 13 + 12) * 3 + 1] - p[i * 13 * 3 + 1]); return s * 1000; };
  // lo que se tuerce el blanco del ojo de una casilla a la de al lado, en grados, lejos del borde
  const arruga = (c) => { const n = c.p.esclerai.geometry.attributes.normal.array; let peor = 1; for (let i = 4; i < 26; i++) for (let j = 3; j < 9; j++) for (const k of [1, 13]) { const a = (i * 13 + j) * 3, q = a + k * 3; peor = Math.min(peor, n[a] * n[q] + n[a + 1] * n[q + 1] + n[a + 2] * n[q + 2]); } return Math.acos(peor) * 180 / Math.PI; };
  const malos = [], asoma = {};
  for (const x of EXPRESIONES_3D) for (const labios of [null, HABLA]) {
    const e = caraEn(x, null, 1, { labios, t: 0.7 }); if (!Number.isFinite(cara.pon(e))) malos.push(x + ': pico');
    for (const [n, m] of Object.entries(cara.p)) if (m.visible && !m.geometry.attributes.position.array.every(Number.isFinite)) malos.push(`${x}: ${n}`);
    if (e.cierra === 1) asoma[x] = Math.max(...['marcoi', 'marcod', 'esclerai', 'esclerad'].map(alto));
  }
  // lo que se ve en un fotograma no depende de los que se pintaron antes: una cara que viene de otra casi igual, y una que no viene de ninguna
  let manchada = ''; const nueva = () => new Cara(d.cara, mapa(d.mapa), () => '#888888', mapa(d.mapa_ojos)), usada = nueva();
  for (let i = 0; i < 12; i++) { const x = EXPRESIONES_3D[(i * 7) % 24], y = EXPRESIONES_3D[(i * 5 + 3) % 24], en = (k, h) => caraEn(x, y, k, { labios: { ...HABLA, habla: h }, t: 1 + i / 30 }), limpia = nueva(); usada.pon(en(0.4 + i / 40, 0.5)); usada.pon(en(0.401 + i / 40, 0.501)); limpia.pon(en(0.401 + i / 40, 0.501));
    for (const n in limpia.p) if (limpia.p[n].visible !== usada.p[n].visible || (limpia.p[n].visible && limpia.p[n].geometry.attributes.position.array.some((v, j) => v !== usada.p[n].geometry.attributes.position.array[j]))) manchada ||= `${x}: ${n}`; }
  cara.pon(caraEn('contento', null, 1)); const sonrie = cara.p.parpadobi.visible;
  for (const c of [cara, sobre]) c.pon(caraEn('sorpresa', null, 1));
  sale[id] = { sonrie, malos, asoma, manchada, abierto: alto('esclerai'), arruga: arruga(cara), sobre: arruga(sobre) };
}
const pico = (x, h = 0) => caraEn(x, null, 1, h ? { labios: { ...HABLA, habla: h } } : {}).pico;
sale.pico = Object.fromEntries(EXPRESIONES_3D.map((x) => [x, pico(x)])); sale.salto = Math.max(...EXPRESIONES_3D.flatMap((x) => [...Array(20)].map((_, i) => Math.abs(pico(x, i / 20) - pico(x, (i + 1) / 20)))));
console.log(JSON.stringify(sale));"""

try:
    print("Los nueve de la fábrica")
    fs = {f["id"]: f for f in M.todos()}
    comprueba("están los cinco de fieltro y los cuatro de «Semillas», en su orden", list(fs) == NUEVE and [i for i, f in fs.items() if M.liso(f)] == LISOS, list(fs))
    viejos = [i for i, f in fs.items() if (d := lee(M.MODELOS / f"{i}.json")).get("huella") != M._huella(f) or not d.get("vista") or (M.MODELOS / f"{i}.bin").stat().st_size < 1e5]
    comprueba("el volumen de cada uno es el de su ficha (si no, `munecos.py modela`)", not viejos, viejos)
    comprueba("y tiene su foto para la galería", all(M.foto(i) for i in fs))
    comprueba("todas las fichas valen, y traen carácter, humor, lo que nunca harían y tres frases", not [falla(M.valida, f) for f in fs.values() if falla(M.valida, f)]
              and all(f[k] for f in fs.values() for k in ("descripcion", "caracter", "humor", "nunca", "signo")) and all(len(f["frases"]) >= 3 for f in fs.values()))
    comprueba("y dicen cómo suena cada uno, con palabras", len({f.get("suena") for f in fs.values()} - {None, ""}) == 9 and all(M.publico(f)["suena"] == f["suena"] for f in fs.values()))
    comprueba("ninguno hace gracia como otro, ni lleva el mismo signo", len({f["humor"] for f in fs.values()}) == len({f["signo"] for f in fs.values()}) == 9)
    o = {i: M.originalidad(f) for i, f in fs.items()}
    comprueba("ninguno se parece demasiado a un personaje conocido, ni entre ellos", all(x["pasa"] and x["cuantos"] <= 4 for x in o.values()), o)
    ids = [v["id"] for f in fs.values() for v in f["voces"].values()]
    comprueba("cada uno tiene su voz en español y en inglés, de su sexo y distinta de las demás", all(M.voz_de(f, i) for f in fs.values() for i in ("es-MX", "es-ES", "en")) and all(all(v["genero"] == f["sexo"] for v in f["voces"].values()) for f in fs.values())
              and len(set(ids)) == len(ids), ids)
    comprueba("con su velocidad, su tono, su pausa y el modelo de Cartesia escritos", all(set(V.PERFIL) <= set(v) and v["modelo"] == M._modelo_voz() for f in fs.values() for v in M.perfil(f).values()))
    comprueba("y ninguna es de Key ni de Regi, ni de la casa", not set(ids) & {i for v in V.VOCES.values() for i in v.values()})

    print("De una frase a un muñeco")
    F = M._frase()
    z, av = F.de_frase("un zorro curioso, naranja y blanco, con ojos ámbar", 4)
    c = F.COLORES
    comprueba("sale lo que se pide: zorro, naranja y blanco, ojos ámbar", (z["especie"], z["colores"]["principal"], z["colores"]["claro"], z["colores"]["iris"]) == ("zorro", c["naranja"], c["blanco"], c["ambar"]) and not av, (z, av))
    comprueba("la misma frase da siempre el mismo, y con otra semilla, otro", F.de_frase("un zorro curioso, naranja y blanco, con ojos ámbar", 4)[0] == z and F.de_frase("un zorro curioso, naranja y blanco, con ojos ámbar", 5)[0] != z)
    x, av = F.de_frase("una coneja gris azulado, sin barriga, con las orejas larguísimas, botas rojas y pajarita amarilla", 1)
    comprueba("cada color va a su parte, y lo que va «sin» no está", x["sexo"] == "mujer" and x["colores"]["pie"] == c["rojo"] and x["colores"]["pajarita"] == c["amarillo"] and "barriga" not in [m["tipo"] for m in x["marcas"]]
              and x["orejas"]["largo"] > 1.2, x)
    x, av = F.de_frase("un cocodrilo verde con pajarita roja y sombrero", 1, estilo="fieltro")
    comprueba("lo que no se sabe hacer se dice, y no se confunde la pajarita con un pájaro", x["especie"] == "criatura" and "cocodrilo" in av[0] and "sombrero" in av[1] and x["prendas"][0]["tipo"] == "pajarita", av)
    comprueba("el «moño» es una pajarita, y no un mono", F.de_frase("un cerdito rosa con moño celeste", 1)[0]["prendas"] == [{"tipo": "pajarita", "color": "pajarita"}] and F.especie_de("un cerdito con moño")[0] == "cerdo")
    x, av = F.de_frase("un hombre alto con barba", 1, estilo="fieltro")
    comprueba("a una persona no se la hace de fieltro: sale lisa, y se dice", (x["especie"], x["acabado"]) == ("persona", "liso") and "fieltro" in " ".join(av), av)
    comprueba("el claro de la casa es su propio color, aclarado: ni blanco ni crema si no se pide", all(min(F.lejos(F.de_frase(f"un {a} {b}", 3)[0]["colores"]["claro"], c[k]) for k in ("blanco", "crema")) > 9 for a, b in (("perro", "rojo"), ("gato", "turquesa"), ("oso", "violeta"))))
    antes = M.originalidad({**z, "id": "nuevo"})
    dichos = []
    y, o = M._distinto(lambda n, otra: {**F.de_frase("un zorro curioso, naranja y blanco, con ojos ámbar", 4 + n * 101, "", otra)[0], "id": "nuevo"}, dichos, False)
    comprueba("si sale parecido a un personaje conocido, se cambia solo, y se dice a quién se parecía", not antes["pasa"] and o["pasa"] and antes["con"] in dichos[0], (antes, o, dichos))
    comprueba("y el que ha salido no se confunde con el zorro de la fábrica, que es de los mismos colores", antes["con"] == "Hojarasco" and "antifaz" not in [m["tipo"] for m in y["marcas"]] and y["cabeza"]["forma"] != z["cabeza"]["forma"], (antes, y))
    comprueba("si la frase es uno de los nuestros, dice cuál y que se use", "usa a Farándula" in falla(M.crea, "una guacamaya fucsia"))
    comprueba("sin tocar lo que pide la frase", [y["colores"][k] for k in ("principal", "claro", "iris")] == [z["colores"][k] for k in ("principal", "claro", "iris")] and y["especie"] == "zorro")

    print("Los de «Semillas»: gente, robots y animales con ropa")
    x, av = F.de_frase("una bombera de piel oscura con el pelo rizado azul, gafas rojas y botas verdes", 2)
    comprueba("una persona, con la ropa de su oficio y lo que se pide además", (x["especie"], x["sexo"], x["acabado"], x["pelo"]["tipo"]) == ("persona", "mujer", "liso", "rizos") and {q: v["tipo"] for q, v in x["ropa"].items()}.items() >= {"gorro": "casco", "encima": "abrigo", "cara": "gafas"}.items()
              and [x["colores"][k] for k in ("pelo", "cara", "pies", "piel")] == [c["azul"], c["rojo"], c["verde"], "#7c4a2d"] and not av, (x, av))
    x, av = F.de_frase("un robot celeste y naranja con dos luces", 3)
    comprueba("un robot, de sus colores y con sus luces", (x["especie"], x["colores"]["principal"], x["cuerpo"]["vaina"]["semillas"]) == ("robot", c["celeste"], 2) and c["naranja"] in x["colores"].values(), x["colores"])
    comprueba("un animal con ropa sale liso; sin ella, de fieltro; y se puede elegir", F.de_frase("un oso panadero", 1)[0].get("acabado") == "liso" and F.de_frase("un oso", 1)[0].get("acabado") != "liso" and F.de_frase("un oso", 1, estilo="semillas")[0].get("acabado") == "liso")
    comprueba("de lo que no se sabe hacer se dice: ni se calla ni se inventa", "varita" in " ".join(F.de_frase("una niña con una varita", 1)[1]) and "trapecista" in " ".join(F.de_frase("un trapecista", 1)[1]))
    comprueba("a nadie le falta ropa, diga lo que diga la frase", all((f := F.de_frase(t, n)[0])["ropa"].get("arriba") or f["ropa"].get("encima", {}).get("tipo") == "abrigo" for n, t in enumerate(("un señor descalzo y sin camiseta", "una niña", "un abuelo calvo", "una mujer sin nada"))))
    k = M.crea("una panadera pelirroja con delantal verde", "Harinela", principal=True)["ficha"]
    comprueba("se crea una persona, no se parece a nadie y entra en la galería", M.busca("Harinela")["especie"] == "persona" and k["parecido"]["pasa"] and M.publico(k)["liso"] and M.publico(k)["colores"]["persona"], k["parecido"])
    M.elimina("Harinela")

    print("Su ropa y su pelo")
    t = fs["tulipa"]
    y, av, _ = M._se_pone(t, "el pelo rosa con coletas, un jersey verde y los ojos rojos")
    quieto = lambda f: {k: f.get(k) for k in ("cabeza", "cuerpo", "hocico", "ojos", "cejas", "talla", "voces", "nombre")} | {"piel": f["colores"]["piel"], "iris": f["colores"]["iris"]}      # noqa: E731
    comprueba("se le cambia la ropa, el corte y el color del pelo, y sigue siendo ella", (y["pelo"]["tipo"], y["colores"]["pelo"], y["ropa"]["arriba"]["tipo"], y["colores"]["arriba"]) == ("coletas", c["rosa"], "jersey", c["verde"]) and quieto(y) == quieto(t) and y["es"] == "tulipa", y)
    comprueba("lo que no es ropa ni pelo no se le cambia, y se dice", "ojos" in " ".join(av) and "no entiendo" in falla(M._con, t, "más alta y con la nariz grande"), av)
    comprueba("a los de fieltro no se les cambia nada, y dice a quién sí", all(q in falla(M._con, fs["catalejo"], "un sombrero") for q in ("fieltro", "Tulipa", "Guisandra")))
    comprueba("los conjuntos de los cuatro valen, ninguno recuerda a un personaje conocido y todos tienen su foto", all(len(fs[i]["vestuario"]) >= 3 and all(M._se_pone(fs[i], n)[2] == q and M.foto(i, n) for n, q in fs[i]["vestuario"].items()) for i in LISOS), {i: [(n, M._se_pone(fs[i], n)[2]) for n in fs[i]["vestuario"]] for i in LISOS})
    y, av, frase = M._se_pone(fs["bellotti"], "gabardina ámbar")
    antes = M.originalidad(M._con(fs["bellotti"], "gabardina ámbar")[0])
    comprueba("si con esa ropa recuerda a alguien, se corre a un color vecino, y se dice", antes["pasa"] == (not av) and M.originalidad(y)["pasa"] and M._huella(M._con(fs["bellotti"], frase)[0]) == M._huella(y), (antes, av, frase))
    y, av, _ = M._se_pone(fs["bellotti"], "de astronauta")
    comprueba("un traje de un solo color cambia entero: si no, un astronauta acababa de rosa y lila", y["colores"]["arriba"] == y["colores"]["abajo"] == c["naranja"] and len(av) >= 2, (y["colores"], av))
    comprueba("y si no hay color que lo arregle, no se hace: un zorro con corona es Pinkfong", "Pinkfong" in falla(M._se_pone, fs["hojarasco"], "de rey"))
    f, av = M.vestuario("tulipa", {"Playa": "camiseta celeste, pantalón corto petróleo"})
    comprueba("se guarda un conjunto con una frase, y su modelo queda hecho", list(f["vestuario"])[-1] == "Playa" and M.sin_foto() == ["tulipa:Playa"] and not av, (f["vestuario"], M.sin_foto()))
    M.vestuario("tulipa", {"Playa": "camiseta celeste, pantalón corto petróleo"}, "Playa")
    g, de = M.como_sale(M.busca("tulipa"))
    comprueba("y puede salir siempre con él: su modelo es el de esa ropa", g["colores"]["arriba"] == c["celeste"] and M._esta(de, g) and de != M.MODELOS and M.publico(M.busca("tulipa"))["puesto"] == "Playa")
    comprueba("mientras no esté su foto, la de siempre", M.foto("tulipa") == M.FOTOS / "tulipa.jpg" and M.foto("tulipa", "Playa") is None and M.foto("tulipa", "-") == M.FOTOS / "tulipa.jpg")
    comprueba("un conjunto que no existe o no se entiende no cambia nada", "ningún conjunto" in falla(M.vestuario, "tulipa", None, "Boda") and "no entiendo" in falla(M.vestuario, "tulipa", {"X": "zzz"}) and "nombre corto" in falla(M.vestuario, "tulipa", {"": "un gorro"}) and M.busca("tulipa")["puesto"] == "Playa")
    M.vestuario("tulipa", {"Playa": None})
    comprueba("al quitarlo vuelve a lo suyo, y se deshace", not M.busca("tulipa")["puesto"] and "Playa" not in M.busca("tulipa")["vestuario"] and M.deshace("tulipa")["puesto"] == "Playa")
    M.restaura("tulipa")
    comprueba("y como vino, con el vestuario de la fábrica", M.busca("tulipa")["vestuario"] == SERIE["tulipa"]["vestuario"] and not M.busca("tulipa").get("puesto"))

    print("El circuito")
    n = M.crea("un pájaro azul con el pico corto", "Pipo")["ficha"]
    comprueba("uno nuevo espera la respuesta, con su volumen hecho, y no está en la galería", [x["id"] for x in M.nuevos()] == [n["id"]] and (M._sitio(n) / f"{n['id']}.bin").stat().st_size > 1e5 and not M.busca("Pipo") and n["parecido"]["pasa"], n["id"])
    g = M.corrige(n["id"], "la cresta verde; los ojos más grandes")["ficha"]
    comprueba("antes de guardarlo se corrige con palabras, y se deshace", g["ojos"]["tamano"] > n["ojos"]["tamano"] and M._huella(M.deshace(n["id"])) == M._huella(n))
    comprueba("lo que no se entiende no cambia nada y lo dice", "no entiendo" in falla(M.corrige, n["id"], "ponle ruedas"))
    comprueba("un nombre repetido, de un animal o de un color no vale", all(q in falla(M.decide, n["id"], True, m) for m, q in (("Catalejo", "ya hay"), ("Key", "ya hay"), ("Perro", "corriente"), ("Canela", "corriente"))) and len(M.nuevos()) == 1)
    f = M.decide(n["id"], True, "Pipo")
    comprueba("guardado, entra en la galería con su volumen, y ya no espera", M.busca("PIPO")["id"] == "pipo" and lee(M.carpeta() / "pipo" / "pipo.json")["id"] == "pipo" and not M.nuevos() and M.busca(n["id"])["id"] == "pipo")
    comprueba("su diseño queda congelado, como el de los de la fábrica", all("congelado" in falla(M.corrige, q, "los ojos verdes") for q in ("pipo", "catalejo")))
    M.renombra("pipo", "Pepón")
    comprueba("con otro nombre, las escenas que dicen el de antes siguen valiendo", M.busca("Pipo")["nombre"] == "Pepón" and M.busca("pepon")["id"] == "pipo")
    M.edita("yavoy", {"caracter": "Un torbellino", "colores": {}, "voces": {}})
    comprueba("de uno de la fábrica se cambian los textos, no el dibujo ni la voz; y aquí solo se guarda la diferencia", M.busca("yavoy")["caracter"] == "Un torbellino" and M.busca("yavoy")["voces"] == SERIE["yavoy"]["voces"]
              and "cuerpo" not in lee(M.carpeta() / "yavoy" / "ficha.json"), lee(M.carpeta() / "yavoy" / "ficha.json").keys())
    M.elimina("yavoy")
    comprueba("eliminado no vuelve solo, su nombre sigue siendo suyo, y se recupera como vino", M.busca("yavoy") is None and M.quitados() == [{"id": "yavoy", "nombre": "Yavoy"}] and "ya hay" in falla(M.renombra, "pipo", "Yavoy")
              and M.restaura() == ["Yavoy"] and M.busca("yavoy")["caracter"] == SERIE["yavoy"]["caracter"])

    print("Su cara")
    if shutil.which("node"):
        (T / "cara.mjs").write_text(CARA, encoding="utf-8")
        r = subprocess.run(["node", str(T / "cara.mjs"), str(R), *NUEVE], capture_output=True, text=True, encoding="utf-8", timeout=60)
        comprueba("se pone sin navegador", r.returncode == 0, r.stderr[-600:])
        x = json.loads(r.stdout) if r.returncode == 0 else {}
        comprueba("las 24 caras, calladas y hablando, están enteras en los nueve", x and len(x["pico"]) == 24 and not any(x[i]["malos"] for i in NUEVE), {i: x[i]["malos"][:4] for i in NUEVE if x})
        # 31-12-2026: junto a los ojos cerrados asomaban astillas del cerco y del blanco, y el ojo de Yavoy se arrugaba en el borde del hocico
        comprueba("con el ojo cerrado no asoma nada por debajo de los párpados", x and all(len(x[i]["asoma"]) >= 4 and max(x[i]["asoma"].values()) < 0.01 and x[i]["abierto"] > 60 for i in NUEVE), {i: (x[i]["asoma"], x[i]["abierto"]) for i in NUEVE if x})
        comprueba("el ojo va cosido a la cabeza, no al hocico: no se arruga", x and x["yavoy"]["arruga"] < 0.6 * x["yavoy"]["sobre"] and all(x[i]["arruga"] <= x[i]["sobre"] + 0.1 for i in NUEVE), {i: (x[i]["arruga"], x[i]["sobre"]) for i in NUEVE if x})
        comprueba("lo que se ve no depende del fotograma de antes: el render se reparte entre máquinas", x and not any(x[i]["manchada"] for i in NUEVE), {i: x[i]["manchada"] for i in NUEVE if x})
        comprueba("quien tiene pico sonríe con los ojos: si no, contento se confundía con neutro", x and [i for i in NUEVE if x[i]["sonrie"]] == ["farandula", "edredona"], {i: x[i]["sonrie"] for i in NUEVE if x})
        comprueba("un pico contento no va abierto como uno asustado, y al callar se cierra sin saltos", x and x["pico"]["contento"] < 0.5 * x["pico"]["sorpresa"] and x["pico"]["enfado"] == 0 and x["salto"] < 0.1, x and (x["pico"], x["salto"]))
    else: print("  · sin node, la cara no se comprueba")

    print("Su voz")
    suya = M.perfil(M.busca("yavoy"))["es-MX"]
    comprueba("está fija: ni otra voz ni otra velocidad sin decirlo a propósito", all("fija" in falla(M.elige_voz, "yavoy", "es-MX", *a, **k) for a, k in ((("beto",), {}), (("auto",), {}), ((), {"velocidad": 1.0}))) and M.perfil(M.busca("yavoy"))["es-MX"] == suya)
    f, _ = M.elige_voz("yavoy", "es-MX", a_proposito=True, velocidad=1.1, tono=-2)
    comprueba("a propósito sí, y se deshace", M.perfil(f)["es-MX"] == {**suya, "velocidad": 1.1, "tono": -2.0} and M.perfil(M.deshace("yavoy"))["es-MX"] == suya)
    comprueba("fuera de lo que suena natural, no", "velocidad: de" in falla(M.elige_voz, "yavoy", "es-MX", a_proposito=True, velocidad=3) and "tono: de" in falla(M.elige_voz, "yavoy", "es-MX", a_proposito=True, tono=9))
    comprueba("dos personajes no llevan la misma", "ya habla con" in falla(M.elige_voz, "pipo", "es-MX", "esteban"))
    v, aviso = M.asegura_voz("yavoy", "fr-FR")
    comprueba("en un idioma nuevo se le busca una, con su misma manera de hablar, y es la suya desde entonces", v and v["genero"] == "hombre" and v["velocidad"] == SERIE["yavoy"]["habla"]["velocidad"] and M.asegura_voz("yavoy", "fr-FR")[0] == v
              and M.busca("yavoy")["voces"]["es-MX"]["id"] == SERIE["yavoy"]["voces"]["es-MX"]["id"], (v, aviso))
    b = M.busca("bellotti")
    comprueba("quien es de un país suena a él en cualquier vídeo de ese idioma", M.voz_de(b, "es-MX") == M.voz_de(b, "es-ES") == M.perfil(b)["es-AR"] and M.voz_de(b, "en")["id"] == b["voces"]["en-GB"]["id"] and M.voz_de(b, "fr-FR") is None)
    f, av = M.pais("bellotti", "es-MX", "es-CO")
    comprueba("se le puede cambiar el país: se le busca una de allí, y la de antes no se pierde", M.voz_de(f, "es-MX") == M.perfil(f)["es-CO"] and f["voces"]["es-AR"] == b["voces"]["es-AR"] and f["acentos"] == ["es-CO", "en-GB"], (f["acentos"], av))
    comprueba("y volver con un solo paso", M.deshace("bellotti")["acentos"] == ["es-AR", "en-GB"] and M.voz_de(M.busca("bellotti"), "es-ES")["nombre"] == "felipe")
    comprueba("un país de otro idioma no vale", "no es un acento" in falla(M.pais, "bellotti", "es-MX", "en-GB"))
    M.restaura("bellotti")
    m = M.muestra("yavoy", "es-MX")
    dura = lambda f: (w := wave.open(str(f))).getnframes() / w.getframerate()      # noqa: E731
    otra = M.muestra("yavoy", "es-MX", "beto")
    comprueba("se oye sin gastar: con otra voz, la muestra de Cartesia, a su velocidad", abs(dura(V.muestra(V.busca("es-MX", "beto")["id"])) / dura(otra) - suya["velocidad"]) < 0.03 and not C.pedidas("/tts"), dura(otra))
    propias = {i: M._grabada(M.busca(i), M.voz_de(M.busca(i), "es-MX")) for i in NUEVE}
    comprueba("y con la suya, él diciendo su frase: están grabadas las de los nueve, y ninguna de sobra", all(propias.values()) and {f.name for f in (R / "motor/munecos/voces").iterdir()} == {f.name for f in propias.values() if f} and dura(m) != dura(otra), propias)

    print("En un vídeo")

    def nuevo(nombre: str, *extra: str, estilo: str = "3d", idioma: str = "es-MX") -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "fabrica.py", "nuevo", nombre, "--idioma", idioma, "--nicho", "pruebas", "--estilo", estilo, *extra], cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=120)

    def voz(v: Path, guion: str | None = None, *extra: str) -> subprocess.CompletedProcess:
        if guion:
            (v / "guion.txt").write_text(guion, encoding="utf-8")
        return subprocess.run([sys.executable, "herramientas/voz.py", str(v), *extra], cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=180)

    VI = R / "videos"
    r = nuevo("uno", "--modo-voces", "dialogo", "--principales", "catalejo,pipo", "--idea", "Yavoy persigue un catalejo")
    e = {p["id"]: p for p in lee(VI / "uno/encargo.json")["principales"]} if r.returncode == 0 else {}
    comprueba("se lleva a los elegidos y a los que nombra la idea con su mayúscula", {k: p["por"] for k, p in e.items()} == {"catalejo": "elegido", "pipo": "elegido", "yavoy": "idea"}, (r.stdout + r.stderr)[-500:])
    comprueba("cada uno con su voz entera en el encargo", all(set(V.PERFIL) <= set(e[k]["voces"]["es-MX"]) for k in e), {k: p["voces"] for k, p in e.items()})
    comprueba("y su cuerpo dentro de la escena, que es de donde lo lee el motor", sorted(f.name for f in (VI / "uno/escena/motor/munecos").iterdir()) == sorted(f"{i}.{x}" for i in e for x in ("json", "bin")))
    r = nuevo("dos", "--principales", "catalejo", estilo="2d")
    comprueba("en 2D no se crea, y dice por qué", r.returncode != 0 and "solo existe en el estilo 3D" in r.stderr and not (VI / "dos").exists(), r.stderr[-300:])
    r = nuevo("tres", "--idea", "Catalejo busca su queso", estilo="2d")
    comprueba("si solo lo nombra la idea, se crea sin él y se avisa", r.returncode == 0 and lee(VI / "tres/encargo.json")["principales"] == [] and "solo salen en el estilo 3D" in r.stdout, (r.stdout + r.stderr)[-400:])
    comprueba("fuera del 3D, el encargo es letra por letra el de siempre", M.elenco(["key", "regi"], "Key y la luna", "", "realista") == P.para_video(["key", "regi"], "Key y la luna", "") and M.para_carta(P.para_video(["key"]), "realista") == P.para_carta(P.para_video(["key"]), "realista")
              and M.para_carta([], "2d") == P.para_carta([], "2d") and M.para_carta(None, "3d") == [])
    carta = "\n".join(M.para_carta(list(e.values()), "3d"))
    comprueba("la carta del director dice quiénes son, su humor, que a los de fieltro no se les cambia nada y cómo se ponen", all(t in carta for t in ("Catalejo", "Su humor", "Ni la cara, ni el cuerpo, ni la voz se les cambian", "de fieltro: tampoco los colores ni lo que llevan", "{ muneco: 'catalejo' }", "La idea nombra a Yavoy")), carta[:800])
    comprueba("y qué otros hay, por si la historia los pide", "Farándula (guacamaya" in carta and "munecos.py trae" in carta, carta[-900:])

    print("La misma voz en todos sus vídeos")
    G = "[YAVOY] ¡Vamos, vamos, que se escapa!\n[CATALEJO] ¿Y ese ruido de dónde viene?\n[YAVOY] ¡Del armario, lo he oído yo!\n[CATALEJO] Interesante. ¿Lo abrimos?\n"
    r = voz(VI / "uno", G)
    q = lee(VI / "uno/voz/voz.json") if (VI / "uno/voz/voz.json").is_file() else {"reparto": {}}
    comprueba("cada uno graba con la suya, sin que nadie la elija", r.returncode == 0 and [x["voz"] for x in C.pedidas("/tts")] == [SERIE[i]["voces"]["es-MX"]["nombre"].title() for i in ("yavoy", "catalejo")] * 2, (r.stdout + r.stderr)[-600:])
    nuevo("cuatro", "--modo-voces", "dialogo_narrador", "--principales", "yavoy", "--duracion", "30")
    (VI / "cuatro/personajes.json").write_text(json.dumps({"rosa": {"sexo": "mujer", "edad": "mayor"}}), encoding="utf-8")
    r = voz(VI / "cuatro", "[NARRADOR] Aquella tarde llovía en el mercado.\n[YAVOY] ¡Vamos, vamos, que se escapa!\n[ROSA] ¿Quién se escapa, hijo?\n[YAVOY] ¡El tomate!\n[NARRADOR] Y tenía razón.\n", "--voces", "yavoy=beto")
    d = lee(VI / "cuatro/voz/voz.json") if (VI / "cuatro/voz/voz.json").is_file() else {"reparto": {}}
    de = lambda x: {k: (x["reparto"].get("yavoy") or {}).get(k) for k in ("voz", "id", *V.PERFIL)}      # noqa: E731
    comprueba("en otro vídeo, con otra gente y aunque se pida otra voz, suena con la misma: actor, modelo, velocidad, tono y pausa", r.returncode == 0 and de(q) == de(d) and de(d)["id"] == suya["id"] and "es fija" in r.stdout, (de(q), de(d), (r.stdout + r.stderr)[-500:]))
    dichas = lambda v: next(t for t in lee(VI / v / "voz/turnos.json")["turnos"] if t["personaje"] == "yavoy")      # noqa: E731
    tarda = {v: round((t := dichas(v))["fin"] - t["ini"], 2) for v in ("uno", "cuatro")}
    comprueba("y la misma frase dura lo mismo en los dos", abs(tarda["uno"] - tarda["cuatro"]) < 0.12, tarda)
    largo, n = q["duracion"], len(C.pedidas("/tts"))
    r = voz(VI / "uno", None, "--duracion-max", f"{largo * 0.95 + 0.35:.2f}")
    comprueba("solo si el vídeo no cabe corren un poco más, y todos igual", r.returncode == 0 and lee(VI / "uno/voz/voz.json")["duracion"] <= largo * 0.95 + 0.02 and 0.9 < (dichas("uno")["fin"] - dichas("uno")["ini"]) / tarda["uno"] < 0.99, (largo, r.stdout[-400:]))
    r = voz(VI / "uno", None, "--duracion-max", f"{largo * 0.7 + 0.35:.2f}")
    comprueba("y si ni así, se dice en vez de acelerarlos hasta que no se les reconozca", r.returncode == 3, (r.returncode, r.stdout[-400:]))
    voz(VI / "uno")
    comprueba("sin volver a pagar la grabación ninguna de las veces", len(C.pedidas("/tts")) == n and lee(VI / "uno/voz/voz.json")["duracion"] == largo, (len(C.pedidas("/tts")) - n, lee(VI / "uno/voz/voz.json")["duracion"], largo))

    print("Su maullido, de verdad")
    RU = SERIE["catalejo"]["ruidos"]
    en = lambda t, r=RU: [(x, bool(y)) for x, y in V.por_ruidos(t, r)]      # noqa: E731
    comprueba("los ruidos de las fichas están, y ninguno de sobra", {s for f in SERIE.values() for r in f.get("ruidos") or [] for s in ([r["suena"]] if isinstance(r["suena"], str) else r["suena"])} == {f.name for f in V.RUIDOS.iterdir()}
              and [i for i in NUEVE if SERIE[i].get("ruidos")] == ["catalejo", "ocurrencio", "yavoy", "farandula", "guisandra"])
    perro = V.por_ruidos("¡Guau, guau, guau! ¡El queso! ¡Guau!", SERIE["yavoy"]["ruidos"])
    comprueba("tres ladridos seguidos son tres distintos", [r and r["suena"] for _, r in perro] == ["ladrido-1.mp3", "ladrido-2.mp3", "ladrido-3.mp3", None, "ladrido-1.mp3"] and [t for t, _ in perro] == ["¡Guau,", "guau,", "guau!", "¡El queso!", "¡Guau!"], perro)
    comprueba("el bip de Guisandra es de dos en dos, y el segundo contesta al primero", [(t, r and r["suena"]) for t, r in V.por_ruidos(SERIE["guisandra"]["frases"][0], SERIE["guisandra"]["ruidos"])][:2] == [("¡Bip,", "bip-1.mp3"), ("bip!", "bip-2.mp3")])
    comprueba("el burro y la guacamaya, los suyos, escritos como sea; y «¡IA!» no es un rebuzno", all(en(t, SERIE[i]["ruidos"]) == [(t, True)] for i, t in (("ocurrencio", "¡Hiaaaaa!"), ("ocurrencio", "Hee-haw!"), ("farandula", "¡Graaaaa!"), ("farandula", "Squawk!")))
              and not any(y for i, t in (("ocurrencio", "¡IA!"), ("ocurrencio", "¡Ya!"), ("farandula", "¡Gracias!"), ("farandula", "¡Gran idea!"), ("yavoy", "¡Guapo!")) for _, y in en(t, SERIE[i]["ruidos"])))
    comprueba("suena cuando va solo en su frase, escrito como sea", en("¡Miau! ¡Quietos todos!") == [("¡Miau!", True), ("¡Quietos todos!", False)] and en("¿Qué? ¡MIAAAU…!") == [("¿Qué?", False), ("¡MIAAAU…!", True)] and en("Meow! What?")[0] == ("Meow!", True) and en("¡Miau! [risa]") == [("¡Miau!", True)])
    comprueba("dentro de una frase lo dice la voz; y a quien no tiene ruido no se le toca el texto", en("No digas miau.  Por favor.") == [("No digas miau.  Por favor.", False)] and en("¡Miau!  Hola.", None) == [("¡Miau!  Hola.", False)])
    comprueba("ni con un sonido que no está o que apunta fuera de su carpeta", not any(y for s in ("nada.mp3", "../voces/catalejo-3ca54c01.mp3") for _, y in en("¡Miau!", [{"dice": ["miau"], "suena": s}])))
    nuevo("gato", "--modo-voces", "dialogo", "--principales", "catalejo,yavoy")
    n = len(C.pedidas("/tts"))
    GM = "[YAVOY] ¡Vamos, vamos, que se escapa!\n[CATALEJO] ¡Miau! ¡Quietos todos ahora mismo!\n[YAVOY] ¿Quién, yo?\n[CATALEJO] ¿Y esto? ¡Miau! ¿De quién es?\n"
    r = voz(VI / "gato", GM)
    dv = VI / "gato/voz"
    pal, q = (lee(dv / "palabras.json"), lee(dv / "voz.json")) if r.returncode == 0 else ([], {"caracteres": 0})
    pide = [x["transcript"] for x in C.pedidas("/tts")[n:]]
    comprueba("a Cartesia no se le pide ni se le paga", pide == ["¡Vamos, vamos, que se escapa!", "¡Quietos todos ahora mismo!", "¿Quién, yo?", "¿Y esto?", "¿De quién es?"] and q["caracteres"] == len(" ".join(pide)), (pide, (r.stdout + r.stderr)[-500:]))
    comprueba("las palabras salen todas y en su orden, cada una de quien la dice", " ".join(p["texto"] for p in pal) == " ".join(x.split("] ")[1] for x in GM.splitlines()) and [p["quien"] for p in pal if "Miau" in p["texto"]] == ["catalejo"] * 2, pal)
    ms = [p for p in pal if "Miau" in p["texto"]] or [{"ini": 0, "fin": 0, "fonemas": []}]
    with wave.open(str(dv / "voz.wav")) as w:
        sr, x = w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float)
    gato = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(V.RUIDOS / RU[0]["suena"]), "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True).stdout, np.int16).astype(float)
    def igual(p: dict) -> float:
        """Cuánto se parece lo que suena en esa palabra al maullido tal como se grabó (1, idéntico): con otro tono u otra velocidad no pasaría de 0,2."""
        a, g = x[max(0, round((p["ini"] - 0.1) * sr)):round((p["fin"] + 0.1) * sr)], gato[sr // 4:sr * 3 // 4]
        c = np.fft.irfft(np.fft.rfft(a, 1 << 18) * np.conj(np.fft.rfft(g, 1 << 18)))[:len(a) - len(g)]
        k = int(c.argmax())
        return float(c[k] / (np.linalg.norm(a[k:k + len(g)]) * np.linalg.norm(g)))
    comprueba("suena el gato tal como se grabó: ni con el tono ni con la velocidad de su voz", all(igual(p) > 0.98 for p in ms), [round(igual(p), 3) for p in ms])
    comprueba("y la boca lo sigue: eme, i, a, u, a su tiempo", all([f[0] for f in p["fonemas"]] == list("miau") and p["ini"] - 0.01 <= p["fonemas"][0][1] < p["fonemas"][2][1] < p["fonemas"][3][2] <= p["fin"] + 0.01 for p in ms), ms)
    t = lee(dv / "turnos.json")["turnos"]
    comprueba("para la escena sigue siendo una sola intervención", [(y["personaje"], y["texto"]) for y in t] == [(a[1:].lower(), b) for a, b in (z.split("] ") for z in GM.splitlines())] and [y["habla"] for y in t] == [["p0", "p4f"], ["p5", "p9f"], ["p10", "p11f"], ["p12", "p17f"]] and not any(set(y) & {"ruido", "sigue", "crudo"} for y in t), t)
    voz(VI / "gato")
    comprueba("y volver a montarla no paga nada", len(C.pedidas("/tts")) == n + 5 and lee(dv / "palabras.json") == pal)
    e = lee(VI / "gato/encargo.json")
    for p in e["principales"]:
        p.pop("ruidos", None)
    (VI / "gato/encargo.json").write_text(json.dumps(e), encoding="utf-8")
    r = voz(VI / "gato", GM)
    comprueba("en un vídeo encargado antes de tenerlo, lo sigue diciendo la voz", r.returncode == 0 and "¡Miau! ¡Quietos todos ahora mismo!" in [x["transcript"] for x in C.pedidas("/tts")[n + 5:]], (r.stdout + r.stderr)[-300:])
    (VI / "gato/encargo.json").write_text(json.dumps({**e, "principales": [{**p, **({"ruidos": RU} if p["id"] == "catalejo" else {})} for p in e["principales"]]}), encoding="utf-8")
    r = voz(VI / "gato", "[YAVOY] ¡Vamos!\n[CATALEJO] ¡Miau!\n[YAVOY] ¿Eso es todo?\n[CATALEJO] ¡Miau!\n")
    comprueba("y quien solo maúlla no gasta", r.returncode == 0 and [p["texto"] for p in lee(dv / "palabras.json")] == ["¡Vamos!", "¡Miau!", "¿Eso", "es", "todo?", "¡Miau!"], (r.stdout + r.stderr)[-400:])
    comprueba("con uno o dos no dice nada", "muletilla" not in r.stdout)
    r = voz(VI / "gato", "[YAVOY] ¡Vamos!\n[CATALEJO] ¡Miau!\n[YAVOY] ¿Eso es todo?\n[CATALEJO] ¡Miau!\n[YAVOY] ¿Qué?\n[CATALEJO] ¡Miau! Nada.\n")
    comprueba("si lo hace a cada paso, avisa de que no es una muletilla, y graba", r.returncode == 0 and "catalejo hace su ruido 3 veces" in r.stdout, (r.stdout + r.stderr)[-400:])
    r = voz(VI / "gato", "[YAVOY] ¡Guau, guau, guau! ¡El queso!\n[CATALEJO] ¿Dónde?\n[YAVOY] ¡Allí! ¡Guau!\n")
    comprueba("tres ladridos de una vez cuentan como uno, y cada uno lleva su palabra", r.returncode == 0 and "muletilla" not in r.stdout and [p["texto"] for p in lee(dv / "palabras.json")][:4] == ["¡Guau,", "guau,", "guau!", "¡El"] and 0.9 < lee(dv / "palabras.json")[3]["ini"] < 1.5, (r.stdout + r.stderr)[-400:])
    comprueba("y el director sabe que solo va cuando la escena lo pide", all("solo cuando la escena lo pid" in "\n".join(M.para_carta(M.elenco([i], "", "es-MX", "3d"), "3d")) for i in ("yavoy", "catalejo")))
    cuenta = {i: "\n".join(M.para_carta(M.elenco([i], "", "es-MX", "3d"), "3d")) for i in NUEVE}
    comprueba("el director sabe quién lo tiene, cómo se escribe y si caben varios", {i for i in NUEVE if "suena de verdad, no lo dice su voz" in cuenta[i]} == {"catalejo", "ocurrencio", "yavoy", "farandula", "guisandra"} and all(t in cuenta[i] for i, t in (("catalejo", "«¡Miau!»"), ("ocurrencio", "«¡Hiaaa!»"), ("farandula", "«¡Graaa!»"), ("yavoy", "«¡Guau, guau! ¡Cuidado!»"), ("guisandra", "«¡Bip, bip! ¡Cuidado!»"), ("yavoy", "caben dos o tres"), ("catalejo", "uno y no varios"))))
    c = lambda f: (w := wave.open(str(f))).getnframes() / w.getframerate()      # noqa: E731
    y = V.por_ruidos(SERIE["yavoy"]["frases"][0], SERIE["yavoy"]["ruidos"])
    comprueba("en la galería, Yavoy ladra tres veces antes de hablar", sum(bool(r) for _, r in y) == 3 and c(M.muestra("yavoy", "es-MX")) > 4.774 / SERIE["yavoy"]["habla"]["velocidad"] + 1.0, c(M.muestra("yavoy", "es-MX")))
    comprueba("y para medirle la voz, sin los ladridos", abs(c(M.muestra("yavoy", "es-MX", ruidos=False)) - 4.774 / SERIE["yavoy"]["habla"]["velocidad"]) < 0.05 and M.muestra("yavoy", "es-MX", ruidos=False) != M.muestra("yavoy", "es-MX"))
    sin = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(M._grabada(M.busca("catalejo"), M.voz_de(M.busca("catalejo"), "es-MX")))], capture_output=True, text=True).stdout
    comprueba("y en la galería suena igual: el gato y, detrás, él", abs(c(M.muestra("catalejo", "es-MX")) - (len(gato) / sr + 0.07 + float(sin) / SERIE["catalejo"]["habla"]["velocidad"])) < 0.06, (c(M.muestra("catalejo", "es-MX")), len(gato) / sr, sin))

    print("Los que trae el director")
    r = subprocess.run([sys.executable, "herramientas/munecos.py", "trae", "videos/uno", "edredona"], cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=60)
    comprueba("trae a uno a mitad de un vídeo: su cuerpo a la escena y su copia para la voz", r.returncode == 0 and (VI / "uno/escena/motor/munecos/edredona.bin").is_file() and [p["nombre"] for p in V.traidos(VI / "uno")] == ["Edredona"], r.stdout + r.stderr)
    r = voz(VI / "uno", G + "[EDREDONA] Es que yo vivo ahí.\n[YAVOY] ¡Ah!\n[EDREDONA] Hace calorcito.\n", "--solo-reparto")
    comprueba("y habla con su voz de siempre, sin declararla", r.returncode == 0 and f"edredona: «{SERIE['edredona']['voces']['es-MX']['nombre']}»" in r.stdout and "suena a su tierra" not in r.stdout, (r.stdout + r.stderr)[-500:])
    M.trae(VI / "uno", ["tulipa"])
    r = voz(VI / "uno", G + "[TULIPA] ¡Miren, miren!\n[YAVOY] ¡Ah!\n[TULIPA] ¡Corre!\n", "--solo-reparto")
    comprueba("quien es de un país, con la de allí aunque el vídeo sea de otro", r.returncode == 0 and "tulipa: «candela»" in r.stdout and "suena a su tierra" in r.stdout, (r.stdout + r.stderr)[-500:])
    k = M.crea("un ratón gris con ojos verdes", "Lino", video=VI / "uno")["ficha"]
    comprueba("y uno inventado para ese vídeo queda en la escena y espera la pregunta", (VI / f"uno/escena/motor/munecos/{k['id']}.bin").is_file() and [x["id"] for x in M.nuevos()] == [k["id"]] and "origen" in k and k["origen"] == "escena")
    r = voz(VI / "uno", G + "[LINO] Yo también lo oí.\n[YAVOY] ¿Tú?\n[LINO] Yo.\n")
    x = lee(VI / "uno/voz/voz.json")["reparto"].get("lino") or {}
    comprueba("si luego se guarda, se queda con la voz que tuvo ahí", r.returncode == 0 and M.decide(k["id"], True)["voces"]["es-MX"]["id"] == x.get("id"), (x, (r.stdout + r.stderr)[-400:]))
    comprueba("en un vídeo de otro estilo no entran", "otro estilo" in falla(M.trae, VI / "tres", ["catalejo"]) and "otro estilo" in falla(M.viste, VI / "tres", "tulipa", "Lluvia"))
    r = subprocess.run([sys.executable, "herramientas/munecos.py", "viste", "videos/uno", "bellotti", "Invierno"], cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=60)
    a = VI / "uno/escena/motor/munecos"
    comprueba("a uno de «Semillas» se le viste para un vídeo: otro modelo suyo, y él también", r.returncode == 0 and all((a / f"{i}.{x}").is_file() for i in ("bellotti", "bellotti_invierno") for x in ("json", "bin")) and lee(a / "bellotti_invierno.json")["id"] == "bellotti_invierno"
              and "quien: 'bellotti'" in r.stdout and "bellotti: { muneco: 'bellotti_invierno' }" in r.stdout, r.stdout + r.stderr)
    comprueba("y su voz va con él", any(p["nombre"] == "Bellotti" for p in V.traidos(VI / "uno")))
    carta = "\n".join(M.para_carta(M.elenco(["tulipa", "catalejo"], "", "es-MX", "3d"), "3d"))
    comprueba("la carta dice a quién se le cambia la ropa, qué tiene y de dónde es su voz", all(t in carta for t in ("A Tulipa sí se le cambia la ropa", "munecos.py viste", "Tiene ropa de: Lluvia, Fiesta, Granja", "Puerto Rico", "Catalejo es de fieltro")), carta[:1800])
    comprueba("y que lo que digan se escriba animado, que es de donde saca la voz la alegría", "como en los dibujos animados" in carta)
finally:
    C.apaga()
    shutil.rmtree(T, ignore_errors=True)
print("\nTODO BIEN" if not fallos else f"\n{len(fallos)} FALLOS: " + "; ".join(fallos))
sys.exit(1 if fallos else 0)
