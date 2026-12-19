#!/bin/sh
# Ghibli conky widgets.
#   start.sh                       (re)start every enabled widget
#   start.sh on|off <weather|clock|calendar>
# Enabled/disabled state: ~/.config/ghibli/widgets.json (shared with ghibli-cards)
D="$HOME/.config/conky/Ghibli"
S="$HOME/.config/ghibli/widgets.json"
conf() { case "$1" in weather) echo weather ;; clock) echo clock ;; calendar) echo right ;; *) return 1 ;; esac; }
enabled() {  # default on when no state file / key
  python3 -I -c 'import json,sys
try: d=json.load(open(sys.argv[1]))
except Exception: d={}
sys.exit(0 if d.get(sys.argv[2],True) else 1)' "$S" "$1"
}
setstate() {
  mkdir -p "${S%/*}"
  python3 -I -c 'import json,sys,os
p=sys.argv[1]
try: d=json.load(open(p))
except Exception: d={}
d[sys.argv[2]]=sys.argv[3]=="1"
t=p+".tmp"; json.dump(d,open(t,"w"),indent=1); os.replace(t,p)' "$S" "$1" "$2"
}
stop1() { pkill -u "$USER" -f "conky -d -c $D/$1.conf" 2>/dev/null; }
start1() { stop1 "$1"; conky -d -c "$D/$1.conf" >/dev/null 2>&1; }

case "${1:-}" in
  on|off)
    c=$(conf "${2:-}") || { echo "usage: start.sh on|off weather|clock|calendar"; exit 1; }
    if [ "$1" = on ]; then setstate "$2" 1; start1 "$c"; else setstate "$2" 0; stop1 "$c"; fi ;;
  count)  # number of enabled conky widgets
    n=0; for w in weather clock calendar; do enabled $w && n=$((n+1)); done; echo $n ;;
  "")
    pkill -u "$USER" -f "conky -d -c $D/" 2>/dev/null && sleep 1   # only our widgets, not other conky setups
    for w in weather clock calendar; do enabled $w && conky -d -c "$D/$(conf $w).conf" >/dev/null 2>&1; done ;;
  *) echo "usage: start.sh [on|off weather|clock|calendar]"; exit 1 ;;
esac
exit 0
