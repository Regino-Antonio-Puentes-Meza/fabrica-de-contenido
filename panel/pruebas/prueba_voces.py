"""    python panel/pruebas/prueba_voces.py

Con qué voz habla cada personaje (herramientas/voces.py): una mujer con voz de mujer, un hombre con voz de hombre, y de esas la que mejor le va
por su acento, su edad y su papel, sin repetir y siempre la misma. Que una voz que no le va se para antes de gastar; que la de un personaje guardado
vuelve en otro vídeo; que si desaparece se le busca otra; y todo eso en el panel: oírla, cambiarla, y la de cada uno en «Guion y voz». Con un Cartesia
de mentira (cartesia_falso.py): sin red, sin gastar y sin Claude."""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ORIGEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")
from cartesia_falso import CartesiaFalso, id_de  # noqa: E402

fallos = []


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""))
    if not ok:
        fallos.append(que)


def falla(hace, *a) -> str:
    """Lo que dice el ValueError de una llamada que tiene que fallar («» si no falla)."""
    try:
        hace(*a)
    except ValueError as e:
        return str(e)
    return ""


T = Path(tempfile.mkdtemp(prefix="fabrica-voces-"))
R = T / "fabrica"
shutil.copytree(ORIGEN, R, ignore=shutil.ignore_patterns(".git", "videos", "node_modules", "datos", "__pycache__", "sonidos", "biblioteca", "claves.env"))
(T / "home").mkdir()
C = CartesiaFalso()
os.environ.update(NOCTURNO_DATOS=str(T / "sueltos"), HOME=str(T / "home"), USERPROFILE=str(T / "home"), FABRICA_SIN_MAQUINAS="1", PYTHONUTF8="1", **C.entorno(T / "cache"))
sys.path.insert(0, str(R / "herramientas"))
import idiomas as I  # noqa: E402
import principales as P  # noqa: E402
import voces as V  # noqa: E402
C.solo_yo(I)

