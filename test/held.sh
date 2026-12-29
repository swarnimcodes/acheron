#!/bin/sh
# A key the compositor took as a shortcut, still held when focus moves, must not be reported as
# down to the window that gets the focus. Usage: test/held.sh OUTPUT_DIR
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
cat > "$out/script" <<SCRIPT
sleep 3
mods 64
down 16
sleep 1
up 16
mods 0
sleep 1
mods 65
key 18
mods 0
SCRIPT
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG=/dev/null WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 TERMINAL=foot \
	timeout 40 "$here/../acheron" \
	--start "WAYLAND_DEBUG=1 foot sh -c 'sleep 30' 2> $out/first.log" \
	--start "sleep 1; foot sh -c 'sleep 30'" \
	--start "sleep 1; python3 -I $here/drive.py $out/script > $out/drive.log 2>&1" > "$out/acheron.log" 2>&1
echo "acheron exit: $?"
# The last time the surviving window got the keyboard: an empty array is what it should say.
grep -E 'wl_keyboard[#@][0-9]+\.enter' "$out/first.log" | tail -1
