#!/bin/sh
# Refresh the weather cache (prints nothing; conky reads the cache).
# City comes from ~/.config/ghibli/settings.json ("city"); empty = detect from your IP.
C=$HOME/.cache/ghibli-weather.txt
mkdir -p "$HOME/.cache"
city=$(python3 -I -c '
import json, os, urllib.parse
try:
    c = json.load(open(os.path.expanduser("~/.config/ghibli/settings.json"))).get("city", "")
except Exception:
    c = ""
print(urllib.parse.quote(str(c).strip()))' 2>/dev/null)
r=$(curl -s --max-time 10 "https://wttr.in/${city}?format=%t|%C&m" 2>/dev/null)
case "$r" in [+-]*'|'*) printf '%s\n' "$r" | sed 's/^+//; s/[[:space:]]*$//' > "$C.tmp" && mv "$C.tmp" "$C" ;; esac
[ -f "$C" ] || echo '--°C|offline' > "$C"
