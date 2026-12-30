"""Lo que pide una escena: su JSON (o solo una frase), leído entero y completado, tal como lo va a montar `escena.py`. Sin Blender, para poder saber antes de montarla si sale (`valida.py`).

Cada cosa la entiende quien sabe de ella, y aquí solo se llaman por orden: la frase (`indicacion.py`), el sitio (`lugares.py`), los grupos de gente (`reparto.py`), las cosas, y quién va encima de qué (`equilibrio.py`). Lo que el JSON dice manda; lo que falta sale de lo demás que dice."""
import json
import re
from pathlib import Path

import numpy as np

import asientos as AS
import equilibrio as EQ
import indicacion as IN
import lugares as LU
import reparto as RP
import tiempo as TI
import variacion as V

CLAVES = {"escena_id", "indicacion", "trabajo", "agua", "mar", "maquinas", "acto", "idioma", "voz", "escenario", "camara", "personajes", "multitud", "objetos", "superficie", "salida", "reparto", "plantilla", "memoria", "clima", "hora_dia"}
DE_ROPA = ("prenda", "estilo", "arriba", "abajo", "calzado", "color", "color2", "patron", "color_abajo", "color_calzado"); DE_RASGOS = ("edad", "tono_piel", "cuerpo_complexion", "cabello_color", "cabello_estilo")      # si vienen sueltos en la persona, son de su `ropa` y de sus `rasgos`
DE_PERSONA = {"personaje_id", "id", "actor", "quien", "nombre", "descripcion", "prompt", "aspecto", "sexo", "rasgos", "ropa", "accesorios", "cabello", "seed", "recurrente", "libreria_base", "creado", "cambios", "principal", "tipo_personaje", "guardar_como_principal", "cantidad", "grupo", "posiciones", "variacion", "animacion", "pose", "accion", "actuacion", "animo", "gestos", "ordenes", "trabajo", "hace", "lleva", "mano",
              "sobre", "en", "mira", "hacia", "interactua_con", "expresion", "dice", "habla", "idioma", "estado", "posicion", "rotacion_z", "rotacion_y", "maneja", "tipo", *RP.CLAVES_2D}


