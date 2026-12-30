#!/bin/sh
# The command socket: state, actions, live settings and subscribing, on a hidden display.
# Needs foot and grim. Usage: test/socket.sh OUTPUT_DIR
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
acheron="$here/../acheron"
cat > "$out/client" <<CLIENT
sleep 2.5
"$acheron" msg subscribe > $out/events &
sub=\$!
"$acheron" msg state > $out/1-state
"$acheron" msg do view 3
"$acheron" msg do layout monocle
"$acheron" msg set gap 30
"$acheron" msg state > $out/2-state
"$acheron" msg activate Foot
sleep 0.3
"$acheron" msg state > $out/3-state
"$acheron" msg focus 1
"$acheron" msg close 1
sleep 0.8
"$acheron" msg state > $out/4-state
"$acheron" msg nonsense > $out/nonsense; echo \$? >> $out/nonsense
"$acheron" msg do quit
sleep 0.2
kill \$sub 2>/dev/null
CLIENT
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG=/dev/null WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 \
	timeout 40 "$acheron" \
	--start "foot sh -c 'printf \"\\033]0;first title\\007\"; sleep 30'" \
	--start "sleep 1; foot --app-id=second sh -c 'sleep 30'" \
	--start "sh $out/client > $out/client.log 2>&1" > "$out/acheron.log" 2>&1
echo "acheron exit: $?"
for f in 1-state 2-state 3-state 4-state nonsense; do echo "== $f"; grep -v '^workspace.*	0	bsp$' "$out/$f"; done
echo "updates to the subscriber: $(grep -c '^end' "$out/events")"
cat "$out/client.log"
