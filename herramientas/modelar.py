"""Modela los objetos que piden las escenas de «3D realista» y no existen (`memoria.py pendientes`). Lo hace Claude y lo aprueba una persona.

    python herramientas/modelar.py haz <objeto> ["cómo lo quieres"]     lo modela y lo deja esperando el visto bueno
    python herramientas/modelar.py corrige <objeto> "más alto, con dos asas"
    python herramientas/modelar.py aprueba <objeto>      entra en la librería, y desde entonces las escenas lo encuentran
    python herramientas/modelar.py descarta <objeto>     fuera lo que se había hecho
    python herramientas/modelar.py quita <objeto>        uno aprobado: sale de la librería
    python herramientas/modelar.py lista

Cómo va: Claude escribe una función como las de `motor/taller/estudio/objetos.py`, con las piezas de `formas.py`; aquí se mira antes de correrla (solo puede usar lo
que ya usan las de la casa); Blender la monta, la mide y le hace cuatro fotos (`modela.py`); y Claude mira las fotos y las medidas y corrige, hasta RONDAS
veces. **Gasta cupo de Claude**, así que nada lo lanza solo: lo pide una persona, aquí o con el botón «Modelar» de Aprendizaje. Con `--modelo` se elige cuál.

Cada uno vive en `<memoria del 3D realista>/objetos/<objeto>/`: `pieza.py`, `<objeto>.blend`, `medidas.json`, las fotos y `estado.json`. Aprobar es copiar el
.blend a la librería; si un día la librería se borra, `libreria.py` lo rehace con su código.
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import consulta  # noqa: E402
import despierto  # noqa: E402
import memoria  # noqa: E402
import taller  # noqa: E402

if str(taller.ESTUDIO) not in sys.path:
    sys.path.append(str(taller.ESTUDIO))
import libreria as LB  # noqa: E402   (la del taller: buscar en ella no pide Blender)

MODELO = "claude-opus-5-5"
RONDAS = 3                 # cuántas veces lo monta Blender, como mucho
CONSULTAS = 6              # y cuántas se le pregunta a Claude, contando los códigos que no valían
SEGUNDOS = 420             # lo que se espera a cada respuesta
LIMITE = 600               # y a Blender: un código que no acaba nunca se corta
FOTOS = {"frente": "Por delante", "lado": "De lado", "detras": "Por detrás", "tamano": "Tamaño"}
CATEGORIAS = ("construccion", "herramienta", "industria", "vehiculos", "naturaleza", "urbano", "interior", "cocina", "comida", "ocio")
EJEMPLOS = ("semaforo", "banca", "pala", "bidon")      # las que mejor enseñan el oficio: detalle, medidas y poco código


# ------------------------------------------------------------------------------------------------ en qué está cada uno

def sitio(objeto: str) -> Path:
    n = memoria.raiz_de(objeto)
    if not n:
        raise ValueError("di qué objeto")
    return memoria.carpeta() / "objetos" / n


def trabajando(objeto: str) -> bool:
    c = sitio(objeto) / "cerrojo"
    return c.exists() and not memoria._abandonado(c, 7200)


def estado(objeto: str) -> dict:
    d = memoria._lee(sitio(objeto) / "estado.json", {})
    if trabajando(objeto):
        return d if d.get("estado") == "trabajando" else {**d, "objeto": memoria.raiz_de(objeto), "estado": "trabajando", "dice": "Empezando"}
    if d.get("estado") == "trabajando":
        d = {**d, "estado": "espera" if d.get("version") else "fallo", "dice": "Se cortó a medias" + ("; esto es lo último que salió" if d.get("version") else ": vuelve a pedirlo")}
    return d


def lista() -> list[dict]:
    fs = sorted((memoria.carpeta() / "objetos").glob("*/estado.json"), key=lambda f: -f.stat().st_mtime)
    return [x for x in (estado(f.parent.name) for f in fs) if x.get("objeto")]


def foto(objeto: str, cual: str) -> Path | None:
    f = sitio(objeto) / f"{cual}.jpg"
    return f if cual in FOTOS and f.is_file() else None


# ------------------------------------------------------------------------------------------------ lo que puede usar un código

def _fuente(f: str) -> str:
    return (taller.ESTUDIO / f).read_text(encoding="utf-8")


def _casa() -> tuple[dict, set, set, str]:
    """Lo que hay en objetos.py, leído y no importado (pide Blender): ({objeto: {categoria, palabras, codigo}}, los nombres del módulo, los atributos que
    usa, las líneas de sus materiales)."""
    texto = _fuente("objetos.py")
    arbol, lineas = ast.parse(texto), texto.splitlines()
    hay, nombres, materiales = {}, {"np", "malla"}, []
    for x in arbol.body:
        if isinstance(x, ast.FunctionDef):
            nombres.add(x.name)
            de = next((d for d in x.decorator_list if isinstance(d, ast.Call)), None)
            if de:
                n, cat, *otras = [ast.literal_eval(a) for a in de.args]
                hay[n] = {"categoria": cat, "palabras": otras, "codigo": "\n".join(lineas[de.lineno - 1:x.end_lineno])}
        elif isinstance(x, ast.ImportFrom):
            nombres |= {a.asname or a.name for a in x.names}
        elif isinstance(x, ast.Assign):
            nombres |= {t.id for t in x.targets if isinstance(t, ast.Name)} - {"CATALOGO"}
            if isinstance(x.value, ast.Lambda):
                materiales += [lineas[x.lineno - 1]] if lineas[x.lineno - 1] not in materiales else []
    return hay, nombres - {"annotations"}, {a.attr for a in ast.walk(arbol) if isinstance(a, ast.Attribute)}, "\n".join(materiales)


PYTHON = set("range len min max abs sum round int float str bool list tuple dict set zip enumerate sorted reversed map filter any all divmod True False None".split())
ATRIBUTOS = set("""pi sin cos tan arctan arctan2 arccos arcsin sqrt hypot radians degrees deg2rad rad2deg array asarray linspace arange interp concatenate stack vstack hstack column_stack ones
    zeros full clip minimum maximum where abs sign floor ceil round sum mean min max cumsum diff cross dot outer linalg norm roll tile repeat meshgrid exp log power random default_rng uniform normal
    integers choice permutation shuffle triangular append extend insert items keys values index reverse sort copy tolist reshape ravel astype T shape size location rotation_euler scale modifiers new
    thickness offset width segments levels render_levels angle_limit limit_method count name data co""".split())
PROHIBIDO = (ast.Import, ast.ImportFrom, ast.While, ast.Try, ast.With, ast.ClassDef, ast.AsyncFunctionDef, ast.AsyncFor, ast.AsyncWith, ast.Global, ast.Nonlocal, ast.Yield, ast.YieldFrom,
             ast.Await, ast.Delete, ast.Raise)


def revisa(codigo: str, objeto: str, palabras_de_otros=lambda p: False) -> tuple[str, list[str]]:
    """El código como tiene que quedar (con el decorador en su sitio y su nombre) y lo que no vale de él. No se corre: se lee."""
    codigo = re.sub(r"(?m)^\s*from (?:comun|formas) import [\w, ]+$\n?|^import numpy as np$\n?", "", codigo).strip() + "\n"
    if len(codigo) > 24_000:
        return codigo, ["es demasiado largo: que quepa en 24.000 letras"]
    try:
        arbol = ast.parse(codigo)
    except (SyntaxError, ValueError) as e:
        return codigo, [f"no se entiende como Python: {getattr(e, 'msg', e)} (línea {getattr(e, 'lineno', '?')})"]
    _, casa, usan, _ = _casa()
    mal: list[str] = []
    for x in arbol.body:
        if not isinstance(x, (ast.FunctionDef, ast.Assign)) and not (isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant)):
            mal.append(f"línea {x.lineno}: fuera de la función solo puede haber otras funciones o constantes")
    suyos = {a.id for a in ast.walk(arbol) if isinstance(a, ast.Name) and not isinstance(a.ctx, ast.Load)} | {a.arg for a in ast.walk(arbol) if isinstance(a, ast.arg)} \
        | {f.name for f in ast.walk(arbol) if isinstance(f, ast.FunctionDef)}
    for x in ast.walk(arbol):
        if isinstance(x, PROHIBIDO):
            mal.append(f"línea {x.lineno}: aquí no se puede usar «{type(x).__name__.lower()}»")
        elif isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load) and x.id not in suyos | casa | PYTHON:
            mal.append(f"línea {x.lineno}: no existe «{x.id}»")
        elif isinstance(x, ast.Attribute) and (x.attr.startswith("_") or x.attr not in usan | ATRIBUTOS):
            mal.append(f"línea {x.lineno}: no se puede usar «.{x.attr}»")
        elif isinstance(x, ast.Name) and x.id.startswith("__"):
            mal.append(f"línea {x.lineno}: no se puede usar «{x.id}»")
    con = [(f, d) for f in arbol.body if isinstance(f, ast.FunctionDef) for d in f.decorator_list if isinstance(d, ast.Call) and getattr(d.func, "id", "") == "objeto_de"]
    if len(con) != 1:
        return codigo, [*dict.fromkeys(mal), "tiene que haber una función, y solo una, con su decorador @objeto_de(…)"]
    f, d = con[0]
    try:
        _, cat, *otras = [ast.literal_eval(a) for a in d.args]
        agarre = next((ast.literal_eval(k.value) for k in d.keywords if k.arg == "agarre"), None)
        assert isinstance(cat, str) and all(isinstance(p, str) for p in otras)
    except (ValueError, AssertionError):
        return codigo, [*dict.fromkeys(mal), "el decorador lleva textos sueltos: @objeto_de(\"objeto\", \"categoría\", \"sinónimo\", …)"]
    if len(f.args.args) != 1:
        mal.append("la función recibe una sola cosa: la colección")
    otras = [p for p in dict.fromkeys(" ".join(memoria.slug(p).split("_")) for p in otras) if p and memoria.slug(p) != objeto and not palabras_de_otros(p)][:8]
    lineas = codigo.splitlines()
    lineas[d.lineno - 1:d.end_lineno] = [f"@objeto_de({', '.join(json.dumps(p, ensure_ascii=False) for p in (objeto, memoria.slug(cat) or 'interior', *otras))}{f', agarre={agarre!r}' if agarre else ''})"]
    return "\n".join(lineas) + "\n", list(dict.fromkeys(mal))[:12]


# ------------------------------------------------------------------------------------------------ lo que se le pide

SISTEMA = ("Modelas objetos para la librería 3D de un estudio de animación, en Blender y con código: con piezas sencillas, medidas de verdad y buenos materiales haces que algo se reconozca de un "
           "vistazo en un vídeo vertical y aguante un primer plano. Contestas con el código, sin explicaciones de más.")


def _piezas() -> str:
    """Las piezas de formas.py con lo que dice cada una: sale del código, así que siempre es verdad."""
    r = []
    for f in ast.parse(_fuente("formas.py")).body:
        if isinstance(f, ast.FunctionDef) and not f.name.startswith("_"):
            r.append(f"{f.name}({ast.unparse(f.args)})" + (f"\n    {' '.join((ast.get_docstring(f) or '').split())}" if ast.get_docstring(f) else ""))
    return "\n".join(r)


def _oficio(objeto: str, ejemplos: bool = True) -> str:
    hay, _, _, materiales = _casa()
    x = next((x for x in memoria._cuentas() if x["objeto"] == objeto), None) or {}
    como = [n for n, d in hay.items() if d["categoria"] == x.get("categoria") and len(d["codigo"]) < 2600][:1]
    muestra = "\n\n\n".join(hay[n]["codigo"] for n in dict.fromkeys([*EJEMPLOS, *como]) if n in hay)
    return f"""# Las piezas (`col` es siempre la colección que recibe la función)
{_piezas()}
malla(nombre, puntos, caras, col, mats=[material])
    Lo que no sale con las demás, punto a punto. Una chapa, con grueso: `malla(…).modifiers.new("Chapa", "SOLIDIFY").thickness = 0.003`