def lee(que, avisos, partes=None, nombres=(), sitios=None):
    """El JSON de una escena, completo. `que`: su fichero, o él mismo ya leído. En `partes`, si se da un diccionario, queda de qué parte es cada aviso. `nombres`: los de quienes ya están, además de los principales.
    `sitios(nombre)`: cómo se describió el sitio de una plantilla aprobada (memoria.sitio_aprobado), para la escena que la pide y no dice dónde pasa."""
    ruta = Path(que) if not isinstance(que, dict) else None; J = json.loads(ruta.read_text(encoding="utf-8")) if ruta else json.loads(json.dumps(que))
    if not isinstance(J, dict): raise SystemExit("el JSON de la escena tiene que ser un objeto { … }")
    def de(k, f): n = len(avisos); r = f(); partes is None or partes.setdefault(k, []).extend(avisos[n:]); return r
    for k in J.keys() - CLAVES: de("json", lambda: avisos.append(f"«{k}»: no sé qué es; no se usa"))
    for k in ("escenario", "superficie"): isinstance(J.get(k), str) and J.__setitem__(k, {"tipo": J[k]})      # «escenario»: «playa»
    for k in ("clima", "hora_dia"):                            # también valen arriba del todo
        if (v := J.pop(k, None)) and isinstance(J.setdefault("escenario", {}), dict): J["escenario"].setdefault(k, v)
    if isinstance(J.get("objetos"), dict): J["objetos"] = [{"objeto_id": k, **(v if isinstance(v, dict) else {"cantidad": v})} for k, v in J["objetos"].items()]      # «objetos»: {«tabla_surf»: 3}
    elif isinstance(J.get("objetos"), str): J["objetos"] = [x.strip() for x in J["objetos"].split(",") if x.strip()]
    if isinstance(J.get("personajes"), dict): q = J["personajes"]; J["personajes"] = [q] if q.keys() & {*DE_PERSONA, *DE_ROPA} else [{"personaje_id": k, **(v if isinstance(v, dict) else {"descripcion": str(v)})} for k, v in q.items()]      # una sola ficha, o por nombres
    for k, v in (("escenario", {}), ("camara", {}), ("multitud", {}), ("superficie", {}), ("salida", {}), ("personajes", []), ("objetos", []), ("maquinas", []), ("voz", {}), ("acto", {})):
        if not isinstance(J.get(k), type(v)): J.get(k) is not None and de("json", lambda: avisos.append(f"«{k}» no tiene la forma esperada; queda vacío")); J[k] = v
    if sitios and isinstance(J.get("plantilla"), str) and not J.get("indicacion") and not J["escenario"].keys() - {"clima", "hora_dia"} and (x := sitios(J["plantilla"])):      # en el sitio de una escena que ya gustó
        e = x.get("escenario") or {}; J["escenario"] = {**({"tipo": e} if isinstance(e, str) else e), **J["escenario"]}; [J.setdefault(k, x[k]) for k in ("agua", "mar") if x.get(k)]
    if isinstance(J["camara"].get("secuencia"), str): J["camara"]["secuencia"] = [J["camara"]["secuencia"]]
    de_frase = bool(J.get("indicacion"))
    if de_frase:                                               # la escena entera, de una frase: lo que el JSON ya dice se queda como está
        solo = J["acto"].get("principales"); salen = [x["nombre"] for x in RP.PR.todos() if solo is None or x["id"] in solo]; J = de("indicacion", lambda: IN.escena(J, avisos, [*salen, *nombres]))
        for p in (p for p in J["personajes"] if isinstance(p, dict) and p.get("descripcion")):
            if (x := RP.PR.busca(p["descripcion"])) and x["nombre"] in salen: p["principal"] = p.pop("descripcion")      # «Regi», «Key»: son ellos, no alguien que se describe
    if ruta and (v := J["voz"].get("audio")) and not Path(v).is_absolute() and (ruta.resolve().parent / v).is_file(): J["voz"]["audio"] = str(ruta.resolve().parent / v)      # el sonido, junto al JSON
    J["escena_id"] = V.limpio(J.get("escena_id") or (ruta.stem if ruta else "escena")); RP.une_2d(J); de("personajes", lambda: [recoge(p, avisos, f"personaje_{i + 1}") for i, p in enumerate(J["personajes"])]); D = de("escenario", lambda: LU.lee(J, avisos)); J["objetos"] = de("objetos", lambda: una_a_una(J["objetos"], avisos))      # el sitio, hecho de sus piezas; las cosas y los grupos, uno a uno
    de("personajes", lambda: RP.abre_grupos(J, avisos)); cascos(J); de("personajes", lambda: leyendo(J)); de("personajes", lambda: EQ.pide(J, avisos)); de("personajes", lambda: AS.pide(J, avisos, D)); de("personajes", lambda: viste(J, avisos)); [p.setdefault("_grupo", "los de la frase") for p in J["personajes"] if de_frase]; RP.turnos(J)      # quien va encima de algo, con su cosa; todos, con ropa de donde están; y quien está sin que se diga qué hace, con los demás (corros.py)
    if D: J["_lugar"] = D
    if not LU.calle(D):                                        # quien cruza una calle que no está descrita (la de modulos.py) solo anda
        for p in J["personajes"]:
            for o in (o for o in p.get("hace") or [] if isinstance(o, dict)):
                if k := next((k for k, v in o.items() if (k, v) == ("cruza", "calle") or v == "otra acera"), None): del o[k]; o.update(verbo="camina" if k == "cruza" else k, metros=5.0)
    if (m := J.get("mar")) and not J["superficie"].get("tipo"): J["superficie"]["tipo"] = "roca" if "rocas" in str(m.get("situacion") if isinstance(m, dict) else m) else "arena"
    return J


def recoge(p, avisos, quien):
    """Lo que venga suelto en una persona, a su sitio: `"prenda": "vestido_de_baño"` es de su ropa. Y lo que no se sepa qué es, se dice."""
    quien = str(p.get("personaje_id") or quien)
    if not RP._es_2d(p):
        for que, ks in (("ropa", DE_ROPA), ("rasgos", DE_RASGOS)):
            if q := {k: p.pop(k) for k in ks if p.get(k) is not None}: ya = p.get(que); p[que] = {**q, **(ya if isinstance(ya, dict) else RP.frase(ya, avisos, quien).get(que, {}) if isinstance(ya, str) else {})}
    if isinstance(p.get("tipo"), str) and not p.get("descripcion"): p["descripcion"] = p.pop("tipo")      # «tipo»: «mujer»
    if isinstance(p.get("accion"), str) and not p.get("animacion"): p["animacion"] = p.pop("accion")
    [avisos.append(f"{quien}: «{k}» no sé qué es; no se usa") for k in p.keys() - DE_PERSONA - {*DE_ROPA, *DE_RASGOS} if not k.startswith("_")]


