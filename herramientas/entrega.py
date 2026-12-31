"""¿Está este vídeo para entregar? Si `renders/<nombre>.mp4` es el máster de verdad o le falta el render final; y la limpieza de las previas que ya no sirven.

    python herramientas/entrega.py <vídeo>                       dice si está para entregar y, si no, qué le falta (sale con 1)
    python herramientas/entrega.py limpia <vídeo>… | --todos     borra las previas de los vídeos terminados hace más de 72 h
            [--ensayo] [--ya]                                    (--ensayo: solo dice qué borraría. --ya: sin esperar las 72 h)

**Un vídeo no está terminado porque exista un fichero con su nombre.** El 30-12-2026 se dio por terminado uno cuyo máster era la mezcla de una previa: la previa
se mezclaba con el nombre del máster, el render final esperaba permiso para alquilar, y la fábrica y el panel solo miraban que hubiera un mp4 y un informe.
Lo que dice si es de verdad está aquí, y lo preguntan todos (`fabrica.py`, el panel, `mezcla.py` y `hoja.py qa`):

- el render final (`renders/render.mp4`) está pintado entero: es del tamaño del encargo, tiene los fotogramas que pide la voz y ninguno está repetido por falta
  de otro. **Contar los fotogramas del mp4 no basta**: la previa tiene los mismos, porque pone dos veces cada uno;
- es el de la escena de ahora: si un acto se ha vuelto a montar después, falta pintarlo;
- y el máster se ha mezclado sobre él.

Quien pinta y quien mezcla dejan apuntado al lado de cada mp4 de dónde sale (`render.de.json`, `previa.de.json`, `<nombre>.de.json`). Un vídeo de antes, que no
los tiene, se mira por lo demás: su tamaño, sus fotogramas y si hay un render final más viejo que su máster.

**Las previas.** La previa con sonido se llama `renders/previa-con-sonido.mp4`, nunca como el máster. Cuando el render final está pintado, `mezcla.py` pone el
máster en su sitio: se une de los fotogramas ya pintados y nadie tiene que rehacer nada a mano. Lo que dejó la previa se borra solo a las 72 h de terminar el vídeo
(FABRICA_GRACIA_PREVIA_H; el panel lo mira cada hora) y queda apuntado en `limpieza.log`, en la carpeta del vídeo. Los fotogramas del final no se tocan: con
ellos, un cambio en un acto no obliga a repintar los demás.
"""
from __future__ import annotations

import contextlib
import functools
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import formatos  # noqa: E402
import memoria  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
FPS, COLA = 30, 0.35                    # los de mezcla.py
CON_SONIDO = "previa-con-sonido.mp4"
GRACIA_S = float(os.environ.get("FABRICA_GRACIA_PREVIA_H", "72")) * 3600
PEDIDO = "renders/realista/pedido.json"          # el render que espera a que lo pinte la fábrica (realista.py, `pide`)
PRESUPUESTO = "renders/realista/presupuesto.json"
REVISION = "renders/realista/revision.json"      # qué actos aprueba el revisor de «3D realista» (realista.py, `_resume_revision`)
CERROJO = "renders/render.cerrojo"
MARCA = "> **Render final (lo apunta la fábrica):**"


def _json(f: Path) -> dict:
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _mtime(f: Path) -> float:
    try:
        return f.stat().st_mtime
    except OSError:
        return 0.0


def _escribe(f: Path, texto: str) -> None:
    medio = f.with_name(f".{f.name}.medio")
    medio.write_text(texto, encoding="utf-8", newline="\n")
    os.replace(medio, f)


def master(video: Path) -> Path:
    return Path(video) / "renders" / f"{Path(video).name}.mp4"


# ------------------------------------------------------------------------------------------------ lo que es cada mp4

@functools.lru_cache(maxsize=512)
def _sonda(ruta: str, ns: int, pesa: int) -> dict | None:
    que = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-of", "json", "-show_entries"]
    try:
        for mas in (["stream=width,height,nb_frames"], ["stream=width,height,nb_read_packets", "-count_packets"]):      # lo segundo lee el fichero entero: solo si no lo dice
            r = subprocess.run([*que, *mas, ruta], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=60)
            s = (json.loads(r.stdout or "{}").get("streams") or [{}])[0]
            n = str(s.get("nb_frames") or s.get("nb_read_packets") or "")
            if not s.get("width"):
                return None
            if n.isdigit():
                return {"ancho": s["width"], "alto": s["height"], "fotogramas": int(n)}
    except FileNotFoundError:
        return {}
    except (ValueError, subprocess.TimeoutExpired):
        pass
    return None


