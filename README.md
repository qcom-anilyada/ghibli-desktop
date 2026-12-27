# Ghibli desktop

A calm, Nord-coloured, Studio-Ghibli-style look for the **MATE** desktop on Ubuntu:

- **Wallpapers:** two sets of Ghibli-style images: `ghibli` (six images recoloured to the Nord palette, the default) and `ghibli-night` (eight darker images in their original colours, picked so the widgets stand out). The current set rotates every 30 minutes, and there is a *Next wallpaper* button.
- **Clock and weather:** a dot-matrix clock, plus weather and a week calendar, drawn with conky.
- **Desktop cards:**
  - **AI research papers** (Hugging Face trending, with upvotes);
  - **market news** with India / US tabs (Google Finance, with publish times);
  - each card is clickable and scrollable and has its own show/hide toggle.
- **Task dock:** a centred dock in the bottom bar.
  - It has pinned apps and dots for open windows.
  - Each workspace has its own set of open apps, and a switcher at the end of the dock shows, renames and adds workspaces.
  - A workspace's apps can be saved under a name and reopened later in one click.
  - Minimised windows go into their icon with a "genie into the lamp" animation.
- **Themes:** Nordic GTK theme, Tela-circle (nord) icons and the Bibata cursor. Window borders are easy to grab for resizing.
- **Select-to-copy:** selecting text copies it, and it pastes with Ctrl+V or a middle click.
- **Layout:** everything lays itself out on one grid and adapts when the screen size changes.

## Requirements

- Ubuntu 22.04 or 24.04. Other Ubuntu-based distros such as Linux Mint or Pop!_OS probably work too.
- A **MATE session on X11**. The dock and the widgets use MATE's window manager (Marco) and its panel, so they **don't work in Ubuntu's default GNOME/Wayland session**. The installer installs MATE for you. Afterwards, log out, click the ⚙ gear on the login screen, choose **MATE**, and log in.
- Internet access during install, to fetch the themes, fonts and wallpapers.

## Install

```sh
git clone <this repo> ghibli-desktop     # or download and extract the .tar.gz
cd ghibli-desktop
./install.sh
```

It asks for your sudo password once, for `apt install`, and asks which city to show the weather for. If you leave the city empty, it detects your city from your IP.

Options:

| Option | Effect |
|---|---|
| `--city "Tokyo"` | Set the weather city without being asked |
| `--yes` | No questions asked |
| `--no-apt` | Skip apt and install the packages yourself (the list is in `install.sh`) |
| `--refresh` | Download the themes, fonts and wallpapers again |
| `--assets DIR` | Use files you already downloaded into DIR (e.g. if a proxy blocks GitHub downloads). The names don't matter: files are matched by sha256, and the URLs are in `install.sh` and `wallpapers/sources.txt`. |

Everything goes into your home folder. Nothing system-wide changes except the apt packages. You can re-run `install.sh` at any time, for example to change the city.

## Using it

| | |
|---|---|
| `theme-switch next` | next wallpaper |
| `theme-switch wallpapers` | list the wallpaper sets (`*` marks the current one) |
| `theme-switch wallpapers ghibli-night` / `ghibli` / `next` | switch to a wallpaper set, or to the next one. The rotation and the *Next wallpaper* button follow the switch. |
| `theme-switch layout side` / `center` | move the clock to the top-right / the centre |
| `theme-switch ghibli` | re-apply the whole look (e.g. after changing themes) |
| `ghibli-dock add firefox` / `remove firefox` / `list` | pin, unpin or list the dock apps (right-clicking an icon works too) |
| `ghibli-dock workspaces` / `rename 2 "Research"` | list the workspaces / name one (`rename 2` with no name clears it). Right-clicking a workspace in the dock does the same. |
| `ghibli-dock workspaces add` / `remove` / `count 6` | add a workspace / remove the last one / set how many there are (the **+** at the end of the dock adds one too) |
| `ghibli-dock save "Research"` / `open "Research"` | save the apps on this workspace / reopen them here (`-w 3`: on workspace 3 instead) |
| `ghibli-dock saved` / `forget "Research"` | list / delete the saved workspaces |
| `ghibli-dock restart` / `stop` | restart or stop the dock on this display (it restarts itself if it ever crashes) |
| `~/.config/conky/Ghibli/start.sh off weather` | hide a conky widget (`weather`, `clock`, `calendar`). The toggles on the desktop do the same. |

- **Dock:**
  - left click opens or raises an app, or minimises it; with several windows it shows their previews;
  - hover an icon to see previews of its open windows: click one to bring it up, × or a middle click closes it
    (set `"previews": "multi"` or `"off"` in `dock.json` to show them only for apps with several windows, or never);
  - middle click opens a new window;
  - right click shows the window list and the pin/unpin options;
  - drag an icon to reorder.
