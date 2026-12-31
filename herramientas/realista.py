"""El «3D realista» de un vídeo: de la voz grabada a los fotogramas de Blender, y de ahí al vídeo mudo con sus subtítulos. Después van `mezcla.py` y
`hoja.py qa`, como en los demás estilos.

    python herramientas/realista.py plan <vídeo>                 qué fotogramas y qué palabras le tocan a cada acto, y lo que no cuadra. No abre Blender
    python herramientas/realista.py valida <vídeo> [acto…]       si cada escena sale solo con su descripción: qué va con qué, qué queda con su bulto hasta modelarlo y qué no se entiende.
    python herramientas/realista.py valida escena.json | "frase" Lo mismo, de una escena suelta o de una frase. Tarda un par de segundos y no monta nada
    python herramientas/realista.py monta <vídeo> [acto…]        monta en Blender los actos que hayan cambiado (--rehacer: también los demás) y los revisa (--sin-revisar: luego)
    python herramientas/realista.py revisa <vídeo> [acto…]       el revisor (motor/taller/estudio/revisor.py): fotograma a fotograma, que lo que se coge no flote ni se clave en la mano, que
            [--primeros-planos] [--cuadros 42,90]                nada atraviese nada y que lo que descansa, descanse. Lo pasa solo `monta`. Deja revision.json, y con un solo fallo el acto
                                                                 «requiere corrección»: no se pinta en final. --primeros-planos: fotos de cerca de cada mano, por seis lados
    python herramientas/realista.py acepta <vídeo> <acto> "por qué"   dar por bueno un acto que el revisor rechaza. Lo decide quien encarga el vídeo, no quien lo hace
    python herramientas/realista.py fotos <vídeo> [acto…]        una foto de cada plano, con su subtítulo, y su hoja (fotos/hoja-<nombre>.jpg)
            [--por-plano 2] [--at p12,31.5] [--de 3 --a 6 --fps 8] [--nombre gancho] [--entero]
    python herramientas/realista.py render <vídeo> --previa      renders/previa.mp4: a la mitad de tamaño, un fotograma de cada dos y menos muestras
    python herramientas/realista.py render <vídeo> [acto…]       renders/render.mp4: el bueno, sin sonido. Lo que ya está pintado no se repite: si se corta,
            [--cada 1] [--sin-unir]                              se vuelve a lanzar y sigue. Dentro de una sesión de la fábrica, si son más de unos
                                                                 minutos solo queda pedido, y lo pinta ella al acabar la sesión (--ya: sin esperar).
                                                                 El final no se une si le falta un solo fotograma
    python herramientas/realista.py une <vídeo> [--previa]       unir otra vez lo ya pintado: para cambiar los subtítulos sin volver a pintar nada
    python herramientas/realista.py suena <vídeo> [--json]       lo que pasa y se oye (la pala que entra, la tierra que cae, la ola que rompe, la pisada en el agua…), con su segundo del vídeo
    python herramientas/realista.py estima <vídeo> [--previa]    cuánto falta por pintar, y cuánto tardaría y costaría: aquí, y en máquinas alquiladas.
                                                                 Mide un par de fotogramas si aún no hay ninguno; no alquila nada

**La escena de un vídeo así**, en su carpeta `escena/`. No hay `historia.js`: lo pinta Blender (`motor/taller/estudio/`), y del motor de dibujos solo
usa los subtítulos.

    historia.json   {"actos": [{"acto": "tienda", "de": 0}, {"acto": "calle", "de": "p17"}], "subtitulos": {"y": 0.7}}
                    los actos, por orden, y cuándo empieza cada uno. Un acto es un mismo sitio en un mismo momento; dentro, los cortes que haga falta
    reparto.json    {"ana": {"descripcion": "mujer de 30 años, morena, chaleco amarillo"}, "key": {"principal": "key", "ropa": "sueter_rosa"}}
                    (un personaje principal, solo si lo trae el encargo)
                    quién es cada uno en todo el vídeo. Con su etiqueta del guion: así le llegan sus palabras y su voz (`"quien"`, si se llama de otra forma).
                    `{"creado": "<id>"}`, uno ya creado para este vídeo y sin guardar. Los demás los inventa la fábrica una vez y salen iguales en todos los actos
    actos/<acto>    .py, un guion de `obra.py` que se escribe a partir del texto; o .json, una escena de `escena.py` (`"plato": "calle"` le pone debajo un plató)
    platos/<plato>  .py (`from platos import calle`) o .json: lo que comparten varios actos

**El puente con la voz.** Cada momento se puede decir con palabras de la voz, en cualquier sitio donde vaya un tiempo: "p14" es cuando empieza la palabra
14 del vídeo, "p14f" cuando acaba, "p14+0.2" un poco después. Lo que dice cada uno, su expresión (la de las emociones del guion) y la duración del acto
llegan solos: el acto solo dice qué se ve. Los fotogramas de los actos suman los de la voz, exactos, porque se cuentan sobre la voz entera.

**Dónde se pinta** lo decide quien encarga el vídeo, no quien lo hace: aquí, gratis y en horas; o en varias máquinas alquiladas a la vez, con su permiso y en
minutos (`cuadrilla.py`). Lo cambia en el panel cuando quiera, también a mitad: lo pintado vale igual.

**Lo que no está bien cogido no se pinta.** Al montar un acto se revisa. Si lo que falla es cómo coge alguien una cosa y se sabe corregir, se monta otra vez ya corregido, y
esa corrección se aprende para las siguientes escenas (`memoria.py agarres`). Lo demás lo arregla quien hace el vídeo, con lo que dice cada fallo. La previa y las fotos
salen igual; el render final, no, hasta que todos los actos estén aprobados.

En `renders/realista/<acto>/` queda lo de cada uno: su .blend, `informe.json` (avisos y medidas), `revision.json` (lo que ha visto el revisor), `bocas.json` (lo que hace cada boca, para
`labios.py`) y sus fotogramas (`previa/`, `final/`). Un acto se vuelve a montar solo si cambia su fichero, su plató, su gente o sus palabras.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import despierto  # noqa: E402
import entrega  # noqa: E402
import formatos  # noqa: E402
import labios  # noqa: E402
import memoria  # noqa: E402
import principales  # noqa: E402
import taller  # noqa: E402
import vehiculos  # noqa: E402
import voces  # noqa: E402
from mezcla import COLA  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
FPS = labios.FPS
REF = re.compile(r"p\d+f?([+-]\d+(\.\d+)?)?")
ENTRA, SALE = 0.15, 0.40        # segundos: la cara cambia un poco antes de la frase, y la expresión se va un poco después
TRAMO = {"previa": 240, "final": 90}        # fotogramas por cada vez que se abre Blender: entre uno y otro puede pasar el render de otro vídeo, y la memoria se vacía
CADA = {"previa": 2, "final": 1}
AHORA = int(os.environ.get("FABRICA_AHORA_S", "480"))      # segundos: lo que se tarda menos en pintar no se deja pedido ni se alquila, se pinta en el momento
CAIDAS = 3                                  # las veces seguidas que Blender se puede caer sin pintar nada nuevo
RESPIRO = float(os.environ.get("FABRICA_RESPIRO_S", "20"))      # segundos que se le dan al ordenador, tras una caída, para soltar la memoria
APARIENCIA = ("ropa", "rasgos", "accesorios", "cabello")
EDADES = {"nino": 9, "joven": 23, "adulto": 38, "mayor": 70}
SUBTITULOS = RAIZ / "motor" / "herramientas"
REVISOR = RAIZ / "motor" / "taller" / "estudio" / "revisor.py"
APROBADA, CORREGIR = "aprobada", "requiere corrección"      # los dos estados de revisor.py
REVISAR_S = float(os.environ.get("FABRICA_REVISAR_S", "1800"))      # lo que se espera al revisor en un acto
PERMISO = 4                     # con lo que sale si falta el permiso para alquilar (lo mira fabrica.py, `_pinta`)


class Mal(ValueError):
    """Algo de la escena no cuadra. El mensaje dice qué es y cómo se arregla."""


class SinAprobar(Mal):
    """El revisor ha rechazado algún acto: no se pinta en final hasta que se corrija."""


class Caida(Mal):
    """Blender se ha cerrado a mitad de pintar. Lo pintado vale."""
    medido: list[float] = []


@dataclass
class Acto:
    nombre: str
    fichero: Path                # escena/actos/<acto>.py o .json
    f0: int                      # el fotograma del vídeo en que empieza, contando desde 0
    n: int                       # cuántos dura
    carpeta: Path                # renders/realista/<acto>

    def montado(self) -> dict:
        """Su montaje, si lo hay y sigue valiendo: enlaza a los personajes con rutas relativas, así que si el vídeo o la librería cambian de sitio, hay que repetirlo."""
        d = _json(self.carpeta / "montado.json")
        return d if isinstance(d, dict) and (self.carpeta / str(d.get("blend"))).is_file() and d.get("sitio") == self.sitio() else {}

    def sitio(self) -> list[str]:
        return [str(self.carpeta), str(taller.libreria())]


def _json(f: Path):
    try:
        return json.loads(f.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _lee(f: Path, forma: type):
    """Un JSON que escribe el director, con lo que falla dicho para que se arregle."""
    try:
        d = json.loads(f.read_text(encoding="utf-8-sig"))
    except OSError:
        raise Mal(f"falta {f.parent.name}/{f.name}") from None
    except ValueError as e:
        raise Mal(f"{f.parent.name}/{f.name} no se puede leer: {e}") from None
    if not isinstance(d, forma):
        raise Mal(f"{f.parent.name}/{f.name} tiene que ser {'un objeto { … }' if forma is dict else 'una lista'}")
    return d


def _escribe(f: Path, datos) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def _junta(a: dict, b: dict) -> dict:
    """`b` encima de `a`, también por dentro."""
    r = copy.deepcopy(a)
    for k, v in b.items():
        r[k] = _junta(r[k], v) if isinstance(v, dict) and isinstance(r.get(k), dict) else copy.deepcopy(v)
    return r


def _redondea(s: float) -> int:
    return int(s * FPS + 0.5)


def _antes(w: dict, t: float) -> dict:
    """Una palabra de la voz, contada desde el segundo `t`: con todo lo que se ha medido de ella."""
    r = {**w, "ini": round(w["ini"] - t, 4), "fin": round(w["fin"] - t, 4)}
    if w.get("suena"):
        r["suena"] = [round(x - t, 4) for x in w["suena"]]
    if w.get("fonemas"):
        r["fonemas"] = [[s, round(a - t, 4), round(b - t, 4)] for s, a, b in w["fonemas"]]
    return r


def a_segundos(x, palabras: list[dict], donde: str):
    """Cada «p14» de un JSON, en segundos del acto. Valen en cualquier sitio donde vaya un tiempo."""
    if isinstance(x, str) and REF.fullmatch(x.strip()):
        s = formatos.segundo_de(x, palabras)
        if s is None:
            raise Mal(f"{donde}: «{x}» no existe: la voz va de p0 a p{len(palabras) - 1}")
        return round(s, 4)
    if isinstance(x, list):
        return [a_segundos(y, palabras, donde) for y in x]
    if isinstance(x, dict):
        return {k: a_segundos(y, palabras, donde) for k, y in x.items()}
    return x


# ------------------------------------------------------------------------------------------------ el vídeo, leído y comprobado

def es(video: Path) -> bool:
    """¿Es un vídeo en «3D realista» con su escena ya escrita?"""
    return (Path(video) / "escena" / "historia.json").is_file()


class Video:
    """Su voz, su reparto y sus actos. Al leerlo se comprueba todo lo que se puede sin abrir Blender."""

    def __init__(self, carpeta: Path) -> None:
        self.dir = Path(carpeta).resolve()
        self.escena, self.sale = self.dir / "escena", self.dir / "renders" / "realista"
        self.reglas, self.avisos = formatos.reglas(self.dir), []
        self.tam = [self.reglas["ancho"], self.reglas["alto"]]
        self.palabras = labios.con_quien(self.dir)
        if not self.palabras:
            raise Mal("todavía no hay voz (voz/palabras.json): antes, voz.py")
        for i, w in enumerate(self.palabras):
            w["i"] = i
        t = _json(self.dir / "voz" / "turnos.json") or {}
        self.turnos, self.emociones = t.get("turnos") or [], t.get("emociones") or []
        self.segundos = float((_json(self.dir / "sonido.json") or {}).get("duracion") or self.palabras[-1]["fin"] + COLA)      # la misma cuenta que mezcla.py
        self.total = max(1, _redondea(self.segundos))
        # los principales que lleva este vídeo: los que eligió quien lo encarga y los que nombra la idea. Un encargo de antes, que no lo dice, puede llevar a cualquiera
        lleva = (_json(self.dir / "encargo.json") or {}).get("principales")
        self.principales = [str(p.get("id")) for p in lleva if isinstance(p, dict)] if isinstance(lleva, list) else None
        h = _lee(self.escena / "historia.json", dict)
        self.subtitulos = h.get("subtitulos") if isinstance(h.get("subtitulos"), dict) else {"activo": False} if h.get("subtitulos") is False else {}
        self.actos = self._actos(h.get("actos"))
        self.reparto = self._reparto()

    def _actos(self, lista) -> list[Acto]:
        if not isinstance(lista, list) or not lista:
            raise Mal('historia.json: falta `actos`: [{"acto": "tienda", "de": 0}, {"acto": "calle", "de": "p17"}]')
        r: list[Acto] = []
        for q in lista:
            q = {"acto": q} if isinstance(q, str) else q if isinstance(q, dict) else {}
            n = str(q.get("acto") or "")
            if not re.fullmatch(r"[\w-]{1,40}", n):
                raise Mal(f"historia.json: «{n}» no vale como nombre de un acto (letras, cifras y guiones)")
            if any(a.nombre == n for a in r):
                raise Mal(f"historia.json: el acto «{n}» sale dos veces. Si la historia vuelve al mismo sitio, es otro acto, con otro nombre, y el sitio va en platos/")
            hay = [f for f in (self.escena / "actos" / f"{n}.py", self.escena / "actos" / f"{n}.json") if f.is_file()]
            if len(hay) != 1:
                raise Mal(f"el acto «{n}» {'está dos veces, en .py y en .json: deja uno' if hay else 'no tiene su fichero: escena/actos/' + n + '.py o .json'}")
            s = formatos.segundo_de(q.get("de", 0 if not r else None), self.palabras)
            if s is None:
                raise Mal(f"historia.json: no se sabe cuándo empieza «{n}» (`de`: un segundo, o una palabra, de p0 a p{len(self.palabras) - 1})")
            r.append(Acto(n, hay[0], _redondea(max(0.0, s)), 0, self.sale / n))
        if r[0].f0:
            self.avisos.append(f"el primer acto, «{r[0].nombre}», empezaba en el segundo {r[0].f0 / FPS:.2f}: empieza en 0")
            r[0].f0 = 0
        for a, sig in zip(r, [*(b.f0 for b in r[1:]), self.total]):
            a.n = sig - a.f0
            if a.n < 1:
                raise Mal(f"historia.json: «{a.nombre}» empieza en el segundo {a.f0 / FPS:.2f} y acaba en el {sig / FPS:.2f}. Los actos van por orden")
        return r

    def _reparto(self) -> dict[str, dict]:
        """{id: {ficha, quien}}: lo que dice reparto.json, con lo que ya se sabía de cada uno por personajes.json."""
        dichos, _ = voces.declarados(self.dir)
        r: dict[str, dict] = {}
        for k, f in _lee(self.escena / "reparto.json", dict).items():
            f = {"descripcion": f} if isinstance(f, str) else dict(f) if isinstance(f, dict) else {}
            if REF.fullmatch(k) or not re.fullmatch(r"\w[\w -]{0,40}", k):
                raise Mal(f"reparto.json: «{k}» no vale como nombre{' (se confunde con una palabra de la voz)' if REF.fullmatch(k) else ''}")
            quien = formatos.clave_personaje(str(f.pop("quien", None) or k)).lower()
            suyo = dichos.get(quien) or {}
            fijo = None if f.get("tipo_personaje") == "dinamico" or f.get("creado") else principales.busca(f.get("principal") or k)
            if fijo and self.principales is not None and fijo["id"] not in self.principales:
                if f.get("principal") or f.get("tipo_personaje") == "fijo":
                    raise Mal(f"reparto.json: «{k}» pide a {fijo['nombre']}, que es un personaje principal, y este vídeo no lo lleva (lleva a: {', '.join(self.principales) or 'ninguno'}). "
                              "Descríbelo con lo que se ve (edad, piel, pelo, ropa) y sale alguien nuevo")
                fijo, f["tipo_personaje"] = None, "dinamico"            # se llama igual, y nada más
            if fijo:
                f.update(tipo_personaje="fijo", principal=fijo["id"])
            elif f.get("principal") or f.get("tipo_personaje") == "fijo":
                raise Mal(f"reparto.json: no hay ningún personaje principal «{f.get('principal') or k}» (hay: {', '.join(x['id'] for x in principales.todos()) or 'ninguno'})")
            else:
                self._dinamico(k, f, suyo)
            r[k] = {"quien": quien, "ficha": f}
        if not r:
            self.avisos.append("reparto.json está vacío: no sale nadie")
        for quien in sorted({w["quien"] for w in self.palabras} - {"", "narrador"} - {p["quien"] for p in r.values()}):
            self.avisos.append(f"habla «{quien}» y no está en reparto.json: si sale en algún plano, que esté; si solo se le oye, bien")
        return r

    def _dinamico(self, k: str, f: dict, suyo: dict) -> None:
        """Uno de los que se inventan: igual en todos los actos (`recurrente`), y con el sexo y la edad con los que se eligió su voz."""
        f.setdefault("recurrente", True)
        if f.get("creado"):
            return
        _, RP = principales._taller()
        sabe = RP.campos(f, notas := [], k)
        self.avisos += notas
        sexo = voces.lee_sexo(f.get("sexo") or sabe.get("sexo"))
        if suyo.get("sexo") and sexo and suyo["sexo"] != sexo:
            raise Mal(f"«{k}» es {sexo} en reparto.json y {suyo['sexo']} en personajes.json, que es con lo que se eligió su voz: tienen que decir lo mismo")
        if suyo.get("sexo") or sexo:
            f["sexo"] = suyo.get("sexo") or sexo
        else:
            self.avisos.append(f"«{k}»: no se sabe si es hombre o mujer; dilo en personajes.json")
        if suyo.get("edad") and not (sabe.get("rasgos") or {}).get("edad"):
            f["rasgos"] = {**(f["rasgos"] if isinstance(f.get("rasgos"), dict) else {}), "edad": EDADES[suyo["edad"]]}

    # ---- lo de cada acto
    def _caras(self, quien: str, t0: float, T: float) -> list:
        """Las expresiones del guion ([LUCÍA · sorpresa]), en el tiempo del acto: entran un poco antes de la frase y se van al acabarla."""
        suyas = [(formatos.segundo_de(e.get("t"), self.palabras), formatos.segundo_de(e.get("hasta"), self.palabras), e.get("cara")) for e in self.emociones
                 if formatos.clave_personaje(str(e.get("personaje") or "")).lower() == quien]
        suyas = sorted((a - ENTRA - t0, (b if b is not None else a + 1.5) + SALE - t0, c) for a, b, c in suyas if a is not None and c)
        r = []
        for i, (a, b, cara) in enumerate(suyas):
            if b <= 0 or a >= T:
                continue
            r.append([round(max(0.0, a), 3), cara])
            if b < T and not (i + 1 < len(suyas) and suyas[i + 1][0] <= b):
                r.append([round(b, 3), "neutro"])
        return r

    def acto(self, a: Acto) -> dict:
        """Lo que necesita un acto para montarse, en su propio tiempo (acto.json): lo lee obra.py tal cual, y de aquí sale el JSON de escena.py."""
        t0, T = a.f0 / FPS, a.n / FPS
        palabras = [_antes(w, t0) for w in self.palabras]
        suena = lambda w: w["fin"] > -0.2 and w["ini"] < T + 0.2      # noqa: E731, la boca se adelanta y se atrasa un poco: también las de la frontera
        de = {p["quien"]: k for k, p in self.reparto.items()}
        personas = {k: {"quien": p["quien"], "ficha": p["ficha"], "dice": [w for w in palabras if w["quien"] == p["quien"] and suena(w)],
                        "expresion": self._caras(p["quien"], t0, T)} for k, p in self.reparto.items()}
        turnos = [[round(max(0.0, t["ini"] - t0), 3), de.get(t["personaje"], t["personaje"])] for t in self.turnos if t["fin"] > t0 and t["ini"] < t0 + T]
        r = {"escena_id": re.sub(r"[^a-z0-9]+", "_", f"{self.dir.name}_{a.nombre}".lower()).strip("_"), "acto": a.nombre, "segundos": T, "fotogramas": a.n, "desde": round(t0, 4),
             "tamano": self.tam, "idioma": self.reglas["idioma"], "voz": {"audio": str(self.dir / "voz" / "voz.wav"), "desde": round(t0, 4)}, "turnos": turnos,
             "personajes": personas, "palabras": palabras, "principales": self.principales}
        # cuándo hay que volver a montarlo: si cambia algo de lo que usa. Las palabras de los demás actos, solo si las nombra
        texto = a.fichero.read_text(encoding="utf-8")
        usa = {int(x) for x in re.findall(r"\bp(\d+)f?\b", texto)}
        quienes = {k: v for k, v in personas.items() if re.search(rf"(?<!\w){re.escape(k)}(?!\w)", texto, re.I)}
        r["huella"] = hashlib.sha1(json.dumps([texto, self._platos(texto), quienes, turnos, [w for w in palabras if suena(w) or w["i"] in usa], a.n, self.tam, r["idioma"]],
                                              ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]
        return r

    def _platos(self, texto: str) -> list[str]:
        """Lo que dicen los platós que nombra un acto, y los que nombren ellos."""
        r, mira = {}, [texto]
        hay = [f for f in sorted((self.escena / "platos").glob("*")) if f.suffix in (".py", ".json")]
        while mira:
            t = mira.pop()
            for f in hay:
                if f.name not in r and re.search(rf"\bplatos?\b", t) and re.search(rf"\b{re.escape(f.stem)}\b", t):
                    r[f.name] = f.read_text(encoding="utf-8")
                    mira.append(r[f.name])
        return [r[k] for k in sorted(r)]

    def escena_json(self, a: Acto, ac: dict) -> dict:
        """El JSON de escena.py de un acto: su fichero, con el plató debajo, y con la gente, las palabras y los tiempos puestos."""
        J, donde = _lee(a.fichero, dict), f"actos/{a.fichero.name}"
        if plato := J.pop("plato", None):
            base = _lee(self.escena / "platos" / f"{plato}.json", dict)
            J = {**_junta(base, J), "objetos": [*(base.get("objetos") or []), *(J.get("objetos") or [])]}
        J = a_segundos(J, ac["palabras"], donde)
        gente = []
        for p in J.get("personajes") or []:
            p = {"personaje_id": p} if isinstance(p, str) else dict(p)
            k = str(p.get("personaje_id") or "")
            suyo = ac["personajes"].get(k)
            if not suyo:
                if not any(p.get(x) for x in ("descripcion", "rasgos", "ropa", "libreria_base", "principal")):
                    raise Mal(f"{donde}: «{k}» no está en reparto.json (hay: {', '.join(ac['personajes']) or 'nadie'})")
                gente.append(p)
                continue
            if "dice" in p:
                self.avisos.append(f"{donde}: lo que dice «{k}» sale de la voz del vídeo; su `dice` no se usa")
                p.pop("dice")
            if suyo["ficha"].get("recurrente") and (otra := {x: p.pop(x) for x in APARIENCIA if x in p}):      # solo en este acto: su ficha no cambia
                p["cambios"] = _junta(otra, p["cambios"]) if isinstance(p.get("cambios"), dict) else [p["cambios"], otra] if p.get("cambios") else otra
            q, habla = _junta(suyo["ficha"], p), p.get("habla", True)
            if isinstance(habla, list):                    # imita a quien habla (el narrador) en esas palabras
                q["dice"], q["habla"] = [w for w in ac["palabras"] if any(x - 1e-3 <= w["ini"] < y for x, y in habla)], True
            else:
                q["dice"], q["habla"] = suyo["dice"], habla is not False
            q.setdefault("expresion", suyo["expresion"])
            gente.append(q)
        J.update(escena_id=ac["escena_id"], idioma=ac["idioma"], voz=ac["voz"], acto={"turnos": ac["turnos"], "huella": ac["huella"], "principales": ac["principales"]}, personajes=gente)
        J["salida"] = {**(J.get("salida") or {}), "resolucion": "x".join(map(str, self.tam)), "duracion_segundos": ac["segundos"]}
        return J

    def elige(self, nombres: list[str]) -> list[Acto]:
        if malos := [n for n in nombres if not any(a.nombre == n for a in self.actos)]:
            raise Mal(f"no hay ningún acto «{malos[0]}» (hay: {', '.join(a.nombre for a in self.actos)})")
        return [a for a in self.actos if not nombres or a.nombre in nombres]


# ------------------------------------------------------------------------------------------------ montar

def _siembra(v: Video) -> None:
    """Quién es cada uno de los inventados, para todos los actos (renders/realista/reparto.json, que llena el taller la primera vez que salen). Aquí se quita el que haya cambiado de
    ficha, para que se haga otra vez, y se pone el que ya estaba creado."""
    f, g = v.sale / "reparto.json", v.sale / "fichas.json"
    sabe, eran = _json(f) or {}, _json(g) or {}
    son = {k: hashlib.sha1(json.dumps(p["ficha"], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12] for k, p in v.reparto.items() if p["ficha"].get("recurrente")}
    for k in [k for k in sabe if son.get(k) != eran.get(k)]:
        del sabe[k]
    for k, p in v.reparto.items():
        if (cual := p["ficha"].get("creado")) and k not in sabe:
            x = principales._lee(principales.carpeta() / "nuevos" / f"{principales.slug(cual)}.json", None)
            if not isinstance(x, dict) or not x.get("cuerpo"):
                raise Mal(f"reparto.json: no hay ningún personaje creado «{cual}»")
            sabe[k] = {"base": "ref_mujer" if x["sexo"] == "mujer" else "ref_hombre", "seed": 0, "pide": None, "cuerpo": x["cuerpo"], "capa": x["capa"]}
    if sabe or f.is_file():
        _escribe(f, sabe)
    _escribe(g, son)


def monta(v: Video, actos: list[Acto], rehacer: bool = False, revisar: bool = True) -> bool:
    """Los que hayan cambiado, montados, medidos y revisados. True si se montan todos: que el revisor los apruebe es otra cosa, y solo hace falta para el render final (`exige`)."""
    if falta := taller.falta():
        raise Mal(f"{falta}: aquí no se puede montar una escena de «3D realista»")
    _siembra(v)
    bien = True
    for a in actos:
        ac = v.acto(a)
        if not rehacer and a.montado().get("huella") == ac["huella"]:
            print(f"  {a.nombre}: ya estaba montado")
            continue
        a.carpeta.mkdir(parents=True, exist_ok=True)
        (a.carpeta / "montado.json").unlink(missing_ok=True)
        log = a.carpeta / "blender.log"
        log.unlink(missing_ok=True)
        _escribe(a.carpeta / "acto.json", ac)
        if a.fichero.suffix == ".json":
            _escribe(a.carpeta / "escena.json", v.escena_json(a, ac))
            orden = ["escena.py", a.carpeta / "escena.json", a.carpeta]
        else:
            orden = ["obra.py", a.fichero, a.carpeta, "--acto", a.carpeta / "acto.json"]
        print(f"  {a.nombre}: montando ({a.n / FPS:.1f} s)…", flush=True)
        t = time.monotonic()
        rc = taller.corre(*orden, "--libreria", taller.libreria(), "--piezas", taller.piezas(), registro=log)
        blend = a.carpeta / f"{ac['escena_id']}.blend"
        if rc or not blend.is_file():
            bien = False
            print(f"  ✗ {a.nombre}: no se ha montado. {_por_que(log)}\n    entero, en {log}")
            continue
        inf = _json(a.carpeta / "informe.json") or {}
        if inf.get("fotogramas") != a.n:
            bien = False
            print(f"  ✗ {a.nombre}: dura {inf.get('fotogramas')} fotogramas y tenía que durar {a.n}")
            continue
        _escribe(a.carpeta / "montado.json", {"huella": ac["huella"], "sello": f"{ac['huella']}-{int(time.time())}", "blend": blend.name, "sitio": a.sitio(), "segundos": round(time.monotonic() - t, 1)})
        b = _json(a.carpeta / "bocas.json") or {}
        print(f"  {a.nombre}: montado en {time.monotonic() - t:.0f} s · {len(b.get('planos') or [])} planos · {a.n} fotogramas")
        for x in dict.fromkeys([*(inf.get("avisos") or []), *tapadas(v, a)]):
            print(f"    ⚠ {x}")
    for x in v.avisos:
        print(f"  ⚠ {x}")
    if revisar:
        revisa(v, [a for a in actos if a.montado()])
    return bien


# ------------------------------------------------------------------------------------------------ el revisor: nada flota, nada se clava, nada se atraviesa

def _reglas() -> int:
    """La versión de las reglas del revisor: lo revisado con otras se revisa otra vez. Se lee del fichero, que para importarlo hace falta numpy."""
    m = re.search(r"^VERSION = (\d+)", REVISOR.read_text(encoding="utf-8"), re.M)
    return int(m.group(1)) if m else 0


def revision(a: Acto) -> dict:
    """Lo que dijo el revisor de lo que hay montado ahora; vacío si no se ha revisado, o si ha cambiado después."""
    d, m = _json(a.carpeta / "revision.json"), a.montado()
    return d if isinstance(d, dict) and m and d.get("sello") == m.get("sello") and d.get("version") == _reglas() and d.get("estado") in (APROBADA, CORREGIR) else {}


def aceptado(a: Acto) -> str:
    """Por qué quien encarga el vídeo ha dado por bueno este acto, tal como está montado ahora. Vacío si no lo ha hecho."""
    d, m = _json(a.carpeta / "aceptado.json"), a.montado()
    return str(d.get("por_que") or "") if isinstance(d, dict) and m and d.get("sello") == m.get("sello") else ""


def _pasa_el_revisor(a: Acto) -> dict:
    f, log, m = a.carpeta / "revision.json", a.carpeta / "revisor.log", a.montado()
    f.unlink(missing_ok=True)
    log.unlink(missing_ok=True)
    print(f"  {a.nombre}: reviso las manos, lo que cogen y lo que descansa en algo…", flush=True)
    rc = taller.corre(REVISOR.name, "--a", f, "--sello", m["sello"], blend=a.carpeta / m["blend"], registro=log, limite=REVISAR_S)
    r = revision(a)
    if rc or not r:
        f.unlink(missing_ok=True)
        print(f"  ✗ {a.nombre}: no se ha podido revisar, y sin revisar no se pinta en final. {'Ha tardado demasiado' if rc < 0 else _por_que(log)}\n    entero, en {log}")
        return {}
    return r


def fallos(r: dict) -> list[str]:
    """Los fallos de un registro del revisor, uno por línea y con cómo se arregla cada uno."""
    return [f"{t} · fotograma {x.get('frame')}: {x.get('arreglo') or x.get('objeto_id')}" for t, l in (r.get("fallas") or {}).items() for x in l]


def revisa(v: Video, actos: list[Acto], otra_vez: bool = False) -> dict[str, dict]:
    """Pasa el revisor por los actos montados que no lo tengan pasado. Si lo que falla es un agarre y el revisor sabe corregirlo, lo vuelve a montar con la corrección, una vez, y mira
    si así pasa: si pasa, se aprende (memoria.py, `aprende_agarres`). Devuelve {acto: su registro}; vacío, el que no se ha podido revisar."""
    hay = {}
    for a in actos:
        r = {} if otra_vez else revision(a)
        if not r:
            r = _pasa_el_revisor(a)
            sabe = _aprende(v, a, r)
            if sabe.get("prueba") and r["estado"] == CORREGIR:
                print(f"  {a.nombre}: corrijo cómo se coge {_lista(sabe['prueba'])} y lo monto otra vez", flush=True)
                if monta(v, [a], rehacer=True, revisar=False):
                    r = _pasa_el_revisor(a)
                    sabe = _aprende(v, a, r)
            if sabe.get("aprende"):
                print(f"  {a.nombre}: apuntado para las siguientes escenas cómo se coge {_lista(sabe['aprende'])}")
        hay[a.nombre] = r
        l = fallos(r)
        print(f"  {a.nombre}: {r['estado'] if r else 'sin revisar'}" + (f", {len(l)} fallo{'s' * (len(l) != 1)}" if l else "") + (f" (dado por bueno: {x})" if l and (x := aceptado(a)) else ""))
        for x in l:
            print(f"    ✗ {x}")
        for n, por in ((r.get("no_revisa") or {}) if r else {}).items():                    # «aprobada» no habla de lo que no se ha mirado: se dice
            print(f"    · sin mirar: «{n}» ({por})")
    _resume_revision(v)
    return hay


def _aprende(v: Video, a: Acto, r: dict) -> dict:
    try:
        return memoria.aprende_agarres(r, f"{v.dir.name}/{a.nombre}") if r else {}
    except (OSError, TimeoutError) as e:                       # un fallo de la memoria no para un vídeo
        print(f"  ⚠ no se ha podido apuntar lo aprendido: {e}")
        return {}


def _lista(l: list[str]) -> str:
    return ", ".join(f"«{x.replace('_', ' ')}»" for x in l)


def _resume_revision(v: Video) -> None:
    """En qué está cada acto para el revisor, junto: lo leen el panel y entrega.py, que no abren Blender."""
    d = {a.nombre: {"estado": r["estado"], "fallos": sum(len(l) for l in r["fallas"].values()), **({"aceptado": x} if (x := aceptado(a)) else {})} if (r := revision(a)) else {"estado": "sin revisar", "fallos": 0} for a in v.actos if a.montado()}
    _escribe(v.sale / "revision.json", {"actos": d, "cuando": round(time.time())})


def exige(v: Video, actos: list[Acto]) -> None:
    """La puerta del render final: aquí se para si el revisor no ha aprobado alguno de esos actos."""
    malos = []
    for a in actos:
        if aceptado(a):
            continue
        r = revision(a) or revisa(v, [a])[a.nombre]
        if r.get("estado") != APROBADA:
            malos.append((a.nombre, fallos(r)))
    _resume_revision(v)
    if malos:
        l = "\n".join(f"  «{n}» requiere corrección: {'; '.join(x[:4]) + (f' … y {len(x) - 4} más' if len(x) > 4 else '') if x else 'no se ha podido revisar (mira su revisor.log)'}" for n, x in malos)
        entrega.en_estado(v.dir, f"requiere corrección, el revisor no aprueba {', '.join(f'«{n}»' for n, _ in malos)}")
        raise SinAprobar(f"no se pinta en final: el revisor no aprueba {'este acto' if len(malos) == 1 else 'estos actos'}.\n{l}\nCorrígelo y vuelve a montarlo (python herramientas/realista.py monta {v.dir.name}), que se revisa solo. "
                         f"De cerca se ve con `revisa {v.dir.name} {malos[0][0]} --primeros-planos`. La previa sí se puede pintar")


def acepta(v: Video, a: Acto, por_que: str) -> None:
    if os.environ.get("FABRICA_PINTA_LUEGO") == "1":           # dentro de una sesión de la fábrica: ahí manda quien hace el vídeo, y esto no es suyo
        raise Mal("dar por bueno lo que el revisor rechaza lo decide quien encarga el vídeo, no quien lo hace. Corrige la escena; y si algo flota o atraviesa a propósito, dilo en ella: ob.no_revisa(cosa, \"por qué\")")
    if not a.montado():
        raise Mal(f"el acto «{a.nombre}» no está montado")
    if len(por_que.strip()) < 4:
        raise Mal("di por qué se da por bueno: queda apuntado con el acto")
    _escribe(a.carpeta / "aceptado.json", {"sello": a.montado()["sello"], "por_que": por_que.strip(), "cuando": round(time.time())})
    _resume_revision(v)


def primeros_planos(v: Video, actos: list[Acto], cuadros: str = "") -> list[Path]:
    """De cada acto, sus manos de cerca y por seis lados: en los fotogramas que fallan, o en los que se digan (contados desde el principio del acto)."""
    hechas = []
    for a in actos:
        if not (m := a.montado()):
            raise Mal(f"el acto «{a.nombre}» no está montado: python herramientas/realista.py monta {v.dir.name} {a.nombre}")
        cu = cuadros or ",".join(map(str, sorted({x["frame"] for l in (revision(a).get("fallas") or {}).values() for x in l})[:3]))
        sale, log = a.carpeta / "cerca", a.carpeta / "cerca.log"
        shutil.rmtree(sale, ignore_errors=True)
        log.unlink(missing_ok=True)
        if taller.corre(REVISOR.name, "--primeros-planos", sale, *(["--cuadros", cu] if cu else []), blend=a.carpeta / m["blend"], registro=log):
            raise Mal(f"{a.nombre}: no han salido los primeros planos. {_por_que(log)}")
        hechas += (l := sorted(sale.glob("*.png")))
        print(f"  {a.nombre}: {len(l)} fotos en {sale}" if l else f"  {a.nombre}: en esos fotogramas nadie coge nada ni apoya las manos")
    return hechas


# ------------------------------------------------------------------------------------------------ si sale solo con describirlo

def valida(que: list) -> list[dict] | None:
    """Cada escena (su JSON ya leído, su fichero o una frase), comprobada por `motor/taller/estudio/valida.py` antes de montarla. La pasa este Python si tiene numpy y, si no, el de Blender; None si no hay ninguno de los dos."""
    guion, casa = taller.ESTUDIO / "valida.py", Path(tempfile.mkdtemp(prefix="valida-"))
    try:
        args = []
        for i, x in enumerate(que):
            if isinstance(x, dict):
                f = casa / str(i) / f"{x.get('escena_id') or 'escena'}.json"
                f.parent.mkdir()
                _escribe(f, x)
                x = f
            args.append(str(x))
        args += ["--libreria", str(taller.libreria()), "--a", str(casa / "dice.json")]
        r = subprocess.run([sys.executable, str(guion), *args], cwd=RAIZ, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1"})
        if r.returncode == 9:                                  # sin numpy
            if not taller.blender():
                return None
            taller.corre("valida.py", *args)
        sale = _json(casa / "dice.json")
        if sale is None:
            raise Mal(f"no se ha podido validar: {(r.stderr or r.stdout).strip().splitlines()[-1:] or ['sin decir por qué']}")
        return sale
    finally:
        shutil.rmtree(casa, ignore_errors=True)


def valida_actos(v: Video, actos: list[Acto]) -> list[dict]:
    """Los actos que son un JSON. Los de `obra.py` son un guion: se sabe al montarlos."""
    suyos = [a for a in actos if a.fichero.suffix == ".json"]
    return valida([v.escena_json(a, v.acto(a)) for a in suyos]) or [] if suyos else []


def _por_que(log: Path) -> str:
    """Qué ha fallado, de todo lo que contó Blender: el error, y la línea del acto o del plató donde pasó."""
    try:
        l = [x.strip() for x in log.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip() and not x.startswith("Error: script failed")]
    except OSError:
        return ""
    que = next((x for x in reversed(l) if re.match(r"(\w+\.)*\w*(Error|Exception|Exit|Interrupt)\b", x) or "Killed" in x), l[-1] if l and not re.match(r"RUEDA |Fra:", l[-1]) else "Se ha cerrado sin decir por qué")
    donde = [m for x in l if (m := re.search(r'[\\/]escena[\\/]((?:actos|platos)[\\/][^"]+)", line (\d+)', x))]
    return (f"{donde[-1].group(1)}, línea {donde[-1].group(2)}: " if donde else "") + que[:400]


# ------------------------------------------------------------------------------------------------ lo que hace cada boca, para labios.py

def _bocas_de(v: Video, a: Acto) -> dict:
    b = _json(a.carpeta / "bocas.json")
    if not b or not a.montado():
        raise Mal(f"el acto «{a.nombre}» no está montado: python herramientas/realista.py monta {v.dir.name}")
    if b.get("huella") != v.acto(a)["huella"]:
        raise Mal(f"el acto «{a.nombre}» ha cambiado (su guion, su gente o la voz) desde que se montó: python herramientas/realista.py monta {v.dir.name}")
    return b


def bocas(video: Path) -> dict | str:
    """Lo que hace cada boca del vídeo en cada fotograma, con la misma forma que lo dice el motor de dibujos (motor/herramientas/labios.mjs). O por qué no se sabe."""
    try:
        v = Video(video)
        fotogramas, dichas, planos = [], [], []
        for a in v.actos:
            b, antes, ac = _bocas_de(v, a), len(planos), v.acto(a)
            for l in b["fotogramas"]:
                fotogramas.append([{**x, "plano": x["plano"] + antes} for x in l])
            cuando = {w["i"]: w for w in ac["palabras"]}
            for p in b["planos"]:
                t0, t1 = (p["de"] - 1) / FPS, p["a"] / FPS
                planos.append([round(a.f0 / FPS + t0, 3), round(a.f0 / FPS + t1, 3)])
                dichas.append({**{k: None for k in b.get("calla") or []}, **{k: [i for i in l if cuando[i]["fin"] > t0 and cuando[i]["ini"] < t1] for k, l in b["dice"].items()}})
    except Mal as e:
        return str(e)
    return {"fps": FPS, "estilo": "realista", "labios": "letras", "idioma": v.reglas["idioma"], "planos": planos, "ancho": v.tam[0], "alto": v.tam[1],
            "reparto": {k: [p["quien"]] for k, p in v.reparto.items()}, "animales": [], "dichas": dichas, "fotogramas": fotogramas}


def tapadas(v: Video, a: Acto) -> list[str]:
    """Los planos en los que un subtítulo cae encima de una cara. El encuadre deja los ojos arriba, pero un acto puede poner a alguien donde quiera."""
    b = _json(a.carpeta / "bocas.json") or {}
    if v.subtitulos.get("activo") is False or not b.get("fotogramas"):
        return []
    y, tam = float(v.subtitulos.get("y") or v.reglas["subtitulos"]["y"]) * v.tam[1], min(v.tam) * 16 / 9 * float(v.subtitulos.get("tam") or 0.0375)
    habla = [any(w["ini"] <= f / FPS + a.f0 / FPS < w["fin"] for w in v.palabras) for f in range(a.n)]
    cae: dict[tuple, int] = {}
    for f, l in enumerate(b["fotogramas"][:a.n]):
        for x in l if habla[f] else ():
            if x["dentro"] and not x["oculto"] and x["giro"] < 100 and x["alto"] > 0.03 * v.tam[1] and x["en"][1] - 0.35 * x["alto"] < y + 0.6 * tam and x["en"][1] + 0.2 * x["alto"] > y - 0.6 * tam:
                cae[x["plano"], x["actor"]] = cae.get((x["plano"], x["actor"]), 0) + 1
    return [f"plano {p}: los subtítulos caen en la cara de «{k}» ({n / FPS:.1f} s): súbela en el cuadro (`desplaza`) o abre el plano" for (p, k), n in sorted(cae.items()) if n >= 6]


# ------------------------------------------------------------------------------------------------ pintar

def _tarda(v: Video) -> dict:
    """Lo medido en esta máquina: {acto: {previa, final}}, y de todo el vídeo, "·con" (la tarjeta) y "·fijo" (lo que cuesta preparar un fotograma antes de pintarlo)."""
    d = _json(v.sale / "tiempos.json")
    return d if isinstance(d, dict) else {}


def _apunta_tiempo(v: Video, a: Acto, cual: str, s: list[float]) -> None:
    """Segundos por fotograma, medidos: el primero de cada vez, que además carga la escena, no cuenta."""
    s = s[1:] or s
    if s:
        d = _tarda(v)
        d.setdefault(a.nombre, {})[cual] = round(sum(s) / len(s), 2)
        _escribe(v.sale / "tiempos.json", d)


def por_fotograma(v: Video, a: Acto, cual: str) -> float:
    """Lo que cuesta un fotograma de ese acto: lo medido en él; si no, en otro acto del vídeo o en los últimos renders de esta máquina."""
    d = _tarda(v)
    otros = sorted(x[cual] for x in d.values() if isinstance(x, dict) and x.get(cual))
    return d.get(a.nombre, {}).get(cual) or (otros[len(otros) // 2] if otros else memoria.por_fotograma(cual == "previa"))


def _pintados(a: Acto, cual: str) -> set[int]:
    """Los que hay de este montaje. Los de antes de volver a montar el acto no cuentan, aunque sigan ahí: rueda.py los borra al empezar."""
    d = a.carpeta / cual
    if (_json(d / "de.json") or {}).get("huella") != a.montado().get("sello", "-"):
        return set()
    return {int(f.stem[1:]) for f in d.glob("f[0-9]*.png")}


def _faltan(a: Acto, cual: str, cada: int) -> list[int]:
    ya = _pintados(a, cual)
    return [n for n in range(1, a.n + 1, cada) if n not in ya]


def _calidad(a: Acto) -> list:
    """Con cuántas muestras basta en esa clase de escena, si ya se midió (memoria.py)."""
    x = memoria.muestras(str((_json(a.carpeta / "informe.json") or {}).get("clase")))
    return ["--muestras", x["muestras"], "--umbral", x["umbral"]] if x else []


def _largo(s: float) -> str:
    return f"{s:.0f} s" if s < 90 else f"{s / 60:.0f} min" if s < 5400 else f"{s / 3600:.1f} h"


def rueda(v: Video, a: Acto, cual: str, que: list, dice=None) -> list[float]:
    """Una pasada de rueda.py sobre un acto. Devuelve lo que ha tardado cada fotograma."""
    m, s, log = a.montado(), [], a.carpeta / f"{cual}.log"

    def linea(x: str) -> None:
        if q := re.match(r"RUEDA (\d+) ([\d.]+)$", x):
            s.append(float(q.group(2)))
            if dice:
                dice(len(s), s)
        elif x.startswith("RUEDA los "):
            print(f"  {a.nombre}: {x[6:]}")
        elif (q := re.match(r"RUEDA con (.+?) · \d+x\d+ ", x)) and (d := _tarda(v)).get("·con") != q.group(1):
            _escribe(v.sale / "tiempos.json", {**d, "·con": q.group(1)})

    rc = taller.corre("rueda.py", a.carpeta / cual, "--huella", m["sello"], *que, blend=a.carpeta / m["blend"], registro=log, linea=linea, largo=dice is not None)
    if rc:
        por = "Lo ha cerrado el sistema, casi siempre porque falta memoria: cierra otros programas." if rc in (-9, 137) else _por_que(log)
        e = Caida(f"{a.nombre}: Blender se ha parado al pintar. {por}\n  entero, en {log}. Lo pintado se queda: vuelve a lanzarlo y sigue")
        e.medido = s
        raise e
    return s


def mide(v: Video, actos: list[Acto], cual: str) -> None:
    """Un par de fotogramas de ahora, si de esa calidad aún no hay ninguno medido: con ellos se estima lo demás. Los buenos ya valen para el vídeo."""
    a = max(actos, key=lambda a: a.n)
    n = min(a.n // 2 + 1, a.n)
    if "·fijo" not in _tarda(v):
        s = rueda(v, a, "fijo", ["--fotos", f"{n},{min(n + 1, a.n)}", "--muestras", 1])
        _escribe(v.sale / "tiempos.json", {**_tarda(v), "·fijo": round(s[-1], 2) if s else 4.5})
        shutil.rmtree(a.carpeta / "fijo", ignore_errors=True)
    d = _tarda(v)
    if not str(d.get("·con")).startswith("CPU") and not any(isinstance(x, dict) and x.get(cual) for x in d.values()):
        cada = CADA[cual]
        n = n + (1 - n) % cada
        _apunta_tiempo(v, a, cual, rueda(v, a, cual, [*(["--previa"] if cual == "previa" else _calidad(a)), "--cada", cada, "--desde", n, "--hasta", min(a.n, n + cada)]))


class _Fuera(Exception):
    """Mientras se pintaba aquí, han dicho que se siga en máquinas alquiladas."""


class _Paso(Exception):
    """Alguien espera a Blender con algo corto (unas fotos, un retrato): pasa él y luego se sigue. Lleva lo que se había medido."""


def pinta(v: Video, actos: list[Acto], previa: bool, cada: int) -> bool:
    """Los fotogramas que falten, por tramos, en esta máquina. False si a mitad han dicho que se siga en máquinas alquiladas."""
    import cuadrilla
    cual = "previa" if previa else "final"
    quedan = {a.nombre: len(_faltan(a, cual, cada)) for a in actos}
    total = sum(len(range(1, a.n + 1, cada)) for a in actos)
    for a in actos:
        ultimo, caidas = 0.0, 0
        while faltan := _faltan(a, cual, cada):
            tramo, medido = faltan[:TRAMO[cual]], []

            def dice(n: int, s: list[float], a=a, faltan=faltan, tramo=tramo) -> None:
                nonlocal ultimo
                por = sum(s[1:] or s) / len(s[1:] or s)
                sin = len(faltan) - n + sum(k for x, k in quedan.items() if x != a.nombre)
                resto = sin * por
                # cómo va, para el panel
                _escribe(v.sale / "marcha.json", {"cual": cual, "hechos": total - sin, "total": total, "falta_s": round(resto), "cuando": round(time.time())})
                if cuadrilla.donde(v) == "maquinas":
                    raise _Fuera
                if n < len(tramo) and taller.hay_cola():
                    raise _Paso(s)
                if n < len(faltan) and time.monotonic() - ultimo < 60:
                    return
                ultimo = time.monotonic()
                print(f"  {a.nombre}: {a.n // cada + (a.n % cada > 0) - len(faltan) + n} de {a.n // cada + (a.n % cada > 0)} · {por:.1f} s cada uno · faltan {_largo(resto)}", flush=True)

            try:
                medido = rueda(v, a, cual, [*(["--previa"] if previa else _calidad(a)), "--cada", cada, "--desde", tramo[0], "--hasta", tramo[-1]], dice)
            except _Fuera:
                (v.sale / "marcha.json").unlink(missing_ok=True)
                return False
            except _Paso as e:
                medido = e.args[0]
            except Caida as e:                                 # en horas de pintar cabe un tropiezo: se vuelve a abrir y sigue por donde iba
                medido, caidas = e.medido, 1 if e.medido else caidas + 1
                if caidas >= CAIDAS:
                    raise
                print(f"  {str(e).splitlines()[0].rstrip('.')}. Lo abro otra vez y sigo", flush=True)
                time.sleep(RESPIRO)
                if not medido:
                    continue
            _apunta_tiempo(v, a, cual, medido)
            if not medido:
                raise Mal(f"{a.nombre}: faltan fotogramas y Blender no los ha pintado: mira {a.carpeta / (cual + '.log')}")
            _a_la_memoria(a, cual, medido)
        quedan[a.nombre] = 0
    (v.sale / "marcha.json").unlink(missing_ok=True)
    return True


def _a_la_memoria(a: Acto, cual: str, medido: list[float]) -> None:
    """Lo pintado, al registro de la fábrica, con una foto: así se puede aprobar o rechazar esa escena en el panel. Sin tiempos (`medido` vacío), lo pintaron otras máquinas."""
    inf = _json(a.carpeta / "informe.json") or {}
    if not (gid := inf.get("generacion")):
        return
    try:
        if medido:
            memoria.apunta("render", inf["escena_id"], {"de": 1, "a": a.n, "previa": cual == "previa"}, sum(medido), [], [f"fotogramas§{len(medido)}"], en=inf["escena_id"], escena=gid,
                           fotogramas=len(medido), por_fotograma=round(sum(medido) / len(medido), 2), previa=cual == "previa")
        f = a.carpeta / cual / f"f{min(_pintados(a, cual), key=lambda n: abs(n - a.n / 2)):04d}.png"
        with tempfile.TemporaryDirectory() as tmp:
            _ffmpeg("-i", f, "-vf", "scale=640:640:force_original_aspect_ratio=decrease", "-q:v", 4, Path(tmp) / "foto.jpg")
            memoria.pon_foto(gid, Path(tmp) / "foto.jpg")
    except (OSError, TimeoutError, ValueError) as e:
        print(f"  (no se ha podido apuntar en la memoria: {e})")


# ------------------------------------------------------------------------------------------------ los subtítulos y la unión

def _ffmpeg(*args: object) -> None:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    if r.returncode:
        raise Mal(f"ffmpeg: {r.stderr.strip()[-500:]}")


def subtitulos(v: Video) -> tuple[Path, list[dict]]:
    """Los del motor de siempre (motor/src/subtitulos.js), uno por imagen con el fondo transparente: la carpeta y sus grupos [{texto, ini, fin, hasta}…]. Si no cambian
    las palabras ni las opciones, los de la última vez."""
    if v.subtitulos.get("activo") is False:
        return v.sale, []
    d, motor = v.sale / "subtitulos", v.escena / "motor"
    motor = motor if (motor / "src" / "subtitulos.js").is_file() else RAIZ / "motor"
    datos = {"ancho": v.tam[0], "alto": v.tam[1], "opciones": v.subtitulos, "palabras": [{k: w[k] for k in ("texto", "ini", "fin")} for w in v.palabras]}
    clave = hashlib.sha1((json.dumps(datos, sort_keys=True) + (motor / "src" / "subtitulos.js").read_text(encoding="utf-8")).encode()).hexdigest()
    if (d / "hecho").is_file() and (d / "hecho").read_text(encoding="utf-8") == clave:
        return d, _json(d / "grupos.json")
    shutil.rmtree(d, ignore_errors=True)
    for c in ("src", "vendor", "fuentes"):
        shutil.copytree(motor / c, d / "motor" / c)
    shutil.copyfile(SUBTITULOS / "subtitulos.mjs", d / "subtitulos.mjs")
    _escribe(d / "datos.json", datos)
    r = subprocess.run(["node", "subtitulos.mjs", "."], cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace")
    grupos = _json(d / "grupos.json")
    if r.returncode or not grupos:
        raise Mal(f"los subtítulos no salen: {r.stderr.strip()[-400:] or 'no hay ninguno'}")
    pagina = (SUBTITULOS / "subtitulos.html").read_text(encoding="utf-8").replace('data-width="1080" data-height="1920" data-duration="4"',
                                                                                  f'data-width="{v.tam[0]}" data-height="{v.tam[1]}" data-duration="{len(grupos) / FPS:.6f}"')
    (d / "index.html").write_text(pagina.replace("width=1080, height=1920", f"width={v.tam[0]}, height={v.tam[1]}"), encoding="utf-8")
    hf = "hyperframes@" + (RAIZ / "motor" / "plantilla" / "version-hyperframes.txt").read_text(encoding="utf-8").strip()
    r = subprocess.run([shutil.which("npx") or "npx", "--yes", hf, "render", ".", "--format", "png-sequence", "--fps", str(FPS), "--workers", "1", "--no-browser-gpu", "-o", "sale"],
                       cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    salen = sorted((d / "sale").glob("*.png"))
    if r.returncode or len(salen) != len(grupos):
        raise Mal(f"los subtítulos no se han pintado ({len(salen)} de {len(grupos)}): {(r.stdout + r.stderr).strip()[-400:]}")
    for i, f in enumerate(salen):
        f.replace(d / f"{i:04d}.png")
    for c in ("motor", "sale"):
        shutil.rmtree(d / c, ignore_errors=True)
    (d / "hecho").write_text(clave, encoding="utf-8")
    return d, grupos


def grupo_en(grupos: list[dict], t: float) -> int:
    """Qué grupo se ve en el segundo `t` (-1, ninguno): la misma cuenta que `Subtitulos._indice`."""
    i = next((k for k in range(len(grupos) - 1, -1, -1) if grupos[k]["ini"] <= t), -1)
    return i if i >= 0 and t < grupos[i]["hasta"] else -1


def _pon(de: Path, a: Path) -> None:
    try:
        os.link(de, a)                                         # sin copiar: son miles de imágenes
    except OSError:
        shutil.copyfile(de, a)


def une(v: Video, previa: bool) -> Path:
    """Los fotogramas de todos los actos, seguidos, con los subtítulos encima: renders/previa.mp4 o renders/render.mp4, sin sonido. En la previa se repite el que
    no está; en el final tienen que estar todos."""
    cual = "previa" if previa else "final"
    lista: list[Path] = []
    for a in v.actos:
        if not a.montado():
            raise Mal(f"falta por montar «{a.nombre}»")
        hay, ultimo = _pintados(a, cual), 0
        for j in range(1, a.n + 1):
            ultimo = j if j in hay else ultimo
            if not ultimo or j - ultimo > (3 if previa else 0):
                raise Mal(f"a «{a.nombre}» le faltan fotogramas (el {j} de {a.n}): python herramientas/realista.py render {v.dir.name}{' --previa' if previa else ''}")
            lista.append(a.carpeta / cual / f"f{ultimo:04d}.png")
    d, grupos = subtitulos(v)
    sale, suyos = v.dir / "renders" / ("previa.mp4" if previa else "render.mp4"), set(lista)
    # de qué está hecho (lo mira entrega.py): con lo mismo, no se vuelve a unir
    de = {"fotogramas": len(lista), "pintados": len(suyos), "actos": {a.nombre: a.montado()["sello"] for a in v.actos}, "ultimo": round(max(f.stat().st_mtime for f in suyos), 2),
          "subtitulos": (d / "hecho").read_text(encoding="utf-8") if grupos else ""}
    if {k: entrega.ficha(sale).get(k) for k in de} == de:
        print(f"  {sale.relative_to(v.dir)} ya estaba hecho con estos fotogramas y estos subtítulos")
        return sale
    with tempfile.TemporaryDirectory(prefix=".une-", dir=v.sale) as tmp:
        T = Path(tmp)
        (T / "f").mkdir()
        for i, f in enumerate(lista):
            _pon(f, T / "f" / f"{i:06d}.png")
        entra = ["-framerate", FPS, "-i", T / "f" / "%06d.png"]
        color = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
        if grupos:
            (T / "s").mkdir()
            _ffmpeg("-f", "lavfi", "-i", f"color=black@0:s={v.tam[0]}x{v.tam[1]},format=rgba", "-frames:v", 1, T / "nada.png")
            for i in range(len(lista)):
                k = grupo_en(grupos, i / FPS)
                _pon(d / f"{k:04d}.png" if k >= 0 else T / "nada.png", T / "s" / f"{i:06d}.png")
            filtro = f"[1]scale={{}}:flags=area[s];[0][s]overlay=format=gbrp,{color}"
            ancho = _mide(lista[0])
            entra += ["-framerate", FPS, "-i", T / "s" / "%06d.png", "-filter_complex", filtro.format(f"{ancho[0]}:{ancho[1]}")]
        else:
            entra += ["-vf", color]
        hecho = sale.with_name(f"{sale.stem}.medio.mp4")
        _ffmpeg(*entra, "-c:v", "libx264", "-preset", "medium", "-crf", 16, "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                "-movflags", "+faststart", "-an", hecho)
        entrega.pon(hecho, sale, **de)
    print(f"  {sale.relative_to(v.dir)}: {len(lista) / FPS:.2f} s, sin sonido ({sale.stat().st_size / 1e6:.1f} MB)")
    return sale


def _mide(f: Path) -> tuple[int, int]:
    b = f.read_bytes()[16:24]                                  # el ancho y el alto de un PNG, en su cabecera
    return int.from_bytes(b[:4], "big"), int.from_bytes(b[4:], "big")


def render(v: Video, actos: list[Acto], previa: bool, cada: int = 0, unir: bool = True) -> Path | None:
    with entrega.uno_a_la_vez(v.dir):
        hecho = _render(v, actos, previa, cada, unir)
    if hecho and (not previa or (_json(v.sale / "pedido.json") or {}).get("previa")):      # lo que estuviera pedido ya está: que la fábrica no lo pinte (y lo pague) otra vez
        (v.sale / "pedido.json").unlink(missing_ok=True)
    return hecho


def _render(v: Video, actos: list[Acto], previa: bool, cada: int, unir: bool) -> Path | None:
    import cuadrilla
    cual = "previa" if previa else "final"
    if not monta(v, actos):
        raise Mal("hay actos sin montar: no se pinta")
    cada = cada or CADA[cual]
    if not previa:                                             # lo que ya está pintado entero no se mira otra vez: nadie va a repintarlo
        exige(v, [a for a in actos if _faltan(a, cual, cada)])
    if sum(len(_faltan(a, cual, cada)) for a in actos):
        mide(v, actos, cual)
        hecho = False
        while not hecho:                                       # lo que queda en unos minutos se pinta aquí, digan lo que digan: alquilar tarda más
            fuera = cuadrilla.donde(v) == "maquinas" and sum(len(_faltan(a, cual, cada)) * por_fotograma(v, a, cual) for a in actos) > AHORA
            if not fuera:
                _escribe(v.sale / "presupuesto.json", {**cuadrilla.presupuesto(v, actos, previa, cada), "pide": False})      # lo enseña el panel, por si se quiere ir más deprisa
            hecho = (cuadrilla.pinta if fuera else pinta)(v, actos, previa, cada)
        (v.sale / "presupuesto.json").unlink(missing_ok=True)
    faltan = sum(len(_faltan(a, cual, cada if previa else 1)) if a.montado() else a.n for a in v.actos)
    if unir and faltan:
        print(f"  no uno {'la previa' if previa else 'el vídeo final'}: le faltan {faltan} fotogramas")
    return une(v, previa) if unir and not faltan else None


def pide(v: Video, previa: bool) -> None:
    """En una sesión de la fábrica no se espera a un render de horas: queda pedido (pedido.json) y lo pinta ella cuando el director acaba su turno, que así no
    gasta cupo (fabrica.py, `_pinta`). Lo que tarda unos minutos se pinta en el momento."""
    if not monta(v, v.actos):
        raise Mal("hay actos sin montar: no se pinta")
    cual = "previa" if previa else "final"
    faltan = {a.nombre: len(_faltan(a, cual, CADA[cual])) for a in v.actos}
    if not previa:                                             # antes de pedirlo, y no al pintarlo: así lo corrige en esta misma sesión
        exige(v, [a for a in v.actos if faltan[a.nombre]])
    s = sum(faltan[a.nombre] * por_fotograma(v, a, cual) for a in v.actos)
    if s < AHORA:
        render(v, v.actos, previa)
        return
    _pide(v, previa, sum(faltan.values()), s)


def _pide(v: Video, previa: bool, faltan: int, s: float) -> None:
    """Un solo pedido por vídeo, el último: el de una escena que ya ha cambiado no se pinta."""
    f, cual = v.sale / "pedido.json", "previa" if previa else "final"
    version = memoria.huella(cual, {a.nombre: a.montado().get("sello") for a in v.actos})
    ya = (_json(f) or {}).get("version") == version
    if not ya:
        _escribe(f, {"previa": previa, "version": version, "fotogramas": faltan, "segundos": round(s), "cuando": round(time.time())})
    print(f"  el render QUEDA PEDIDO{' (ya lo estaba, con esta misma escena: no se pide dos veces)' if ya else ''}: {faltan} fotogramas, unas {_largo(s)}. Pon ESTADO.md al día (qué "
          f"toca después) y acaba tu turno: la fábrica lo pinta y te vuelve a llamar con renders/{'previa' if previa else 'render'}.mp4 hecho"
          + ("" if previa else ".\n  Hasta entonces el vídeo está PENDIENTE DE RENDER FINAL: no lo des por terminado, ni aquí ni en INFORME.md"))


# ------------------------------------------------------------------------------------------------ mirar, y saber cuánto falta

def fotos(v: Video, actos: list[Acto], *, por_plano: int = 1, en: list[float] | None = None, planos: list[int] | None = None, nombre: str = "", entero: bool = False) -> list[Path]:
    """Fotogramas sueltos con su subtítulo, y su hoja. `en`: segundos del vídeo; si no, `por_plano` de cada corte. Quedan en fotos/<nombre>/."""
    if not monta(v, actos):
        raise Mal("hay actos sin montar: corrígelos y vuelve a pedir las fotos")
    nombre = re.sub(r"[^\w-]+", "-", nombre or (actos[0].nombre if len(actos) == 1 else "actos"))
    pide: list[tuple[Acto, int, dict]] = []
    n = 0
    for a in v.actos:
        cortes = (_json(a.carpeta / "bocas.json") or {}).get("planos") or []
        for p in cortes:
            n += 1
            if a not in actos or planos and n not in planos:
                continue
            p = {**p, "n": n}
            largo = p["a"] - p["de"] + 1
            suyos = [p["de"] + int(largo * (2 * k + 1) / (2 * por_plano)) for k in range(por_plano)] if en is None else [f for f in (_redondea(s) + 1 - a.f0 for s in en) if p["de"] <= f <= p["a"]]
            pide += [(a, f, p) for f in suyos]
    if not pide:
        raise Mal("no hay ningún fotograma que cumpla eso")
    sitio, (subs, grupos) = v.dir / "fotos" / nombre, subtitulos(v)
    shutil.rmtree(sitio, ignore_errors=True)
    sitio.mkdir(parents=True)
    salen = []
    for a in actos:
        suyas = [(f, p) for x, f, p in pide if x is a]
        if not suyas:
            continue
        cual = "fotos-entero" if entero else "fotos"
        rueda(v, a, cual, ["--fotos", ",".join(str(f) for f, _ in suyas), *([] if entero else ["--previa"])])
        for f, p in suyas:
            t, k = (a.f0 + f - 1) / FPS, grupo_en(grupos, (a.f0 + f - 1) / FPS)
            de, a_ = a.carpeta / cual / f"f{f:04d}.png", sitio / f"t{t:06.2f}.jpg"
            w, h = _mide(de)
            _ffmpeg("-i", de, *(["-i", subs / f"{k:04d}.png", "-filter_complex", f"[1]scale={w}:{h}:flags=area[s];[0][s]overlay=format=gbrp"] if k >= 0 else []), "-q:v", 3, a_)
            salen.append(a_)
            dice = " ".join(str(w_["texto"]) for w_ in v.palabras if w_["fin"] > t - 0.6 and w_["ini"] < t + 0.6)
            print(f"  {a_.relative_to(v.dir)} · {a.nombre}, plano {p['n']} ({p['plano']}{', ' + ' y '.join(p['quien']) if p.get('quien') else ''}{', por el hombro de ' + p['tras'] if p.get('tras') else ''}): «{dice}»")
    col = min(8 if v.tam[0] < v.tam[1] else 4, len(salen))
    lista = sitio / "lista.txt"
    lista.write_text("".join(f"file '{f.name}'\nduration 1\n" for f in salen), encoding="utf-8")
    hoja = v.dir / "fotos" / f"hoja-{nombre}.jpg"
    _ffmpeg("-f", "concat", "-safe", 0, "-i", lista, "-vf", f"scale=-2:{640 if v.tam[0] < v.tam[1] else 270},tile={col}x{-(-len(salen) // col)}:padding=6:color=white", "-frames:v", 1, "-q:v", 3, hoja)
    lista.unlink()
    print(f"  hoja: {hoja.relative_to(v.dir)} ({len(salen)} fotos, por orden, {col} por fila)")
    return salen


def estima(v: Video, previa: bool) -> dict:
    """Lo que falta por pintar, y cuánto tardaría y costaría aquí y en máquinas alquiladas. No alquila nada."""
    import cuadrilla
    cual = "previa" if previa else "final"
    if not monta(v, v.actos):
        raise Mal("hay actos sin montar: no se puede estimar")
    mide(v, v.actos, cual)
    r = cuadrilla.presupuesto(v, v.actos, previa, CADA[cual])
    for a in v.actos:
        print(f"  {a.nombre}: faltan {len(_faltan(a, cual, CADA[cual]))} de {len(range(1, a.n + 1, CADA[cual]))} fotogramas, a {por_fotograma(v, a, cual):.1f} s cada uno aquí")
    print("  " + cuadrilla.dice(r))
    _escribe(v.sale / "estima.json", r)
    return r


AEREA = re.compile(r"""["'](?:toma_)?a[eé]rea["']|["']dron(?:e|_aereo)?["']""")