`material(…)` con el mismo nombre devuelve el mismo: dale a cada uno un nombre que diga lo que es. Ya hay estos, que se llaman sin nada:
{materiales}

# Reglas
- Una función con su decorador, `@objeto_de("{objeto}", "categoría", "sinónimo", …)`. Categorías: {", ".join(CATEGORIAS)}. Los sinónimos, como lo pediría otra persona: en singular, sin tildes y que no valgan para otra cosa.
- En metros y con las medidas que tiene de verdad. El suelo en z = 0, el centro en el origen y el frente hacia -y: lo que se ve primero.
- Nada flota: cada pieza se cruza un poco con la que la sujeta. Dos caras en el mismo plano parpadean: separa una un milímetro.
- Nada es un bloque perfecto: cantos matados, grosor en las chapas, juntas, tornillos, desgaste donde se toca. De 8 a 80 piezas, y las que se ven de cerca, con más lados.
- Los colores, los de verdad y algo apagados; el metal con `metal` y `rugosidad`; la madera, la piedra y el plástico, con su `relieve`.
- Solo `np`, lo de Python de siempre (`range`, `for`, listas) y las piezas y materiales de arriba. Sin `import`, sin `bpy`, sin `while`, sin leer ni escribir nada.
- Sin marcas, logotipos ni letras.
- `agarre={{"largo": …, "arriba": [x, y, z], "abajo": [x, y, z]}}` solo en una herramienta de mango largo: dónde van las dos manos.
""" + (f"\n# Así se escriben los de la casa\n```python\n{muestra}\n```\n" if ejemplos else "")


def _que(objeto: str, pide: str) -> str:
    x = next((x for x in memoria._cuentas() if x["objeto"] == objeto), None) or {}
    t = " × ".join(f"{v:g}" for v in x["tamano"]) if x.get("tamano") else ""
    return "\n".join([f"Modela «{objeto.replace('_', ' ')}» para la librería.",
                      *([f"Lo piden {x['veces']} escenas: {', '.join(e.replace('_', ' ') for e in x['escenas'][:6])}. Tiene que valer para todas."] if x.get("escenas") else []),
                      *([f"Categoría: {x['categoria']}."] if x.get("categoria") else []),
                      *([f"En una le dejaron un hueco de {t} m (ancho, fondo, alto). Es orientativo: manda la medida que tiene de verdad."] if t else []),
                      *([f"Quien lo encarga dice: «{pide}»."] if pide else [])])


def _mirada(objeto: str, pide: str, codigo: str, m: dict, mal: list[str], cambio: str = "") -> str:
    con = "una lata de refresco (11,5 cm)" if m.get("junto_a") == "lata" else "un maniquí de 1,70 m"
    return f"""{_que(objeto, pide)}

