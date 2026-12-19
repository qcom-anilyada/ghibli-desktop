#!/usr/bin/env python3
"""Ghibli desktop cards: trending AI papers (left), market news India/US (right), widget toggles.

Run with: python3 -I ghibli-cards.py      (single instance; started at login)
State:    ~/.config/ghibli/widgets.json   (shared with ~/.config/conky/Ghibli/start.sh)
Cache:    ~/.cache/ghibli-cards/
"""
import fcntl, json, os, subprocess, sys, threading, time
import urllib.parse
from datetime import datetime, timezone

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango

HOME = os.path.expanduser('~')
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HOME, '.cache/ghibli-cards')
STATE = os.path.join(HOME, '.config/ghibli/widgets.json')
CONKY = os.path.join(HOME, '.config/conky/Ghibli/start.sh')
REFRESH = 15 * 60

def _load(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location('ghibli_' + name, os.path.join(HOME, f'.local/share/ghibli/{name}.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GRID = _load('layout')   # shared with the conky configs: ~/.local/share/ghibli/layout.py
WALLPAPER_NEXT = os.path.join(HOME, '.local/bin/ghibli-wallpaper')


def layout(size=None):
    g = GRID.grid(*(size or GRID.screen()))
    return {'papers': g['papers'], 'finance': g['finance'], 'strip_y': g['strip_y'], 'W': g['W']}


CSS = b"""
window.ghibli, .ghibli scrolledwindow, .ghibli viewport, .ghibli box, .ghibli list {
  background: none; background-color: transparent; border: none; box-shadow: none; }
.ghibli scrollbar, .ghibli scrollbar trough { background: none; background-color: transparent; border: none; }
.ghibli scrollbar slider { background-color: rgba(136,192,208,0.35); min-width: 5px; border-radius: 5px;
  border: none; margin: 0; }
.ghibli scrollbar slider:hover { background-color: rgba(136,192,208,0.6); }
.ghibli scrolledwindow undershoot, .ghibli scrolledwindow overshoot { background: none; }

.ghibli button.card { background-image: none; background-color: rgba(46,52,64,0.74);
  border: 1px solid rgba(136,192,208,0.16); border-radius: 12px; box-shadow: none; text-shadow: none;
  padding: 10px 12px; margin: 0 8px 8px 0; color: #e5e9f0; }
.ghibli button.card:hover { background-color: rgba(59,66,82,0.92); border-color: rgba(136,192,208,0.75); }
.ghibli button.card:active { background-color: rgba(67,76,94,0.95); }
.ghibli .ctitle { font-family: "Ubuntu"; font-size: 10.5pt; font-weight: 500; color: #eceff4; }
.ghibli .meta { font-family: "Space Mono"; font-size: 8pt; color: #7b88a1; }

.ghibli .badge { font-family: "Space Mono"; font-size: 8pt; font-weight: bold; border-radius: 9px;
  padding: 0 8px; }
.ghibli .badge.up { background-color: rgba(235,203,139,0.16); color: #ebcb8b; }
.ghibli .badge.time { background-color: rgba(136,192,208,0.16); color: #88c0d0; }
.ghibli .badge.old { background-color: rgba(97,110,136,0.20); color: #a3adc2; }

.ghibli .head { font-family: "Doto Round"; font-weight: bold; font-size: 19pt; color: #eceff4; }
.ghibli .sub { font-family: "Space Mono"; font-size: 8pt; color: #a3adc2; }
.ghibli button.flat-ic, .ghibli button.seg, .ghibli button.pill {
  background-image: none; box-shadow: none; text-shadow: none; min-height: 0; }
.ghibli button.flat-ic { background-color: transparent; border: none; color: #88c0d0; padding: 0 6px;
  font-size: 13pt; }
.ghibli button.flat-ic:hover { color: #eceff4; }
.ghibli button.seg { background-color: rgba(46,52,64,0.7); border: 1px solid rgba(136,192,208,0.25);
  color: #7b88a1; padding: 2px 16px; font-family: "Space Mono"; font-size: 9pt; border-radius: 0; }
.ghibli button.seg.first { border-radius: 10px 0 0 10px; }
.ghibli button.seg.last { border-radius: 0 10px 10px 0; border-left: none; }
.ghibli button.seg:checked { background-color: rgba(136,192,208,0.28); color: #eceff4; }
.ghibli button.pill { background-color: rgba(46,52,64,0.74); border: 1px solid rgba(97,110,136,0.4);
  border-radius: 14px; padding: 2px 12px; margin-right: 6px; color: #616e88;
  font-family: "Space Mono"; font-size: 9pt; }
.ghibli button.pill.on { color: #8fbcbb; border-color: rgba(143,188,187,0.55); }
.ghibli button.pill:hover { border-color: rgba(236,239,244,0.7); }
"""


# ---------------------------------------------------------------- state
def load_state():
    try:
        with open(STATE) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def save_state(**kv):
    d = load_state()
    d.update(kv)
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, STATE)


def load_cache(name):
    try:
        with open(os.path.join(CACHE, name)) as f:
            return json.load(f)
    except Exception:
        return None


def open_url(url):
    if not isinstance(url, str) or not url.startswith(('https://', 'http://')):
        return
    try:
        Gio.AppInfo.launch_default_for_uri(url, None)
    except Exception:
        subprocess.Popen(['xdg-open', url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)


def ago(ts, now):
    s = max(0, int(now - ts))
    if s < 60:
        return 'now'
    if s < 3600:
        return f'{s // 60}m ago'
    if s < 86400:
        return f'{s // 3600}h ago'
    return f'{s // 86400}d ago'


def time_badge(ts):
    if not ts:
        return None
    now = time.time()
    t = datetime.fromtimestamp(ts)
    if now - ts < 86400 and t.date() == datetime.now().date():
        return f'{t:%H:%M} · {ago(ts, now)}'
    return f'{t:%b %d %H:%M} · {ago(ts, now)}'


# ---------------------------------------------------------------- wallpaper (fake transparency)
class Wallpaper:
    """Fake transparency. Normally paints a server-side copy of the desktop's own root pixmap
    (rootbg.py): pixel-identical to the desktop and switched the moment the desktop changes.
    Fallback: the MATE wallpaper decoded and zoomed like picture-options=zoom."""

    def __init__(self, on_change):
        self.full, self.decoded = None, None
        self.on_change = on_change
        try:
            self.root = _load('rootbg').RootBackground(on_change)
        except Exception as e:                      # never let the background break the widgets
            print('rootbg failed:', e, flush=True)
            self.root = None
        self.settings = Gio.Settings.new('org.mate.background')
        for k in ('picture-filename', 'picture-options'):
            self.settings.connect('changed::' + k, lambda *a: self.on_setting())

    def using_root(self):
        return self.root is not None and self.root.ok

    def on_setting(self):
        # with the root pixmap the property notify drives the switch, in step with the desktop
        if not self.using_root():
            self.decoded = None
            self.on_change()

    def reload(self):
        """Screen size changed: drop cached crops and repaint."""
        if self.root is not None:
            self.root.invalidate()
        self.decoded = None
        self.on_change()

    def decode(self):
        sw, sh = GRID.screen()
        path = self.settings.get_string('picture-filename')
        self.decoded, self.full = (path, sw, sh), None
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file(path)
            iw, ih = pb.get_width(), pb.get_height()
            k = max(sw / iw, sh / ih)
            w, h = max(1, round(iw * k)), max(1, round(ih * k))
            if (w, h) != (iw, ih):
                pb = pb.scale_simple(w, h, GdkPixbuf.InterpType.BILINEAR)
            ox, oy = (w - sw) // 2, (h - sh) // 2
            self.full = pb.new_subpixbuf(ox, oy, sw, sh) if (ox or oy) else pb
        except Exception:
            self.full = None

    def paint(self, widget, cr):
        if self.using_root() and self.root.paint(widget, cr) is not None:
            return False
        gw = widget.get_window()
        if self.decoded is None:
            self.decode()
        if self.full is not None and gw is not None:
            _, x, y = gw.get_origin()
            Gdk.cairo_set_source_pixbuf(cr, self.full, -x, -y)
        else:
            cr.set_source_rgb(0x2e / 255, 0x34 / 255, 0x40 / 255)
        cr.paint()
        return False


def desk_window(wall, x, y, w=None, h=None):
    win = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    win.set_title('ghibli-cards')
    win.set_decorated(False)
    win.set_resizable(True)   # non-resizable GTK windows ignore the default size (use natural width)
    win.set_keep_below(True)
    win.stick()
    win.set_skip_taskbar_hint(True)
    win.set_skip_pager_hint(True)
    win.set_accept_focus(False)
    win.set_focus_on_map(False)
    win.set_type_hint(Gdk.WindowTypeHint.NORMAL)
    win.get_style_context().add_class('ghibli')
    win.set_app_paintable(True)
    if w and h:
        win.set_size_request(w, h)
        win.set_default_size(w, h)
    win.move(x, y)
    win.pos = (x, y)
    # the WM may place a window itself on first map: pin it back to its spot
    def mapped(wd, ev):
        for ms in (200, 800, 2000):
            GLib.timeout_add(ms, pin, wd)
        return False
    win.connect('map-event', mapped)
    win.connect('draw', wall.paint)
    win.connect('delete-event', lambda *a: True)   # only the toggle hides it
    return win


def pin(win):
    gw = win.get_window()
    if gw is not None and win.get_visible():
        win.move(*win.pos)
        gw.move(*win.pos)
    return False


def label(text, cls, wrap=False, lines=0, xalign=0.0):
    lb = Gtk.Label()
    lb.set_text(text)                      # plain text only, never markup
    lb.set_xalign(xalign)
    lb.get_style_context().add_class(cls)
    if wrap:
        lb.set_line_wrap(True)
        lb.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        lb.set_max_width_chars(1)
        lb.set_hexpand(True)
        if lines:
            lb.set_lines(lines)
            lb.set_ellipsize(Pango.EllipsizeMode.END)
    return lb


# ---------------------------------------------------------------- card widgets
class CardWidget:
    def __init__(self, wall, geom, title, status_below=False):
        x, y, w, h = geom
        self.win = desk_window(wall, x, y, w, h)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        outer.set_border_width(4)
        head = Gtk.Box(spacing=6)
        head.pack_start(label(title, 'head'), False, False, 0)
        self.sub = label('', 'sub')
        self.sub.set_ellipsize(Pango.EllipsizeMode.END)
        head.pack_start(Gtk.Box(), True, True, 0)
        self.refresh_btn = Gtk.Button(label='↻')
        self.refresh_btn.get_style_context().add_class('flat-ic')
        self.refresh_btn.set_relief(Gtk.ReliefStyle.NONE)
        self.refresh_btn.set_tooltip_text('Fetch now')
        head.pack_end(self.refresh_btn, False, False, 0)
        outer.pack_start(head, False, False, 0)
        self.extra = Gtk.Box(spacing=0)
        outer.pack_start(self.extra, False, False, 0)
        # status line sits under the title (right of the India|US switch on the finance card)
        self.extra.pack_end(self.sub, True, True, 0)
        self.sub.set_xalign(1.0 if status_below else 0.0)
        sc = Gtk.ScrolledWindow()
        sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sc.set_overlay_scrolling(False)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        sc.add(self.list)
        self.scroller = sc
        outer.pack_start(sc, True, True, 0)
        self.win.add(outer)
        self.time_badges = []

    def set_status(self, data, ok, busy=False, note=''):
        if busy:
            self.sub.set_text('fetching…')
            return
        if not data:
            self.sub.set_text('offline · no data yet')
            return
        t = datetime.fromtimestamp(data.get('fetched', 0)).strftime('%H:%M')
        self.sub.set_text(('updated ' if ok else 'cached ') + t + note)

    def fill(self, cards):
        for c in self.list.get_children():
            c.destroy()
        self.time_badges = []
        for c in cards:
            self.list.pack_start(c, False, False, 0)
        if not cards:
            self.list.pack_start(label('nothing to show yet', 'meta'), False, False, 8)
        self.list.show_all()
        self.scroller.get_vadjustment().set_value(0)

    def card(self, url, body):
        b = Gtk.Button()
        b.set_relief(Gtk.ReliefStyle.NONE)
        b.get_style_context().add_class('card')
        b.set_can_focus(False)
        b.add(body)
        b.set_tooltip_text('Open in browser · ' + (urllib.parse.urlsplit(url).hostname or ''))  # full URLs can be 2000+ px
        b.connect('clicked', lambda *_: open_url(url))
        return b


def paper_card(w, it):
    body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    top = Gtk.Box(spacing=10)
    badge = label('▲ ' + str(it.get('upvotes', 0)), 'badge')
    badge.get_style_context().add_class('up')
    badge.set_valign(Gtk.Align.START)
    top.pack_start(badge, False, False, 0)
    top.pack_start(label(it.get('title', ''), 'ctitle', wrap=True, lines=3), True, True, 0)
    body.pack_start(top, False, False, 0)
    meta = []
    if it.get('org'):
        meta.append(it['org'])
    try:
        meta.append(datetime.fromisoformat(it['published'].replace('Z', '+00:00')).strftime('%b %d'))
    except Exception:
        pass
    meta.append(f"💬 {it.get('comments', 0)}")
    if it.get('stars'):
        meta.append(f"★ {it['stars']:,}")
    body.pack_start(label('  ·  '.join(meta), 'meta', wrap=True, lines=1), False, False, 0)
    return w.card(it['url'], body)


def news_card(w, it):
    body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
    body.pack_start(label(it.get('title', ''), 'ctitle', wrap=True, lines=3), False, False, 0)
    row = Gtk.Box(spacing=8)
    row.pack_start(label(it.get('source', ''), 'meta', wrap=True, lines=1), True, True, 0)
    txt = time_badge(it.get('ts')) or it.get('rel') or ''
    if txt:
        badge = label(txt, 'badge')
        badge.get_style_context().add_class('time' if it.get('ts') and time.time() - it['ts'] < 86400 else 'old')
        row.pack_end(badge, False, False, 0)
        if it.get('ts'):
            w.time_badges.append((badge, it['ts']))
    body.pack_start(row, False, False, 0)
    return w.card(it['url'], body)


# ---------------------------------------------------------------- app
class App:
    TOGGLES = [('weather', 'Weather'), ('clock', 'Clock'), ('calendar', 'Calendar'),
               ('papers', 'Papers'), ('finance', 'Finance')]

    def __init__(self):
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
        self.wall = Wallpaper(self.repaint)
        st = load_state()
        self.region = st.get('region', 'in') if st.get('region') in ('in', 'us') else 'in'
        self.busy = set()
        self.ok = {}

        geo = layout()
        self.papers = CardWidget(self.wall, geo['papers'], 'TRENDING PAPERS')
        self.papers.refresh_btn.connect('clicked', lambda *_: self.fetch('papers'))
        self.finance = CardWidget(self.wall, geo['finance'], 'MARKET NEWS', status_below=True)
        self.finance.refresh_btn.connect('clicked', lambda *_: self.fetch(self.region))
        seg_in = Gtk.ToggleButton(label='India')
        seg_us = Gtk.ToggleButton(label='US')
        for s, pos in ((seg_in, 'first'), (seg_us, 'last')):
            s.get_style_context().add_class('seg')
            s.get_style_context().add_class(pos)
            s.set_can_focus(False)
            self.finance.extra.pack_start(s, False, False, 0)
        self.segs = {'in': seg_in, 'us': seg_us}
        self._seg_lock = False
        seg_in.connect('toggled', self.on_seg, 'in')
        seg_us.connect('toggled', self.on_seg, 'us')
        self.sync_segs()

        self.strip = desk_window(self.wall, 0, geo['strip_y'])
        box = Gtk.Box(spacing=0)
        box.set_border_width(2)
        self.pills = {}
        for key, name in self.TOGGLES:
            b = Gtk.Button()
            b.get_style_context().add_class('pill')
            b.set_can_focus(False)
            b.set_relief(Gtk.ReliefStyle.NONE)
            b.connect('clicked', self.on_pill, key)
            self.pills[key] = (b, name)
            box.pack_start(b, False, False, 0)
        sep = Gtk.Label(label='│')
        sep.get_style_context().add_class('sub')
        box.pack_start(sep, False, False, 6)
        wb = Gtk.Button(label='❯  Next wallpaper')
        wb.get_style_context().add_class('pill')
        wb.get_style_context().add_class('on')
        wb.set_can_focus(False)
        wb.set_relief(Gtk.ReliefStyle.NONE)
        wb.set_tooltip_text('Switch to the next Ghibli wallpaper')
        wb.connect('clicked', lambda *_: subprocess.Popen([WALLPAPER_NEXT, 'next'], start_new_session=True,
                                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        box.pack_start(wb, False, False, 0)
        self.strip.add(box)
        self.screen_size = GRID.screen()
        self.strip_hooked = False
        self.strip.show_all()
        self.center_strip(geo)

        self.show_papers()
        self.show_finance()
        self.apply_visibility()
        self.update_pills()
        self.fetch_all()
        GLib.timeout_add_seconds(REFRESH, self.fetch_all)
        GLib.timeout_add_seconds(60, self.tick)
        GLib.timeout_add_seconds(5, self.poll_state)
        Gdk.Screen.get_default().connect('size-changed', lambda *_: self.check_screen())
        GLib.timeout_add_seconds(4, self.check_screen)   # some X servers resize without a signal

    def center_strip(self, geo=None):
        if geo:
            self.strip_geo = (geo['W'], geo['strip_y'])
        W, y = self.strip_geo
        pos = (max(0, (W - self.strip.get_allocated_width()) // 2), y)
        if pos != self.strip.pos:
            self.strip.pos = pos
            self.strip.move(*pos)
        if not self.strip_hooked:   # the real width is only known once themed + allocated
            self.strip_hooked = True
            self.strip.connect('size-allocate', lambda *_: GLib.idle_add(self.center_strip))
        return False

    def check_screen(self):
        size = GRID.screen()
        if size != self.screen_size:
            self.screen_size = size
            self.relayout(size)
        return True

    def relayout(self, size):  # display switched / resized: re-grid everything
        geo = layout(size)
        for key, win in (('papers', self.papers.win), ('finance', self.finance.win)):
            x, y, w, h = geo[key]
            win.pos = (x, y)
            win.set_size_request(w, h)
            win.resize(w, h)
            win.move(x, y)
        self.center_strip(geo)
        self.wall.reload()
        # conky computes its placement at start-up: restart the enabled widgets on the new grid
        subprocess.Popen([CONKY], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

    # ---- visibility / toggles
    def enabled(self, key, st=None):
        return (st if st is not None else load_state()).get(key, True) is not False

    def apply_visibility(self):
        st = load_state()
        for key, w in (('papers', self.papers), ('finance', self.finance)):
            if self.enabled(key, st):
                w.win.show_all()
            else:
                w.win.hide()

    def update_pills(self):
        st = load_state()
        for key, (b, name) in self.pills.items():
            on = self.enabled(key, st)
            b.set_label(('●  ' if on else '○  ') + name)
            ctx = b.get_style_context()
            (ctx.add_class if on else ctx.remove_class)('on')
            b.set_tooltip_text(('Hide ' if on else 'Show ') + name.lower())

    def on_pill(self, _b, key):
        on = not self.enabled(key)
        if key in ('papers', 'finance'):
            save_state(**{key: on})
            self.apply_visibility()
        else:
            subprocess.Popen([CONKY, 'on' if on else 'off', key], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
            save_state(**{key: on})
        self.update_pills()

    def poll_state(self):  # keep pills in sync if start.sh on|off is used from a terminal
        self.update_pills()
        return True

    def on_seg(self, btn, region):
        if self._seg_lock:
            return
        if btn.get_active() and region != self.region:
            self.region = region
            save_state(region=region)
            self.show_finance()
            data = load_cache(f'finance-{region}.json')
            if not data or time.time() - data.get('fetched', 0) > REFRESH:
                self.fetch(region)
        self.sync_segs()

    def sync_segs(self):
        self._seg_lock = True
        for r, b in self.segs.items():
            b.set_active(r == self.region)
        self._seg_lock = False

    # ---- data
    def show_papers(self):
        data = load_cache('papers.json')
        self.papers.fill([paper_card(self.papers, it) for it in (data or {}).get('items', [])])
        self.papers.set_status(data, self.ok.get('papers', False), 'papers' in self.busy)

    def show_finance(self):
        data = load_cache(f'finance-{self.region}.json')
        self.finance.fill([news_card(self.finance, it) for it in (data or {}).get('items', [])])
        note = ' · Google News' if data and data.get('via') == 'news' else ''
        self.finance.set_status(data, self.ok.get(self.region, False), self.region in self.busy, note)

    def fetch_all(self):
        self.fetch('papers')
        self.fetch('in')
        self.fetch('us')
        return True

    def fetch(self, what):
        if what in self.busy:
            return
        self.busy.add(what)
        (self.show_papers if what == 'papers' else self.refresh_finance_status)()
        cmd = [sys.executable, '-I', os.path.join(HERE, 'fetch_hf.py' if what == 'papers' else 'fetch_gf.py')]
        if what != 'papers':
            cmd.append(what)

        def run():
            try:
                r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=120)
                ok = r.returncode == 0
                if not ok:
                    sys.stderr.write(f'{what}: {r.stderr.decode(errors="replace")[-400:]}\n')
            except Exception as e:
                ok = False
                sys.stderr.write(f'{what}: {e}\n')
            GLib.idle_add(self.fetched, what, ok)

        # finance pages use one Chrome profile: run those one after another
        if what == 'papers':
            threading.Thread(target=run, daemon=True).start()
        else:
            threading.Thread(target=self._serial, args=(run,), daemon=True).start()

    _chrome = threading.Lock()

    def _serial(self, fn):
        with self._chrome:
            fn()

    def refresh_finance_status(self):
        data = load_cache(f'finance-{self.region}.json')
        note = ' · Google News' if data and data.get('via') == 'news' else ''
        self.finance.set_status(data, self.ok.get(self.region, False), self.region in self.busy, note)

    def fetched(self, what, ok):
        self.busy.discard(what)
        self.ok[what] = ok
        if what == 'papers':
            self.show_papers()
        elif what == self.region:
            self.show_finance()
        return False

    def tick(self):  # keep "18m ago" badges current
        for badge, ts in self.finance.time_badges:
            badge.set_text(time_badge(ts))
        return True

    def repaint(self):
        for w in (self.papers.win, self.finance.win, self.strip):
            w.queue_draw()


def main():
    GLib.set_prgname('ghibli-cards')
    os.makedirs(CACHE, exist_ok=True)
    lock = open(os.path.join(CACHE, 'app.lock'), 'a+')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print('ghibli-cards already running')
        return
    lock.seek(0)
    lock.truncate()
    lock.write(str(os.getpid()))
    lock.flush()
    App()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 15, Gtk.main_quit)
    Gtk.main()


if __name__ == '__main__':
    main()