def sin_vehiculo(v: Video) -> str:
    """El vehículo en el que va la gente, si ningún acto lo enseña entero y en marcha; o vacío. Si no se ve por dónde va, parece que están en un decorado (el dueño, 29-12-2026: «mencionan que van
    en un tren», y no salía ni una toma del tren)."""
    va = vehiculos.van_en(str((_json(v.dir / "encargo.json") or {}).get("idea") or "")) or next((k for f in ("guion.txt", "planos.md") if (v.dir / f).is_file() and (k := vehiculos.van_en((v.dir / f).read_text(encoding="utf-8")))), "")
    return "" if not va or any(AEREA.search(a.fichero.read_text(encoding="utf-8")) for a in v.actos) else va


def plan(v: Video) -> None:
    """Qué le toca a cada acto, y lo que no cuadra."""
    print(f"{v.dir.name}: {v.total} fotogramas ({v.total / FPS:.2f} s), {v.tam[0]}x{v.tam[1]}, {v.reglas['idioma'] or 'sin idioma'}")
    for a in v.actos:
        ac = v.acto(a)
        if a.fichero.suffix == ".json":
            v.escena_json(a, ac)                               # que se lea y cuadre
        else:
            try:
                compile(a.fichero.read_text(encoding="utf-8"), str(a.fichero), "exec")
            except SyntaxError as e:
                raise Mal(f"actos/{a.fichero.name}, línea {e.lineno}: {e.msg}") from None
        suyas = [w for w in v.palabras if a.f0 <= _redondea(w["ini"]) < a.f0 + a.n]
        print(f"  {a.nombre} ({a.fichero.suffix[1:]}): del segundo {a.f0 / FPS:.2f} al {(a.f0 + a.n) / FPS:.2f}, {a.n} fotogramas"
              + (f", de p{suyas[0]['i']} a p{suyas[-1]['i']}" if suyas else ", sin palabras") + (" · montado" if a.montado().get("huella") == ac["huella"] else " · por montar"))
        for k, p in ac["personajes"].items():
            if p["dice"]:
                print(f"      {k}: «{' '.join(str(w['texto']) for w in p['dice'])[:90]}»" + (f" · {', '.join(str(c) for _, c in p['expresion'] if c != 'neutro')}" if p["expresion"] else ""))
    for d in valida_actos(v, v.actos):
        print(f"  {d['escena']}: {d['veredicto']}")
        for c in d["cosas"]:
            if c["estado"] != "sale":
                print(f"    {'⚠' if c['estado'] == 'no' else '·'} {c['clase']} · {c['que']}: {c['con']}")
    if k := sin_vehiculo(v):
        print(f"  ⚠ la historia va en un vehículo ({k}) y ningún plano lo enseña entero y en marcha: pon una toma aérea al principio, con ob.marcha y \"plano\": \"aerea\" (skill estilo-realista, § Si van en algo). "
              "Si está parado, o solo se nombra, déjalo")
    for x in v.avisos:
        print(f"  ⚠ {x}")


