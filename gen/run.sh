#!/bin/sh
# Regenerates sys/offsets.blood. Run after upgrading wlroots.
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
wayland-scanner server-header protocols/wlr-layer-shell-unstable-v1.xml "$out/wlr-layer-shell-unstable-v1-protocol.h"
for name in stable/xdg-shell/xdg-shell; do
	wayland-scanner server-header "/usr/share/wayland-protocols/$name.xml" "$out/$(basename "$name")-protocol.h"
done
wayland-scanner server-header /usr/share/wayland-protocols/staging/cursor-shape/cursor-shape-v1.xml "$out/cursor-shape-v1-protocol.h"
cc -DWLR_USE_UNSTABLE -D_GNU_SOURCE -I"$out" $(pkg-config --cflags wlroots-0.20 wayland-server xkbcommon) offsets.c -o "$out/offsets"
"$out/offsets" > ../sys/offsets.blood
