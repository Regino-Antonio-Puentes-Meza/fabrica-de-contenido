"""Los escenarios guardados del estilo «3D», para las pantallas del panel. La galería es `herramientas/escenarios_guardados.py`; aquí va lo que se enseña de ella y
sus fotos, que se hacen en segundo plano y de una en una con el navegador de esta máquina."""
from __future__ import annotations

import threading

import escenarios_guardados as escenarios      # de herramientas/, que nucleo pone en la ruta

_cerrojo = threading.RLock()                    # lo que escribe en la galería, de uno en uno
_fotos: dict = {"en_marcha": False, "ultimo": None}


def breve() -> list[dict]:
    """Lo que necesita el Estudio para elegir: los que se pueden usar. Una galería rota no deja el panel sin arrancar."""
    try:
        return [{k: x[k] for k in ("id", "nombre", "categorias", "decorado_nombre", "visual", "nota", "fotos", "provisional", "veces", "ultimo")} for x in escenarios.todos() if not x["rechazado"]]
    except Exception:                          # noqa: BLE001
        return []


def datos() -> dict:
    haciendo = _fotos["en_marcha"]             # antes de mirar las fotos: si acaba entre medias, la pantalla pregunta otra vez
    por_que = escenarios.no_puede_retratar()
    return {"escenarios": escenarios.todos(), "candidatos": escenarios.candidatos(), "quitados": escenarios.quitados(), "categorias": escenarios.CATEGORIAS,
            "decorados": escenarios.DECORADOS, "vistas": escenarios.VISTAS, "max": escenarios.MAX_POR_VIDEO,
            "fotos": {"puede": not por_que, "por_que": por_que, "haciendo": haciendo, "ultimo": _fotos["ultimo"]}}


def haz(d: dict) -> dict:
    """Lo que se pide desde la pantalla. Devuelve la galería como queda; ValueError con el motivo si no se puede."""
    accion, i = str(d.get("accion") or ""), str(d.get("id") or "")
    with _cerrojo:
        if accion == "guarda":
            x = escenarios.guarda(str(d.get("video") or ""), str(d.get("plato") or ""), str(d.get("nombre") or ""), d.get("categorias"), str(d.get("nota") or ""))
            i = x["id"]
        elif accion == "edita":
            escenarios.edita(i, *(None if d.get(k) is None else str(d[k]) if k != "categorias" else d[k] for k in ("nombre", "categorias", "nota")))
        elif accion == "migra":
            escenarios.migra(i, str(d.get("decorado") or ""))
        elif accion == "rechaza":
            escenarios.rechaza(i, str(d.get("motivo") or ""))
        elif accion == "recupera":
            escenarios.recupera(i)
        elif accion == "elimina":
            escenarios.elimina(i)
        elif accion != "fotos":
            raise ValueError("Esa acción no existe")
    if accion in ("guarda", "migra", "fotos"):
        retrata()
    return {**datos(), "id": i}


def retrata() -> None:
    """Las fotos que falten, sin esperar. Si ya se están haciendo, las nuevas entran en la misma tanda."""
    if escenarios.no_puede_retratar():
        return
    with _cerrojo:
        if _fotos["en_marcha"]:
            return
        _fotos.update(en_marcha=True, ultimo=None)
    threading.Thread(target=_tanda, name="fotos-escenarios", daemon=True).start()


def _tanda() -> None:
    fallidos: set[str] = set()
    while True:
        try:
            with _cerrojo:                     # mirar que no falta ninguna y acabar, sin que entre otra en medio
                faltan = [x["id"] for x in escenarios.sin_foto() if x["id"] not in fallidos]
                if not faltan:
                    _fotos["en_marcha"] = False
                    return
            try:
                if not escenarios.retrata(faltan[:1]):
                    fallidos.add(faltan[0])
            except Exception as e:             # noqa: BLE001 — una que no sale no para a las demás
                fallidos.add(faltan[0])
                _fotos["ultimo"] = str(e)[:300]
        except Exception as e:                 # noqa: BLE001
            _fotos.update(en_marcha=False, ultimo=str(e)[:300])
            return