def sonda(mp4: Path) -> dict | None:
    """{ancho, alto, fotogramas}. None si no se puede abrir; vacío si en este equipo no hay con qué mirarlo (ffprobe)."""
    try:
        s = mp4.stat()
    except OSError:
        return None
    return _sonda(str(mp4), s.st_mtime_ns, s.st_size)


def pon(medio: Path, mp4: Path, **datos) -> None:
    """Un mp4 recién hecho, a su sitio de una vez (nunca hay ahí uno a medias), y a su lado de dónde sale."""
    nota = mp4.with_suffix(".de.json")
    nota.unlink(missing_ok=True)
    os.replace(medio, mp4)
    _escribe(nota, json.dumps({**datos, "bytes": mp4.stat().st_size, "cuando": round(time.time(), 2)}, ensure_ascii=False, indent=1) + "\n")


def ficha(mp4: Path) -> dict:
    """Lo que se apuntó de ese mp4; vacío si no hay nada, o si era de otro que tuvo su nombre."""
    d = _json(mp4.with_suffix(".de.json"))
    return d if d and mp4.is_file() and d.get("bytes") == mp4.stat().st_size else {}


def cual(render: Path) -> dict:
    """Con qué se reconoce un render: lo apunta el máster que sale de él."""
    return {"bytes": render.stat().st_size, "cuando": ficha(render).get("cuando")}


def _es_realista(video: Path) -> bool:
    return (video / "escena" / "historia.json").is_file()


def esperados(video: Path) -> int | None:
    """Los fotogramas del vídeo entero: la voz y su cola, o lo que diga sonido.json (la misma cuenta que mezcla.py y realista.py)."""
    try:
        s = _json(video / "sonido.json").get("duracion") or json.loads((video / "voz" / "palabras.json").read_text(encoding="utf-8"))[-1]["fin"] + COLA
        return max(1, int(float(s) * FPS + 0.5))
    except (OSError, ValueError, LookupError, TypeError):
        return None


def no_cuadra(video: Path, mp4: Path, de_antes: bool = False) -> list[str]:
    """En qué no es ese mp4 el vídeo entero: su tamaño y sus fotogramas. `de_antes`: un máster sin apuntar, de cuando no se comprobaba: se le perdona algo más."""
    s, r, que = sonda(mp4), formatos.reglas(video), f"renders/{mp4.name}"
    if s is None:
        return [f"{que} no se puede abrir: está roto o a medias"]
    if not s:
        return []
    malo = []
    if (s["ancho"], s["alto"]) != (r["ancho"], r["alto"]):
        malo.append(f"{que} es de {s['ancho']}x{s['alto']} y el vídeo, de {r['ancho']}x{r['alto']}: no es un render final")
    total = esperados(video)
    # en «3D realista» los fotogramas se cuentan sobre la voz, exactos; en los demás estilos la duración la pone la escena: el cuarto de segundo de mezcla.py
    if total and abs(s["fotogramas"] - total) > (1 if _es_realista(video) else 8) * (4 if de_antes else 1):
        malo.append(f"{que} tiene {s['fotogramas']} fotogramas y el vídeo entero son {total}")
    return malo


# ------------------------------------------------------------------------------------------------ si se puede entregar

def _repetidos(render: Path) -> list[str]:
    d = ficha(render)
    n, de = d.get("pintados"), d.get("fotogramas")
    return [f"del render final solo se han pintado {n} de sus {de} fotogramas: los demás son repetidos"] if n and de and n < de else []


def render_listo(video: Path) -> list[str]:
    """Por qué aún no se puede hacer el máster con `renders/render.mp4`; vacío si está pintado entero y es el de la escena de ahora."""
    video = Path(video).resolve()
    render = video / "renders" / "render.mp4"
    if not render.is_file():
        return ["el render final no se ha pintado (no hay renders/render.mp4)"]
    malo, sellos = no_cuadra(video, render) + _repetidos(render), ficha(render).get("actos")
    if isinstance(sellos, dict) and _es_realista(video):
        lista = _json(video / "escena" / "historia.json").get("actos") or []
        son = [str((a if isinstance(a, dict) else {"acto": a}).get("acto")) for a in lista]
        otros = [a for a in son if sellos.get(a) != _json(video / "renders" / "realista" / a / "montado.json").get("sello")]
        if otros:
            malo.append(f"el render final es de antes de cambiar {', '.join(otros)}: falta pintarlo")
    return malo


