"""An X11 window that reads what a Wayland program copied, then copies something back.
Usage: clipboard.py OUTPUT_FILE"""
import sys

import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gdk, GLib, Gtk


def activate(app):
    window = Gtk.ApplicationWindow(application=app, title='clipboard')
    window.present()
    clipboard = window.get_clipboard()

    def read(source, result):
        with open(sys.argv[1], 'w') as out:
            out.write(f'{type(Gdk.Display.get_default()).__name__} read: {source.read_text_finish(result)}\n')
        clipboard.set_content(Gdk.ContentProvider.new_for_value('copied in X11'))

    GLib.timeout_add(1500, lambda: clipboard.read_text_async(None, read))


app = Gtk.Application(application_id='org.acheron.clipboard')
app.connect('activate', activate)
app.run([])
