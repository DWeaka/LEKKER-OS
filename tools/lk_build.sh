#!/bin/bash
# Build a Lekker Studios game inside the devkitARM 20241104 rootfs (run as root in WSL Ubuntu).
# usage: lk_build.sh <game-folder-name> [clean]
set -e
GAME="$1"
ROOT=/opt/dkp-root
SRC="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p $ROOT/lekker $ROOT/proc $ROOT/dev
mountpoint -q $ROOT/proc || mount -t proc proc $ROOT/proc
mountpoint -q $ROOT/dev || mount --bind /dev $ROOT/dev
mountpoint -q $ROOT/lekker || mount --bind "$SRC" $ROOT/lekker
CMD="make -C /lekker/games/$GAME"
[ "$2" = "clean" ] && CMD="make -C /lekker/games/$GAME clean && $CMD"
chroot $ROOT /usr/bin/env -i HOME=/root TERM=xterm \
  DEVKITPRO=/opt/devkitpro DEVKITARM=/opt/devkitpro/devkitARM \
  PATH=/opt/devkitpro/tools/bin:/opt/devkitpro/devkitARM/bin:/usr/local/bin:/usr/bin:/bin \
  /bin/bash -c "$CMD 2>&1" | grep -v -E 'warning: This implementation of __sync_synchronize|specs=sync-|to specify exactly which barrier|cow-string-inst|LOAD segment with RWX|note: the message above' || true
test -f "$SRC/games/$GAME/$GAME.nds" && ls -la "$SRC/games/$GAME/$GAME.nds"
