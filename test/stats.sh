#!/bin/sh
# The performance overlay on a hidden display: idle, busy, clicked through, and off again.
# Needs foot and grim. Usage: test/stats.sh OUTPUT_DIR
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
cat > "$out/script" <<SCRIPT
sleep 3
mods 65
key 33
mods 0
sleep 3
shot $out/1-idle.png
# A click under the overlay reaches the window there, which then gets the typing: focus
# goes to the left window first, so that it has to move back.
click 300 300
sleep 0.3
click 1200 50
sleep 0.3
key 24
key 28
# Something that redraws constantly.
run foot sh -c 'while :; do date +%N; sleep 0.005; done' >/dev/null 2>&1 &
sleep 4
shot $out/2-busy.png
mods 65
key 33
mods 0
sleep 1.5
shot $out/3-off.png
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
