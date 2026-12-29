#!/bin/sh
# The config file: read at startup, and again when saved. Usage: test/config.sh OUTPUT_DIR
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
mkdir "$out/conf"
cat > "$out/conf/config" <<CONF
gap 40
border 8
border_focused #ff0000
bind mod+p spawn echo first >> $out/spawned.txt
this line is wrong
CONF
cat > "$out/script" <<SCRIPT
sleep 3
shot $out/1-start.png
mods 64
key 25
mods 0
sleep 0.5
# Saved the way editors do: written beside it and moved into place.
run printf 'gap 0\nborder 4\nborder_focused #00ff00\nbind mod+p spawn echo second >> $out/spawned.txt\n' > $out/conf/new && mv $out/conf/new $out/conf/config
sleep 1
shot $out/2-reloaded.png
mods 64
key 25
mods 0
sleep 0.5
mods 65
key 18
mods 0
SCRIPT
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG="$out/conf/config" WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 \
	timeout 40 "$here/../acheron" \
	--start "foot sh -c 'echo ONE; sleep 30'" \
	--start "sleep 1; foot sh -c 'echo TWO; sleep 30'" \
	--start "sleep 1; python3 -I $here/drive.py $out/script > $out/drive.log 2>&1" > "$out/acheron.log" 2>&1
echo "acheron exit: $?"
echo "spawned: $(tr '\n' ' ' < "$out/spawned.txt")"
grep '^acheron:' "$out/acheron.log"
cat "$out/drive.log"
