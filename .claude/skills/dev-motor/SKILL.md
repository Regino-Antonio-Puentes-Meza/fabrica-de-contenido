---
name: dev-motor
description: Solo para cambiar el código de la fábrica (no para hacer vídeos). Cómo se cambia el motor de render (motor/src, motor/kit, motor/API.md) sin romper los vídeos de antes, cuidando que el fotograma sea repetible y midiendo lo que cuesta el render. Úsala al mejorar el acabado, añadir piezas, el estilo 3D o cualquier cosa del motor.
---

# Cambiar el motor

Si te han pedido hacer o corregir un vídeo, no es la tuya: usa `short-animado` (y un vídeo nunca toca `motor/`).

## Lo que hay que saber antes

- Cada vídeo lleva **su copia** del motor en `escena/motor/`. Cambiar `motor/` solo afecta a los vídeos nuevos. No hace falta
  mantener compatibilidad con los vídeos viejos, pero sí con **la API de las historias** (`motor/API.md`): una historia escrita
  ayer tiene que seguir funcionando con el motor de hoy.
- Lo nuevo entra **detrás de una opción** (`acabado`, `estilo`…) con el valor de antes por defecto hasta que el dueño lo
  apruebe.
- `motor/VERSIONES.md`: una línea por cambio que se note en la imagen.
- **Rehacer una pieza del kit para el decorado blando** (fieltro y liso): en `motor/kit/blandas.js`, con `rehacer('<pieza>', …)`, el mismo nombre y las mismas opciones; la de siempre no
  se toca. Su origen va en `motor/kit/origenes.json` (desde cero, o heredada de un objeto de «3D realista», que se lee y no se modifica): la prueba falla si falta.
  Cuáles tocan y en qué orden, en `docs/PLAN-ESCENARIOS.md` § 2.

## Las tres comprobaciones

1. **Mirar el antes y el después**: fotos de la demo (`motor/demo/`) con `herramientas/fotos.py`, antes y después del cambio, en
   clásico, pulido y 3D, y con los tres decorados: lo que se toca para uno se cuela en otro. Un cambio que no buscaba cambiar la imagen no debe cambiarla.
2. **Repetible**: el mismo fotograma dos veces sale igual, byte a byte (`python herramientas/repetible.py`; lo
   corre la prueba `prueba_motor_repetible`). El render se reparte entre máquinas: cualquier ruido (oclusión, partículas,
   tramas) lleva semilla fija por fotograma, nunca `Math.random()` ni el reloj.
3. **Coste**: mide los segundos por fotograma del vídeo de prueba en vast.ai, antes y después. Límites del plan: «pulido» no
   más de 1,3 veces el clásico; 3D no más de 1,5.

## Después

- `motor/API.md` al día (es lo que leen el director y los subagentes), con sus trampas.
- Las pruebas: `python panel/pruebas/todas.py` (skill `dev-pruebas`) y la revisión antes del commit (`dev-revision`).
