#!/bin/sh
# A screen is turned off and on again on a hidden display, and draws as before; what is typed
# meanwhile still arrives. Needs foot and grim. Usage: test/power.sh OUTPUT_DIR
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
cat > "$out/script" <<SCRIPT
sleep 2
shot $out/1-on.png
run python3 -I $here/power.py off
sleep 0.5
run timeout 2 grim $out/2-off.png || echo "no frame while off"
key 30
run python3 -I $here/power.py on
sleep 0.5
key 48
key 28
sleep 0.5
shot $out/3-again.png
mods 65
key 18
mods 0
SCRIPT
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG=/dev/null WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 \
	timeout 40 "$here/../acheron" \
	--start "foot sh -c 'echo ONE; cat > $out/one.txt; sleep 9'" \
	--start "sleep 1; python3 -I $here/drive.py $out/script > $out/drive.log 2>&1" \
	> "$out/acheron.log" 2>&1
echo "acheron exit: $?"
echo "typed: $(cat "$out/one.txt")"
grep '^acheron:' "$out/acheron.log"
cat "$out/drive.log"
