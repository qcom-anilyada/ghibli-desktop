# Changelog

Each section here becomes the notes of a GitHub release. To publish one, see
[Releases](README.md#releases) in the README.

## v1 — 2026-12-28

The first release of Ghibli desktop: a calm, Nord-coloured, Studio-Ghibli-style look for the
MATE desktop on Ubuntu 22.04 and 24.04 (X11). Install it with `./install.sh`, and see the README
for requirements and usage.

### The look
- **Wallpapers:** two sets that rotate every 30 minutes. `ghibli` has six images recoloured to the
  Nord palette, and `ghibli-night` has eight darker ones. Your own images can be added to a set,
  and any new folder in `~/Pictures/wallpapers/` becomes a set (`theme-switch wallpapers NAME`).
- **Desktop widgets:** a dot-matrix clock, weather, a week calendar, and cards for trending AI
  research papers and for India / US market news. Each one can be shown or hidden.
- **Themes:** the Nordic GTK theme, Tela-circle (nord) icons, the Bibata cursor, and window
  borders that are easy to grab.
- **Select-to-copy**, and a layout that adapts when the screen size changes.

### Task dock
- A centred dock in the bottom bar, with pinned apps (`ghibli-dock add` / `remove`, or
  right-click), dots for open windows, window previews on hover, and a "genie into the lamp"
  animation when a window is minimised.
- **Per-workspace windows:** each workspace has its own open apps. Move windows from the icon or
  preview menus, or by dragging a preview onto a workspace pill.
- **Workspace switcher:** click or scroll to switch, right-click to rename (`2 · Research`).
  The **+** pill adds a workspace, and the last one can be removed (its windows move to the one
  before).
- **Saved workspaces:** right-click a workspace → *Save workspace as…*, then reopen all its
  apps later in one click with *Open saved here ▸*. Each window comes back at its saved size,
  position and maximised/minimised state. Terminals reopen in their folder, and Caja on the
  folder it showed. App contents (terminal history, open files, tabs) are not saved.
- **Commands:** `ghibli-dock save | open | saved | forget`, `ghibli-dock workspaces add | remove | count N`
  and `ghibli-dock rename N NAME`.
- There is one dock per display, and it restarts itself if it crashes.

### Known issues
- Running `install.sh` while a MATE panel is up can, rarely, mix Ubuntu MATE's default panel
  layout into the bottom bar. To fix it, run
  `dconf load /org/mate/panel/ < panel/bottom.dconf && setsid -f mate-panel --replace`.
