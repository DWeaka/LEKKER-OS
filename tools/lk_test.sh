#!/bin/bash
# Headless emulator test: run a ROM in DeSmuME under Xvfb, replay a script of inputs, save screenshots.
# usage: lk_test.sh <rom.nds> <outdir> "<script>"
# script: space-separated steps:
#   wait:<seconds>          key:<name>            hold:<name>:<seconds>
#   tap:<x>:<y>             (bottom-screen DS coords, 0..255 / 0..191)
#   drag:<x>:<y>:<x2>,<y2>  touch at x,y, slide to x2,y2, release
#   press:<x>:<y>:<secs>    hold the stylus down
#   shot:<name>             screenshot (256x384: top screen above bottom screen)
# Key names (DS button -> X key): A=x B=z X=s Y=a L=q R=w START=Return SELECT=Shift_R  d-pad=Up/Down/Left/Right
set -e
ROM="$1"; OUT="$2"; SCRIPT="$3"
mkdir -p "$OUT"
N=$((90 + RANDOM % 9))
while [ -e /tmp/.X$N-lock ]; do N=$((N + 1)); done
DISP=":$N"
Xvfb $DISP -screen 0 640x480x24 >/dev/null 2>&1 &
XPID=$!
sleep 1
export DISPLAY=$DISP
/usr/games/desmume-cli --disable-sound --nojoy=1 $DESMUME_EXTRA "$ROM" >/dev/null 2>&1 &
EPID=$!
sleep 3
WIN=$(xdotool search --onlyvisible --name . 2>/dev/null | head -1)
xdotool windowmove "$WIN" 0 0 2>/dev/null || true
xdotool windowfocus --sync "$WIN" 2>/dev/null || true
for step in $SCRIPT; do
  IFS=: read -r cmd a b c <<< "$step"
  case "$cmd" in
    wait) sleep "$a" ;;
    key) xdotool keydown "$a"; sleep 0.09; xdotool keyup "$a"; sleep 0.12 ;;
    hold) xdotool keydown "$a"; sleep "$b"; xdotool keyup "$a"; sleep 0.05 ;;
    tap) xdotool mousemove --window "$WIN" "$a" $((b + 192)); sleep 0.05; xdotool mousedown 1; sleep 0.09; xdotool mouseup 1; sleep 0.12 ;;
    press) xdotool mousemove --window "$WIN" "$a" $((b + 192)); xdotool mousedown 1; sleep "$c"; xdotool mouseup 1; sleep 0.05 ;;
    drag) IFS=, read -r x2 y2 <<< "$c"
          xdotool mousemove --window "$WIN" "$a" $((b + 192)); xdotool mousedown 1; sleep 0.08
          for k in 1 2 3 4 5 6; do
            xdotool mousemove --window "$WIN" $((a + (x2 - a) * k / 6)) $((b + 192 + (y2 - b) * k / 6)); sleep 0.03
          done
          sleep 0.05; xdotool mouseup 1; sleep 0.1 ;;
    shot) import -window "$WIN" "$OUT/$a.png" 2>/dev/null || import -window root "$OUT/$a.png" ;;
  esac
done
kill $EPID 2>/dev/null || true
kill $XPID 2>/dev/null || true
wait 2>/dev/null || true
ls "$OUT"
