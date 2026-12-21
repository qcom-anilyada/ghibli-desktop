#!/usr/bin/env bash
# Remove the Ghibli desktop and put back the MATE settings saved by install.sh.
#
#   ./uninstall.sh [--purge] [--yes]
#
#   --purge   also delete the downloaded themes, icons, cursor, fonts and wallpapers
#   --yes     don't ask
set -uo pipefail
PURGE=0 YES=0
for a in "$@"; do
  case "$a" in --purge) PURGE=1 ;; --yes|-y) YES=1 ;;
    -h|--help) sed -n '2,7p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $a"; exit 1 ;; esac
done
say()  { printf '\033[1;36m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!!\033[0m  %s\n' "$*" >&2; }
[ "$(id -u)" -ne 0 ] || { echo "run as your normal user"; exit 1; }
if [ $YES = 0 ]; then
  read -rp "Remove the Ghibli desktop$( [ $PURGE = 1 ] && echo ' and its themes, fonts and wallpapers')? [y/N] " a
  case "$a" in [Yy]*) ;; *) exit 0 ;; esac
fi

dconf_load() {  # dconf_load PATH FILE: like `dconf load`, but skips keys locked by the system
  dconf load "$1" < "$2" 2>/dev/null && return 0
  python3 -I - "$1" "$2" <<'PY'
import subprocess, sys
base, sec, skipped = sys.argv[1], '', []
for line in open(sys.argv[2], encoding='utf-8'):
    line = line.rstrip('\n')
    if line.startswith('[') and line.endswith(']'):
        sec = line[1:-1].strip('/')
        sec = '' if sec == '/' else sec
    elif '=' in line and not line.startswith('#'):
        k, v = line.split('=', 1)
        key = base + (sec + '/' if sec else '') + k
        if subprocess.run(['dconf', 'write', key, v], capture_output=True).returncode:
            skipped.append(key)
if skipped:
    print('    skipped (locked by the system): ' + ', '.join(skipped[:5]) + (' ...' if len(skipped) > 5 else ''))
PY
}

say "stopping the widgets, dock and wallpaper rotation"
pkill -u "$USER" -f "$HOME/.local/bin/ghibli-wallpaper loop" 2>/dev/null
pkill -u "$USER" -f "$HOME/.local/bin/ghibli-dock (start|watch)" 2>/dev/null   # the restart guard first
pkill -u "$USER" -f "$HOME/.local/bin/ghibli-dock run" 2>/dev/null
pkill -u "$USER" -f "python3 -I $HOME/.local/share/ghibli/cards/ghibli-cards.py" 2>/dev/null
pkill -u "$USER" -f "conky -d -c $HOME/.config/conky/Ghibli/" 2>/dev/null

say "removing files"
for f in ghibli-cards ghibli-conky ghibli-dock ghibli-wallpaper autocutsel; do
  rm -f "$HOME/.config/autostart/$f.desktop"
done
rm -f "$HOME/.local/bin/ghibli-dock" "$HOME/.local/bin/ghibli-wallpaper" "$HOME/.local/bin/theme-switch"
rm -rf "$HOME/.local/share/ghibli" "$HOME/.config/conky/Ghibli" "$HOME/.themes/Nordic-Resize" \
       "$HOME/.cache/ghibli-cards" "$HOME/.cache/ghibli-panel" "$HOME/.cache/ghibli-dock"
rm -f "$HOME"/.cache/ghibli-weather.txt "$HOME"/.cache/ghibli-wallpaper.* "$HOME"/.cache/ghibli-dock.lock \
      "${XDG_RUNTIME_DIR:-/nonexistent}"/ghibli-dock-*.lock "${XDG_RUNTIME_DIR:-/nonexistent}"/ghibli-wallpaper-*.lock \
      "$HOME"/.cache/ghibli-conky.log
rmdir "$HOME/.config/conky" 2>/dev/null

CFG=$HOME/.config/ghibli
B=$(ls "$CFG"/backup-*.dconf 2>/dev/null | sort | head -1)
say "restoring MATE settings${B:+ from $B}"
for k in "org.mate.interface gtk-theme" "org.mate.interface icon-theme" "org.mate.interface enable-animations" \
         "org.mate.peripherals-mouse cursor-theme" "org.mate.Marco.general theme" \
         "org.mate.Marco.general button-layout" "org.mate.background show-desktop-icons" \
         "org.mate.background background-fade" "org.mate.background picture-filename" \
         "org.mate.background picture-options" "org.gnome.desktop.interface gtk-theme" \
         "org.gnome.desktop.interface cursor-theme"; do
  # shellcheck disable=SC2086
  gsettings reset $k 2>/dev/null
done
dconf reset -f /org/mate/panel/   # empty = MATE's default panel layout on next start
if [ -n "$B" ]; then
  dconf_load /org/mate/ "$B" || warn "could not load $B"
fi
rm -f "$CFG/settings.json" "$CFG/dock.json" "$CFG/widgets.json" "$CFG/wallpaper-set"
[ -n "$B" ] && echo "    (backup kept at $B)" || rmdir "$CFG" 2>/dev/null

if [ $PURGE = 1 ]; then
  say "removing downloaded themes, fonts and wallpapers"
  rm -rf "$HOME/.themes/Nordic" "$HOME/.icons/Bibata-Modern-Classic" \
         "$HOME/.icons/Tela-circle-nord" "$HOME/.icons/Tela-circle-nord-dark" "$HOME/.icons/Tela-circle-nord-light" \
         "$HOME/.local/share/fonts/ghibli" "$HOME/Pictures/wallpapers/ghibli" \
         "$HOME/Pictures/wallpapers/ghibli-night"
  fc-cache -f "$HOME/.local/share/fonts" >/dev/null 2>&1
fi

if [ -n "${DISPLAY:-}" ] && pgrep -u "$USER" -x mate-panel >/dev/null 2>&1; then
  setsid -f mate-panel --replace >/dev/null 2>&1
fi
say "done. Log out and back in for a completely clean session."
