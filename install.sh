#!/usr/bin/env bash
# Ghibli desktop installer for Ubuntu + MATE (X11). Run as your normal user, not root.
#
#   ./install.sh [--yes] [--no-apt] [--city NAME] [--refresh] [--assets DIR]
#
#   --yes        don't ask questions (city defaults to auto-detect)
#   --no-apt     skip the `sudo apt install` step (install the packages yourself)
#   --city NAME  weather city, e.g. --city "London" ("" = detect from your IP)
#   --refresh    re-download themes, fonts and wallpapers even if already present
#   --assets DIR use files already downloaded into DIR (any names; matched by sha256),
#                e.g. when GitHub downloads are blocked by a proxy
#
# Safe to re-run. Your current MATE settings are backed up to ~/.config/ghibli/ first;
# ./uninstall.sh puts them back.
set -uo pipefail

REPO=$(cd "$(dirname "$0")" && pwd)
YES=0 APT=1 REFRESH=0 CITY= CITY_GIVEN=0 ASSETS=
while [ $# -gt 0 ]; do
  case "$1" in
    --yes|-y) YES=1 ;;
    --no-apt) APT=0 ;;
    --refresh) REFRESH=1 ;;
    --city) shift; CITY=${1-}; CITY_GIVEN=1 ;;
    --city=*) CITY=${1#--city=}; CITY_GIVEN=1 ;;
    --assets) shift; ASSETS=${1-} ;;
    --assets=*) ASSETS=${1#--assets=} ;;
    -h|--help) sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1 (see --help)"; exit 1 ;;
  esac
  shift
done

say()  { printf '\033[1;36m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!!\033[0m  %s\n' "$*" >&2; }
die()  { printf '\033[1;31mxx\033[0m  %s\n' "$*" >&2; exit 1; }
ask()  { [ "$YES" = 1 ] && return 0; read -rp "$1 [Y/n] " a; case "$a" in ''|[Yy]*) return 0 ;; *) return 1 ;; esac; }

[ "$(id -u)" -ne 0 ] || die "run this as your normal user (it installs into your home folder and asks for sudo only for apt)"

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

# ------------------------------------------------------------------ 1. preflight
. /etc/os-release 2>/dev/null || true
[ "${ID:-}" = ubuntu ] || [[ "${ID_LIKE:-}" == *ubuntu* ]] || warn "this is made for Ubuntu (found: ${PRETTY_NAME:-unknown}); continuing anyway"
SESSION_OK=1
if [ "${XDG_SESSION_TYPE:-x11}" = wayland ]; then
  SESSION_OK=0; warn "you are in a Wayland session; this theme needs X11"
fi
case "${XDG_CURRENT_DESKTOP:-}${DESKTOP_SESSION:-}" in
  *MATE*|*mate*) ;;
  *) SESSION_OK=0
     warn "you are not in a MATE session (XDG_CURRENT_DESKTOP='${XDG_CURRENT_DESKTOP:-}')."
     warn "Everything will be installed now; to see it, log out, click the gear icon on the"
     warn "login screen, choose \"MATE\", and log in again." ;;
esac

cat <<EOF

  Ghibli desktop will:
    - install packages with apt (asks for your password)$( [ $APT = 0 ] && echo ' [skipped: --no-apt]')
    - download Nordic (GTK), Tela-circle (icons), Bibata (cursor), Doto + Space Mono (fonts)
      and 14 wallpapers in two sets, all checked against pinned sha256 sums
    - copy its scripts to ~/.local/bin, ~/.local/share/ghibli, ~/.config/conky/Ghibli
    - replace your MATE panels with one bottom bar + a centred dock, and hide desktop icons
    - back up your current MATE settings first (undo with ./uninstall.sh)

EOF
ask "Continue?" || exit 0

# ------------------------------------------------------------------ 2. packages
PKGS=(mate-desktop-environment-core mate-applet-brisk-menu conky-all autocutsel
      python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0 python3-pil python3-fonttools
      curl x11-utils xz-utils fonts-noto-color-emoji fonts-ubuntu dconf-cli)
missing=()
for p in "${PKGS[@]}"; do
  dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q 'ok installed' || missing+=("$p")
