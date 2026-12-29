#!/bin/sh
# Runs acheron on a hidden display and drives it. Needs foot and grim.
# Usage: test/session.sh OUTPUT_DIR   (an empty folder for screenshots and logs)
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
cat > "$out/script" <<SCRIPT
sleep 3
# Typing reaches the newest window: "hi" and Return.
key 35
key 23
key 28
shot $out/1-tiled.png
# Clicking the other one focuses it.
click 300 300
key 24
key 28
shot $out/2-clicked.png
# Super+Return opens a terminal, Super+Q closes it.
mods 64
key 28
mods 0
sleep 1.5
shot $out/3-three.png
mods 64
key 16
mods 0
sleep 0.8
# Fullscreen and back.
mods 64
key 33
mods 0
sleep 0.5
shot $out/4-fullscreen.png
mods 64
key 33
mods 0
# Send to workspace 2, then look at it.
mods 65
key 3
mods 0
shot $out/5-sent.png
mods 64
key 3
mods 0
shot $out/6-workspace2.png
mods 64
key 2
mods 0
sleep 0.5
# Super+drag floats and moves; the right button resizes.
move 600 300
mods 64
press left
move 700 380
move 780 420
release left
press right
move 880 500
release right
mods 0
shot $out/7-dragged.png
mods 65
key 18
mods 0
SCRIPT
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG=/dev/null WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 TERMINAL=foot \
	timeout 60 "$here/../acheron" \
	--start "foot sh -c 'echo ONE; cat > $out/one.txt'" \
	--start "sleep 1; foot sh -c 'echo TWO; cat > $out/two.txt'" \
	--start "sleep 1.5; python3 -I $here/drive.py $out/script > $out/drive.log 2>&1" \
	> "$out/acheron.log" 2>&1
echo "acheron exit: $?"
echo "one.txt: $(cat "$out/one.txt" 2>/dev/null)"
echo "two.txt: $(cat "$out/two.txt" 2>/dev/null)"
grep -v '^warn' "$out/acheron.log" | grep -v 'roundtrip\|^ *err\|^:' | head -20
cat "$out/drive.log"