def una_a_una(objetos, avisos):
    """Los objetos del JSON, cada uno con su nombre: `"silla"` es {"objeto_id": "silla"}, y con `cantidad` salen esos (con `posiciones`, cada uno en la suya)."""
    r = []
    for o in objetos:
        if isinstance(o, str): o = {"objeto_id": V.limpio(o)}
        if not isinstance(o, dict): avisos.append(f"objeto «{o}»: no tiene la forma esperada; se queda fuera"); continue
        try: n = int(np.clip(int(o.get("cantidad") or 1), 1, 60))
        except (TypeError, ValueError): avisos.append(f"{o.get('objeto_id')}: no entiendo la cantidad «{o['cantidad']}»; sale uno"); n = 1
        q = {k: v for k, v in o.items() if k not in ("cantidad", "posiciones")}; si = o.get("posiciones") or []
        r += [q] if n == 1 else [{**q, "objeto_id": f"{o.get('objeto_id') or 'objeto'}_{i + 1}", "asset": o.get("asset") or o.get("objeto_id"), **({"posicion": si[i]} if i < len(si) else {})} for i in range(n)]
    return r


def leyendo(J):
    """Quien empieza leyendo ya lo tiene en las manos: no se levanta a cogerlo. Si está puesto en un sitio, sí va a por él."""
    puesto = {V.limpio(str(o.get(k) or "")) for o in J["objetos"] if o.get("posicion") for k in ("objeto_id", "asset")}
    for p in J["personajes"]:
        o = next((o for o in p.get("hace") or [] if not (isinstance(o, dict) and ("sienta" in o and o.get("ya") or "cara" in o))), None); que = o.get("lee") if isinstance(o, dict) else None
        if not que or V.limpio(str(que)) in puesto: continue
        ll = p.get("lleva"); ll = [] if ll is None else ll if isinstance(ll, list) else [ll]
        if not any(V.limpio(str(x.get("que") if isinstance(x, dict) else x)) == V.limpio(str(que)) for x in ll): p["lleva"] = [*ll, que] if ll else que


def cascos(J):
    """«Un obrero con casco», «dos hombres con cascos blancos»: el casco es una cosa de la librería que se lleva en la cabeza, y no una prenda."""
    for i, p in enumerate(J["personajes"]):
        d = p.get("descripcion"); m = isinstance(d, str) and re.search(r"(?i)[\s,]+(?:con |y )?(?:un |el |su |sus |unos )?cascos?(?: de (?:obra|seguridad|trabajo|miner[oa]|protecci[oó]n))?(?: (\w+))?(?=\s|,|$)", d)
        if not m: continue
        color = V.busca(V.limpio(m[1]), V.COLOR) if m[1] else None; p["descripcion"] = (d[:m.start()] + d[m.end() if color or not m[1] else m.start(1) - 1:]).strip(" ,") or "persona"; pid = str(p.get("personaje_id") or f"personaje_{i + 1}")
        if not any(o.get("asignado_a_personaje") == pid and V.limpio(o.get("constraint") or "") == "cabeza" for o in J["objetos"]): J["objetos"].append({"objeto_id": f"casco_{pid}", "asset": "casco", "asignado_a_personaje": pid, "constraint": "cabeza", **({"color": color} if color else {})})


def viste(J, avisos):
    """A quien nadie dice qué lleva puesto, ropa para donde está: surfeando, de surf; en la orilla del mar al sol, de baño; en la nieve, de abrigo. Con la de siempre saldría en vaqueros y camisa. Los personajes que ya tienen la suya, con la suya."""
    m = J.get("mar"); c, h, _ = TI.lee(J["escenario"].get("clima") or {}, []); al_sol = c in ("soleado", "despejado") and h not in ("noche", "amanecer"); playa = bool(m) and al_sol and not any(x in str(m.get("situacion") if isinstance(m, dict) else m) for x in ("rocas", "abierto")) and not (isinstance(m, dict) and m.get("muelle")); van = {}; frio = V.limpio(J["superficie"].get("tipo") or "") == "nieve"
    for i, p in enumerate(J["personajes"]):
        pid = str(p.get("personaje_id") or f"personaje_{i + 1}")
        if p.get("principal") or p.get("recurrente") or p.get("seed") is not None or V.limpio(p.get("tipo_personaje") or "") == "fijo" or RP.PR.busca(p.get("nombre") or pid): continue
        if set(RP.campos({k: v for k, v in p.items() if k != "rasgos"}, [], pid).get("ropa") or {}) - {"estado", "turno", "calzado"}: continue      # «descalza» no dice qué ropa lleva
        if que := "surf" if (p.get("_sobre") or {}).get("sobre") == "ola" else "bano" if playa else "invierno" if frio else None: p["ropa"] = {**(p["ropa"] if isinstance(p.get("ropa"), dict) else {}), "estilo": que}; van.setdefault(que, []).append(pid)
    if J["multitud"].get("activa") and not J["multitud"].get("ropa") and (que := "bano" if playa else "invierno" if frio else None): J["multitud"]["ropa"] = que; van.setdefault(que, []).append("la multitud")
    for que, q in van.items(): avisos.append(f"{', '.join(q)}: no se dice qué ropa llevan; {dict(surf='de surf, que es lo que hacen', bano='de playa, que es donde están y hace sol', invierno='de abrigo, que hay nieve')[que]}")
