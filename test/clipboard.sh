#!/bin/sh
# Copy and paste between Wayland and X11 programs. Usage: test/clipboard.sh OUTPUT_DIR
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
cat > "$out/script" <<SCRIPT
sleep 6
run timeout 5 wl-paste > $out/pasted.txt 2>&1
mods 65
key 18
mods 0
SCRIPT
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG=/dev/null WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 \
	timeout 40 "$here/../acheron" \
	--start "wl-copy 'copied in Wayland'" \
	--start "sleep 1; GDK_BACKEND=x11 python3 -I $here/clipboard.py $out/x11.txt > $out/x11.log 2>&1" \
	--start "sleep 0.5; python3 -I $here/drive.py $out/script > $out/drive.log 2>&1" > "$out/acheron.log" 2>&1
echo "acheron exit: $?"
cat "$out/x11.txt"
echo "Wayland read: $(cat "$out/pasted.txt")"
