#!/usr/bin/env bash
# La receta «blender» de las manos (manos.py pinta), en la máquina alquilada y como root: los fotogramas de /trabajo/tareas.txt,
# pintados con la tarjeta por kit/rueda.py a partir de los .blend de /trabajo/actos, que llegan todos juntos en actos.tar.zst. Quedan en /trabajo/pintado/<acto>/, de donde
# el cerebro se los va llevando mientras se pintan; en /trabajo/salida, solo los registros.
#   tareas.txt   una línea por acto: <acto> <lo que se le pasa a rueda.py>
#   cola.txt     lo que le toca, por orden: <acto> <fotogramas, separados por comas>. La trae el cerebro cada pocos segundos (manos.py) y la va cambiando
#                mientras se pinta: quita lo que hace otra máquina y pasa lo que a otra no le va a dar tiempo. «fin», cuando no va a llegar nada más
#   bash receta.sh prepara [estela] [roce] [estela,roce] [nada]
#                solo baja Blender y le prepara la tarjeta para esas clases de escena. Va aparte, mientras suben los actos
# Preparar la escena de cada fotograma es cosa del procesador, y pintarla, de la tarjeta: con un solo Blender, la tarjeta estaría
# parada media vida. Se abren los que quepan, y cada uno va cogiendo de la cola el siguiente que no tenga nadie.
# Con MPS (de NVIDIA) la usan a la vez en lugar de turnarse: un 11 % menos por fotograma, y hasta un 33 % con un procesador lento
# (29-12-2026). Donde no se pueda, sin él.
# Los fotogramas viajan en WebP sin pérdida, un tercio más ligeros: los convierte envia.py con el Python que trae Blender, cuando el cerebro viene a por ellos.
# Sale con 0 si están todos, con 3 si no ha podido preparar Blender, con 6 si Blender no ve la tarjeta y con 5 si faltan fotogramas.
set -uo pipefail
T="${TRABAJO:-/trabajo}"
S="$T/salida"; P="$T/pintado"
mkdir -p "$S" "$P"
VERSION=4.5.18
SUMA=1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad
DIR="blender-$VERSION-linux-x64"
B="${BLENDER:-/root/$DIR/blender}"
MODO=${1:-pinta}
MPS="$T/mps"
T0=$(date +%s)
paso() { echo "$1 $(( $(date +%s) - T0 ))s" >> "$S/tiempos.txt"; T0=$(date +%s); }

# libGL se baja suelta: con apt trae detrás el controlador que dibuja sin tarjeta (Mesa y LLVM), 41 MB de 45 que aquí no se usan. En tres de seis máquinas
# los servidores de Ubuntu daban 0,3 MB/s: de dos a cuatro minutos esperándolos, y pagando (29-12-2026)
paquetes() (
  export DEBIAN_FRONTEND=noninteractive
  cd /tmp || return
  apt-get update -y && apt-get install -y --no-install-recommends ca-certificates curl xz-utils libx11-6 libxi6 libxxf86vm1 libxfixes3 \
      libxrender1 libxkbcommon0 libsm6 libice6 libgomp1 && apt-get download libgl1 libglx0 libglvnd0 \
    && for d in libgl*.deb; do dpkg -x "$d" / || exit 1; done && ldconfig
)
baja() {  # Blender, que se va abriendo según llega (son 380 MB, y 1.200 abiertos). Si su suma no es la que toca, fuera
  local k
  for k in 1 2 3; do
    rm -rf "/root/$DIR" /root/abierto
    curl -fsSL "https://download.blender.org/release/Blender4.5/$DIR.tar.xz" | tee >(tar -xJ -C /root; echo $? > /root/abierto) | sha256sum > /root/suma
    until [ -s /root/abierto ]; do sleep 0.2; done
    grep -q "^$SUMA " /root/suma && [ "$(cat /root/abierto)" = 0 ] && return
    echo "el intento $k de bajar Blender no ha salido entero"
  done
  rm -rf "/root/$DIR"
}
instala() {
  [ -x "$B" ] && return
  paquetes > "$S/preparar.log" 2>&1 || echo "⚠ algún paquete no se instaló" >> "$S/preparar.log"
  paso paquetes
  baja >> "$S/preparar.log" 2>&1
  "$B" --version > /dev/null 2>&1 && return
  echo "⚠ a Blender le falta algo: libGL, con todo lo que trae" >> "$S/preparar.log"
  apt-get install -y --no-install-recommends libgl1 libegl1 >> "$S/preparar.log" 2>&1
}

