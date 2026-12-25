"use strict";
/* El modo claro u oscuro del panel. Va en <head> y sin `defer`, antes de que se pinte nada: así no hay un parpadeo del modo
   equivocado al abrir. Pone <html data-tema="claro|oscuro"> (los colores de cada modo, en los tokens de app.css :root).
   La elección se guarda en este navegador: «sistema» (lo que diga el dispositivo, y cambia con él), «claro» u «oscuro».
   app.js la cambia con TEMA.pon(…) desde el botón de la barra de arriba. */
(function () {
  const CLAVE = "fabrica-tema";
  const claro = matchMedia("(prefers-color-scheme: light)");
  const pref = () => { try { return localStorage.getItem(CLAVE) || "sistema"; } catch { return "sistema"; } };
  const aplica = () => {
    const p = pref(), t = p === "sistema" ? (claro.matches ? "claro" : "oscuro") : p;
    document.documentElement.dataset.tema = t;
    // el color de la barra del sistema (el móvil, la app instalada), el del fondo del modo que manda
    document.querySelectorAll('meta[name="theme-color"]').forEach((m) => { m.content = t === "claro" ? "#f6f3ec" : "#0d1117"; m.removeAttribute("media"); });
    document.dispatchEvent(new CustomEvent("fabrica:tema", { detail: { pref: p, tema: t } }));
  };
  claro.addEventListener("change", () => { if (pref() === "sistema") aplica(); });
  window.TEMA = {
    pref,
    actual: () => document.documentElement.dataset.tema,
    pon(p) {
      try { if (p === "sistema") localStorage.removeItem(CLAVE); else localStorage.setItem(CLAVE, p); } catch { /* sin almacenamiento: solo ahora */ }
      aplica();
    },
  };
  aplica();
})();
