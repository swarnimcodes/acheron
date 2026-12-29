#!/bin/sh
# Pointer lock, as games use it: the pointer stays put and movement is still reported.
# Usage: test/pointer.sh OUTPUT_DIR
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
{
	# Over the window first, so that it has the pointer when it asks to lock it.
	echo "sleep 1.5"
	echo "move 640 360"
	echo "rel 1 1"
	echo "sleep 3"
	# Four moves of 3000 pixels, far past the edge of any window: a free pointer would stop.
	for _ in 1 2 3 4; do echo "rel 3000 0"; echo "sleep 0.2"; done
	echo "sleep 6"
	echo "mods 65"
	echo "key 18"
	echo "mods 0"
} > "$out/script"
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG=/dev/null WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 \
	timeout 40 "$here/../acheron" \
	--start "SDL_VIDEODRIVER=wayland WAYLAND_DEBUG=1 python3 -I $here/grab.py 7 > $out/grab.log 2> $out/wayland.log" \
	--start "sleep 0.5; python3 -I $here/drive.py $out/script > $out/drive.log 2>&1" > "$out/acheron.log" 2>&1
echo "acheron exit: $?"
cat "$out/grab.log" "$out/drive.log"
grep -oE 'zwp_(locked|confined)_pointer[^(]*\((|[^)]*)\)|lock_pointer\([^)]*\)' "$out/wayland.log" | head
echo "relative events: $(grep -c 'zwp_relative_pointer.*relative_motion' "$out/wayland.log")"
