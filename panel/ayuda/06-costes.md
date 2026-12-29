# Costes y topes

Lo que cuesta un vídeo, en tres partes. La pantalla [Gasto](#/gasto) enseña lo de cada una.

## Claude: el cupo

Cada vídeo gasta del cupo de tu plan de Claude: Opus 5.5 y Opus 5.6 del semanal general; Fable 5.2, de su propio cupo. El
**esfuerzo del director** (bajo, medio o alto) cambia cuánto gasta: alto es lo de siempre; medio y bajo gastan menos y salen algo
más simples. Lo que gasta cada nivel es una estimación hasta que haya vídeos terminados con él. **Fable solo
entra en los planes Max**: con Pro solo se puede usar pagando aparte con créditos de uso, así que el panel lo desactiva y no
deja encargar ni lanzar un vídeo con él mientras la cuenta conectada sea Pro. El **tope del
cupo** (en [Configuración](#/configuracion) → Modelo y costes, o en [Ajustes](#/ajustes)) es hasta dónde puede llegar la
fábrica: por encima, ningún vídeo empieza y el que va espera. Si se llega a un límite de Claude (las 5 horas o el
semanal), el vídeo **no se pierde**: se queda en espera y sigue solo cuando vuelve el uso.

### Las dos ventanas de Claude

Claude tiene **dos límites a la vez**, y cada uno vuelve a cero por su cuenta, a horas distintas. El panel los enseña por
separado en «Te da para» y en [Gasto](#/gasto), cada uno con la suya:

- **Ventana de 5 horas**: la de corto plazo. Empieza a contar con tu primer mensaje y vuelve a cero cinco horas después, así
  que casi nunca cae en una hora en punto (si empezaste a las 8:40 p. m., vuelve a cero a la 1:40 a. m.).
- **Uso semanal**: el de tu plan. Se reinicia a una hora fija (por ejemplo, a la 1:00 a. m.). De este salen los «vídeos más»
  que caben.

Si en Claude ves una hora redondeada («la 1 a. m.») y aquí sale 1:40, no es un fallo: son estas dos ventanas distintas, y el
panel enseña el minuto exacto que le dice Claude.

## Cartesia: la voz

Se paga por caracteres locutados. Un vídeo de unos 58 s son unos 1.300 caracteres, y la fábrica locuta como mucho cuatro
veces por vídeo.

El **plan se detecta solo** y no hay que elegirlo: la API de Cartesia no tiene forma de decir cuál tienes contratado, pero sí
cuántos créditos te quedan, y el panel suma eso a lo que lleva gastado el ciclo. Si la suma se parece a un plan conocido (hasta
un 20 % de diferencia), ese es. Hace falta la **clave de administración** de Cartesia (en [Ajustes](#/ajustes), es opcional);
sin ella se cuenta el plan Pro. Si compras créditos aparte, la suma no cuadrará con ningún plan y entonces lo eliges a mano en
[Gasto](#/gasto), donde además se queda fijo.

## Vast.ai: las máquinas

Las fotos de prueba y el render se hacen en máquinas con tarjeta gráfica alquiladas por minutos: un vídeo normal gasta
céntimos. Hay dos topes:

- **El del día**, para toda la instalación: 6 $. Por encima no se alquila nada más hoy.
- **El de cada vídeo** (en el perfil, «Lo más que gasta un vídeo en máquinas»; 0 es sin tope propio). Si un vídeo llega,
  se para y su ficha te deja subirlo y seguir. Cuenta todo lo de ese vídeo, también la máquina de guardia que tiene sus
  fotos a punto, con el margen de lo que la factura suele salir más cara que lo apuntado.

Un vídeo en **3D realista** pintado en máquinas alquiladas cuesta más que uno normal, porque son varias a la vez (unas diez para un minuto):
alrededor de medio dólar uno de un minuto. Por eso siempre [pide permiso antes](#/ayuda/un-video), con el precio delante. Lo que permites cuenta también
para el tope del vídeo y para el del día.

Ninguna máquina se queda viva: cada sesión las apaga al acabar, y el panel repasa cada 5 minutos las que se hayan quedado
sin dueño.
