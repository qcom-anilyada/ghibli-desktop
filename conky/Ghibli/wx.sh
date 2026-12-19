#!/bin/sh
# wx.sh temp|cond -> one field from the weather cache
f=1; [ "$1" = cond ] && f=2
cut -d'|' -f$f "$HOME/.cache/ghibli-weather.txt" 2>/dev/null || echo '--'
