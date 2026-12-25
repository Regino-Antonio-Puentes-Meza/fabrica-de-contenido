"""La ayuda del panel: páginas en markdown (`panel/ayuda/NN-<id>.md`) que se sirven como HTML en la pantalla «Ayuda».

No se copia nada que ya esté escrito en otro sitio. Una página puede llevar, en una línea suya:

    {{formato/BIBLIA.md § 5.5 Lo que tapan las aplicaciones}}   una sección de otro markdown del repositorio, tal como esté
                                                                 hoy (el título, desde el principio: basta con «5.5»)
    {{campos canal}}            las opciones de esa pestaña de Configuración, con su título y su ayuda (panel/esquema.py)
    {{formatos}} {{contenidos}} {{tonos}} {{plataformas}}       los catálogos, en una tabla (herramientas/formatos.py,
                                                                 herramientas/plataformas/)

Si una marca no se encuentra (alguien renombró la sección), la página lo dice en rojo en su sitio y la prueba
(panel/pruebas/prueba_ayuda.py) falla: la ayuda no se queda desfasada sin que nadie se entere.

El markdown que entiende: títulos #-###, párrafos, listas (- y 1.), tablas, citas (>), bloques de código (```),
**negrita**, *cursiva*, `código` y enlaces [texto](destino). Todo se escapa: el HTML de un .md no pasa tal cual.
"""
from __future__ import annotations

import html
import re
import unicodedata
from pathlib import Path

from nucleo import RAIZ

import esquema

CARPETA = Path(__file__).resolve().parent / "ayuda"
MARCA = re.compile(r"^\{\{\s*(.+?)\s*\}\}\s*$")
# solo se citan markdowns de estas carpetas del repositorio (nunca un fichero cualquiera)
CITABLES = ("formato/", "motor/API.md", "herramientas/", "panel/", ".claude/skills/", "README.md")


def ancla(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:60] or "seccion"


# ------------------------------------------------------------------------------------------------ las páginas

def paginas() -> list[dict]:
    """[{id, titulo, resumen}] en su orden (el número delante del nombre del fichero)."""
    salida = []
    for f in sorted(CARPETA.glob("[0-9][0-9]-*.md")):
        texto = f.read_text(encoding="utf-8")
        titulo = next((l[2:].strip() for l in texto.splitlines() if l.startswith("# ")), f.stem)
        resumen = next((l.strip() for l in texto.splitlines()[1:] if l.strip() and not l.startswith(("#", "{{", ">", "|", "-"))), "")
        salida.append({"id": f.stem[3:], "titulo": titulo, "resumen": resumen[:200]})
    return salida


def _fichero(pid: str) -> Path | None:
    if not re.fullmatch(r"[a-z0-9-]{1,40}", pid or ""):
        return None
    return next(iter(sorted(CARPETA.glob(f"[0-9][0-9]-{pid}.md"))), None)


def pagina(pid: str) -> dict | None:
    """{id, titulo, html, secciones: [{id, titulo}], fallos: [...]} o None si no existe."""
    f = _fichero(pid)
    if not f:
        return None
    fallos: list[str] = []
    md = expande(f.read_text(encoding="utf-8"), fallos)
    cuerpo, secciones = a_html(md)
    titulo = next((s["titulo"] for s in secciones if s["nivel"] == 1), pid)
    return {"id": pid, "titulo": titulo, "html": cuerpo, "secciones": [s for s in secciones if s["nivel"] == 2], "fallos": fallos}


def busca(q: str, n: int = 12) -> list[dict]:
    """Lo que dice q en las páginas (ya expandidas): [{id, titulo, seccion, ancla, trozo}]."""
    q = (q or "").strip()
    if len(q) < 2:
        return []
    norm = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()   # noqa: E731
    nq, salida = norm(q), []
    for p in paginas():
        md = expande(_fichero(p["id"]).read_text(encoding="utf-8"), [])
        seccion, anc = p["titulo"], ""
        for linea in md.splitlines():
            m = re.match(r"^(#{1,3})\s+(.*)", linea)
            if m:
                seccion, anc = m.group(2).strip(), ancla(m.group(2))
            texto = re.sub(r"[*`#|>]", "", linea).strip()
            i = norm(texto).find(nq)
            if i >= 0 and texto:
                salida.append({"id": p["id"], "titulo": p["titulo"], "seccion": seccion, "ancla": anc,
                               "trozo": ("…" if i > 60 else "") + texto[max(0, i - 60): i + 120]})
                if len(salida) >= n:
                    return salida
    return salida


# ------------------------------------------------------------------------------------------------ las marcas