def suena(v: Video) -> list[dict]:
    """Lo que pasa y se oye en los actos ya montados (quien cava, el agua, lo que se coge y se deja), en segundos del vídeo: `t` va tal cual a los efectos de `sonido.json`. Lo que dura (el río, el mar de fondo) trae también `hasta`."""
    r = []
    for a in v.actos:
        inf, de, dura = _json(a.carpeta / "informe.json") or {}, a.f0 / FPS, a.n / FPS
        for quien, x in (inf.get("trabajos") or {}).items():
            r += [{"t": round(de + c["s"], 2), "que": c["que"], "fuerza": c["fuerza"], "quien": quien, "herramienta": x["herramienta"], "material": x["material"], "acto": a.nombre}
                  for c in x.get("sucesos") or [] if c["s"] < dura]
        r += [{"t": round(de + c["s"], 2), **({"hasta": round(de + min(dura, c["hasta"]), 2)} if c.get("hasta") else {}), "que": c["que"], "fuerza": c["fuerza"], **({"quien": c["quien"]} if c.get("quien") else {}), "acto": a.nombre}
              for c in inf.get("sucesos") or [] if c["s"] < dura]
    return sorted(r, key=lambda x: x["t"])


def _arg(a: list[str], n: str, defecto: str = "") -> str:
    i = a.index(n) + 1 if n in a else len(a)
    return a[i] if i < len(a) and not a[i].startswith("--") else defecto


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("plan", "valida", "monta", "revisa", "acepta", "fotos", "render", "une", "suena", "estima"):
        print(__doc__)
        return 2
    con_valor = {"--cuadros", "--at", "--por-plano", "--planos", "--nombre", "--cada", "--de", "--a", "--fps"}
    sueltos = [x for i, x in enumerate(a[2:], 2) if not x.startswith("--") and a[i - 1] not in con_valor]
    try:
        if a[0] == "valida" and not es(d := Path(a[1]) if Path(a[1]).is_dir() else RAIZ / "videos" / a[1]):      # una escena suelta, o una frase
            r = valida([x for x in a[1:] if not x.startswith("--")])
            if r is None:
                raise Mal("para validar hace falta numpy, o Blender")
            print(json.dumps(r, ensure_ascii=False, indent=1) if "--json" in a else "\n\n".join(x["dice"] for x in r))
            return int(any(x["cuentas"]["no"] for x in r))
        v = Video(Path(a[1]) if Path(a[1]).is_dir() else RAIZ / "videos" / a[1])
        if a[0] == "acepta":
            if len(sueltos) != 2:
                raise Mal('va así: python herramientas/realista.py acepta <vídeo> <acto> "por qué"')
            acepta(v, v.elige(sueltos[:1])[0], sueltos[1])
            print(f"  «{sueltos[0]}», dado por bueno tal como está montado. Si se vuelve a montar, se vuelve a revisar")
            return 0
        actos, previa = v.elige(sueltos), "--previa" in a
        if a[0] == "plan":
            plan(v)
        elif a[0] == "valida":
            r = valida_actos(v, actos)
            print("\n\n".join(x["dice"] for x in r) or "los actos de este vídeo son guiones de obra.py: lo que les falte se sabe al montarlos (monta)")
            return int(any(x["cuentas"]["no"] for x in r))
        elif a[0] == "monta":
            return 0 if monta(v, actos, "--rehacer" in a, "--sin-revisar" not in a) else 1
        elif a[0] == "revisa":
            if not monta(v, actos, revisar=False):
                raise Mal("hay actos sin montar: no hay qué revisar")
            if "--primeros-planos" in a:
                primeros_planos(v, actos, _arg(a, "--cuadros"))
            else:
                r = revisa(v, actos, otra_vez=True)
                return 0 if all(x.get("estado") == APROBADA or aceptado(b) for b, x in ((b, r[b.nombre]) for b in actos)) else 1
        elif a[0] == "render" and os.environ.get("FABRICA_PINTA_LUEGO") == "1" and "--ya" not in a:
            pide(v, previa)
        elif a[0] == "render":
            with despierto.mientras(f"pintar {v.dir.name}"):
                render(v, actos, previa, int(_arg(a, "--cada", "0")), "--sin-unir" not in a)
        elif a[0] == "une":
            une(v, previa)
        elif a[0] == "suena":
            x = suena(v)
            print(json.dumps(x, ensure_ascii=False) if "--json" in a else "\n".join(
                f"{q['t']:7.2f}  {q['que']:14} fuerza {q['fuerza']:.1f}  " + (f"{q['quien']}, {q['herramienta']} en {q['material'].replace('_', ' ')} " if q.get("material") else (f"hasta {q['hasta']:.2f} " if q.get("hasta") else "") + (f"{q['quien']} " if q.get("quien") else "")) + f"({q['acto']})" for q in x)
                or "nadie trabaja con las manos en los actos ya montados: los efectos salen del plan de planos")
        elif a[0] == "estima":
            estima(v, previa)
        else:
            en = [formatos.segundo_de(float(x) if re.fullmatch(r"[\d.]+", x) else x, v.palabras) for x in _arg(a, "--at").split(",") if x] or None
            if "--de" in a:                                    # una ráfaga, para ver el movimiento
                de, hasta, fps = float(_arg(a, "--de")), float(_arg(a, "--a", str(v.segundos))), float(_arg(a, "--fps", "8"))
                en = [de + k / fps for k in range(max(1, int((hasta - de) * fps)))]
            if en and None in en:
                raise Mal(f"--at {_arg(a, '--at')}: van segundos (31.5) o palabras de la voz (p12)")
            fotos(v, actos, por_plano=int(_arg(a, "--por-plano", "1")), en=en, planos=[int(x) for x in _arg(a, "--planos").split(",") if x] or None, nombre=_arg(a, "--nombre"),
                  entero="--entero" in a)
    except Mal as e:
        falta = type(e).__name__ == "SinPermiso"               # (cuadrilla.py) no es un fallo: espera a que quien lo encargó diga si se alquila
        print(f"{'⏸' if falta else '✗'} {e}")
        if falta and os.environ.get("FABRICA_PINTA_LUEGO") == "1":      # en su sesión, con --ya: que lo que falta por pintar conste, y lo pinte la fábrica al darle permiso
            faltan = {x.nombre: len(_faltan(x, "previa" if previa else "final", CADA["previa" if previa else "final"])) for x in v.actos}
            _pide(v, previa, sum(faltan.values()), sum(faltan[x.nombre] * por_fotograma(v, x, "previa" if previa else "final") for x in v.actos))
        return PERMISO if falta else 1
    return 0


if __name__ == "__main__":
    if os.name != "nt":
        import signal
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))      # que un kill pase por los `finally`: cierra Blender y suelta las máquinas alquiladas
    import realista                                            # por su nombre: cuadrilla.py lo importa, y tienen que ser las mismas clases
    sys.exit(realista.main())