juntos() {  # la tarjeta, para varios a la vez
  export CUDA_MPS_PIPE_DIRECTORY="$MPS" CUDA_MPS_LOG_DIRECTORY="$MPS-registro"
}
sueltos() {  # y otra vez por turnos
  echo quit | timeout 20 nvidia-cuda-mps-control >> "$S/preparar.log" 2>&1
  unset CUDA_MPS_PIPE_DIRECTORY CUDA_MPS_LOG_DIRECTORY
  rm -rf "$MPS"
}
calienta() {  # [clase de escena]…: bien si la tarjeta ha pintado todas
  local como
  for como in "$@"; do "$B" -b --factory-startup --python "$T/kit/rueda.py" -- "$S/tarjeta" --calienta "$como" > "$S/tarjeta-$como.log" 2>&1 9>&- & done
  wait
  rm -rf "$S/tarjeta"
  for como in "$@"; do grep -q "RUEDA lista, con OPTIX" "$S/tarjeta-$como.log" || return 1; done
}

# lo prepara uno; si el otro llega antes de que acabe, le espera
exec 9> "$T/preparando"
flock 9
if [ ! -e "$T/listo" ]; then
  instala
  "$B" --version > "$S/version.txt" 2>&1 9>&- || { echo "Blender no arranca en esta máquina"; tail -5 "$S/preparar.log" "$S/version.txt" 2>/dev/null; exit 3; }
  paso preparar
  PY=$(ls "$(dirname "$B")"/*/python/bin/python3.[0-9]* 2>/dev/null | head -1)      # si aquí no le va, no hay /trabajo/envia, y viajan como están
  if [ -n "$PY" ] && timeout 20 "$PY" "$T/envia.py" < /dev/null > /dev/null 2>> "$S/preparar.log" 9>&-; then
    printf '#!/bin/sh\nexec "%s" "%s"\n' "$PY" "$T/envia.py" > "$T/envia.medio" && chmod +x "$T/envia.medio" && mv "$T/envia.medio" "$T/envia"
  fi
  if [ "$MODO" = prepara ]; then
    shift
    mkdir -p "$MPS" "$MPS-registro"
    juntos
    nvidia-cuda-mps-control -d >> "$S/preparar.log" 2>&1 9>&- && calienta "$@" || { sueltos; calienta "$@"; }
    paso "calentar$([ -d "$MPS" ] || echo ", sin MPS")"
  fi
  touch "$T/listo"
fi
flock -u 9
exec 9>&-
[ "$MODO" = prepara ] && exit 0
T0=$(date +%s)                                               # lo que ha esperado aquí a que estuviera lista no es pintar: de lo que dice «pintar» aprende cuadrilla.py
[ -d "$MPS" ] && juntos
if [ -f "$T/actos.tar.zst" ]; then
  "$B" -b --factory-startup --python-exit-code 3 --python "$T/kit/rueda.py" -- "$T" --abre "$T/actos.tar.zst" > "$S/abrir.log" 2>&1 \
    || { echo "no se han podido abrir los actos"; tail -3 "$S/abrir.log"; exit 5; }
  rm -f "$T/actos.tar.zst"
  paso abrir
fi

# cuántos Blender a la vez: cada uno son unos 4 GB de memoria, 2,8 de la tarjeta y tres o cuatro hilos mientras prepara. El cuarto ya no gana
# nada, ni con un procesador rápido (1,50 s por fotograma con tres y 1,48 con cuatro) ni con uno lento (4,34 y 4,39)
VRAM=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits 2>/dev/null | head -1 | tr -dc 0-9)
W=$(( ${VRAM:-0} / 4000 )); M=$(( ${MAQ_RAM_GB:-16} / 6 )); H=$(( ${MAQ_HILOS:-8} / 4 ))
[ "$M" -lt "$W" ] && W=$M; [ "$H" -lt "$W" ] && W=$H; [ "$W" -gt 3 ] && W=3; [ "$W" -lt 1 ] && W=1
[ "${BLENDERS:-0}" -gt 0 ] && W=$BLENDERS
echo "$W Blender a la vez (${VRAM:-?} MB de tarjeta, ${MAQ_RAM_GB:-?} GB, ${MAQ_HILOS:-?} hilos)" | tee -a "$S/tiempos.txt"

sin_pintar() {  # [de-nadie]: de lo que dice ahora la cola, el acto de cada fotograma que no está; con «de-nadie», sin los que alguien tiene a medias
  local acto cuales n
  while read -r acto cuales; do
    for n in ${cuales//,/ }; do
      printf -v n %04d "$n"
      [ -e "$P/$acto/f$n.png" ] || { [ -n "${1:-}" ] && [ -e "$P/$acto/va$n" ]; } || echo "$acto"
    done
  done < "$T/cola.txt"
}

acabado() {  # ¿no va a llegar nada más? Lo dice la cola. Y si el cerebro lleva dos minutos sin traerla, es que ya no está: no se le espera, que esto se paga
  grep -qx fin "$T/cola.txt" || [ $(( $(date +%s) - $(stat -c %Y "$T/cola.txt") )) -gt 120 ]
}

trabaja() {  # <turno>: lo que vaya diciendo la cola
  local acto resto rc caidas=0
  until [ -e "$T/ciega" ] || [ -e "$T/caido" ]; do
    acto=$(sin_pintar de-nadie | head -1)
    if [ -z "$acto" ]; then
      acabado && return
      ls "$T"/abierto-* > /dev/null 2>&1 || rm -f "$P"/*/va*  # nadie pinta: lo que siga a medias es de uno que se cayó, y vuelve a estar libre
      sleep 1
      continue
    fi
    touch "$T/abierto-$1"
    resto=$(sed -n "s/^$acto //p" "$T/tareas.txt")
    # shellcheck disable=SC2086
    "$B" -b --factory-startup "$T/actos/$acto.blend" --python "$T/kit/rueda.py" -- "$P/$acto" --cola "$T/cola.txt" --turno "$1" --con-tarjeta $resto < /dev/null >> "$S/$acto-$1.log" 2>&1
    rc=$?
    rm -f "$T/abierto-$1"
    [ $rc = 6 ] && touch "$T/ciega"
    [ $rc = 0 ] || caidas=$(( caidas + 1 ))
    [ $caidas -lt 2 ] || touch "$T/caido"                    # una vez le pasa a cualquiera; dos, es que así no puede ser
  done
}