def expande(md: str, fallos: list[str]) -> str:
    salida = []
    for linea in md.splitlines():
        m = MARCA.match(linea.strip())
        if not m:
            salida.append(linea)
            continue
        try:
            salida.append(_marca(m.group(1)))
        except LookupError as e:
            fallos.append(str(e))
            salida.append(f"> **No se encuentra**: {e}")
    return "\n".join(salida)


def _marca(que: str) -> str:
    cat = esquema._catalogos()
    if que.startswith("campos"):
        sec = que.split(None, 1)[1] if " " in que else ""
        campos = [c for c in esquema.campos() if c["seccion"] == sec]
        if not campos:
            raise LookupError(f"no hay ninguna pestaña de Configuración que se llame «{sec}»")
        lineas, grupo = [], None
        for c in campos:
            if c.get("grupo") and c["grupo"] != grupo:
                grupo = c["grupo"]
                lineas.append(f"\n#### {grupo}\n")
            extra = ""
            if c["tipo"] == "numero":
                extra = f" ({c.get('min', '')}–{c.get('max', '')}{' ' + c['unidad'] if c.get('unidad') else ''}; por defecto {c['defecto']})"
            elif c["tipo"] in ("elige", "varios") and c.get("opciones") in cat and len(cat[c["opciones"]]) <= 8:
                extra = " (" + ", ".join(o["nombre"] for o in cat[c["opciones"]].values()) + ")"
            lineas.append(f"- **{c['titulo']}**{extra}{{#campo-{ancla(c['ruta'])}}}: {c['ayuda']}")
        return "\n".join(lineas)
    if que in ("formatos", "contenidos", "tonos", "plataformas"):
        filas = {"formatos": lambda k, o: f"| {o['nombre']} | {str(o['ancho']) + '×' + str(o['alto']) if o['ancho'] else 'a mano'} | {o['lema']} |",
                 "contenidos": lambda k, o: f"| {o['nombre']} | {o['lema']} |",
                 "tonos": lambda k, o: f"| {o['nombre']} | {o['lema']} |",
                 "plataformas": lambda k, o: f"| {o['nombre']}{' (la principal)' if o['principal'] else ''} | "
                                             f"{ {'api': 'automática (pronto)', 'borrador': 'como borrador', 'manual': 'copiar y pegar'}[o['publicar']] } | {o['lema']} |"}[que]
        cab = {"formatos": "| Formato | Tamaño | Para |\n|---|---|---|", "contenidos": "| Contenido | De qué va |\n|---|---|",
               "tonos": "| Tono | Cómo suena |\n|---|---|", "plataformas": "| Plataforma | Publicación | Nota |\n|---|---|---|"}[que]
        return cab + "\n" + "\n".join(filas(k, o) for k, o in cat[que].items())
    m = re.match(r"^(.+?\.md)\s*§\s*(.+)$", que)
    if m:
        return _seccion(m.group(1).strip(), m.group(2).strip())
    raise LookupError(f"marca desconocida: {{{{{que}}}}}")


def _seccion(fichero: str, titulo: str) -> str:
    """Una sección de un markdown del repositorio: desde su título hasta el siguiente de su nivel o de uno más alto. Sus
    títulos bajan de nivel para que encajen dentro de la página (su título pasa a ser ###)."""
    if ".." in fichero or not fichero.startswith(CITABLES):
        raise LookupError(f"{fichero} no se puede citar desde la ayuda")
    ruta = RAIZ / fichero
    if not ruta.is_file():
        raise LookupError(f"no existe {fichero}")
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    ini, nivel = None, 0
    for i, l in enumerate(lineas):
        m = re.match(r"^(#{1,6})\s+(.*)", l)
        if m and m.group(2).strip().lower().startswith(titulo.lower()):
            ini, nivel = i, len(m.group(1))
            break
    if ini is None:
        raise LookupError(f"{fichero} ya no tiene una sección «{titulo}»")
    fin = len(lineas)
    for j in range(ini + 1, len(lineas)):
        m = re.match(r"^(#{1,6})\s", lineas[j])
        if m and len(m.group(1)) <= nivel:
            fin = j
            break
    trozo = lineas[ini:fin]
    baja = 3 - nivel
    trozo = [re.sub(r"^(#{1,6})", lambda x: "#" * min(6, len(x.group(1)) + baja), l) if re.match(r"^#{1,6}\s", l) else l for l in trozo]
    return "\n".join(trozo) + f"\n\n*De `{fichero}`.*"


# ------------------------------------------------------------------------------------------------ markdown → HTML

