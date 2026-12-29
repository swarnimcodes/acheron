#!/bin/sh
# X11 windows through XWayland: tiling, typing, closing. Needs GTK4 for Python.
# Usage: test/x11.sh OUTPUT_DIR
set -u
out=$(cd "${1:?output folder}" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
cat > "$out/entry.py" <<PY
import gi, sys
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gdk

def activate(app):
    window = Gtk.ApplicationWindow(application=app, title='x11')
    entry = Gtk.Entry()
    button = Gtk.MenuButton(label='Menu', halign=Gtk.Align.START)
    popover = Gtk.Popover()
    popover.set_child(Gtk.Label(label='an X11 menu'))
    button.set_popover(popover)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    for child in (button, Gtk.Label(label=type(Gdk.Display.get_default()).__name__), entry):
        box.append(child)
    window.set_child(box)
    window.present()
    entry.grab_focus()
    entry.connect('changed', lambda e: open('$out/typed.txt', 'w').write(e.get_text()))

app = Gtk.Application(application_id='org.acheron.x11', flags=0)
app.connect('activate', activate)
app.run([])
PY
cat > "$out/script" <<SCRIPT
sleep 6
shot $out/1-tiled.png
key 35
key 23
sleep 0.5
shot $out/2-typed.png
# Click the menu button of the X11 window, in the right-hand tile.
click 740 27
sleep 1
shot $out/3-menu.png
key 1
# Float it, drag it, and check that clicks still land.
mods 64
key 33
mods 0
sleep 0.5
shot $out/4-fullscreen.png
mods 64
key 33
mods 0
sleep 0.5
# Close the terminal and keep Q held while focus passes to the X11 window, which must not
# think it was pressed.
click 300 300
mods 64
down 16
sleep 1
up 16
mods 0
sleep 1
shot $out/5-closed.png
mods 65
key 18
mods 0
SCRIPT
env -u WAYLAND_DISPLAY -u DISPLAY ACHERON_CONFIG=/dev/null WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 TERMINAL=foot \
	timeout 60 "$here/../acheron" \
	--start "foot sh -c 'echo WAYLAND; sleep 50'" \
	--start "sleep 1.5; GDK_BACKEND=x11 python3 $out/entry.py > $out/x11.log 2>&1" \
	--start "sleep 2; python3 -I $here/drive.py $out/script > $out/drive.log 2>&1" > "$out/acheron.log" 2>&1
echo "acheron exit: $?"
echo "typed into the X11 window: $(cat "$out/typed.txt" 2>/dev/null)"
cat "$out/drive.log" "$out/x11.log" | head -10
grep -iE 'assert|trap|segfault' "$out/acheron.log" || echo "no assertions"
