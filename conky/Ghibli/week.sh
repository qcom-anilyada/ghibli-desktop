#!/usr/bin/env python3
# Right-edge panel: vertical week calendar + vertical letters (conky markup)
import datetime as dt
T = dt.date.today()
TEXT = "WELCOME TO GHIBLI"
PAST = ['4c566a', '616e88', '7b88a1', 'd8dee9', 'e5e9f0']
FUT = ['bf616a', 'bf616a', '8fbcbb', '8fbcbb', '88c0d0']
rows = [''] * 2
for i, d in enumerate(range(-5, 0)):
    day = T + dt.timedelta(days=d)
    rows.append(f"${{color #4c566a}}|${{color #{PAST[i]}}}{day:%a %d}")
rows.append(f"${{voffset 8}}${{color #88c0d0}}${{font Space Mono:bold:size=18}}|${{font}} "
            f"${{color #ebcb8b}}${{font Doto Round:bold:size=28}}{T:%d}${{font}}"
            f"${{goto 104}}${{color #ebcb8b}}${{font Space Mono:italic:size=10}}{T:%A}${{font}}")
rows.append(f"${{voffset -6}}${{goto 104}}${{color #81a1c1}}{T:%B}")
for i, d in enumerate(range(1, 6)):
    day = T + dt.timedelta(days=d)
    rows.append(f"${{color #4c566a}}|${{color #{FUT[i]}}}{day:%a %d}")
letters = [c if c != ' ' else '' for c in TEXT]
n = max(len(rows), len(letters))
for r in range(n):
    left = rows[r] if r < len(rows) else ''
    right = letters[r] if r < len(letters) else ''
    print(f"{left}${{alignr}}${{color #d8dee9}}${{font Space Mono:bold:size=10}}{right}${{font}}")