- **Workspaces:**
  - every workspace has its own dock: the pinned apps are the same everywhere, but the dots, previews and running apps only count the windows on the current workspace. Windows set to show on all workspaces appear on each one. Clicking a pinned app that is only open on another workspace opens a new window here;
  - the pills at the end of the dock are the workspaces (`2 · Research` once named). Click or scroll on them to switch, and right-click one to rename it or to bring its windows here. A dot under a pill means that workspace has windows;
  - to move windows: right-click an icon and choose *Move to workspace*, right-click a window preview, or drag a preview onto a pill. The icon menu also lists the app's windows on the other workspaces, with *Go to workspace…* and *Move here*;
  - the names are Marco's own workspace names, so they also show in its Ctrl+Alt+arrow switcher. Ctrl+Shift+Alt+arrow still moves the focused window;
  - the **+** after the pills adds a workspace (drop a window preview on it to move that window to a new one). Right-click the last workspace to remove it: its windows move to the one before;
  - in `dock.json`, `"workspaces": "all"` brings back one dock showing every workspace's windows, and `"switcher": false` hides the pills.
- **Saved workspaces:**
  - right-click a workspace → *Save workspace as…* saves its apps under a name, with each window's size, position and maximised/minimised state;
  - right-click any workspace → *Open saved here ▸* reopens them all on that workspace in one click (right-click **+** → *New workspace from saved* opens them on a new one). It always opens new windows, and an unnamed workspace takes the saved name;
  - terminals reopen in the folder they were in (read from the window title that Ubuntu's bash prompt sets), and Caja windows on the folder they showed;
  - what is inside an app is not saved: terminal history, open files and unsaved text start fresh, and browsers restore their own tabs. Apps without a `.desktop` file can't be reopened and are left out;
  - they are stored in `~/.config/ghibli/workspaces.json`.
- **Wallpapers:**
  - put your own `.jpg`/`.png` files into a set's folder (e.g. `~/Pictures/wallpapers/ghibli/`) and they join its rotation;
  - any new folder of images in `~/Pictures/wallpapers/` is a new set: `theme-switch wallpapers` lists it, and `theme-switch wallpapers FOLDER` switches to it;
  - the current set is stored in `~/.config/ghibli/wallpaper-set`;
  - `wallpapers/nordify.py in.jpg out.jpg` recolours any image to the Nord palette the same way as the `ghibli` set.
- **Settings:**
  - `~/.config/ghibli/settings.json` holds the weather city;
  - `dock.json` holds the pinned apps;
  - `widgets.json` records which widgets are shown.
- **Links:** they open in your default browser. Market news uses headless Google Chrome when it's installed (the Google Finance page needs it), otherwise the Google News feed.

## Uninstall

```sh
./uninstall.sh            # remove our scripts and restore your previous MATE settings
./uninstall.sh --purge    # ...and also the downloaded themes, icons, fonts and wallpapers
```

The apt packages, including MATE, are left installed. Remove them with apt if you want to.

## What's where

```
bin/                 ghibli-dock, ghibli-wallpaper, theme-switch   -> ~/.local/bin
share/ghibli/        layout grid, desktop cards, font helper       -> ~/.local/share/ghibli
conky/Ghibli/        clock / weather / calendar widgets            -> ~/.config/conky/Ghibli
themes/Nordic-Resize Marco window borders                          -> ~/.themes
autostart/           session autostart entries                     -> ~/.config/autostart
panel/bottom.dconf   the bottom bar layout
wallpapers/          sources.txt / ghibli-night.txt (pinned URLs + sha256), nordify.py, fit.py
```

## Troubleshooting

- **No widgets after login:** run `theme-switch ghibli`. Logs are in `~/.cache/ghibli-cards/app.log` and `~/.cache/ghibli-conky.log`.
- **No dock:** run `ghibli-dock restart`. Its log is in `~/.cache/ghibli-dock/<host>-d<display>.log`.
- **Weather shows `offline`:** wttr.in was unreachable. It retries every 30 minutes.
- **Squares instead of dots in the clock:** the fonts are missing. Run `./install.sh --refresh`.
- **Black instead of transparent widget backgrounds:** this means the widgets couldn't read the root window background. It can happen if another tool sets the wallpaper. Set the wallpaper with `theme-switch next`.

## Releases

What changed in each version is in [CHANGELOG.md](CHANGELOG.md). Releases are published only when
you ask for one:

1. Add a section at the top of `CHANGELOG.md`, for example `## v1.1 — 2027-01-10`, with the
   notes. Commit and push it.
2. On GitHub, open **Actions → release → Run workflow**, pick the branch (`main`), enter the
   version (`v1.1`) and run it.

The workflow (`.github/workflows/release.yml`) tags the branch's latest commit with that version
and publishes the GitHub release, with the changelog section as its notes plus the source
archives. It stops without publishing anything if the version has no changelog section or is
already released.

## Licence

MIT for the scripts (see `LICENSE`). The themes, fonts and wallpapers belong to their authors; see [THIRD_PARTY.md](THIRD_PARTY.md).
