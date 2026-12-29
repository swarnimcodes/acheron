"""A window that opens a popup menu on its own, to exercise xdg popups."""
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import GLib, Gtk

def activate(app):
    window = Gtk.ApplicationWindow(application=app, title='popup')
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    button = Gtk.MenuButton(label='Menu', halign=Gtk.Align.START)
    popover = Gtk.Popover()
    popover.set_child(Gtk.Label(label='  This is a popup  \n  drawn by the client  '))
    button.set_popover(popover)
    box.append(button)
    window.set_child(box)
    window.present()
    GLib.timeout_add(800, lambda: popover.popup() and False)

app = Gtk.Application(application_id='org.acheron.popup')
app.connect('activate', activate)
app.run([])