Esto es lo que has hecho, en las cuatro fotos: por delante, de lado, por detrás y al lado de {con}. Mide {_metros(m["tamano"])} y son {m["piezas"]} piezas.
{"Lo que se ha medido mal: " + "; ".join(mal) + "." if mal else "Las medidas están bien: apoya en el suelo, está centrado y nada flota."}

Su código:
```python
{codigo.strip()}
```

{f"Quien lo encarga ha visto las fotos y pide este cambio: «{cambio}». Hazlo, y contesta con el código entero en un bloque ```python." if cambio else '''Míralo como quien lo va a ver en un vídeo: ¿se reconoce de un vistazo? ¿Las proporciones y el tamaño son los de verdad? ¿Falta algo que siempre lleva? ¿Los materiales parecen lo que son? ¿Hay algo atravesado, torcido o que flota?
Si está bien, contesta solo BIEN y, en una frase, qué se ve. Si no, el código entero corregido en un bloque ```python y, encima, en una frase, qué has cambiado.'''}

{_oficio(objeto, ejemplos=False)}"""


def _metros(t) -> str:
    return " × ".join(f"{v:.2f}".replace(".", ",") for v in t) + " m"


def _codigo_de(texto: str) -> str:
    b = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", texto, re.S)
    return max(b, key=len) if b else texto[texto.index("@objeto_de"):] if "@objeto_de" in texto else ""


def _nota_de(texto: str) -> str:
    t = re.sub(r"```.*?(```|$)", " ", texto, flags=re.S)
    t = re.sub(r"[*_`<>#]", "", re.sub(r"^\W*BIEN\b[\s.:,;—-]*", "", t.strip()))
    t = " ".join(t.split())[:260]
    return t[:1].upper() + t[1:]


def mal_medido(m: dict) -> list[str]:
    """Lo que no está en su sitio, con palabras: se le dice a Claude y, si se queda así, a quien lo tiene que aprobar."""
    r, (x, y, z) = [], m["tamano"]
    if abs(m["suelo"]) > max(0.006, 0.01 * z):
        r.append(f"{'flota' if m['suelo'] > 0 else 'se hunde'} {abs(m['suelo']) * 100:.1f} cm".replace(".", ",") + (" sobre el suelo" if m["suelo"] > 0 else " en el suelo"))
    if max(abs(m["centro"][0]) / max(x, 0.05), abs(m["centro"][1]) / max(y, 0.05)) > 0.12:
        r.append(f"no está centrado: su centro queda en x = {m['centro'][0]:g}, y = {m['centro'][1]:g}")
    r += [f"«{n}» no toca nada: queda a {d * 100:.1f} cm de la pieza más cercana".replace(".", ",") for n, d in m["sueltas"][:5]]
    if m["sin_material"]:
        r.append(f"sin material: {', '.join(m['sin_material'][:5])}")
    if m["vertices"] > 400_000:
        r.append(f"pesa demasiado: {m['vertices']} vértices, y con 100.000 sobra")
    if max(x, y, z) > 40 or max(x, y, z) < 0.01:
        r.append("el tamaño no es de este mundo: va en metros")
    return r


# ------------------------------------------------------------------------------------------------ el trabajo

class _Trabajo:
    def __init__(self, objeto: str, pide: str, modelo: str):
        self.n, self.modelo, self.d = objeto, modelo, sitio(objeto)
        ya = memoria._lee(self.d / "estado.json", {})
        self.e = {"objeto": objeto, "pide": pide, "version": 0, "consultas": 0, "coste_api_usd": 0.0, "segundos": 0.0, "nota": "", "avisos": [],
                  **{k: ya[k] for k in ("pide", "version", "consultas", "coste_api_usd", "segundos", "nota", "avisos", "ficha", "tamano", "piezas", "junto_a") if k in ya and (ya[k] or not pide)}}
        self.e.update(pide=pide or self.e["pide"], estado="trabajando", modelo=modelo, desde=round(time.time()), ronda=0)
        self.t0, self.antes = time.time(), self.e["segundos"]
        try:                                       # los nombres que ya son de otro no se le pueden quitar
            self.hay = LB.indice(taller.libreria())
        except (OSError, ValueError):
            self.hay = {}
        self.casa = {n: {"palabras": d["palabras"]} for n, d in _casa()[0].items()}

    def dice(self, que: str, **mas) -> None:
        self.e.update(dice=que, cuando=round(time.time()), segundos=round(self.antes + time.time() - self.t0, 1), **mas)
        memoria._escribe(self.d / "estado.json", self.e)
        print(que, flush=True)

    def de_otro(self, palabra: str) -> bool:
        return any(LB.busca(palabra, donde) not in (None, self.n) for donde in (self.hay, self.casa))

    def pregunta(self, trozos: list) -> str:
        texto, fin = consulta.pregunta(trozos, SISTEMA, self.modelo, segundos=SEGUNDOS, para="modelarlo")
        self.e["consultas"] += 1
        self.e["coste_api_usd"] = round(self.e["coste_api_usd"] + float(fin.get("total_cost_usd") or 0), 4)
        return texto

    def monta(self, codigo: str) -> tuple[dict | None, str]:
        """Blender lo monta y le hace las fotos, aparte: lo que ya había solo se cambia si sale entero. Devuelve (medidas, por qué no)."""
        p = self.d / "prueba"
        shutil.rmtree(p, ignore_errors=True)
        p.mkdir(parents=True)
        (p / "pieza.py").write_text(codigo, encoding="utf-8", newline="\n")
        rc = taller.corre("modela.py", p / "pieza.py", p, registro=p / "blender.log", limite=LIMITE)
        dijo = (p / "blender.log").read_text(encoding="utf-8", errors="replace") if (p / "blender.log").exists() else ""
        m = memoria._lee(p / "medidas.json", None)
        if rc or not m or not all((p / f"{f}.jpg").is_file() for f in FOTOS):
            i = dijo.rfind("Traceback")
            por = "tarda demasiado: algo se repite sin fin o tiene millones de puntos" if rc < 0 else dijo[i:].strip() if i >= 0 else (dijo.strip().splitlines() or ["Blender no terminó"])[-1]
            return None, "\n".join(re.sub(r'File ".*[/\\]([^/\\"]+)"', r'File "\1"', x) for x in por.splitlines()[-12:])[:1500]
        for f in [*(f"{x}.jpg" for x in FOTOS), "medidas.json", "pieza.py", f"{self.n}.blend", "blender.log"]:
            os.replace(p / f, self.d / f)
        shutil.rmtree(p, ignore_errors=True)
        return m, ""

    def va(self, cambio: str = "") -> None:
        """Escribir, mirar cómo queda y corregir; o, con `cambio`, partir de lo que hay y de lo que ha pedido quien lo mira."""
        self.dice("Claude está pensando el cambio" if cambio else "Claude lo está escribiendo")
        if cambio:
            m = memoria._lee(self.d / "medidas.json", None)
            trozos = [*self.fotos(), _mirada(self.n, self.e["pide"], (self.d / "pieza.py").read_text(encoding="utf-8"), m, mal_medido(m), cambio)]
        else:
            trozos = [_que(self.n, self.e["pide"]) + "\n\n" + _oficio(self.n) + "\nContesta solo con el código, en un bloque ```python."]
        rondas, tope, por = 0, self.e["consultas"] + CONSULTAS, "Claude no ha dado con un código que valga"
        while self.e["consultas"] < tope:
            texto = self.pregunta(trozos)
            codigo = _codigo_de(texto)
            if not codigo:
                if rondas:                         # lo ha mirado y le parece bien
                    self.e["nota"] = _nota_de(texto) or self.e["nota"]
                    break
                trozos = [*trozos[:-1], str(trozos[-1]) + "\n\nNo has contestado con ningún código: hace falta el bloque ```python."]
                continue
            codigo, mal = revisa(codigo, self.n, self.de_otro)
            if mal:
                por = "el código usaba cosas que no puede: " + mal[0]
                trozos = [*(self.fotos() if self.e["version"] and rondas else []), f"{_que(self.n, self.e['pide'])}\n\nEste código no vale:\n- " + "\n- ".join(mal)
                          + f"\n\n```python\n{codigo.strip()}\n```\n\nCorrígelo y contesta con el código entero en un bloque ```python.\n\n{_oficio(self.n, ejemplos=False)}"]
                continue
            self.dice(f"Blender lo está montando{f' otra vez ({rondas + 1} de {RONDAS})' if rondas else ''}", ronda=rondas + 1)
            m, falla = self.monta(codigo)
            if not m:
                por = "Blender no pudo montarlo: " + falla.splitlines()[-1]
                trozos = [f"{_que(self.n, self.e['pide'])}\n\nAl montar este código en Blender ha fallado:\n{falla}\n\n```python\n{codigo.strip()}\n```\n\nCorrígelo y contesta con el código entero en un bloque "
                          f"```python.\n\n{_oficio(self.n, ejemplos=False)}"]
                continue
            rondas += 1
            mal = mal_medido(m)
            self.e.update(version=self.e["version"] + 1, nota=_nota_de(texto) or self.e["nota"], avisos=mal, ficha=m["ficha"], tamano=m["tamano"], piezas=m["piezas"], junto_a=m["junto_a"])
            if rondas >= RONDAS or cambio and not mal:      # lo que ha pedido una persona lo juzga ella, no otra vuelta
                break
            self.dice("Claude mira cómo ha quedado")
            trozos = [*self.fotos(), _mirada(self.n, self.e["pide"], codigo, m, mal)]
        if not rondas:
            raise RuntimeError(por[:300])
        self.dice("Espera tu visto bueno", estado="espera")

    def fotos(self) -> list[tuple]:
        return [(FOTOS[f], "image/jpeg", (self.d / f"{f}.jpg").read_bytes()) for f in FOTOS]


def _trabaja(objeto: str, pide: str, modelo: str, cambio: str = "") -> dict:
    n = memoria.raiz_de(objeto)
    if por := taller.falta():
        raise ValueError(por)
    d = sitio(n)
    if trabajando(n):
        raise ValueError(f"«{n}» ya se está modelando")
    d.mkdir(parents=True, exist_ok=True)
    with memoria.candado(d / "cerrojo", espera=5, viejo=7200):
        t = _Trabajo(n, pide, modelo)
        t.dice("Empezando")
        try:
            with despierto.mientras(f"modelando {n}"):
                t.va(cambio)
        except (RuntimeError, OSError, TimeoutError) as e:
            if t.e["version"]:                     # lo que ya había sigue ahí, esperando
                t.dice("Espera tu visto bueno", estado="espera", avisos=[f"No se ha podido cambiar: {str(e)[:200]}", *t.e["avisos"]][:6])
            else:
                t.dice(str(e)[:300], estado="fallo")
        finally:
            shutil.rmtree(d / "prueba", ignore_errors=True)
    return estado(n)


def haz(objeto: str, pide: str = "", modelo: str = MODELO) -> dict:
    n = memoria.raiz_de(objeto)
    if estado(n).get("estado") == "aprobado":
        raise ValueError(f"«{n}» ya está aprobado y en la librería; para hacerlo de nuevo, antes `quita {n}`")
    if (ya := LB.busca(n, LB.indice(taller.libreria()))):
        raise ValueError(f"la librería ya lo tiene: «{ya}»")
    return _trabaja(n, " ".join(pide.split())[:400], modelo)


def corrige(objeto: str, cambio: str, modelo: str = MODELO) -> dict:
    e = estado(objeto)
    if e.get("estado") != "espera":
        raise ValueError(f"«{memoria.raiz_de(objeto)}» no está esperando el visto bueno")
    if not (cambio := " ".join(cambio.split())[:400]):
        raise ValueError("di qué hay que cambiar")
    return _trabaja(objeto, "", modelo, cambio)


# ------------------------------------------------------------------------------------------------ lo que decide una persona

def aprueba(objeto: str) -> dict:
    n, d, e = memoria.raiz_de(objeto), sitio(objeto), estado(objeto)
    if e.get("estado") != "espera":
        raise ValueError(f"«{n}» no está esperando el visto bueno")
    lib = taller.libreria()
    if (ya := LB.busca(n, LB.indice(lib))) and ya != n:
        raise ValueError(f"la librería ya lo tiene, con otro nombre: «{ya}»")
    (lib / "objetos").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(d / f"{n}.blend", lib / "objetos" / f"{n}.tmp")
    os.replace(lib / "objetos" / f"{n}.tmp", lib / "objetos" / f"{n}.blend")
    LB.apunta(lib, {n: {**e["ficha"], "modelado": True}})
    e.update(estado="aprobado", dice="En la librería", cuando=round(time.time()))
    memoria._escribe(d / "estado.json", e)
    memoria.modelado(n, f"{e['modelo']}, {e['consultas']} consultas", e.get("segundos"))
    return e


def descarta(objeto: str) -> None:
    n = memoria.raiz_de(objeto)
    if trabajando(n):
        raise ValueError(f"«{n}» se está modelando: espera a que acabe")
    if estado(n).get("estado") == "aprobado":
        raise ValueError(f"«{n}» ya está en la librería: para sacarlo, `quita {n}`")
    shutil.rmtree(sitio(n), ignore_errors=True)


def quita(objeto: str) -> None:
    """Uno aprobado, fuera de la librería. Las escenas ya montadas lo pierden al volver a abrirse: es un enlace."""
    n = memoria.raiz_de(objeto)
    if estado(n).get("estado") != "aprobado":
        raise ValueError(f"«{n}» no se ha modelado aquí")
    lib = taller.libreria()
    (lib / "objetos" / f"{n}.blend").unlink(missing_ok=True)
    LB.apunta(lib, {n: None})
    shutil.rmtree(sitio(n), ignore_errors=True)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    modelo = a.pop(a.index("--modelo") + 1) if "--modelo" in a[:-1] else MODELO
    a = [x for x in a if x != "--modelo"]
    try:
        if a[:1] == ["haz"] and len(a) in (2, 3):
            e = haz(a[1], *a[2:], modelo=modelo)
        elif a[:1] == ["corrige"] and len(a) == 3:
            e = corrige(a[1], a[2], modelo)
        elif a[:1] == ["aprueba"] and len(a) == 2:
            e = aprueba(a[1])
        elif a[:1] in (["descarta"], ["quita"]) and len(a) == 2:
            (descarta if a[0] == "descarta" else quita)(a[1])
            print("hecho")
            return 0
        elif a[:1] == ["lista"]:
            print("\n".join(f"{x['objeto']:<24} {x['estado']:<11} {x.get('dice', '')}" for x in lista()) or "nada todavía")
            return 0
        else:
            print(__doc__)
            return 2
    except (ValueError, OSError, RuntimeError, TimeoutError) as e:
        print(f"✗ {e}")
        return 1
    print(f"{e['objeto']}: {e['dice']}" + (f"\n  {_metros(e['tamano'])}, {e['piezas']} piezas, {e['consultas']} consultas · {sitio(e['objeto'])}" if e.get("tamano") else "")
          + "".join(f"\n  aviso: {x}" for x in e.get("avisos") or []) + (f"\n  python herramientas/modelar.py aprueba {e['objeto']}" if e["estado"] == "espera" else ""))
    return 0 if e["estado"] in ("espera", "aprobado") else 1


if __name__ == "__main__":
    sys.exit(main())
