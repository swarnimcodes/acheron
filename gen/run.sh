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

cc $(pkg-config --cflags vulkan) vulkan.c -o "$out/vulkan"
"$out/vulkan" > ../sys/vk_offsets.blood
# The shaders, as hex, so that the compositor is one file.
for name in vert solid textured; do
	case $name in
	vert) glslc -O ../render/shaders/quad.vert -o "$out/$name.spv" ;;
	solid) glslc -O ../render/shaders/shape.frag -o "$out/$name.spv" ;;
	textured) glslc -O -DTEXTURE ../render/shaders/shape.frag -o "$out/$name.spv" ;;
	esac
	printf 'pub const SHADER_%s: str = "%s"\n' "$(echo "$name" | tr a-z A-Z)" "$(od -An -v -tx1 "$out/$name.spv" | tr -d ' \n')" >> ../sys/vk_offsets.blood
done