def falta(video: Path) -> list[str]:
    """Por qué `renders/<nombre>.mp4` no es el máster de verdad; vacío si lo es."""
    video = Path(video).resolve()
    m, render = master(video), video / "renders" / "render.mp4"
    if not m.is_file():
        return render_listo(video) or ["el render final está pintado y falta mezclarlo (mezcla.py)"]
    if d := ficha(m):                                          # lo hizo mezcla.py, que no lo pone ahí si el render final no está entero
        s = sonda(m)
        return [] if d.get("de") == "render.mp4" and s is not None and (not s or s["fotogramas"] == d.get("fotogramas")) else [f"renders/{m.name} no es el máster que se apuntó"]
    malo = no_cuadra(video, m, de_antes=True)
    if render.is_file():
        malo += _repetidos(render)
        if _mtime(m) + 1 < _mtime(render):
            malo.append("el render final es más nuevo que el máster: falta mezclarlo (mezcla.py)")
    elif any((video / "renders").glob("previa*.mp4")):
        malo.append("el render final no se ha pintado nunca: lo que hay es la mezcla de una previa")
    return malo


def final(video: Path) -> bool:
    return not falta(video)


def pedido_final(video: Path) -> dict:
    """El render final que está pedido y sin pintar; vacío si no hay ninguno."""
    d = _json(Path(video) / PEDIDO)
    return d if d and not d.get("previa") else {}


def al_dia(video: Path) -> bool:
    """Tras un cambio pedido sobre un vídeo terminado: ¿lo lleva ya el máster? Mientras no, el máster de antes sigue siendo bueno, pero es el de antes."""
    video = Path(video).resolve()
    m, render = master(video), video / "renders" / "render.mp4"
    if pedido_final(video) or falta(video):
        return False
    if not render.is_file():
        return True
    de = ficha(m).get("render")
    return not render_listo(video) and (de == cual(render) if de else _mtime(m) + 1 >= _mtime(render))


def por_corregir(video: Path) -> list[str]:
    """Los actos de un «3D realista» que el revisor ha rechazado y nadie ha dado por buenos: con ellos no hay render final."""
    d = _json(Path(video) / REVISION).get("actos")
    return [n for n, x in d.items() if isinstance(x, dict) and x.get("estado") == "requiere corrección" and not x.get("aceptado")] if isinstance(d, dict) else []


def pendiente(video: Path) -> str:
    """Si a un vídeo ya no le falta más que el render final (o mezclarlo), por qué no se puede entregar; si no es eso, vacío."""
    video = Path(video)
    p, pedido = _json(video / PRESUPUESTO), _json(video / PEDIDO)
    if p.get("cual") == "previa" or pedido.get("previa"):      # aún va por la previa
        return ""
    if not (pedido or p.get("cual") == "final" or (video / "INFORME.md").is_file() and any((video / "renders").glob("*.mp4"))):
        return ""
    malo = falta(video)
    if not malo:
        return ""
    if p.get("cual") == "final" and p.get("pide"):
        return f"faltan {p.get('fotogramas')} fotogramas del render final, y pintarlos en máquinas alquiladas espera tu permiso"
    if l := por_corregir(video):
        return f"requiere corrección, el revisor no aprueba {', '.join(f'«{x}»' for x in l)}: algo flota, se clava o se atraviesa"
    return malo[0]


def en_estado(video: Path, ahora: str = "") -> None:
    """La línea de `ESTADO.md` que dice cómo va el render final. La pone la fábrica, a la vista de los ficheros, y no quien hace el vídeo: así no puede decir que está
    listo si no lo está. `ahora`: lo que está pasando («se está pintando…»)."""
    f = Path(video) / "ESTADO.md"
    try:
        t = f.read_text(encoding="utf-8")
    except OSError:
        return
    cuando = time.strftime("%d-%m-%Y %H:%M")
    if al_dia(video) and not ahora:
        s = sonda(master(video)) or {}
        dice = f"hecho y mezclado{f' ({n} fotogramas)' if (n := s.get('fotogramas')) else ''}. `renders/{Path(video).name}.mp4` es el máster ({cuando})."
    elif ahora or (por := pendiente(video) or (pedido_final(video) and "está pedido y sin pintar")):
        dice = f"**PENDIENTE DE RENDER FINAL**, no está terminado: {ahora or por} ({cuando})."
    else:
        dice = ""
    lineas = [x for x in t.split("\n") if not x.startswith(MARCA)]
    if dice:
        i = j = next((k + 1 for k, x in enumerate(lineas) if x.startswith("# ")), 0)
        while j < len(lineas) and not lineas[j].strip():
            j += 1
        lineas[i:j] = [""] * bool(i) + [f"{MARCA} {dice}", ""]
    if (nuevo := "\n".join(lineas)) != t:
        _escribe(f, nuevo)


