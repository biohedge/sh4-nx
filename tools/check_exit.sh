#!/bin/sh
# Проверка выхода через главное меню в Linux. Запуск из корня проекта.
set -eu
docker run --rm --cap-add=SYS_PTRACE -v "$PWD:/src:ro" -v "${GAME:-$PWD/build/test-sd/switch/sh4-nx}:/game:ro" \
  -e SH4_KEYS='14:Return,21:Up,22:Return,24:Up,25:Return' -e SDL_AUDIODRIVER=dummy sh4nx-linux sh -ec '
  mkdir -p /tmp/game/save
  cd /tmp/game
  for f in sh4.exe sh4_caps.dat input.ini data demo movie sound; do ln -s "/game/$f" .; done
  printf "resolution=640x480\nfmv=0\n" > sh4.ini
  timeout 40 xvfb-run -a gdb -q -batch -x /src/tools/check_exit.gdb /src/build/linux/sh4'