def _en_linea(t: str) -> str:
    t = html.escape(t, quote=False)
    codigos: list[str] = []
    t = re.sub(r"`([^`]+)`", lambda m: codigos.append(m.group(1)) or f"\x00{len(codigos) - 1}\x00", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)

    def enlace(m):
        texto, destino = m.group(1), html.unescape(m.group(2)).strip()
        if destino.startswith("#/"):                       # una pantalla del panel
            return f'<a href="{html.escape(destino)}">{texto}</a>'
        if re.match(r"https://", destino):
            return f'<a href="{html.escape(destino)}" target="_blank" rel="noopener noreferrer">{texto}</a>'
        return f"{texto} (<code>{html.escape(destino)}</code>)"          # un fichero del repositorio: se nombra
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", enlace, t)
    return re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{codigos[int(m.group(1))]}</code>", t)


def a_html(md: str) -> tuple[str, list[dict]]:
    """(el HTML, [{nivel, id, titulo}]). Un título puede llevar su ancla al final: «## Título{#mi-ancla}»."""
    salida, secciones, usadas = [], [], set()
    lineas = md.splitlines()
    i = 0

    def id_de(titulo: str, propio: str | None) -> str:
        base = propio or ancla(titulo)
        k, n = base, 2
        while k in usadas:
            k, n = f"{base}-{n}", n + 1
        usadas.add(k)
        return k

    while i < len(lineas):
        l = lineas[i]
        if not l.strip():
            i += 1
            continue
        if l.startswith("```"):
            j = i + 1
            while j < len(lineas) and not lineas[j].startswith("```"):
                j += 1
            salida.append("<pre><code>" + html.escape("\n".join(lineas[i + 1:j])) + "</code></pre>")
            i = j + 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*?)(?:\{#([a-z0-9-]+)\})?\s*$", l)
        if m:
            n, titulo = len(m.group(1)), m.group(2).strip()
            k = id_de(titulo, m.group(3))
            secciones.append({"nivel": n, "id": k, "titulo": re.sub(r"[*`]", "", titulo)})
            salida.append(f'<h{n} id="{k}">{_en_linea(titulo)}</h{n}>')
            i += 1
            continue
        if l.startswith("|") and i + 1 < len(lineas) and re.match(r"^\|[\s:|-]+\|?\s*$", lineas[i + 1]):
            celdas = lambda x: [c.strip() for c in x.strip().strip("|").split("|")]       # noqa: E731
            cab = celdas(l)
            j, filas = i + 2, []
            while j < len(lineas) and lineas[j].startswith("|"):
                filas.append(celdas(lineas[j]))
                j += 1
            salida.append('<div class="tabla"><table><thead><tr>' + "".join(f"<th>{_en_linea(c)}</th>" for c in cab) + "</tr></thead><tbody>"
                          + "".join("<tr>" + "".join(f"<td>{_en_linea(c)}</td>" for c in f) + "</tr>" for f in filas) + "</tbody></table></div>")
            i = j
            continue
        if re.match(r"^\s*([-*]|\d+\.)\s", l):
            ordenada = bool(re.match(r"^\s*\d+\.", l))
            items, j = [], i
            while j < len(lineas) and (re.match(r"^\s*([-*]|\d+\.)\s", lineas[j]) or (lineas[j].startswith("  ") and lineas[j].strip() and items)):
                if re.match(r"^\s*([-*]|\d+\.)\s", lineas[j]):
                    items.append(re.sub(r"^\s*([-*]|\d+\.)\s+", "", lineas[j]))
                else:
                    items[-1] += " " + lineas[j].strip()
                j += 1
            lis = []
            for it in items:
                m2 = re.search(r"\{#([a-z0-9-]+)\}", it)
                ida = f' id="{id_de("", m2.group(1))}"' if m2 else ""
                lis.append(f"<li{ida}>{_en_linea(re.sub(r'{#[a-z0-9-]+}', '', it))}</li>")
            etiqueta = "ol" if ordenada else "ul"
            salida.append(f"<{etiqueta}>" + "".join(lis) + f"</{etiqueta}>")
            i = j
            continue
        if l.startswith(">"):
            j, trozo = i, []
            while j < len(lineas) and lineas[j].startswith(">"):
                trozo.append(lineas[j].lstrip("> "))
                j += 1
            salida.append("<blockquote>" + _en_linea(" ".join(trozo)) + "</blockquote>")
            i = j
            continue
        j, trozo = i, []
        while j < len(lineas) and lineas[j].strip() and not re.match(r"^(#{1,6}\s|```|\||>|\s*([-*]|\d+\.)\s)", lineas[j]):
            trozo.append(lineas[j].strip())
            j += 1
        if j == i:                                    # una línea que parece otra cosa y no lo es (un «|» suelto): párrafo
            trozo, j = [l.strip()], i + 1
        salida.append("<p>" + _en_linea(" ".join(trozo)) + "</p>")
        i = j
    return "\n".join(salida), secciones
