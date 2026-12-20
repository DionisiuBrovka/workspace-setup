#!/usr/bin/env python3
"""A non-interactive shade for external monitors without a backlight interface."""
import cairo
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, Gtk, GtkLayerShell as Layer

display = Gdk.Display.get_default()
shades = []
css = Gtk.CssProvider()
css.load_from_data(b"window { background: rgba(0,0,0,0.42); }")
for i in range(display.get_n_monitors()):
    win = Gtk.Window()
    win.set_visual(win.get_screen().get_rgba_visual())
    win.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    Layer.init_for_window(win)
    Layer.set_namespace(win, "niri-dim")
    Layer.set_layer(win, Layer.Layer.OVERLAY)
    Layer.set_keyboard_mode(win, Layer.KeyboardMode.NONE)
    Layer.set_exclusive_zone(win, -1)
    Layer.set_monitor(win, display.get_monitor(i))
    for edge in (Layer.Edge.TOP, Layer.Edge.RIGHT, Layer.Edge.BOTTOM, Layer.Edge.LEFT):
        Layer.set_anchor(win, edge, True)
    win.connect("realize", lambda w: w.input_shape_combine_region(cairo.Region()))
    win.show_all()
    shades.append(win)
Gtk.main()
