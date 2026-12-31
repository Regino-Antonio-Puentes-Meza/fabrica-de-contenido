"""    python panel/pruebas/prueba_entrega.py

Un vídeo no se da por terminado, ni se entrega, si su render final no está pintado entero (herramientas/entrega.py). El 30-12-2026 se entregó como final la mezcla
de una previa, con el render final esperando permiso para alquilar. Aquí está ese caso, con mp4 de verdad (pequeños): lo que dicen la fábrica, el panel, la mezcla y
la hoja de calidad; que no se paga dos veces el mismo render; y la limpieza de las previas. Sin red, sin Blender y sin alquilar nada. El caso entero, con el director
y el render, está en prueba_realista.py."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
T = Path(tempfile.mkdtemp(prefix="fabrica-entrega-"))
os.environ.update(NOCTURNO_DATOS=str(T / "datos"), HOME=str(T), USERPROFILE=str(T), FABRICA_SIN_MAQUINAS="1", FABRICA_CACHE=str(T / "cache"), FABRICA_SIN_ANALISTA="1")
os.environ.pop("FABRICA_GRACIA_PREVIA_H", None)
sys.path[:0] = [str(RAIZ), str(RAIZ / "panel"), str(RAIZ / "herramientas")]
sys.stdout.reconfigure(encoding="utf-8")

import entrega  # noqa: E402
import fabrica  # noqa: E402
import manos  # noqa: E402
import trabajos  # noqa: E402
import videos  # noqa: E402

trabajos.VIDEOS = videos.VIDEOS = fabrica.VIDEOS = T / "videos"
fallos = []
DURA, N = 1.65, 60                       # la voz, y con su cola de 0,35 s, los fotogramas del vídeo entero


def comprueba(que: str, ok: bool, detalle: object = "") -> None:
    print(("  ✓ " if ok else "  ✗ ") + que + (f"  → {detalle}" if detalle != "" and not ok else ""), flush=True)
    if not ok:
        fallos.append(que)


class Costes:
    uso: dict = {}


cola = trabajos.Trabajos(None, Costes())
estados = cola.estados = videos.Estados(cola, None)


def mp4(f: Path, n: int = N, ancho: int = 72, alto: int = 128, hace: float = 0) -> Path:
    f.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s={ancho}x{alto}:r=30", "-frames:v", str(n), "-pix_fmt", "yuv420p", "-preset", "ultrafast", str(f)], check=True)
    if hace:
        os.utime(f, (time.time() - hace,) * 2)
    return f


def escribe(f: Path, d) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False), encoding="utf-8")


def video(nombre: str, realista: bool = True, **trabajo) -> Path:
    """Uno con todo hecho menos sus renders."""
    v = T / "videos" / nombre
    escribe(v / "encargo.json", {"nombre": nombre, "idioma": "es-MX", "nicho": "prueba", "idea": "una prueba", "modelo": "claude-opus-5-5", "estilo": "realista" if realista else "2d",
                                 "formato": {"clave": "libre", "ancho": 72, "alto": 128}, "duracion_objetivo": 2, "duracion_max": 8})
    escribe(v / "voz" / "palabras.json", [{"i": 0, "texto": "hola", "ini": 0.0, "fin": DURA}])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f=220:d={DURA}", str(v / "voz" / "voz.wav")], check=True)
    for f in ("investigacion.md", "guion.txt", "guion.md", "planos.md", "INFORME.md", "critica.json", "sonido.json", "audio/mezcla.wav", "ESTADO.md", "progreso.log"):
        escribe(v / f, {"critica.json": "{}", "sonido.json": "{}", "ESTADO.md": "# Estado\n\n- Puerta 7: pasada.\n"}.get(f, "x"))
    if realista:
        escribe(v / "escena" / "historia.json", {"actos": [{"acto": "uno", "de": 0}, {"acto": "dos", "de": 1}]})
        for a in ("uno", "dos"):
            escribe(v / "renders" / "realista" / a / "montado.json", {"sello": f"{a}-1"})
    cola.d[nombre] = {"origen": "panel", "estado": "fin", "lanzado": time.time() - 600, "hasta": 8, **trabajo}
    return v


def pinta(v: Path, sello: str = "1", n: int = N, pintados: int = N, hace: float = 0) -> Path:
    """El render final, como lo deja realista.py."""
    r = v / "renders" / "render.mp4"
    entrega.pon(mp4(r.with_name("medio.mp4"), n, hace=hace), r, fotogramas=n, pintados=pintados, actos={"uno": "uno-1", "dos": f"dos-{sello}"})
    return r


def mezcla(v: Path, *a: object) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(RAIZ / "herramientas" / "mezcla.py"), str(v), *map(str, a)], capture_output=True, text=True, encoding="utf-8")


def fallo(hace, *a) -> str:
    try:
        hace(*a)
    except (trabajos.ErrorTrabajo, SystemExit) as e:
        return str(e)
    return ""


try:
    print("1. El caso del 30-12-2026: la mezcla de una previa con el nombre del máster, su informe y el render final por pintar")
    v = video("huellas")
    mp4(v / "renders" / "previa.mp4", ancho=36, alto=64)
    m = mp4(entrega.master(v), ancho=36, alto=64)
    pide = {"cual": "final", "fotogramas": N, "pide": True, "maquinas": 3, "minutos": 9, "dolares": 0.3, "hasta": 1}
    escribe(v / entrega.PRESUPUESTO, pide)
    s = entrega.sonda(m)
    comprueba("contar los fotogramas no lo habría visto: tiene los del vídeo entero", s["fotogramas"] == entrega.esperados(v) == N, s)
    comprueba("no es el máster, y se dice por qué", any("36x64" in x for x in entrega.falta(v)) and any("no se ha pintado nunca" in x for x in entrega.falta(v)), entrega.falta(v))
    comprueba("ni la fábrica ni el panel lo dan por terminado", not fabrica._hito(v, 8) and not videos._hito(v, 8) and fabrica._hito(v, 7) and videos._hito(v, 7))
    r, d = estados.resumen(v), estados.detalle("huellas")
    comprueba("el panel dice «Pendiente de render final» y que espera el permiso", r["estado"] == "permiso" and r["estado_txt"] == "Pendiente de render final" and "espera tu permiso" in r["motivo"] and r["pct"] < 100,
              {k: r[k] for k in ("estado", "estado_txt", "motivo", "pct")})
    comprueba("lo que se ve es la prueba, no el máster", "master" not in d["archivos"] and d["archivos"].get("previa"), d["archivos"])
    comprueba("no se le puede pedir un cambio como si estuviera hecho", "todavía no está terminado" in fallo(cola.feedback, "huellas", "Que se vea más de cerca"))
    comprueba("ni lo mira el analista", "no está terminado" in fallo(lambda: (setattr(sys, "argv", ["fabrica.py", "analizar", "huellas"]), fabrica.analizar())))
    entrega.en_estado(v)
    t = (v / "ESTADO.md").read_text(encoding="utf-8")
    comprueba("ESTADO.md lo dice arriba, y lo demás se queda", t.startswith("# Estado\n\n" + entrega.MARCA) and "PENDIENTE DE RENDER FINAL" in t and "- Puerta 7: pasada." in t, t)
    r = subprocess.run([sys.executable, str(RAIZ / "herramientas" / "entrega.py"), str(v)], capture_output=True, text=True, encoding="utf-8")
    comprueba("la orden de comprobarlo sale con 1", r.returncode == 1 and "PENDIENTE" in r.stdout, r.stdout + r.stderr)
    escribe(v / entrega.PRESUPUESTO, {**pide, "pide": False})
    r = estados.resumen(v)
    comprueba("sin nada que contestar sigue pendiente, y se puede reanudar", r["estado"] != "terminado" and r["estado_txt"] == "Pendiente de render final" and "reanudar" in r["acciones"], (r["estado"], r["estado_txt"], r["acciones"]))
    (v / entrega.PRESUPUESTO).unlink()

    print("2. La mezcla: el máster solo sale del render final entero")
    antes = m.read_bytes()
    r = mezcla(v, "--render", v / "renders" / "previa.mp4")
    comprueba("la de la previa se llama de otra forma y no toca el máster", r.returncode == 0 and (v / "renders" / entrega.CON_SONIDO).is_file() and m.read_bytes() == antes, r.stdout + r.stderr)
    m.unlink()
    for que, hace, dice in (("le faltan fotogramas al final", lambda: pinta(v, n=N - 8, pintados=N - 8), f"tiene {N - 8} fotogramas y el vídeo entero son {N}"),
                            ("tiene fotogramas repetidos", lambda: pinta(v, pintados=N - 2), f"solo se han pintado {N - 2} de sus {N}"),
                            ("es del tamaño de una previa", lambda: entrega.pon(mp4(v / "renders" / "x.mp4", ancho=36, alto=64), v / "renders" / "render.mp4"), "no es un render final"),
                            ("está roto", lambda: (v / "renders" / "render.mp4").write_bytes(b"x"), "no se puede abrir"),
                            ("es de antes de cambiar un acto", lambda: pinta(v, sello="0"), "es de antes de cambiar dos")):
        hace()
        r = mezcla(v)
        comprueba(f"si el render {que}, no hay máster y se dice", r.returncode == 1 and dice in r.stdout and not m.exists() and not entrega.final(v), r.stdout + r.stderr)
    pinta(v)
    comprueba("pintado entero y sin mezclar, aún no está", "falta mezclarlo" in entrega.falta(v)[0], entrega.falta(v))
    r = mezcla(v)
    d = entrega.ficha(m)
    comprueba("con el render entero sale el máster, contado", r.returncode == 0 and d.get("de") == "render.mp4" and d["fotogramas"] == d["esperados"] == N and entrega.final(v) and entrega.al_dia(v), (r.stdout + r.stderr, d))
    r, d = estados.resumen(v), estados.detalle("huellas")
    comprueba("y ahora sí: terminado, con su máster para bajar", r["estado"] == "terminado" and r["pct"] == 100 and d["archivos"].get("master") and "previa" not in d["archivos"], (r["estado"], r["pct"], d["archivos"]))
    entrega.en_estado(v)
    t = (v / "ESTADO.md").read_text(encoding="utf-8")
    comprueba("ESTADO.md también, en la misma línea", t.count(entrega.MARCA) == 1 and "hecho y mezclado" in t and "PENDIENTE" not in t, t)

    print("3. Un cambio sobre uno terminado")
    escribe(v / "renders" / "realista" / "dos" / "montado.json", {"sello": "dos-2"})
    comprueba("el máster de antes sigue valiendo, pero no lleva el cambio", entrega.final(v) and not entrega.al_dia(v), entrega.render_listo(v))
    escribe(v / entrega.PEDIDO, {"previa": False, "fotogramas": 30})
    cola.d["huellas"]["feedback"] = {"ts": time.time() - 5, "texto": "un cambio"}
    cola.d["huellas"]["feedbacks"] = [{"ts": time.time() - 5, "texto": "un cambio", "estado": "aplicando"}]
    comprueba("con su render pedido y sin pintar, el cambio no se da por aplicado", cola._cierra_feedback("huellas", cola.d["huellas"]) is False)
    entrega.en_estado(v)
    comprueba("y ESTADO.md vuelve a decir que está pendiente", "PENDIENTE DE RENDER FINAL" in (v / "ESTADO.md").read_text(encoding="utf-8"))
    (v / entrega.PEDIDO).unlink()
    pinta(v, sello="2")
    comprueba("pintado y sin mezclar, tampoco está al día", entrega.final(v) and not entrega.al_dia(v) and not entrega.render_listo(v), entrega.render_listo(v))
    mezcla(v)
    comprueba("mezclado, sí", entrega.al_dia(v), entrega.falta(v) + entrega.render_listo(v))
    f = v / entrega.PEDIDO
    escribe(f, "{a medias")
    comprueba("un pedido que no se puede leer no se pinta: no se adivina cuál era", "no se puede leer" in (fabrica._pinta(v) or "") and not f.exists())

    print("4. Los demás estilos: la previa tiene el tamaño del final, y los vídeos de antes no llevan nada apuntado")
    w = video("dibujos", realista=False)
    mp4(w / "renders" / "previa.mp4")
    mp4(entrega.master(w))
    comprueba("una previa mezclada como máster tampoco pasa", any("no se ha pintado nunca" in x for x in entrega.falta(w)), entrega.falta(w))
    mp4(w / "renders" / "render.mp4", hace=60)
    comprueba("uno de antes, con su render final y su máster, sigue terminado", entrega.final(w) and estados.resumen(w)["estado"] == "terminado", entrega.falta(w))
    (w / "renders" / "render.mp4").unlink()
    (w / "renders" / "previa.mp4").unlink()
    comprueba("y uno del que solo se guardó el máster, también", entrega.final(w), entrega.falta(w))
    mp4(entrega.master(w), n=20)
    comprueba("salvo que esté cortado", not entrega.final(w))

    print("5. El mismo render no se paga dos veces")
    escribe(w / "escena" / "index.html", "<html></html>")
    escribe(w / "escena" / "historia.js", "// uno")
    alquila = []

    def correr(paquete, orden, salida, nombre, **k) -> dict:
        alquila.append(nombre)
        mp4(Path(salida) / "render.mp4")
        return {"estado": "hecho", "coste": 0.02}

    manos.correr = correr
    manos.render(w)
    manos.render(w)
    comprueba("la misma escena no vuelve a alquilar", len(alquila) == 1, alquila)
    manos.render(w, previa=True)
    comprueba("la previa y el final son dos renders", alquila[-1] == "previa-dibujos" and len(alquila) == 2, alquila)
    escribe(w / "escena" / "historia.js", "// dos")
    manos.render(w)
    comprueba("si la escena cambia, sí", len(alquila) == 3, alquila)
    manos.render(w, rehacer=True)
    comprueba("y si se pide repetirlo, también", len(alquila) == 4, alquila)
    escribe(w / "escena" / "historia.js", "// tres")
    hilos = [threading.Thread(target=manos.render, args=(w,)) for _ in range(2)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(30)
    comprueba("dos a la vez: el segundo espera y se queda con el del primero", len(alquila) == 5 and not (w / entrega.CERROJO).exists(), alquila)

    print("6. Las previas de un vídeo terminado se borran solas, y queda dicho")
    r = v / "renders"
    for a in ("uno", "dos"):
        escribe(r / "realista" / a / "previa" / "f0001.png", "previa")
        escribe(r / "realista" / a / "final" / "f0001.png", "final")
    escribe(r / "critica-imagen" / "hoja.jpg", "x")
    mp4(r / "huellas.anterior.mp4", ancho=36, alto=64)
    hay = {f.relative_to(v).as_posix() for f in entrega.sobran(v)}
    comprueba("sobra lo de la previa, y el «anterior» si también lo era", hay == {"renders/previa.mp4", f"renders/{entrega.CON_SONIDO}", "renders/previa-con-sonido.de.json",
                                                                                          "renders/realista/uno/previa", "renders/realista/dos/previa", "renders/huellas.anterior.mp4"}, hay)
    borrado, por = entrega.limpia(v)
    comprueba("recién terminado no se borra nada: hay 72 h", not borrado and "72 h" in por and (r / "previa.mp4").is_file(), por)
    hace = time.time() - 73 * 3600
    for f in (r / "render.mp4", m):
        os.utime(f, (hace, hace))
    borrado, _ = entrega.limpia(v, ensayo=True)
    comprueba("el ensayo lo dice y no lo borra", borrado and (r / "previa.mp4").is_file() and not (v / "limpieza.log").exists(), borrado)
    cola.d["huellas"].update(estado="en_cola", feedback=None)
    cola._barre_previas()
    comprueba("con el vídeo en la cola, el panel no toca nada", (r / "previa.mp4").is_file())
    cola.d["huellas"]["estado"], cola._barrido_previas = "fin", 0
    cola._barre_previas()
    comprueba("a las 72 h lo borra el panel", not entrega.sobran(v), entrega.sobran(v))
    comprueba("ni el máster, ni los fotogramas del final, ni las críticas", entrega.final(v) and (r / "render.mp4").is_file() and all((r / "realista" / a / "final" / "f0001.png").is_file() for a in ("uno", "dos"))
              and (r / "critica-imagen" / "hoja.jpg").is_file())
    log = (v / "limpieza.log").read_text(encoding="utf-8")
    comprueba("queda apuntado qué y cuándo", log.count("borrado ") == len(borrado) and time.strftime("%Y-%m-%d") in log and "renders/previa.mp4" in log, log)
    x = estados.resumen(v)
    comprueba("sin su previa, sigue terminado y con todas sus puertas", x["estado"] == "terminado" and {7, 8} <= set(x["hitos"]) and x["pct"] == 100, (x["estado"], x["hitos"], x["pct"]))
    mp4(r / "huellas.anterior.mp4")
    comprueba("un «anterior» que era un máster de verdad se queda", not entrega.sobran(v), entrega.sobran(v))
    y = video("a-medias")
    mp4(y / "renders" / "previa.mp4", ancho=36, alto=64, hace=90 * 3600)
    comprueba("de uno sin terminar no se borra nunca", not entrega.limpia(y, ya=True)[0] and (y / "renders" / "previa.mp4").is_file())
finally:
    shutil.rmtree(T, ignore_errors=True)

print("\n" + ("TODO BIEN" if not fallos else f"{len(fallos)} FALLOS: " + "; ".join(fallos)))
sys.exit(1 if fallos else 0)
