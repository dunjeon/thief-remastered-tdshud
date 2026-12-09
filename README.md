# TDS HUD — Thief: The Dark Project Remastered

Deadly Shadows-style compass for the light gem: the far half of a copper compass ring arcs over
the game's own light gem at the bottom centre of the screen. The ring turns as you look around;
the letter under the pointer is the way you face (N is bright cyan).

- **Gem**: the game's own 3D light gem, untouched (since v0.11).
- **Arc**: 2D, drawn by the script around the gem's top: copper band, engraved track with ticks and
  N/E/S/W, ends beside the gem. The game draws its gem UNDER the script HUD, so the arc leaves the
  gem's box empty.
- Compact: about 310 x 100 px at 1080p (v0.10's full ring with its own gem was 338 x 166).
- Sharp: drawn from a 3x art sheet as a scaled overlay (since v0.12), so it isn't blown up with the
  HUD canvas.

## Download & install
1. Download **TDS-HUD-v<version>.zip** from [Releases](https://github.com/dunjeon/thief-remastered-tdshud/releases/latest) and unzip it anywhere.
2. Quit the game, then run the installer:
   - **Windows:** double-click `INSTALL.bat`
   - **Linux / Steam Deck:** run `./install_linux.sh`
3. Done. It finds the game through Steam, copies `tdshud.kpf` into the game's `mods` folder and adds
   it to `mod_path` in `cam_mod.ini` (backup kept as `cam_mod.ini.bak-tdshud`).

To remove it: `UNINSTALL.bat` / `./uninstall_linux.sh`. Manual steps are in the zip's `INSTALL.txt`.
Also on the [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3852616674) (the game
can't load Workshop mods yet, so the Workshop page explains how to copy the file in by hand).

## Building from source
Linux: `./build.sh install`; `./release.sh` makes the release zip in `dist/` (packs `src/` only, no
art rebuild). Art needs Python 3 + Pillow and Thief: Deadly Shadows (copper grain texture); game
files are read at build time, nothing from them is kept in `src`.

## Files
- `release/installer/`: `install.ps1` (Windows, run by INSTALL.bat) and `install.py` (Linux), same logic.
- `tools/make_art.py`: `src/intrface/tdshud_arc.png` (64 headings, 8x8, 138x48 each; stock gem centre
  at 69,39, ring centre 5 px above it so the gem's corners clear the band), `tdshud_arc_hr.png`
  (the same at 3x, 4 columns) and `build/preview*.png`. Copper = TDS `STMgoodnessA_D` grain
  coloured with a ramp sampled from the stock gem frame. The stock gem box (70x24 canvas px, from
  the UICRY models' bbox) is kept clear.
- `tools/utx.py`: reads textures from TDS `.utx` packages (UE2 v95/v88).
- `tools/compass_offset.py`: prints each mission's Compass Offset in a .kpf/.zip (see Facts learned).
- `src/sq_scripts/tdshud.nut`: draws the arc. Registers with the Remaster's EE player core
  (`ND.g_PlayerCore.AddHandler`), falls back to its own `IDarkOverlayHandler`.
- `src/dbmods/tdshud.dml`: puts `TdsHudPlayer` on `Avatar` so registration happens when scripts begin.

## Install notes (by hand)
Add `kpf:/mods/tdshud` anywhere on `mod_path` in `Saved Games/Nightdive Studios/Thief Remastered/cam_mod.ini`
(or tick it under Extras > Mods). Since v0.11 the order no longer matters.

## Facts learned
- Overlay canvas is 853x480 at 16:9 (`Engine.GetCanvasSize`), stretched to the screen (2.25x at
  1080p); bitmaps draw 1:1 in canvas pixels. EE's `ND.Graphics.CanvasSize()` halves it (wrong here).
- Only one DarkOverlay handler per script module; the EE scripts own it.
- Stock gem centre on screen: canvas ~(427, 464) (confirmed from screenshots); about 53 canvas px per
  model unit; size ~70x24 canvas px.
- Hiding the stock gem via a transparent texture doesn't work (its material ignores alpha -> black).
- Compass: `Camera.GetFacing().z` is degrees CCW from world +X. The stock compass's red point =
  world -X (`TDSHUD_NORTH_FACING` 180), checked in game. The engine also adds a per-mission
  Compass Offset, stored in the mission file's `MAPISRC` tagfile chunk (int source mission, int
  compass offset), not on an object, so the script can't read it and assumes 0. Stock T1 missions
  have no MAPISRC chunk; The Black Parade, Thief: The Mirror (thief-ttm) and cityblock are all 0
  (checked 2026-12-07). For a new FM run `tools/compass_offset.py` on it.

- Sharper HUD art: `DarkOverlay.DrawBitmap` draws 1:1 on the ~853x480 canvas, which is stretched to the
  screen. A transparent overlay item (`CreateTOverlayItem` at 3x size, filled from a 3x sheet in
  `Begin/EndTOverlayUpdate`, shown at 1x with `UpdateTOverlaySize`) renders at screen resolution and
  keeps PNG alpha. It needs `DrawTOverlay`, which thiefee's `ND.PlayerOverlay` doesn't pass on, so the
  mod adds a handler extending it (both handlers run; if ours ever replaced it, ours forwards
  `DrawHUD`). Falls back to plain drawing if the overlay isn't drawn.
  The game drops overlay items when it rebuilds its UI (menus, other screens): remake them in
  `OnUIEnterMode` (the handler gets it on every return to the game).

## Tunables
`tdshud.nut`: `TDSHUD_NORTH_FACING` (default 180 = world -X, matches the stock compass),
`TDSHUD_GEM_FROM_BOTTOM` / `TDSHUD_GEM_DX` / `TDSHUD_GEM_DY` (where the arc's centre goes),
`TDSHUD_USE_HR` (0 = plain canvas drawing, no scaled overlay), `TDSHUD_DEBUG`.

## Status
- v0.1–0.3 (2026-12-07): 2D gem experiments; sizing/placement learned from user screenshots.
- v0.5–0.6 (2026-12-07): user asked for the real 3D look and suggested reusing the original gem model.
  Stock gem models moved into the ring; 2D gem and stock-gem hiding removed. Untested in game:
  first in-game try showed nothing: the gem was hidden under the solid ring face. v0.6 cuts a window. Untested.
- v0.7 (2026-12-07): moving/enlarging the 3D gem failed (clipped to its box: only a strip showed).
  Now: own gem from the stock art in the ring + stock gem moved out of its box. Untested.
- v0.8 (2026-12-07): compass flipped: the way you face is at the top (far side), pointer above it.
- 2026-12-07: v0.8 tested in game by the user and released on the Steam Workshop (id 3852616674).
- v0.9 (2026-12-07): north fixed: TDSHUD_NORTH_FACING 90 -> 180 (world -X), matching the stock compass red point (was 90 degrees off). Verified in game against the stock compass (straight ahead and 90 degrees turned).
- 2026-12-07: v0.9 uploaded to the Workshop; description now says the compass is verified. Fan mission
  Compass Offsets checked (all 0), `tools/compass_offset.py` added.
- v0.10 (2026-12-09): light gem no longer jitters between brightness levels. `make_art.py` cut the
  stock gem atlas at a 98.2 px row pitch; the real pitch is 98 px, so frames drifted 0-2 texture px
  (up to ~0.85 px on screen). Reported by a Workshop user; checked in game.
- v0.11 (2026-12-09): a Workshop user found the ring too big (close to the health display). New
  layout: the game's own 3D gem is back, with only the far half of the ring arcing over it (the
  user's idea). Gem models and 2D gem removed; `make_gem_models.py` dropped (see git history).
  Placement and art tuned from in-game screenshots.
- v0.12 (2026-12-09): from player feedback: ring raised 5 px so the gem's top corners no longer cut
  into it, and the arc is sharp (3x sheet drawn as a scaled overlay; was upscaled 2.25x at 1080p).
  Checked in game.
- v0.13 (2026-12-09): the arc's ends overlapped the gem's frame by ~1 screen px at the lower right
  (the cut-out was 0.5 px narrower than the gem). Ends now stop 3 px sooner and the cut-out is 1 px
  wider each side; nothing touches the gem. Checked in game.
- v0.14 (2026-12-09): the HUD vanished after opening a menu or another screen: the game drops
  overlay items when it rebuilds its UI. The item is now remade on `OnUIEnterMode` and refilled about
  once a second. Checked in game.

## License
MIT, see [LICENSE](LICENSE). This covers the scripts and tools.

**Game assets are not covered.** `src/intrface/tdshud_arc.png` and `tdshud_arc_hr.png` are generated by `tools/make_art.py`
from a *Thief: Deadly Shadows* grain texture (Ion Storm / Eidos; the texture itself is not included)
coloured with the Remaster's gem colours (Nightdive Studios).