faltan() {  # cuántos no están, después de olvidar lo que quedó a medias
  rm -f "$P"/*/va*
  sin_pintar | wc -l
}

todos() {
  local k
  for k in $(seq 0 $(( W - 1 ))); do trabaja "$k" & done
  wait
}

for _ in $(seq 240); do [ -e "$T/cola.txt" ] && break; sleep 0.5; done
[ -e "$T/cola.txt" ] || { echo "no ha llegado qué hay que pintar"; exit 5; }
todos
if [ -d "$MPS" ] && { [ -e "$T/ciega" ] || [ "$(faltan)" -gt 0 ]; }; then      # si uno se cae, puede llevarse por delante a los demás
  echo "algo ha fallado con la tarjeta compartida: lo que falta, por turnos" | tee -a "$S/tiempos.txt"
  sueltos
  rm -f "$T/ciega" "$T/caido"
  todos
fi
grep -h "RUEDA con" "$S"/*-0.log 2>/dev/null | sort -u | tail -1
[ -e "$T/ciega" ] && { echo "Blender no ve la tarjeta de esta máquina"; exit 6; }
F=$(faltan)
if [ "$F" -gt 0 ]; then    # alguno se quedó por el camino (la memoria no daba para tantos): lo que falta, con uno solo
  echo "faltan $F: los repaso con un solo Blender" | tee -a "$S/tiempos.txt"
  rm -f "$T/caido"
  trabaja 0
  F=$(faltan)
fi
# hasta el último que pintó: lo que ha esperado después, por si otra le pasaba algo, no es pintar
ULTIMO=$(find "$P" -name 'f*.png' -printf '%T@\n' | sort -n | tail -1)
ULTIMO=${ULTIMO%.*}
echo "pintar ($(find "$P" -name 'f*.png' | wc -l) fotogramas) $(( ${ULTIMO:-$T0} - T0 ))s" >> "$S/tiempos.txt"
[ "$F" = 0 ] || { echo "faltan $F fotogramas"; tail -qn 4 "$S"/*-0.log; exit 5; }
echo "todo pintado"
