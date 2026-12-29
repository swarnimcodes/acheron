#!/bin/sh
# acheron in a window inside another acheron. The inner one gets the keyboard an outer
# compositor gives, so this is where keymaps built from the config are tested.
# Usage: test/nested.sh OUTPUT_DIR
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
mkdir "$out/conf"
echo "gap 4" > "$out/conf/config"
cat > "$out/script" <<SCRIPT
sleep 4
# h, i, Return.
key 35
key 23
key 28
sleep 0.5
shot $out/1-nested.png
# The same keys under Dvorak are d, c.
run printf 'keyboard_layout us\nkeyboard_variant dvorak\n' > $out/conf/config
sleep 1
key 35
key 23
key 28
sleep 0.5
# Resize the inner window by making it fullscreen outside: its screen must follow.
run WAYLAND_DISPLAY=\$(cat $out/display) wlr-randr > $out/before.txt
mods 64
key 33
mods 0
sleep 1
run WAYLAND_DISPLAY=\$(cat $out/display) wlr-randr > $out/after.txt
# Close the inner window with the outer's Super+Q: the inner acheron must exit.
mods 64
key 16
mods 0
sleep 2
run cp $out/inner.exit $out/closed.exit
mods 65
key 18
mods 0
SCRIPT
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG=/dev/null WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 \
	timeout 40 "$here/../acheron" \
	--start "env -u DISPLAY -u WLR_LIBINPUT_NO_DEVICES WLR_BACKENDS=wayland ACHERON_MOD=alt ACHERON_CONFIG=$out/conf/config $here/../acheron --start 'foot sh -c \"echo \\\$WAYLAND_DISPLAY > $out/display; cat > $out/typed.txt\"' > $out/inner.log 2>&1; echo \$? > $out/inner.exit" \
	--start "sleep 0.5; python3 -I $here/drive.py $out/script > $out/drive.log 2>&1" > "$out/acheron.log" 2>&1
echo "acheron exit: $?"
echo "typed: $(tr '\n' ' ' < "$out/typed.txt" 2>/dev/null)"
grep -hE '^acheron:|XKB|assert|trap' "$out/inner.log" | head -5
cat "$out/drive.log"
echo "inner screen: $(grep current "$out/before.txt" | xargs), then $(grep current "$out/after.txt" | xargs)"
echo "inner exit after its window closed: $(cat "$out/closed.exit" 2>/dev/null || echo still running)"

# The host ending with the inner window still open.
printf 'sleep 3\nmods 65\nkey 18\nmods 0\n' > "$out/quit"
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG=/dev/null WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 \
	timeout 40 "$here/../acheron" \
	--start "env -u DISPLAY -u WLR_LIBINPUT_NO_DEVICES WLR_BACKENDS=wayland ACHERON_CONFIG=/dev/null $here/../acheron > $out/inner2.log 2>&1; echo \$? > $out/inner2.exit" \
	--start "sleep 0.5; python3 -I $here/drive.py $out/quit" > "$out/acheron2.log" 2>&1
sleep 2
echo "inner exit after its host ended: $(cat "$out/inner2.exit" 2>/dev/null || echo still running)"
