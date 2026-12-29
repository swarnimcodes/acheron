#!/bin/sh
# Locks the screen with swaylock, checks nothing gets through, and unlocks.
# Usage: test/lock.sh OUTPUT_DIR
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
cat > "$out/script" <<SCRIPT
sleep 3
shot $out/1-before.png
run swaylock -e -c 336699 > $out/swaylock.log 2>&1 & echo \$! > $out/pid
sleep 2
shot $out/2-locked.png
# Typing, clicking and a binding. None may reach the terminal or open one. The lock screen
# must never try a password, since repeated failures lock the account: Escape empties what
# was typed, and -e makes the Return in Super+Return do nothing on an empty one.
key 35
key 23
key 1
click 300 300
mods 64
key 28
mods 0
sleep 1
shot $out/3-still-locked.png
run kill -USR1 \$(cat $out/pid)
sleep 2
shot $out/4-unlocked.png
key 24
key 28
sleep 0.5
# A lock screen that dies must leave the screen locked, and a new one must be able to unlock it.
run swaylock -c 336699 >> $out/swaylock.log 2>&1 & echo \$! > $out/pid
sleep 2
run kill -9 \$(cat $out/pid)
sleep 1
key 30
key 28
shot $out/5-crashed.png
run swaylock -c 884422 >> $out/swaylock.log 2>&1 & echo \$! > $out/pid
sleep 2
shot $out/6-relocked.png
run kill -USR1 \$(cat $out/pid)
sleep 1
key 48
key 28
sleep 0.5
mods 65
key 18
mods 0
SCRIPT
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG=/dev/null WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 TERMINAL=foot \
	timeout 60 "$here/../acheron" \
	--start "foot sh -c 'echo SECRET DOCUMENT; cat > $out/typed.txt'" \
	--start "sleep 1; python3 -I $here/drive.py $out/script > $out/drive.log 2>&1" > "$out/acheron.log" 2>&1
echo "acheron exit: $?"
# Only what was typed while unlocked: "o" after the first unlock and "b" after the second.
echo "typed: $(tr '\n' ' ' < "$out/typed.txt")"
cat "$out/drive.log" "$out/swaylock.log"
