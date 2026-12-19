#!/usr/bin/env python3
"""One layout grid for every Ghibli desktop widget (conky + cards), computed from the screen size.

  weather                                      ┌ calendar ┐
                        clock                  │          │
  ┌─────────┐                                  ├──────────┤
  │ papers  │                                  │ finance  │
  │  cards  │                                  │  cards   │
  └─────────┘     [ toggles · next wallpaper ] └──────────┘
  ═════════════════════════ dock ════════════════════════════

Both card widgets have the same size and mirror each other below the calendar line.
  python3 -I layout.py         -> key=value lines (read by the conky configs)
  import layout; layout.grid() -> dict (used by ghibli-cards)
"""
import re, subprocess, sys

def _panel(toplevel, default):
    """Height of a mate-panel bar, or 0 when that bar doesn't exist."""
    try:
        ids = subprocess.run(['dconf', 'read', '/org/mate/panel/general/toplevel-id-list'],
                             capture_output=True, text=True, timeout=5).stdout
        if f"'{toplevel}'" not in ids:
            return 0
        v = subprocess.run(['dconf', 'read', f'/org/mate/panel/toplevels/{toplevel}/size'],
                           capture_output=True, text=True, timeout=5).stdout.strip()
        return int(v) if v else default
    except Exception:
        return default


TOP_PANEL, DOCK = _panel('top', 24), _panel('bottom', 40)
CAL_H = 424          # measured height of the calendar conky (quote + week + letters); conky fonts are fixed size
CLOCK_W = 800        # clock cluster footprint


_last = None


def screen():
    """Root window size. A failed/slow probe returns the last good size, never a made-up
    one, so long-running callers (dock, cards) don't mistake a hiccup for a display switch."""
    global _last
    try:
        out = subprocess.run(['xwininfo', '-root'], capture_output=True, text=True, timeout=5).stdout
        _last = int(re.search(r'Width:\s*(\d+)', out).group(1)), int(re.search(r'Height:\s*(\d+)', out).group(1))
    except Exception:
        pass
    return _last or (2560, 1440)


def grid(W=None, H=None):
    if W is None:
        W, H = screen()
    M = 32 if W >= 1800 else 20                       # outer margin
    col = int(max(280, min(460, (W - CLOCK_W) / 2 - M - 20)))
    top = TOP_PANEL + 10                                 # first row of widgets
    bottom = H - DOCK - M                                # where both columns end
    fin_y = top + CAL_H + 16
    return {
        'W': W, 'H': H, 'M': M, 'COL': col, 'TOP': top, 'BOTTOM': bottom,
        'weather': (M, top),                             # conky top_left gaps
        'calendar': (M, top),                            # conky top_right gaps, width COL
        'clock_y': max(top + 90, round(H * 0.22)),       # conky top_middle gap_y
        'papers': (M, fin_y, col, bottom - fin_y),
        'finance': (W - M - col, fin_y, col, bottom - fin_y),
        'strip_y': bottom - 30,                          # centred horizontally by the app
    }


if __name__ == '__main__':
    g = grid()
    flat = {k: v for k, v in g.items() if isinstance(v, int)}
    flat.update(WEATHER_X=g['weather'][0], WEATHER_Y=g['weather'][1],
                CAL_X=g['calendar'][0], CAL_Y=g['calendar'][1], CLOCK_Y=g['clock_y'])
    sys.stdout.write(''.join(f'{k}={v}\n' for k, v in flat.items()))
