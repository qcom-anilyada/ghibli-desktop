#!/bin/sh
# Login launcher: wait for the desktop, start widgets, verify, retry once.
LOG="$HOME/.cache/ghibli-conky.log"
i=0
# wait (max ~90s) for panel + desktop (caja) to be up
while [ $i -lt 45 ]; do
  pgrep -u "$USER" -x mate-panel >/dev/null && pgrep -u "$USER" -x caja >/dev/null && break
  sleep 2; i=$((i+1))
done
sleep 6
for attempt in 1 2 3; do
  "$HOME/.config/conky/Ghibli/start.sh" >>"$LOG" 2>&1
  sleep 8
  [ "$(pgrep -u "$USER" -x conky | wc -l)" -ge "$("$HOME/.config/conky/Ghibli/start.sh" count)" ] && { echo "$(date) ok attempt $attempt" >>"$LOG"; exit 0; }
  echo "$(date) retry after attempt $attempt" >>"$LOG"
done