panel = None
try:
    # ---- 1. lo que dice una ficha
    f = lambda **k: {"name": "", "tagline": "", "description": "", **k}      # noqa: E731
    comprueba("la edad de una voz sale de su ficha, y para qué sirve no cuenta («perfect for kids' stories» no es un niño)",
              [V.edad_voz(f(description=x)) for x in ("Elderly man", "Young woman in her 20s", "Mature, middle-aged", "Little boy", "A 72-year-old farmer",
                                                      "Adult woman, perfect for kids' stories", "Clear and calm")] == ["mayor", "joven", "adulto", "nino", "mayor", "adulto", ""])
    comprueba("el sexo y la edad de un personaje se entienden como se escriban", [V.lee_sexo(x) for x in ("Mujer", "f", "niño", "masculino", "un robot", "")] ==
              ["mujer", "mujer", "hombre", "hombre", "", ""] and [V.lee_edad(x) for x in (8, "unos 70 años", "anciana", "adolescente", "")] == ["nino", "mayor", "mayor", "joven", ""])

    # ---- 2. la automática: en la casa, en inglés y fuera de la casa
    gente = {"madre": {"sexo": "mujer", "edad": "adulto", "papel": "la que cuenta", "caracter": "cariñosa"}, "padre": {"sexo": "hombre", "edad": "adulto"},
             "abuela": {"sexo": "mujer", "edad": "mayor", "caracter": "sabia y paciente"}, "nuevo": {"sexo": "hombre", "edad": "joven", "caracter": "bromista"}}
    genero = {v["id"]: V.GENERO.get(v["gender"], "") for v in C.voces}
    salen = {}
    for idioma, abuela in (("es-MX", "graciela"), ("en", "margaret"), ("fr-FR", "simone")):
        r = V.reparte(idioma, ["narrador", *gente], gente)
        salen[idioma] = {p: x["voz"] for p, x in r["voces"].items()}
        ids = [x["id"] for x in r["voces"].values()]
        comprueba(f"{idioma}: cada uno con voz de su sexo, la abuela con una mayor y ninguna repetida (ni la del narrador)", not r["problemas"] and len(set(ids)) == len(ids)
                  and all(genero[r["voces"][p]["id"]] == q["sexo"] for p, q in gente.items()) and salen[idioma]["abuela"] == abuela, r)
    comprueba("con el mismo catálogo sale siempre la misma, venga en el orden que venga", V.reparte("es-MX", ["narrador", *gente], gente)["voces"]["nuevo"]["voz"] == salen["es-MX"]["nuevo"]
              and [x["nombre"] for x in V.candidatas("es-MX", gente["madre"])] == [x["nombre"] for x in V.candidatas("es-MX", gente["madre"])])
    r = V.reparte("es-MX", ["jefa", "nieto", "tendero"], {"jefa": {"sexo": "mujer", "edad": "adulto", "papel": "la jefa, autoritaria"}, "nieto": {"sexo": "hombre", "edad": "nino"},
                                                         "tendero": {"sexo": "hombre", "edad": "mayor", "caracter": "gruñón"}})
    comprueba("el papel y la edad cuentan: la jefa, el niño y el viejo gruñón llevan las suyas", [r["voces"][p]["voz"] for p in ("jefa", "nieto", "tendero")] == ["jefa-norma", "paquito", "ramon"], r["voces"])
    comprueba("y queda escrito por qué", all(x["por"] == "automatica" and x["motivo"] for x in r["voces"].values()) and "authoritative" in r["voces"]["jefa"]["motivo"], r["voces"]["jefa"])
    x, aviso = V.automatica("es-AR", {"sexo": "mujer", "edad": "adulto"})
    comprueba("si el acento no tiene ninguna de ese género, una del idioma, y lo dice", x and x["genero"] == "mujer" and x["acento"] == 1 and "Argentina" in aviso, (x, aviso))
    x, aviso = V.automatica("sv-SE", {"sexo": "mujer", "edad": "adulto"})
    comprueba("si no hay ninguna de mujer en el idioma, una neutra y lo dice: nunca una de hombre en silencio", x and x["nombre"] == "nova" and "neutra" in aviso, (x, aviso))
    r = V.reparte("fr-FR", list("abcd"), {p: {"sexo": "mujer"} for p in "abcd"})
    comprueba("si hay más mujeres que voces de mujer, se repite una y se dice", len({x["voz"] for x in r["voces"].values()}) == 3 and any("repite" in a for a in r["avisos"]) and not r["problemas"], r)
    r = V.reparte("ka-GE", ["ana"], {"ana": {"sexo": "mujer"}})
    comprueba("y si no hay ninguna, se dice y no se graba", not r["voces"] and "ninguna voz de mujer" in r["problemas"][0], r)

    # ---- 2b. el acento de cada personaje
    comprueba("el acento se dice por su clave o por su país, y solo vale uno del idioma del vídeo", [V.lee_acento(x, "es-MX") for x in ("es-ES", "España", "colombia", "fr-FR", "Marte", "")] ==
              ["es-ES", "es-ES", "es-CO", "", "", ""])
    deotro = {"ana": {"sexo": "mujer", "acento": "es-ES"}, "luz": {"sexo": "mujer", "edad": "joven", "acento": "es-CO"}, "eva": {"sexo": "mujer", "edad": "joven"}}
    r = V.reparte("es-MX", list(deotro), deotro)
    comprueba("quien es de otro sitio lleva una voz de allí, y los demás, la del vídeo", {p: (x["voz"], x.get("acento")) for p, x in r["voces"].items()} ==
              {"ana": ("carmen", "es-ES"), "luz": ("valentina", "es-CO"), "eva": ("ximena", None)} and not r["problemas"], r)
    r = V.reparte("es-MX", ["ana"], deotro, {}, {"ana": id_de("Laura")})
    comprueba("si se dice después de grabar, se le cambia la voz por una de allí", r["voces"]["ana"]["voz"] == "carmen", r)
    r = V.reparte("es-MX", ["ana"], deotro, {}, {"ana": id_de("Carmen")})
    comprueba("y la de allí que ya tenía, se queda", (r["voces"]["ana"]["por"], r["voces"]["ana"].get("acento")) == ("previa", "es-ES"), r)
    r = V.reparte("es-MX", ["ana"], deotro, {"ana": "graciela"}, elegidas={"ana"})
    comprueba("la voz que elige una persona manda sobre el acento", r["voces"]["ana"]["voz"] == "graciela" and "acento" not in r["voces"]["ana"], r)

    # ---- 3. el orden: pedida, la suya, la que tuvo, automática; y lo que no cuadra
    suya = {"nombre": "laura", "id": id_de("Laura"), "genero": "mujer", "ficha": "", "por": "elegida", "de": "es-MX"}
    q = {"ana": {"sexo": "mujer", "edad": "joven", "voz": suya}}
    comprueba("manda la pedida; luego, la de su ficha; luego, la que tuvo en el vídeo; y si no, una automática", [
        V.reparte("es-MX", ["ana"], *a)["voces"]["ana"]["por"] for a in ((q, {"ana": "graciela"}), (q, {}, {"ana": id_de("Ximena")}), ({"ana": {"sexo": "mujer"}}, {}, {"ana": id_de("Ximena")}),
                                                                         ({"ana": {"sexo": "mujer"}},))] == ["pedida", "ficha", "previa", "automatica"])
    r = V.reparte("es-MX", ["ana"], q, {"ana": "beto"})
    comprueba("una voz de otro género es un problema, y ofrece otras de las suyas", "ana es mujer" in r["problemas"][0] and "voz de hombre" in r["problemas"][0] and "ximena" in r["problemas"][0], r["problemas"])
    r = V.reparte("es-MX", ["ana"], q, {"ana": "beto"}, elegidas={"ana"})
    comprueba("si la eligió quien encarga el vídeo, se respeta y se avisa", not r["problemas"] and r["voces"]["ana"]["voz"] == "beto" and any("se respeta" in a for a in r["avisos"]), r)
    r = V.reparte("es-MX", ["ana"], q, {"ana": "alex"})
    comprueba("una neutra vale, con aviso", not r["problemas"] and any("neutra" in a for a in r["avisos"]), r)
    r = V.reparte("es-MX", ["ana"], q, {"ana": "ghost"})
    comprueba("y si su ficha no dice el género, se avisa", not r["problemas"] and any("no dice su género" in a for a in r["avisos"]), r)
    r = V.reparte("es-MX", ["sam"], {})
    comprueba("sin sexo declarado no se adivina por el nombre: se pide y no se graba", "no se sabe si sam es hombre o mujer" in r["problemas"][0], r)
    r = V.reparte("es-MX", ["ana", "luis"], {"ana": {"sexo": "mujer"}, "luis": {"sexo": "hombre"}}, grupo=["beto", "laura"])
    comprueba("dos voces elegidas sin decir de quién: cada una, para quien es de su género", {p: x["voz"] for p, x in r["voces"].items()} == {"ana": "laura", "luis": "beto"}, r["voces"])
    r = V.reparte("es-MX", ["ana"], {"ana": {"sexo": "mujer"}}, {"ana": "lorra"})
    comprueba("una voz que no existe se dice, con las que se le parecen", "lorra" in r["problemas"][0] and "laura" in r["problemas"][0], r["problemas"])

    # ---- 4. voz.py, de verdad (con el Cartesia de mentira)
    def nuevo(nombre: str, *extra: str, idioma: str = "es-MX") -> Path:
        r = subprocess.run([sys.executable, "fabrica.py", "nuevo", nombre, "--idioma", idioma, "--nicho", "pruebas", *extra], cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=120)
        if r.returncode:
            print(r.stdout[-300:], r.stderr[-600:])
        return R / "videos" / nombre

    def voz(v: Path, guion: str | None = None, *extra: str) -> subprocess.CompletedProcess:
        if guion:
            (v / "guion.txt").write_text(guion, encoding="utf-8")
        return subprocess.run([sys.executable, "herramientas/voz.py", str(v), *extra], cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=180)

    lee = lambda f: json.loads(f.read_text(encoding="utf-8"))      # noqa: E731
    G = "[LUCIA] ¿Quién se ha comido el queso?\n[ABUELO] Yo no he sido, te lo juro.\n[LUCIA] Tienes migas en el bigote.\n[ABUELO] Bueno, un poco.\n"
    v = nuevo("dialogo-sin-voces", "--modo-voces", "dialogo")
    comprueba("un diálogo se encarga sin elegir ninguna voz", lee(v / "encargo.json")["voces"] == {"modo": "dialogo", "narrador": "", "reparto": []}, lee(v / "encargo.json")["voces"])
    r = voz(v, G)
    comprueba("sin decir quién es cada uno, voz.py sale con 5, lo pide y no gasta", r.returncode == 5 and "personajes.json" in r.stdout and not C.pedidas("/tts"), (r.stdout + r.stderr)[-400:])
    (v / "personajes.json").write_text(json.dumps({"LUCÍA": {"sexo": "mujer", "edad": "joven", "papel": "la nieta"}, "abuelo": {"sexo": "hombre", "edad": "mayor", "caracter": "gruñón"}}), encoding="utf-8")
    r = voz(v, None, "--solo-reparto")
    comprueba("--solo-reparto dice la voz de cada uno y por qué, sin grabar", r.returncode == 0 and "lucia: «ximena»" in r.stdout and "abuelo: «ramon»" in r.stdout and not C.pedidas("/tts")
              and not (v / "voz").exists(), (r.stdout + r.stderr)[-400:])
    r = voz(v, None, "--voces", "lucia=beto")
    comprueba("una voz del género equivocado se detecta antes de gastar", r.returncode == 5 and "lucia es mujer" in r.stdout and not C.pedidas("/tts"), (r.stdout + r.stderr)[-400:])
    r = voz(v)
    f = lee(v / "voz" / "voz.json") if (v / "voz" / "voz.json").is_file() else {}
    comprueba("con las suyas, graba: cada frase con la voz de quien la dice", r.returncode == 0 and [x["voz"] for x in C.pedidas("/tts")] == ["Ximena", "Ramon", "Ximena", "Ramon"], (r.stdout + r.stderr)[-500:])
    comprueba("voz.json y turnos.json dicen qué voz lleva cada uno y por qué", (f.get("reparto") or {}).get("abuelo", {}).get("por") == "automatica" and "hombre mayor" in f["reparto"]["abuelo"]["motivo"]
              and lee(v / "voz" / "turnos.json")["personajes"]["lucia"]["genero"] == "mujer", f)
    n = len(C.pedidas("/tts"))
    (v / "personajes.json").write_text(json.dumps({"lucia": {"sexo": "mujer", "edad": "mayor"}, "abuelo": "hombre"}), encoding="utf-8")
    r = voz(v)
    comprueba("al volver a lanzar siguen con la que tenían, sin pagar otra vez", r.returncode == 0 and len(C.pedidas("/tts")) == n and lee(v / "voz" / "voz.json")["reparto"]["lucia"]["por"] == "previa", (r.stdout + r.stderr)[-300:])
    r = voz(v, "[LUCIA] Hablo yo sola todo el rato.\n[LUCIA] Y sigo.\n", "--solo-reparto")
    comprueba("un diálogo de uno solo no vale", r.returncode == 4 and "al menos dos personajes" in r.stdout, r.stdout[-300:])

    # ---- 4a. un diálogo se actúa, no se narra; y cada uno con su acento
    n = len(C.pedidas("/tts"))
    largas = " ".join(["En aquel pueblo nadie sabía que el hombre del sombrero mentía."] * 5)
    (v / "personajes.json").write_text(json.dumps({"lucia": {"sexo": "mujer", "acento": "España"}, "abuelo": {"sexo": "hombre", "acento": "Marte"}}), encoding="utf-8")
    r = voz(v, f"[LUCIA] {largas}\n[ABUELO] {largas}\n")
    comprueba("una historia contada por turnos no se graba ni gasta, y dice por qué", r.returncode == 4 and "sin que nadie le conteste" in r.stdout and "narrar por turnos" in r.stdout
              and len(C.pedidas("/tts")) == n, (r.stdout + r.stderr)[-500:])
    r = voz(v, None, "--guion-a-mano", "--solo-reparto")
    comprueba("si la ha escrito una persona, solo se avisa", r.returncode == 0 and "narrar por turnos" in r.stdout, (r.stdout + r.stderr)[-500:])
    comprueba("un acento que no hay se dice, con los que hay", "«Marte»" in r.stdout and "es-CO" in r.stdout, r.stdout[-600:])
    (v / "personajes.json").write_text(json.dumps({"lucia": {"sexo": "mujer", "acento": "España"}, "abuelo": {"sexo": "hombre"}}), encoding="utf-8")
    r = voz(v, "\n".join(["[LUCIA] ¿Me lo vendes o no me lo vendes, que tengo prisa?", "[ABUELO] Ya te he dicho que no."] * 6))
    comprueba("una escena de réplicas cortas sí se graba, y ella con su voz de España", r.returncode == 0 and lee(v / "voz" / "voz.json")["reparto"]["lucia"].get("acento") == "es-ES"
              and "Carmen" in [x["voz"] for x in C.pedidas("/tts")[n:]], (r.stdout + r.stderr)[-500:])
    n = len(C.pedidas("/tts"))
    r = voz(v)
    comprueba("y al volver a lanzar no se paga otra vez", r.returncode == 0 and len(C.pedidas("/tts")) == n, (r.stdout + r.stderr)[-300:])

    # ---- 4b. la cuenta de antes de grabar: un guion que no cabe con esa voz no se paga dos veces
    v = nuevo("largo")
    r, n = voz(v, "Hola a todos, esto es corto.", "--duracion-max", "10"), len(C.pedidas("/tts"))
    ritmos = lee(T / "cache" / "ritmos.json")
    suyo = ritmos.get(lee(v / "voz" / "voz.json")["voz_id"] + " es")
    comprueba("al grabar se apunta lo que corre cada voz", r.returncode == 0 and suyo and suyo[0] == 21 and 1.4 < suyo[1] < 2.2, (ritmos, r.stdout[-300:], r.stderr[-300:]))
    frase = "El tren salió de noche y nadie miró el cielo hasta que empezó a llover."
    r = voz(v, " ".join([frase] * 5), "--duracion-max", "12")
    comprueba("de una voz que casi no se ha oído, avisa y graba (y luego dice que no cabe)", r.returncode == 3 and "cuenta aproximada" in r.stdout and "voz-larga" in r.stdout and len(C.pedidas("/tts")) == n + 1, (r.stdout + r.stderr)[-500:])
    r = voz(v, " ".join([frase] * 6), "--duracion-max", "12")
    comprueba("de una que ya se conoce, no graba: dice cuántas palabras quitar y no gasta", r.returncode == 3 and "ni gastado" in r.stdout and "quita unas" in r.stdout and len(C.pedidas("/tts")) == n + 1, (r.stdout + r.stderr)[-500:])
    quedan = int(re.search(r"que quede en unas (\d+)", r.stdout).group(1))
    r = voz(v, None, "--duracion-max", "12", "--solo-reparto")
    comprueba("--solo-reparto dice cuánto durará, sin gastar", r.returncode == 0 and "el vídeo durará unos" in r.stdout and "por lo que han corrido" in r.stdout and len(C.pedidas("/tts")) == n + 1, r.stdout[-300:])
    r = voz(v, " ".join((" ".join([frase] * 6)).split()[:quedan]) + ".", "--duracion-max", "12")
    comprueba("y con las que dice, cabe a la primera", r.returncode == 0 and len(C.pedidas("/tts")) == n + 2 and lee(v / "voz" / "voz.json")["duracion"] + 0.35 <= 12, (quedan, r.stdout[-400:]))
    r = voz(v, " ".join([frase] * 6), "--duracion-max", "12", "--graba-igual")
    comprueba("con --graba-igual, se graba de todas formas", r.returncode == 3 and "voz-larga" in r.stdout and len(C.pedidas("/tts")) == n + 3, r.stdout[-300:])
    r = voz(v, None, "--duracion-max", "12", "--pps", "3.9")
    comprueba("lo ya grabado se vuelve a apretar sin pasar por la cuenta", r.returncode == 3 and "ni gastado" not in r.stdout and len(C.pedidas("/tts")) == n + 3, r.stdout[-300:])

    # ---- 5. la voz guardada de un principal
    antes = json.dumps({k: P.busca("key")[k] for k in ("cuerpo", "capa", "version", "cambiado", "de")}, sort_keys=True)
    comprueba("a Key no se le da una voz de hombre sin querer", "voz de hombre" in falla(P.elige_voz, "key", "es-MX", "beto") and not P.busca("key").get("voces"))
    P.elige_voz("key", "es-MX", "laura")
    k = P.busca("key")
    comprueba("elegida, queda en su ficha por idioma", k["voces"]["es-MX"]["nombre"] == "laura" and k["voces"]["es-MX"]["por"] == "elegida", k["voces"])
    comprueba("cambiar la voz no toca su maestro: ni la cara, ni la versión, ni la miniatura", json.dumps({c: k[c] for c in ("cuerpo", "capa", "version", "cambiado", "de")}, sort_keys=True) == antes)
    uno, dos = (nuevo(f"con-key-{i}", "--modo-voces", "dialogo", "--principales", "key,regi") for i in (1, 2))
    e1, e2 = ({p["id"]: p for p in lee(x / "encargo.json")["principales"]} for x in (uno, dos))
    comprueba("en dos vídeos sale con la misma cara y la misma voz, y Regi con una de hombre que se queda en su ficha", e1["key"]["voces"]["es-MX"]["nombre"] == e2["key"]["voces"]["es-MX"]["nombre"] == "laura"
              and e1["regi"]["voces"] == e2["regi"]["voces"] == P.busca("regi")["voces"] and e1["regi"]["voces"]["es-MX"]["genero"] == "hombre"
              and e1["regi"]["voces"]["es-MX"]["por"] == "automatica" and P.maestro(P.busca("key")) == "key_v1", (e1["key"].get("voces"), e1["regi"].get("voces")))
    carta = subprocess.run([sys.executable, "-c", "import sys, json; sys.argv = ['fabrica.py']; sys.path.insert(0, '.'); import fabrica; print('\\n'.join(fabrica._carta_voces(json.load(open('videos/con-key-1/encargo.json', encoding='utf-8')), 'videos/con-key-1')))"],
                           cwd=R, capture_output=True, text=True, encoding="utf-8", timeout=60).stdout
    comprueba("la carta del director dice que hablan Key y Regi con su voz, y que declare a los demás", "Key y Regi, cada uno con su voz de siempre" in carta and "personajes.json" in carta, carta[:900])
    r = voz(uno, "[KEY] ¿Has visto la luna?\n[REGI] Está enorme.\n[KEY] Se nos cae encima.\n[REGI] Exagerada.\n", "--solo-reparto")
    comprueba("y al grabar hablan con ella, sin declararlos otra vez", r.returncode == 0 and "key: «laura» · la suya" in r.stdout and "regi: «" in r.stdout, r.stdout + r.stderr[-300:])
    en = nuevo("con-key-en", "--modo-voces", "dialogo", "--principales", "key", idioma="en")
    k = P.busca("key")
    comprueba("en otro idioma se le busca una parecida y se añade, como propuesta, sin tocar la otra", k["voces"]["en"]["genero"] == "mujer" and k["voces"]["en"]["por"] == "automatica" and k["voces"]["es-MX"]["nombre"] == "laura", k["voces"])
    v0, aviso = P.asegura_voz("key", "es-CO")
    comprueba("en otro acento del mismo idioma que su voz no habla, también", v0["nombre"] == "valentina", (v0, aviso))
    P.elige_voz("key", "es-MX", "beto", True)
    comprueba("a propósito, sí se le da una de otro género", P.busca("key")["voces"]["es-MX"]["nombre"] == "beto")
    P.elige_voz("key", "es-MX", "laura")
    n = P.de_indicaciones("mujer mayor, piel morena, pelo blanco")["nuevo"]
    pr = P.propone_voces(n["id"], "es-MX")
    comprueba("a uno nuevo se le proponen las que mejor le van, y no la que ya lleva otro", pr["voz"] is None and pr["propuestas"][0]["nombre"] == "graciela" and "laura" not in [x["nombre"] for x in pr["propuestas"]], pr)
    P.renombra("key", "Kéyla")
    P.edita("key", {"maestro": "pelo más corto"})
    P.deshace("key")
    comprueba("la voz sigue ahí si se le cambia el nombre o el aspecto, y al deshacerlo", P.busca("key")["voces"]["es-MX"]["nombre"] == "laura", P.busca("key").get("voces"))

    # ---- 6. una voz que desaparece de Cartesia
    C.quita("Laura")
    viejo = time.time() - 2 * 86400
    os.utime(I.CATALOGO, (viejo, viejo))
    v0, aviso = P.asegura_voz("key", "es-MX")
    comprueba("si su voz ya no está en Cartesia, se le busca una equivalente y se avisa", v0 and v0["nombre"] != "laura" and v0["genero"] == "mujer" and "ya no está en Cartesia" in aviso, (v0, aviso))
    r = voz(dos, "[KEY] ¿Has visto la luna?\n[REGI] Está enorme.\n[KEY] Se nos cae encima.\n[REGI] Exagerada.\n", "--solo-reparto")
    comprueba("también en un vídeo encargado antes de que desapareciera", r.returncode == 0 and "ya no está en Cartesia" in r.stdout and "key: «" in r.stdout and "key: «laura»" not in r.stdout, r.stdout + r.stderr[-300:])

    # ---- 7. oír una voz: la muestra, que no gasta
    n = len(C.pedidas("/tts"))
    a = V.muestra(id_de("Ximena"))
    m = len(C.pedidas("/muestras"))
    comprueba("la muestra se baja una vez y se guarda, sin gastar caracteres", a.suffix == ".wav" and a.read_bytes()[:4] == b"RIFF" and V.muestra(id_de("Ximena")) == a and len(C.pedidas("/muestras")) == m == 1
              and len(C.pedidas("/tts")) == n)
    comprueba("una voz sin muestra, o un id que no lo es, no rompen nada", V.muestra(id_de("Voz Atenta")) is None and "catálogo" in falla(V.muestra, "../../claves"))

    # ---- 8. en el panel
    DATOS = T / "datos"
    DATOS.mkdir()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    panel = subprocess.Popen([sys.executable, str(R / "panel" / "servidor.py"), "--puerto", str(puerto), "--datos", str(DATOS)], env={**os.environ, "NOCTURNO_DATOS": str(DATOS), "FABRICA_BLENDER": str(T / "no-hay")},
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    galleta = ""

    def pide(ruta: str, cuerpo: dict | None = None) -> tuple[int, object]:
        global galleta
        cab = {"X-Nocturno": "1", "Content-Type": "application/json", **({"Cookie": galleta} if galleta else {})}
        q = urllib.request.Request(f"http://127.0.0.1:{puerto}{ruta}", data=json.dumps(cuerpo).encode() if cuerpo is not None else None, headers=cab)
        try:
            with urllib.request.urlopen(q, timeout=120) as x:
                galleta = (x.headers.get("Set-Cookie") or "").split(";")[0] or galleta
                b = x.read()
                return x.status, json.loads(b.decode() or "{}") if "json" in x.headers.get("Content-Type", "") else b
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or "{}")

    for _ in range(150):
        try:
            pide("/api/sesion")
            break
        except Exception:
            time.sleep(0.2)
    comprueba("las voces no se enseñan ni se oyen sin entrar", pide("/api/voces/propone?id=key&idioma=es-MX")[0] == 401 and pide("/api/voces/muestra?idioma=es-MX&voz=ximena")[0] == 401)
    pide("/api/alta", {"clave": "clave-de-prueba-local"})
    c, d = pide("/api/voces/propone?id=key&idioma=es-MX")
    comprueba("la ficha propone voces de mujer para Key, con su porqué", c == 200 and d["voz"] is None and len(d["propuestas"]) == 4 and all(x["genero"] == "mujer" and x["motivo"] for x in d["propuestas"]), d)
    c, b = pide("/api/voces/muestra?idioma=es-MX&voz=ximena")
    comprueba("se oye una muestra desde el panel", c == 200 and b[:4] == b"RIFF", c)
    comprueba("una que no existe, o con una ruta dentro, no", [pide(f"/api/voces/muestra?idioma=es-MX&voz={x}")[0] for x in ("nadie", "..%2F..%2Fajustes", "voz-atenta")] == [404, 404, 404]
              and pide("/api/voces/propone?id=key&idioma=xx")[0] == 400)
    c, d = pide("/api/principales", {"accion": "voz", "id": "key", "idioma": "es-MX", "voz": "beto"})
    comprueba("una voz de otro género no entra sin querer", c == 400 and "voz de hombre" in d["error"], d)
    c, d = pide("/api/principales", {"accion": "voz", "id": "key", "idioma": "es-MX", "voz": "ximena"})
    k = next(x for x in d.get("principales") or [{}] if x.get("id") == "key")
    comprueba("se le cambia la voz desde su ficha, y el retrato sigue al día", c == 200 and k["voces"]["es-MX"]["nombre"] == "ximena" and k["foto_al_dia"] and "ximena" in d["dice"], d)
    c, d = pide("/api/principales", {"accion": "crea", "texto": "hombre mayor, barba blanca, camisa azul"})
    c, d = pide("/api/principales", {"accion": "guarda", "id": d["nuevos"][0]["id"], "nombre": "Ernesto", "idioma": "es-MX", "voz": "ramon"})
    comprueba("al guardar a uno nuevo se guarda también su voz", c == 200 and d["principales"][-1]["voces"]["es-MX"]["nombre"] == "ramon", d)
    c, d = pide("/api/principales", {"accion": "crea", "texto": "mujer joven, pelo corto rojo", "principal": True, "nombre": "Rita", "idioma": "fr-FR"})
    comprueba("y si no se elige, la que mejor le va, como propuesta", c == 200 and d["principales"][-1]["voces"]["fr-FR"] == {**d["principales"][-1]["voces"]["fr-FR"], "nombre": "camille", "por": "automatica"}, d)
    c, d = pide("/api/inicio")
    comprueba("el Estudio sabe qué voz llevará cada uno", {x["nombre"]: x["voces"].get("es-MX", {}).get("nombre") for x in d["personajes"]["principales"]} == {"Key": "ximena", "Regi": None, "Ernesto": "ramon", "Rita": None}, d["personajes"])
    c, d = pide("/api/perfiles")
    pr = d["perfiles"][0]
    pr["canal"].update(idioma="es-MX", modo_voces="dialogo", voz="", personajes=["Marcos"])
    c, d = pide("/api/perfiles/principal", {"perfil": pr})
    comprueba("un perfil puede ser de diálogo sin elegir voces, y con nombres", c == 200 and d["perfil"]["canal"]["modo_voces"] == "dialogo" and d["perfil"]["canal"]["personajes"] == ["Marcos"], d)
    c, d = pide("/api/videos", {"ideas": [{"modo": "nada", "texto": "Key y un gato", "principales": ["key"]}]})
    e = lee(R / "videos" / d["nombres"][0] / "encargo.json") if c == 200 else {}
    comprueba("y el vídeo sale así: Marcos sin voz todavía y Key con la suya", c == 200 and e["voces"]["reparto"] == [{"personaje": "Marcos", "voz": ""}] and e["principales"][0]["voces"]["es-MX"]["nombre"] == "ximena", d if c != 200 else e)

    # la voz de cada uno en «Guion y voz»
    c, d = pide("/api/videos", {"ideas": [{"modo": "nada", "texto": "Dos en un bar", "modo_voces": "dialogo", "voz": "ramon,beto", "personajes": ["Pepe", "Luis"], "idioma": "es-MX", "principales": []}]})
    n, v = d["nombres"][0], R / "videos" / d["nombres"][0]
    largo = "[PEPE] " + "Te digo que la máquina tragaperras estaba viva y me miraba. " * 2 + "\n[LUIS] " + "Anda ya, lo que estaba era enchufada, como todas las máquinas. " * 2 + "\n[PEPE] Me guiñó un ojo.\n[LUIS] Era el piloto.\n"
    (v / "personajes.json").write_text(json.dumps({"pepe": {"sexo": "hombre", "edad": "mayor"}, "luis": {"sexo": "hombre"}, "marta": {"sexo": "mujer"}}), encoding="utf-8")

    def graba(texto: str, **mas) -> dict:
        c, d = pide(f"/api/videos/{n}/guion", {"texto": texto, **mas})
        for _ in range(200):
            t = lee(DATOS / "trabajos.json").get(n, {}) if (DATOS / "trabajos.json").is_file() else {}
            if c != 200 or t.get("estado") != "voz":
                break
            time.sleep(0.1)
        return {"codigo": c, "error": d.get("error"), **t}

    t = graba(largo)
    comprueba("«Guion y voz» graba el diálogo con las voces del encargo", t.get("voz_tono") == "done" and {p: x["voz"] for p, x in lee(v / "voz" / "voz.json")["reparto"].items()} == {"pepe": "ramon", "luis": "beto"}, t)
    t = graba(largo, voces={"luis": "mateo"})
    comprueba("se cambia la voz de uno, y la del otro no", t.get("voz_tono") == "done" and {p: x["voz"] for p, x in lee(v / "voz" / "voz.json")["reparto"].items()} == {"pepe": "ramon", "luis": "mateo"}
              and lee(v / "encargo.json")["voces"]["reparto"] == [{"personaje": "Pepe", "voz": "ramon"}, {"personaje": "Luis", "voz": "mateo"}], t)
    t = graba(largo, voces={"luis": "ximena"})
    comprueba("una de otro género elegida ahí se respeta, y queda el aviso", t.get("voz_tono") == "done" and any("se respeta" in a for a in lee(v / "voz" / "voz.json")["avisos"]), t)
    t = graba(largo.replace("[LUIS]", "[MARTA]"))
    comprueba("si se quita a un personaje del guion a mano, deja de esperarse, y al nuevo se le busca la suya", t.get("voz_tono") == "done" and [x["personaje"] for x in lee(v / "encargo.json")["voces"]["reparto"]] == ["Pepe"]
              and lee(v / "voz" / "voz.json")["reparto"]["marta"]["genero"] == "mujer", t)
    antes, g = len(C.pedidas("/tts")), largo.replace("[LUIS]", "[ZOE]")
    t = graba(g)
    comprueba("de uno que nadie ha declarado, dice qué falta y no gasta", t.get("voz_tono") == "warn" and "zoe" in t["voz_msg"] and "ni gastado" in t["voz_msg"] and len(C.pedidas("/tts")) == antes, t)
    t = graba(g, voces={"zoe": "ximena"})
    comprueba("y con elegirle una voz basta", t.get("voz_tono") == "done" and lee(v / "voz" / "voz.json")["reparto"]["zoe"]["voz"] == "ximena", t)
    comprueba("una voz o un personaje raros no pasan", graba(g, voces={"zoe": "x;rm -rf"})["codigo"] == 400 and graba(g, voces={"--voz": "ximena"})["codigo"] == 400)
finally:
    if panel:
        panel.terminate()
        panel.wait(10)
    C.apaga()
    shutil.rmtree(T, ignore_errors=True)
print("\nTODO BIEN" if not fallos else f"\n{len(fallos)} FALLOS")
sys.exit(1 if fallos else 0)
