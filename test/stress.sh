#!/bin/sh
# Idle and busy CPU, memory, and many windows opening and closing. Usage: test/stress.sh OUTPUT_DIR
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG=/dev/null WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 \
	"$here/../acheron" --start "echo \$WAYLAND_DISPLAY > $out/display" > "$out/acheron.log" 2>&1 &
pid=$!
for i in $(seq 100); do [ -s "$out/display" ] && break; sleep 0.05; done
export WAYLAND_DISPLAY=$(cat "$out/display")
unset DISPLAY
ticks() { awk '{print $14 + $15}' /proc/$pid/stat; }
report() { echo "$1: $(( ($(ticks) - $2) * 100 / $(getconf CLK_TCK) * 10 / $3 )) ms of CPU per second, memory $(grep VmRSS /proc/$pid/status | awk '{print $2}') kB"; }
sleep 2
a=$(ticks); sleep 5; report "idle, nothing open" $a 5
foot sh -c 'sleep 60' & f=$!
sleep 1.5
a=$(ticks); sleep 5; report "idle, one terminal" $a 5
kill $f; wait $f 2>/dev/null
foot sh -c 'while :; do seq 200; done' & f=$!
sleep 1.5
a=$(ticks); sleep 5; report "one terminal printing flat out" $a 5
kill $f; wait $f 2>/dev/null
for round in 1 2 3 4 5; do
	pids=""
	for i in $(seq 12); do foot sh -c 'sleep 30' 2>/dev/null & pids="$pids $!"; done
	sleep 1.5
	# Some close politely, some are killed outright.
	n=0; for p in $pids; do n=$((n + 1)); if [ $((n % 2)) = 0 ]; then kill -9 $p; else kill $p; fi; done
	wait $pids 2>/dev/null
	sleep 0.3
	echo "round $round: compositor $(kill -0 $pid 2>/dev/null && echo alive || echo DEAD), memory $(grep VmRSS /proc/$pid/status | awk '{print $2}') kB"
done
kill $pid; wait $pid 2>/dev/null
grep -iE 'trap|assert|abort|segfault' "$out/acheron.log" || echo "no traps or assertions"
