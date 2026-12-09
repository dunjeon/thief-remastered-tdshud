# TDS HUD — Thief: The Dark Project Remastered

Deadly Shadows layout for the light gem: the gem sits in the middle of a compass ring at the
bottom centre of the screen. The ring turns as you look around (the letter at the front is the way
you face; N is bright cyan).

- **Gem**: drawn by the script in the middle of the ring, using the Remaster's own gem art (the
  16 frames of `obj/txt16/ND-lightgem.dds` that its 3D gem model shows, cut out and shadowed).
- **Game's gem hidden**: the game draws its 3D gem (`obj/UICRY01..16.bin`) only inside a fixed box at
  the bottom of the screen, UNDER the script HUD, and clips it to that box. `make_gem_models.py`
  raises the models 3 units so they're clipped away entirely.
- **Ring**: 2D, drawn by the script, in the Remaster's copper style.

## Download & install
1. Download **TDS-HUD-v<version>.zip** from [Releases](https://github.com/dunjeon/thief-remastered-tdshud/releases/latest) and unzip it anywhere.
2. Quit the game, then run the installer:
   - **Windows:** double-click `INSTALL.bat`
   - **Linux / Steam Deck:** run `./install_linux.sh`
3. Done. It finds the game through Steam, copies `tdshud.kpf` into the game's `mods` folder and adds
   it to `mod_path` in `cam_mod.ini` **at the front**, so it loads before the game's own `thiefee` (backup kept as `cam_mod.ini.bak-tdshud`).

To remove it: `UNINSTALL.bat` / `./uninstall_linux.sh`. Manual steps are in the zip's `INSTALL.txt`.
Also on the [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3852616674) (the game
can't load Workshop mods yet, so the Workshop page explains how to copy the file in by hand).

## Building from source
Linux only: `./build.sh install` (`REBUILD_GEM=1` to remake the gem models); `./release.sh` makes the
release zip in `dist/` (packs `src/` only, no art rebuild). Needs Python 3 + Pillow, Wine,
Thief: Deadly Shadows (copper grain texture) and the GOG Thief Gold folder ("3ds to bin" Workshop
tools BintoE.exe / BSP.exe). Game files are read at build time; nothing from them is kept in src
except the converted gem models.

## Files
- `release/installer/`: `install.ps1` (Windows, run by INSTALL.bat) and `install.py` (Linux), same logic.
- `tools/make_gem_models.py`: stock UICRY*.bin -> BintoE -> scale/raise points -> BSP -> fix up.
  Gotchas: BSP drops a material line with `TRANSP 100` (removed, stock trans/illum/flags are
  patched back in afterwards); BintoE numbers polygon materials from 0 but BSP wants 1-based;
  BSP shifts V by +1.0 (patched back). The sidecar `.txt` bbox is scaled too.
- `tools/make_art.py`: `src/intrface/tdshud_cmp_back.png` / `tdshud_cmp_front.png` (64 headings,
  8x8; ring + marks behind / in front of the gem) and `build/preview*.png`.
  Copper = TDS `STMgoodnessA_D` grain coloured with a ramp sampled from the stock gem frame.
- `tools/utx.py`: reads textures from TDS `.utx` packages (UE2 v95/v88).
- `tools/compass_offset.py`: prints each mission's Compass Offset in a .kpf/.zip (see Facts learned).
- `src/sq_scripts/tdshud.nut`: draws the ring. Registers with the Remaster's EE player core
  (`ND.g_PlayerCore.AddHandler`), falls back to its own `IDarkOverlayHandler`.
- `src/dbmods/tdshud.dml`: puts `TdsHudPlayer` on `Avatar` so registration happens when scripts begin.

## Install notes (by hand)
`mod_path` in `Saved Games/Nightdive Studios/Thief Remastered/cam_mod.ini` must list
`kpf:/mods/tdshud` BEFORE `kpf:/mods/thiefee` (earlier = higher priority) so our gem models win.

## Facts learned
- Overlay canvas is 853x480 at 16:9 (`Engine.GetCanvasSize`), stretched to the screen (2.25x at
  1080p); bitmaps draw 1:1 in canvas pixels. EE's `ND.Graphics.CanvasSize()` halves it (wrong here).
- Only one DarkOverlay handler per script module; the EE scripts own it.
- Stock gem centre on screen: canvas ~(427, 464); about 53 canvas px per model unit.
- Hiding the stock gem via a transparent texture doesn't work (its material ignores alpha -> black).
- Compass: `Camera.GetFacing().z` is degrees CCW from world +X. The stock compass's red point =
  world -X (`TDSHUD_NORTH_FACING` 180), checked in game. The engine also adds a per-mission
  Compass Offset, stored in the mission file's `MAPISRC` tagfile chunk (int source mission, int
  compass offset), not on an object, so the script can't read it and assumes 0. Stock T1 missions
  have no MAPISRC chunk; The Black Parade, Thief: The Mirror (thief-ttm) and cityblock are all 0
  (checked 2026-12-07). For a new FM run `tools/compass_offset.py` on it.

## Tunables
`tdshud.nut`: `TDSHUD_NORTH_FACING` (default 180 = world -X, matches the stock compass), `TDSHUD_BOTTOM_MARGIN`, `TDSHUD_DEBUG`.
`make_gem_models.py`: `SCALE`, `RAISE_Z` (gem centre must meet ring centre `TDSHUD_CMP_CY`).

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

## License
MIT, see [LICENSE](LICENSE). This covers the scripts and tools.

**Game assets are not covered.** These files are derived from *Thief: The Dark Project
Remastered* (Nightdive Studios) or *Thief: Deadly Shadows* and remain the property of their owners; they are included only
so the mod works:
- `src/obj/UICRY01..16.bin` and `.txt`: the game's light gem models, converted and moved.
- `src/intrface/tdshud_gem.png`: cut from the game's light gem texture (`ND-lightgem.dds`).
- `src/intrface/tdshud_cmp_back.png` / `tdshud_cmp_front.png`: the compass ring, generated by
  `tools/make_art.py` from a *Thief: Deadly Shadows* grain texture (the texture itself is not
  included) coloured with the Remaster's gem colours.
