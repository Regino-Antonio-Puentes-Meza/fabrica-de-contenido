---
name: dev-motor
description: Solo para cambiar el código de la fábrica (no para hacer vídeos). Cómo se cambia el motor de render (motor/src, motor/kit, motor/API.md) sin romper los vídeos de antes, comparando con las imágenes de referencia, cuidando que el fotograma sea repetible y midiendo lo que cuesta el render. Úsala al mejorar el acabado, añadir piezas, el estilo 3D o cualquier cosa del motor.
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

## Las tres comprobaciones

1. **Imágenes de referencia**: 12 fotos de la demo del motor (tres platós, día y noche, multitud, efectos, once expresiones),
   guardadas en `motor/referencias/<acabado>/`. Se pintan por software y sin alquilar nada (en Windows, desde WSL):
   ```
   python herramientas/referencias.py comparar clasico --ahora     # la referencia contra el motor de ahora: PSNR y hoja
   python herramientas/referencias.py hacer --acabado pulido       # las de un acabado nuevo (la demo con acabado: 'pulido')
   python herramientas/referencias.py comparar clasico pulido      # las dos, lado a lado
   ```
   El 3D tiene las suyas (`--acabado 3d`), y el «3D detallado» (`--acabado detallado`). **Compara los cuatro**: lo que se toca para uno se cuela en otro. La hoja queda en `motor/referencias/comparaciones/` (no va al repositorio): **mírala**. Un cambio que no buscaba cambiar
   la imagen no debe cambiarla (PSNR «igual» o más de 40); si la cambia a propósito, rehaz la referencia (`hacer`) en el mismo
   commit.
2. **Repetible**: el mismo fotograma dos veces sale igual, byte a byte (`python herramientas/referencias.py repetir`; lo
   corre la prueba `prueba_motor_referencias`). El render se reparte entre máquinas: cualquier ruido (oclusión, partículas,
   tramas) lleva semilla fija por fotograma, nunca `Math.random()` ni el reloj.
3. **Coste**: mide los segundos por fotograma del vídeo de prueba en vast.ai, antes y después. Límites del plan: «pulido» no
   más de 1,3 veces el clásico; 3D no más de 1,5.

## Después

- `motor/API.md` al día (es lo que leen el director y los subagentes), con sus trampas.
- Las pruebas: `python panel/pruebas/todas.py` (skill `dev-pruebas`) y la revisión antes del commit (`dev-revision`).
