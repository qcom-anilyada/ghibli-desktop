"""Fake transparency from the desktop's own background pixmap (_XROOTPMAP_ID), kept on the X server.

Windows paint a server-side copy of the root pixmap under themselves, so the pixels match what
mate-settings-daemon drew (same scaling, no JPEG decode, nothing uploaded over the network), and
`on_change` fires the moment the desktop picture changes.

    bg = RootBackground(on_change)        # on_change() -> queue redraws
    if bg.ok: win.connect('draw', bg.paint)

`ok` is False when the pieces aren't available (no root pixmap yet, odd visual, ...); callers fall
back to decoding the wallpaper themselves.
"""
import ctypes
import ctypes.util

import gi
gi.require_version('Gdk', '3.0')
from gi.repository import Gdk, GLib
import cairo
import sys

CAIRO_SURFACE_TYPE_XLIB = 3      # cairo_surface_type_t value; pycairo does not export it

PROPERTY_NOTIFY, PROPERTY_CHANGE_MASK = 28, 1 << 22
XA_PIXMAP = 20


class RootBackground:
    def __init__(self, on_change):
        self.on_change = on_change
        self.ok = False
        self.cache = {}           # GdkWindow -> ((pixmap, x, y, w, h), surface)
        self.pending = 0
        try:
            self._init_x()
            self.ok = self.pixmap() != 0
        except (OSError, AttributeError) as e:
            print('rootbg: unavailable:', e, flush=True)

    # ---------------------------------------------------------------- X plumbing (own connection)
    def _init_x(self):
        X = self.X = ctypes.CDLL('libX11.so.6')
        C = self.C = ctypes.CDLL('libcairo.so.2')
        X.XOpenDisplay.restype = ctypes.c_void_p
        X.XOpenDisplay.argtypes = [ctypes.c_char_p]
        for f in ('XDefaultRootWindow', 'XInternAtom'):
            getattr(X, f).restype = ctypes.c_ulong
        X.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        X.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        X.XCreateGC.restype = ctypes.c_void_p
        X.XCreateGC.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p]
        X.XSetGraphicsExposures.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        X.XCopyArea.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p,
                                ctypes.c_int, ctypes.c_int, ctypes.c_uint, ctypes.c_uint, ctypes.c_int, ctypes.c_int]
        X.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
        X.XSelectInput.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_long]
        X.XConnectionNumber.argtypes = [ctypes.c_void_p]
        X.XPending.argtypes = [ctypes.c_void_p]
        X.XNextEvent.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        X.XFree.argtypes = [ctypes.c_void_p]
        X.XGetWindowProperty.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_long,
                                         ctypes.c_long, ctypes.c_int, ctypes.c_ulong,
                                         ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_int),
                                         ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong),
                                         ctypes.POINTER(ctypes.POINTER(ctypes.c_ulong))]
        C.cairo_surface_get_type.argtypes = [ctypes.c_void_p]
        C.cairo_xlib_surface_get_drawable.restype = ctypes.c_ulong
        C.cairo_xlib_surface_get_drawable.argtypes = [ctypes.c_void_p]
        C.cairo_xlib_surface_get_depth.argtypes = [ctypes.c_void_p]

        name = Gdk.Display.get_default().get_name().encode()
        d = X.XOpenDisplay(name)
        if not d:
            raise OSError('cannot open display')
        self.d = d
        # Errors on *our* connection (e.g. the old pixmap freed mid-copy) must not kill the app.
        # Xlib's handler is process-wide, so chain everything else to the previous one (GDK's).
        HANDLER = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
        X.XSetErrorHandler.restype = ctypes.c_void_p
        X.XSetErrorHandler.argtypes = [HANDLER]
        prev = [None]

        def on_error(disp, ev):
            if disp == self.d or prev[0] is None:
                return 0
            return HANDLER(prev[0])(disp, ev)
        self._handler = HANDLER(on_error)
        prev[0] = X.XSetErrorHandler(self._handler)

        self.root = X.XDefaultRootWindow(d)
        self.atom = X.XInternAtom(d, b'_XROOTPMAP_ID', 0)
        self.gc = X.XCreateGC(d, self.root, 0, None)
        X.XSetGraphicsExposures(d, self.gc, 0)
        X.XSelectInput(d, self.root, PROPERTY_CHANGE_MASK)
        X.XSync(d, 0)
        self.ev = ctypes.create_string_buffer(192)          # sizeof(XEvent) on 64-bit
        GLib.io_add_watch(X.XConnectionNumber(d), GLib.PRIORITY_DEFAULT, GLib.IO_IN, self._on_x)

    def pixmap(self):
        X = self.X
        at, fmt, n, after = ctypes.c_ulong(), ctypes.c_int(), ctypes.c_ulong(), ctypes.c_ulong()
        data = ctypes.POINTER(ctypes.c_ulong)()
        if X.XGetWindowProperty(self.d, self.root, self.atom, 0, 1, 0, XA_PIXMAP, ctypes.byref(at),
                                ctypes.byref(fmt), ctypes.byref(n), ctypes.byref(after), ctypes.byref(data)) != 0:
            return 0
        pm = data[0] if n.value and data else 0
        if data:
            X.XFree(data)
        return pm

    def _on_x(self, fd, cond):
        X, changed = self.X, False
        while X.XPending(self.d):
            X.XNextEvent(self.d, self.ev)
            etype = ctypes.c_int.from_buffer(self.ev, 0).value
            atom = ctypes.c_ulong.from_buffer(self.ev, 40).value      # XPropertyEvent.atom
            if etype == PROPERTY_NOTIFY and atom == self.atom:
                changed = True
        if changed and not self.pending:
            # a fading/rewriting setter can fire many notifies: coalesce into one refresh
            self.pending = GLib.timeout_add(40, self._refresh)
        return True

    def _refresh(self):
        self.pending = 0
        self.ok = self.pixmap() != 0
        self.cache.clear()
        self.on_change()
        return False

    def invalidate(self):
        self.cache.clear()

    # ---------------------------------------------------------------- painting
    def _surface(self, gw, x, y, w, h):
        pm = self.pixmap()
        if not pm:
            return None
        key = (pm, x, y, w, h)
        hit = self.cache.get(gw)
        if hit and hit[0] == key:
            return hit[1]
        surf = gw.create_similar_surface(cairo.CONTENT_COLOR, w, h)
        # pycairo object layout: PyObject_HEAD, then the cairo_surface_t* (checked before use)
        ptr = ctypes.c_void_p.from_address(id(surf) + 16).value
        if (not ptr or self.C.cairo_surface_get_type(ptr) != CAIRO_SURFACE_TYPE_XLIB
                or self.C.cairo_xlib_surface_get_depth(ptr) != 24):
            self.ok = False
            return None
        Gdk.Display.get_default().sync()        # the pixmap must exist on the server before we copy
        self.X.XCopyArea(self.d, pm, self.C.cairo_xlib_surface_get_drawable(ptr), self.gc, x, y, w, h, 0, 0)
        self.X.XSync(self.d, 0)
        surf.mark_dirty()
        self.cache[gw] = (key, surf)
        return surf

    def paint(self, widget, cr):
        gw = widget.get_window()
        if gw is None:
            return False
        _, x, y = gw.get_origin()
        surf = None
        if self.ok:
            try:
                surf = self._surface(gw, x, y, gw.get_width(), gw.get_height())
            except Exception as ex:          # never break drawing: fall back to the decoded picture
                print('rootbg failed:', ex, file=sys.stderr)
                self.ok = False
        if surf is None:
            return None             # caller falls back
        cr.set_source_surface(surf, 0, 0)
        cr.paint()
        return False
