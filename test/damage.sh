#!/bin/sh
# Repainting only what changed must leave the same picture as repainting everything. At each
# step this takes a screenshot, has the whole screen painted again by reloading the config,
# takes another and compares: nothing else changes between the two. test/damage.sh DIR
set -u
dir=$1
here=$(dirname "$(readlink -f "$0")")
binary=${ACHERON:-$here/../acheron}
mkdir -p "$dir/conf"
printf 'mod super\ngap 8\nborder 2\ncorner_radius 14\nrepeat_delay 5000\n' > "$dir/conf/config"
# Terminals that only change when typed into.
client="foot -o cursor.blink=no cat"
check() {
	printf 'sleep 0.6\nshot %s/%s-part.png\nmods 65\nkey 19\nmods 0\nsleep 0.5\nshot %s/%s-full.png\n' "$dir" "$1" "$dir" "$1"
}
{
	echo 'sleep 3'
	for code in 30 31 32 28 33; do echo "key $code"; done
	echo 'move 300 300'; check 1
	echo 'mods 64'; echo 'key 36'; echo 'mods 0'
	for code in 34 35 36; do echo "key $code"; done
	check 2
	echo 'mods 64'; echo 'move 900 300'; echo 'press left'
	for x in 860 800 720 640 560 500 470; do echo "move $x 320"; done
	echo 'release left'; echo 'mods 0'
	for code in 37 38; do echo "key $code"; done
	echo 'move 200 500'; check 3
	for code in 30 31 28 32; do echo "key $code"; done
	echo 'mods 64'; echo 'key 36'; echo 'mods 0'
	check 4
	for code in 34 35; do echo "key $code"; done
	echo 'mods 65'; echo 'key 16'; echo 'mods 0'
	echo 'move 400 400'; check 5
	echo 'mods 65'; echo 'key 18'; echo 'mods 0'
} > "$dir/script"
env -u WAYLAND_DISPLAY -u DISPLAY WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 \
	ACHERON_CONFIG="$dir/conf/config" timeout 90 "$binary" \
	--start "$client" --start "sleep 0.7; $client" \
	--start "sleep 1.5; python3 -I $here/drive.py $dir/script >$dir/drive.log 2>&1" \
	> "$dir/acheron.log" 2>&1
echo "acheron exit: $?"
failed=0
for n in 1 2 3 4 5; do
	differ=$(magick compare -metric AE "$dir/$n-part.png" "$dir/$n-full.png" "$dir/$n-diff.png" 2>&1)
	echo "step $n: $differ pixels differ"
	case $differ in 0|"0 "*) ;; *) failed=1 ;; esac
done
grep -h 'wlroots is drawing' "$dir/acheron.log"
exit $failed
