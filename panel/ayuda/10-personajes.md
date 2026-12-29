# Personajes

En cada vídeo hay dos clases de personajes. Los **principales** son fijos: Key, Regi y los que guardes tienen siempre la
misma cara, la misma piel, el mismo pelo, la misma altura y la misma voz. A los **demás** los inventa el director para esa historia. La
galería está en la pantalla [Personajes](#/personajes).

**Los principales son opcionales.** Si no eliges a ninguno, ni en el perfil ni en el Estudio, no sale ninguno: con «unos trabajadores en
el tren», el director se inventa a los trabajadores.

## Ponerlos en un vídeo

- **En el Estudio**, el botón **Personajes principales** enseña la galería: marca los que salen (hasta 6). Valen para todas
  las ideas que mandes a la vez.
- **En el perfil del canal** (Configuración → Contenido y tono), los que marques salen en todos sus vídeos, también en los
  programados. En el Estudio se pueden cambiar para un vídeo.
- **Si la idea los nombra** («Key y Regi van al mercado») y no los marcaste, el director lo sabe y los usa igual.

El vídeo se lleva una copia: si después cambias o eliminas al personaje, los vídeos ya creados no cambian.

## Qué cambia y qué no

| Cambia con cada escena | No cambia nunca solo |
|---|---|
| La ropa: la de su vestuario o la que pida el guion | La cara: ojos, nariz, boca y mandíbula |
| La expresión, los gestos y lo que hace | El tono de piel |
| El pelo suelto o recogido, con gorra, mojado o seco | El corte y el color del pelo |
| El barro, el agua o el polvo que lleve encima | La complexión y la altura |
| El tono con el que habla: susurro, risa, sorpresa | Su voz en cada idioma |

El corte y el color del pelo se pueden pedir para un vídeo, si la idea lo dice con todas las letras.

## Su voz

Cada principal tiene **una voz por idioma**, porque la de un acento no vale para todos. En su ficha se ve cuál lleva, se oye (el
triángulo toca la muestra de Cartesia, que no gasta) y se cambia: primero salen las que mejor le van, con el porqué, y
debajo todas las demás.

- La primera vez que habla en un idioma sin voz, se le busca una parecida y se queda como **propuesta de la fábrica**, hasta
  que pulses **Confirmar** o elijas otra.
- Una voz de otro sexo se puede elegir, pero lo pregunta antes.
- Si Cartesia retira su voz, se le busca una equivalente y se avisa.
- Cambiarle la voz no toca su cara ni su retrato, y los vídeos ya grabados no cambian.

## ¿Guardar como personaje principal?

Cada personaje nuevo hace esa pregunta una vez, en la pantalla Personajes o al elegirlo en el Estudio:

- **Sí**: se le pone nombre (se sugiere uno) y voz (se propone la que mejor le va), queda congelado tal como está y entra en
  la galería.
- **No**: solo vale para el vídeo o la escena en la que sale, y no se vuelve a preguntar por él.

Los nuevos llegan de tres sitios: los que creas con una frase («mujer de 60 años, pelo rizado blanco, gafas y abrigo
verde»), los que haces [desde una foto](#/ayuda/personajes/desde-una-foto) y los que salen en las escenas de 3D realista.

Mientras no lo guardes se puede **corregir con palabras**: «la nariz un poco más ancha», «los ojos menos juntos», «piel más
clara», «sin gafas», «pelo por los hombros», «barba corta canosa», «moño alto». Comparar («más», «menos», «un poco más», «mucho más») suma o quita sobre lo que
tiene, así que se puede repetir hasta que quede bien. Cada corrección se puede **deshacer**.

## Desde una foto

El botón **Desde una foto** está en la pantalla Personajes y en el menú de personajes del Estudio.

1. Elige de 1 a 4 fotos **de la misma persona**. La mejor es de frente, con luz y la cara despejada; una de perfil ayuda con la
   nariz y el mentón. Marca que tienes permiso para usarlas.
2. Claude lee la forma de la cara, la piel, los ojos, el pelo, la barba y la complexión, y sale un personaje **semirrealista que se le
   parece**. No es una copia: es un dibujo en 3D hecho con esos rasgos.
3. Se ve su retrato al lado de la foto. Corrígelo con palabras, o pulsa **Compararlo otra vez con la foto**: Claude busca lo
   que no se parece y lo ajusta.
4. Decide si se guarda como principal, con qué nombre y con qué voz.

**Qué pasa con la foto.** Se envía a Claude (Anthropic) con tu cuenta, y esta fábrica no la guarda: ni en el disco, ni en la ficha, ni
en los registros. Antes de salir de tu navegador se achica y pierde sus metadatos, también el sitio donde se hizo. Al
cerrar la ventana se olvida. Lo que queda es el personaje: sus rasgos, en números, y una frase que lo describe.

**Qué fotos no valen.** Las de menores de edad, las de personas públicas, las de personajes conocidos y las que no dejan ver
bien una cara. Claude no intenta saber quién es: mira lo que hay alrededor, y tú confirmas que se puede usar. Leer una foto
gasta un poco del cupo de Claude, como pedir una idea.

## Cambiar, renombrar y eliminar

Pulsa un personaje de la galería. Se le puede cambiar el nombre (las escenas que decían el de antes siguen valiendo), la
descripción que lee el director, su vestuario y, con una frase, cómo es de base («pelo más corto»). Ese último cambio se
puede **deshacer**. Key y Regi se pueden eliminar y volver a traer; los demás, al eliminarlos, se pierden.

## El retrato

Tarda de uno a tres minutos. Si Blender está pintando un vídeo, el retrato pasa delante: el vídeo para entre dos fotogramas y
luego sigue por donde iba.

Lo hace Blender, y es tal como sale en los vídeos en **3D realista**: ahí la cara es la suya. Si este servidor no tiene Blender, se ve un dibujo con sus colores, y
los retratos se hacen en otro ordenador con `motor/taller/estudio/maestro.py`. En los vídeos en 2D y 3D salen dibujados, con
su piel, su pelo y su ropa; en **3D detallado**, con el modelo que más se les parece: ahí la cara es la del modelo.