@contextlib.contextmanager
def uno_a_la_vez(video: Path):
    """Un render de cada vídeo a la vez. El segundo espera, y cuando le toca encuentra pintado lo que hizo el primero: no se paga dos veces."""
    c, fin = Path(video) / CERROJO, threading.Event()

    def late() -> None:                                        # el de un proceso que murió sin soltarlo deja de latir, y a los cinco minutos no vale
        while not fin.wait(20):
            with contextlib.suppress(OSError):
                os.utime(c)

    with memoria.candado(c, espera=86400, viejo=300, avisa=lambda: print("  (otro proceso ya está pintando este vídeo: espero a que acabe)", flush=True)):
        threading.Thread(target=late, daemon=True).start()
        try:
            yield
        finally:
            fin.set()


# ------------------------------------------------------------------------------------------------ lo que sobra cuando ya hay máster

def sobran(video: Path) -> list[Path]:
    """Lo que dejó la previa en un vídeo: sus mp4 y sus fotogramas. Ni los fotogramas del final, ni las críticas, ni las hojas."""
    video = Path(video).resolve()
    r = video / "renders"
    l = [r / "previa.mp4", r / "previa.de.json", r / CON_SONIDO, (r / CON_SONIDO).with_suffix(".de.json"), *r.glob("previa*/previa.mp4"), *r.glob("realista/*/previa"), *r.glob("realista/*/previa.log")]
    viejo = r / f"{video.name}.anterior.mp4"                   # el máster de antes de un cambio se guarda, salvo que fuera también una previa
    s, reglas = sonda(viejo) if viejo.is_file() else {}, formatos.reglas(video)
    if s and (s["ancho"], s["alto"]) != (reglas["ancho"], reglas["alto"]):
        l.append(viejo)
    return [f for f in l if f.exists() and not f.is_symlink() and f.resolve().is_relative_to(r)]


def _pesa(f: Path) -> int:
    return sum(x.stat().st_size for x in f.rglob("*") if x.is_file()) if f.is_dir() else f.stat().st_size


def limpia(video: Path, ya: bool = False, ensayo: bool = False) -> tuple[list[str], str]:
    """Borra lo que sobra de un vídeo que ya tiene su máster de verdad, y lo apunta en su limpieza.log. Devuelve lo borrado y, si no ha borrado nada, por qué."""
    video = Path(video).resolve()
    if malo := falta(video):
        return [], f"no está para entregar ({malo[0]}): sus previas se quedan"
    if time.time() - _mtime(video / CERROJO) < 300:
        return [], "se está pintando: sus previas se quedan"
    hecho = _mtime(master(video))
    if not ya and (queda := hecho + GRACIA_S - time.time()) > 0:
        return [], f"se terminó hace poco: sus previas se quedan {queda / 3600:.0f} h más"
    r = []
    for f in sobran(video):
        pesa, que = _pesa(f), f.relative_to(video).as_posix()
        if not ensayo:
            shutil.rmtree(f) if f.is_dir() else f.unlink()
            with (video / "limpieza.log").open("a", encoding="utf-8", newline="\n") as log:
                log.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} borrado {que} ({pesa / 1e6:.1f} MB): de una previa; el máster es del {time.strftime('%Y-%m-%d %H:%M', time.localtime(hecho))}\n")
        r.append(f"{que} ({pesa / 1e6:.1f} MB)")
    return r, "" if r else "no queda nada de sus previas"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    ve = lambda n: Path(n) if Path(n).is_dir() else RAIZ / "videos" / n      # noqa: E731
    if a[:1] == ["limpia"] and (a[1:] or "--todos" in sys.argv):
        lista = sorted(p for p in (RAIZ / "videos").iterdir() if (p / "encargo.json").is_file()) if "--todos" in sys.argv and (RAIZ / "videos").is_dir() else [ve(n) for n in a[1:]]
        for v in lista:
            borrado, por = limpia(v, "--ya" in sys.argv, "--ensayo" in sys.argv)
            print(f"{v.name}: " + (("borraría " if "--ensayo" in sys.argv else "borrado ") + ", ".join(borrado) if borrado else por))
        return 0
    if len(a) != 1 or not re.fullmatch(r"[^-].*", a[0]) or not (ve(a[0]) / "encargo.json").is_file():
        print(__doc__)
        return 2
    v = ve(a[0]).resolve()
    if malo := falta(v):
        print(f"{v.name}: PENDIENTE, no se puede entregar\n" + "\n".join(f"  ✗ {x}" for x in malo))
        return 1
    s = sonda(master(v)) or {}
    print(f"{v.name}: ✓ para entregar" + (f" · {s['ancho']}x{s['alto']}, {s['fotogramas']} fotogramas (el vídeo entero son {esperados(v) or '?'})" if s else ""))
    if not al_dia(v):
        print("  ⚠ es el de antes: la escena ha cambiado, o hay un render final pedido y sin pintar")
    return 0


if __name__ == "__main__":
    sys.exit(main())
