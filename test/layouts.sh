#!/bin/sh
# Layouts, direction keys, gap keys, the previous workspace, pointer focus, a float rule and a
# monitor rule, on a hidden display. Needs foot and grim. Usage: test/layouts.sh OUTPUT_DIR
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
printf 'gap 10\nfloat floater\nmonitor HEADLESS-1 1600x900 0,0\nworkspace_layout 3 monocle\n' > "$out/config"
# Each step types a letter into whichever window has the focus, and Return.
cat > "$out/script" <<SCRIPT
sleep 4
shot $out/1-bsp.png
# Mod+Space cycles to the next layout.
mods 64
key 57
mods 0
sleep 0.4
shot $out/2-tall.png
mods 64
key 31
mods 0
sleep 0.4
shot $out/3-scrolling.png
mods 64
key 50
mods 0
sleep 0.4
shot $out/4-monocle.png
# Back to tall. Mod+H goes left to the master, which gets an "a".
mods 64
key 20
key 35
mods 0
key 30
key 28
# Mod+Shift+L moves it right, out of the master's place.
mods 65
key 38
mods 0
sleep 0.4
shot $out/5-moved.png
# Wider gaps.
mods 64
key 13
key 13
key 13
key 13
mods 0
sleep 0.4
shot $out/6-gaps.png
# Workspace 2, then Mod+Tab back.
mods 64
key 3
key 15
mods 0
key 48
key 28
# drive.py counts in a 1280x720 screen. The pointer moved onto the top of the stack gives it the focus: a "c".
move 1200 120
move 1220 140
sleep 0.3
key 46
key 28
run foot --app-id=floater sh -c 'echo FLOATER; sleep 30' >/dev/null 2>&1 &
sleep 1.5
shot $out/7-float.png
mods 65
key 18
mods 0
SCRIPT
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG="$out/config" WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 TERMINAL=foot \
	timeout 60 "$here/../acheron" \
	--start "foot sh -c 'echo ONE; cat > $out/one.txt'" \
	--start "sleep 1; foot sh -c 'echo TWO; cat > $out/two.txt'" \
	--start "sleep 2; foot sh -c 'echo THREE; cat > $out/three.txt'" \
	--start "sleep 2.5; python3 -I $here/drive.py $out/script > $out/drive.log 2>&1" \
	> "$out/acheron.log" 2>&1
echo "acheron exit: $?"
for n in one two three; do echo "$n: $(tr '\n' ' ' < "$out/$n.txt")"; done
grep '^acheron:' "$out/acheron.log"
cat "$out/drive.log"
