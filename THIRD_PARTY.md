# Third-party components

Only `themes/Nordic-Resize/` is shipped in this repository. Everything else is
downloaded by `install.sh` from its original source, pinned to a fixed version and
checked against a sha256 sum.

| Component | Author | Licence | Source | How it's used |
|---|---|---|---|---|
| Nordic GTK theme v2.2.0 | Eliver Lara | GPL-3.0 | https://github.com/EliverLara/Nordic | GTK theme, downloaded to `~/.themes/Nordic` |
| **Nordic-Resize** (in this repo) | derived from Nordic | GPL-3.0 | `themes/Nordic-Resize/` | Nordic's Marco (metacity-1) theme with wider, grab-able resize borders |
| Tela-circle icon theme (tag 2026-07-07) | Vince Liuice | GPL-3.0 | https://github.com/vinceliuice/Tela-circle-icon-theme | icons, `nord` colour, installed with its own `install.sh` into `~/.icons` |
| Bibata Modern Classic v2.0.7 | Abdulkaiz Khatri (ful1e5) | GPL-3.0 | https://github.com/ful1e5/Bibata_Cursor | cursor theme, `~/.icons` |
| Doto | Óliver Lalan | SIL OFL 1.1 | https://github.com/google/fonts/tree/main/ofl/doto | the dot-matrix font; `install.sh` cuts two static rounded instances named "Doto Round" (allowed: Doto has no Reserved Font Name) |
| Space Mono | Colophon Foundry | SIL OFL 1.1 | https://github.com/google/fonts/tree/main/ofl/spacemono | widget text |

The OFL text for both fonts is saved next to them in `~/.local/share/fonts/ghibli/`.

## Wallpapers

The wallpapers are **not** included in this repository. `install.sh` downloads them from
[wallhaven.cc](https://wallhaven.cc). It recolours the `ghibli` set to the Nord palette on your
machine (`wallpapers/nordify.py`); the `ghibli-night` set keeps its original colours and is only
downscaled (`wallpapers/fit.py`). They are fan art and stills in the style of Studio
Ghibli films. The rights stay with their creators and rights holders, and they are for
personal desktop use. The pages are:

| File | Source page |
|---|---|
| 01-meadow | https://wallhaven.cc/w/96l5xd |
| 02-lantern | https://wallhaven.cc/w/x17oqo |
| 03-forest | https://wallhaven.cc/w/z8zkmw |
| 04-totoro | https://wallhaven.cc/w/5dlxq8 |
| 05-tracks | https://wallhaven.cc/w/e8xzvl |
| 06-train | https://wallhaven.cc/w/r28qk7 |

`ghibli-night` set:

| File | Source page |
|---|---|
| 01-lantern-depths | https://wallhaven.cc/w/5g3pl8 |
| 02-kiki-night-city | https://wallhaven.cc/w/r2oy3w (artist: https://www.deviantart.com/ricodz) |
| 03-totoro-tree-night | https://wallhaven.cc/w/x8oxez (artist: https://www.artstation.com/artwork/b5Pw5a) |
| 04-misty-fields | https://wallhaven.cc/w/weqzzr (still from *Only Yesterday*, https://www.ghibli.jp/works/omoide/) |
| 05-hotel-dusk | https://wallhaven.cc/w/r7rrp7 |
| 06-garden-night | https://wallhaven.cc/w/d5987g |
| 07-totoro-moon | https://wallhaven.cc/w/4ygx17 (artist: http://cargocollective.com/SLiD3/) |
| 08-totoro-minimal | https://wallhaven.cc/w/4dp5zo |

If you publish screenshots or forks, link back to these pages. To use your own images
instead, put any `.jpg`/`.png` files in `~/Pictures/wallpapers/ghibli/`, or make a new set folder
next to it (see the README).

## Online data used by the widgets

- Weather: [wttr.in](https://wttr.in), refreshed every 30 minutes.
- AI papers: [Hugging Face trending papers](https://huggingface.co/papers/trending).
- Market news: [Google Finance](https://www.google.com/finance/) when Google Chrome is
  installed (read headlessly with its own profile), otherwise the Google News RSS feed.
