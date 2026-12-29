#!/bin/sh
# Two monitors; one is turned off and on again. Usage: test/hotplug.sh OUTPUT_DIR
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
cat > "$out/script" <<SCRIPT
sleep 3
shot $out/1-two.png
# Send the newest window to the second monitor's workspace.
mods 65
key 3
mods 0
shot $out/2-moved.png
run wlr-randr --output HEADLESS-2 --off
sleep 1
shot $out/3-off.png
run wlr-randr --output HEADLESS-2 --on
sleep 1
shot $out/4-on.png
run wlr-randr --output HEADLESS-1 --off --output HEADLESS-2 --off
sleep 1
run wlr-randr --output HEADLESS-1 --on
sleep 1
shot $out/5-both-off-then-one.png
mods 65
key 18
mods 0
SCRIPT
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG=/dev/null WLR_BACKENDS=headless WLR_HEADLESS_OUTPUTS=2 WLR_LIBINPUT_NO_DEVICES=1 TERMINAL=foot \
	timeout 60 "$here/../acheron" \
	--start "foot sh -c 'echo ONE; sleep 40'" \
	--start "sleep 1; foot sh -c 'echo TWO; sleep 40'" \
	--start "sleep 1.5; python3 -I $here/drive.py $out/script > $out/drive.log 2>&1" > "$out/acheron.log" 2>&1
echo "acheron exit: $?"
cat "$out/drive.log"
grep -iE 'assert|trap|segfault' "$out/acheron.log" || echo "no assertions"