done
if [ ${#missing[@]} -gt 0 ]; then
  if [ $APT = 1 ]; then
    say "installing: ${missing[*]}"
    echo "    sudo apt-get install -y ${missing[*]}"
    sudo apt-get update -qq && sudo apt-get install -y "${missing[@]}" || die "apt failed; fix it and re-run"
  else
    warn "not installed (you used --no-apt): ${missing[*]}"
  fi
fi
for c in python3 curl gsettings dconf conky sha256sum tar; do
  command -v "$c" >/dev/null || die "'$c' is missing; install the packages above and re-run"
done
for m in gi:python3-gi PIL:python3-pil fontTools:python3-fonttools; do
  python3 -I -c "import ${m%%:*}" 2>/dev/null || warn "${m#*:} is missing; some steps will fail"
done

# ------------------------------------------------------------------ 3. backup
CFG=$HOME/.config/ghibli
mkdir -p "$CFG"
if ! ls "$CFG"/backup-*.dconf >/dev/null 2>&1; then  # keep the very first (pre-Ghibli) backup
  B="$CFG/backup-$(date +%Y%m%d-%H%M%S).dconf"
  dconf dump /org/mate/ > "$B" && say "backed up your MATE settings to $B"
fi

# ------------------------------------------------------------------ 4. third-party assets
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
LOCAL=$TMP/local.sha256
if [ -n "$ASSETS" ]; then
  [ -d "$ASSETS" ] || die "--assets: no such folder: $ASSETS"
  find "$ASSETS" -maxdepth 2 -type f -size -200M -exec sha256sum {} + > "$LOCAL" 2>/dev/null
fi
fetch() {  # fetch URL SHA256 OUTFILE
  local hit try
  hit=$(grep -m1 "^$2 " "$LOCAL" 2>/dev/null | cut -d' ' -f3-)
  if [ -n "$hit" ]; then cp "$hit" "$3" && return 0; fi
  for try in 1 2 3; do
    curl -sfL --retry 4 --retry-all-errors --retry-delay 2 --connect-timeout 20 --max-time 600 -o "$3" "$1" && break
    rm -f "$3"; [ $try = 3 ] || sleep $((try * 5))
  done
  [ -s "$3" ] || { warn "download failed: $1${ASSETS:+ (and not found in $ASSETS)}"; return 1; }
  echo "$2  $3" | sha256sum -c --quiet - >/dev/null 2>&1 \
    || { warn "checksum mismatch, not installing: $1"; rm -f "$3"; return 1; }
}
mkdir -p "$HOME/.themes" "$HOME/.icons" "$HOME/.local/share/fonts/ghibli"

if [ $REFRESH = 1 ] || [ ! -f "$HOME/.themes/Nordic/gtk-3.0/gtk.css" ]; then
  say "GTK theme: Nordic v2.2.0"
  if fetch https://github.com/EliverLara/Nordic/releases/download/v2.2.0/Nordic.tar.xz \
       d162d694e13bec518636b193fbe84ccea44da9a81a89015c6713f6b258ee36d5 "$TMP/nordic.tar.xz"; then
    mkdir "$TMP/nordic" && tar -xJf "$TMP/nordic.tar.xz" -C "$TMP/nordic" && [ -d "$TMP/nordic/Nordic/gtk-3.0" ] \
      && rm -rf "$HOME/.themes/Nordic" && cp -r "$TMP/nordic/Nordic" "$HOME/.themes/" || warn "Nordic: unexpected archive"
  fi
fi

if [ $REFRESH = 1 ] || [ ! -f "$HOME/.icons/Bibata-Modern-Classic/index.theme" ]; then
  say "cursor: Bibata-Modern-Classic v2.0.7"
  if fetch https://github.com/ful1e5/Bibata_Cursor/releases/download/v2.0.7/Bibata-Modern-Classic.tar.xz \
       7d3495864e5bbef02f5e77de760b2905903b63c71495a78ef6306d19a3b556d8 "$TMP/bibata.tar.xz"; then
    mkdir "$TMP/bibata" && tar -xJf "$TMP/bibata.tar.xz" -C "$TMP/bibata" && [ -d "$TMP/bibata/Bibata-Modern-Classic/cursors" ] \
      && rm -rf "$HOME/.icons/Bibata-Modern-Classic" && cp -r "$TMP/bibata/Bibata-Modern-Classic" "$HOME/.icons/" || warn "Bibata: unexpected archive"
  fi
fi

if [ $REFRESH = 1 ] || [ ! -f "$HOME/.icons/Tela-circle-nord-dark/index.theme" ]; then
  say "icons: Tela-circle (nord), release 2026-07-07"
  if fetch https://github.com/vinceliuice/Tela-circle-icon-theme/archive/refs/tags/2026-07-07.tar.gz \
       0a8aee6e95f19ff96cc497d804c75e2af4271a5e6472c55891fb8ac5b099b59b "$TMP/tela.tar.gz"; then
    mkdir "$TMP/tela" && tar -xzf "$TMP/tela.tar.gz" -C "$TMP/tela" \
      && (cd "$TMP" && bash "$TMP/tela/Tela-circle-icon-theme-2026-07-07/install.sh" -d "$HOME/.icons" nord >/dev/null) \
      || warn "Tela-circle install failed"
  fi
fi

GF=https://raw.githubusercontent.com/google/fonts/f8656d9819bfc7754f09a597410c58825a5efcfc/ofl
FD=$HOME/.local/share/fonts/ghibli
if [ $REFRESH = 1 ] || [ ! -f "$FD/DotoRound-Bold.ttf" ] || [ ! -f "$FD/SpaceMono-Regular.ttf" ]; then
  say "fonts: Doto (rounded) + Space Mono"
  ok=1
  while read -r f sum path; do
    fetch "$GF/$path" "$sum" "$TMP/$f" || ok=0
  done <<'EOF'
Doto.ttf               6f4fe7d37853b91df3698daa84cde2dbe1c9695d88c986e6510134910337d426 doto/Doto%5BROND,wght%5D.ttf
SpaceMono-Regular.ttf  95837e182baeeada83368f7748db28357f0a1b75c6b84ff7065b5edf933c8e18 spacemono/SpaceMono-Regular.ttf
SpaceMono-Bold.ttf     405e73d41afb7e5906efce206a326af5c956f38e255f35421c260e861e599c59 spacemono/SpaceMono-Bold.ttf
SpaceMono-Italic.ttf   eca264c8690a91fe837d19a6badf2d88961610c4c8aafcb196526192a9f258c5 spacemono/SpaceMono-Italic.ttf
EOF
  for f in SpaceMono-Regular.ttf SpaceMono-Bold.ttf SpaceMono-Italic.ttf; do
    [ -f "$TMP/$f" ] && cp "$TMP/$f" "$FD/"
  done
  if [ -f "$TMP/Doto.ttf" ]; then
    python3 -I "$REPO/share/ghibli/make-doto-round.py" "$TMP/Doto.ttf" "$FD" || { ok=0; warn "could not build Doto Round"; }
  fi
  curl -sfL --retry 4 --retry-all-errors --retry-delay 2 -o "$FD/OFL-Doto.txt" "$GF/doto/OFL.txt" || true
  curl -sfL --retry 4 --retry-all-errors --retry-delay 2 -o "$FD/OFL-SpaceMono.txt" "$GF/spacemono/OFL.txt" || true
  [ $ok = 1 ] || warn "some fonts are missing; the widgets will fall back to other fonts"
  fc-cache -f "$HOME/.local/share/fonts" >/dev/null 2>&1 || true
fi

# ------------------------------------------------------------------ 5. wallpapers
# Each set is a folder in ~/Pictures/wallpapers; switch with `theme-switch wallpapers NAME`.
wallset() {  # wallset SET LIST CONVERTER DESCRIPTION
  local WD=$HOME/Pictures/wallpapers/$1 name sum url args out src
  mkdir -p "$WD"
  say "wallpapers -> $WD ($4)"
  while read -r name sum url args; do
    case "$name" in ''|\#*) continue ;; esac
    out="$WD/$name.jpg"
    [ $REFRESH = 0 ] && [ -s "$out" ] && continue
    src="$TMP/wp-$1-$name.${url##*.}"
    # shellcheck disable=SC2086  # args are word-split on purpose
    fetch "$url" "$sum" "$src" && python3 -I "$REPO/wallpapers/$3" "$src" "$out.tmp.jpg" $args \
      && mv "$out.tmp.jpg" "$out" && echo "    $name" || { rm -f "$out.tmp.jpg"; warn "wallpaper $1/$name skipped"; }
  done < "$REPO/wallpapers/$2"
  [ -n "$(find "$WD" -maxdepth 1 \( -name '*.jpg' -o -name '*.png' \) -print -quit)" ] || warn "no wallpapers yet; drop any .jpg/.png into $WD"
}
wallset ghibli       sources.txt      nordify.py "downloaded from wallhaven.cc and colour-graded to the Nord palette"
wallset ghibli-night ghibli-night.txt fit.py     "downloaded from wallhaven.cc, original colours"

# ------------------------------------------------------------------ 6. our files
say "installing the Ghibli scripts"
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/ghibli" "$HOME/.config/conky/Ghibli" "$HOME/.config/autostart" \
         "$HOME/.cache/ghibli-cards"
install -m 755 "$REPO"/bin/* "$HOME/.local/bin/"
cp -r "$REPO/share/ghibli/." "$HOME/.local/share/ghibli/"
cp -r "$REPO/conky/Ghibli/." "$HOME/.config/conky/Ghibli/"
chmod +x "$HOME"/.config/conky/Ghibli/*.sh "$HOME"/.local/share/ghibli/cards/*.py
rm -rf "$HOME/.themes/Nordic-Resize" && cp -r "$REPO/themes/Nordic-Resize" "$HOME/.themes/"
for t in "$REPO"/autostart/*.desktop.in; do
  f=$(basename "$t" .in)
  python3 -I -c 'import sys; s=open(sys.argv[1]).read().replace("@HOME@", sys.argv[2]); open(sys.argv[3],"w").write(s)' \
    "$t" "$HOME" "$HOME/.config/autostart/$f"
done

if [ $CITY_GIVEN = 0 ]; then
  CITY=$(python3 -I -c 'import json,sys
try: print(json.load(open(sys.argv[1])).get("city",""))
except Exception: pass' "$CFG/settings.json" 2>/dev/null)
  if [ $YES = 0 ]; then
    read -rp "Weather city (e.g. London; leave empty to detect from your IP) [${CITY:-auto}]: " c
    [ -n "$c" ] && CITY=$c
  fi
fi
python3 -I -c 'import json,sys,os
p=sys.argv[1]
try: d=json.load(open(p))
except Exception: d={}
d["city"]=sys.argv[2].strip(); d.setdefault("browser","xdg-open")
json.dump(d,open(p+".tmp","w"),indent=1); os.replace(p+".tmp",p)' "$CFG/settings.json" "$CITY"
rm -f "$HOME/.cache/ghibli-weather.txt"
say "weather city: ${CITY:-auto-detect}"

# ------------------------------------------------------------------ 7. apply
say "applying MATE settings"
gs() { gsettings set "$@" 2>/dev/null || warn "could not set $1 $2 (is MATE installed?)"; }
gs org.mate.interface gtk-theme Nordic
gs org.mate.interface icon-theme Tela-circle-nord-dark
gs org.mate.interface enable-animations false
gs org.mate.peripherals-mouse cursor-theme Bibata-Modern-Classic
gs org.mate.Marco.general theme Nordic-Resize
gs org.mate.Marco.general button-layout 'menu:minimize,maximize,close'
gs org.mate.background show-desktop-icons false
gs org.mate.background background-fade false
gsettings set org.gnome.desktop.interface gtk-theme Nordic 2>/dev/null || true
gsettings set org.gnome.desktop.interface cursor-theme Bibata-Modern-Classic 2>/dev/null || true
dconf reset -f /org/mate/panel/ && dconf_load /org/mate/panel/ "$REPO/panel/bottom.dconf" || warn "could not set up the panel"

case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) warn "~/.local/bin is not on your PATH yet; it will be after you log in again" ;; esac

if [ $SESSION_OK = 1 ] && [ -n "${DISPLAY:-}" ] && pgrep -u "$USER" -x mate-session >/dev/null 2>&1; then
  say "starting it in this session"
  setsid -f mate-panel --replace >/dev/null 2>&1
  # replace this display's wallpaper loop and dock (an older version may be running)
  d=${DISPLAY##*:}; d=${d%%.*}
  for p in $(pgrep -u "$USER" -f "ghibli-wallpaper loop"); do
    pd=$(tr '\0' '\n' 2>/dev/null < /proc/$p/environ | sed -n 's/^DISPLAY=//p'); pd=${pd##*:}
    [ "${pd%%.*}" = "$d" ] && kill "$p" 2>/dev/null
  done
  "$HOME/.local/bin/ghibli-dock" stop 2>/dev/null
  setsid -f "$HOME/.local/bin/ghibli-wallpaper" loop 30 >/dev/null 2>&1
  pgrep -u "$USER" -x autocutsel >/dev/null || { autocutsel -fork; autocutsel -selection PRIMARY -fork; } 2>/dev/null
  sleep 2
  "$HOME/.local/bin/theme-switch" ghibli || warn "theme-switch failed; try logging out and back in"
  echo
  say "done. Enjoy!"
else
  echo
  say "installed. Log in to a MATE (X11) session to see it; everything starts automatically."
fi
cat <<'EOF'
    theme-switch next             next wallpaper (or the "Next wallpaper" button)
    theme-switch layout side      clock in the top-right (center = default)
    ghibli-dock add firefox       pin an app to the dock (or right-click an icon)
    ./uninstall.sh                put your old desktop back
EOF
