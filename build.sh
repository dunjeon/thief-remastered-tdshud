#!/bin/sh
# Build build/tdshud.kpf (stored zip) from src/, optionally install into the game's mods folder.
#   ./build.sh            regenerate art + pack
#   ./build.sh install    also copy to <game>/mods/tdshud.kpf
# Needs Thief: Deadly Shadows installed (art is made from its HUD textures).
set -e
cd "$(dirname "$0")"
GAME="${THIEF_DIR:-$HOME/.local/share/Steam/steamapps/common/Thief The Dark Project Remastered}"
python3 tools/make_art.py
if [ ! -f src/obj/UICRY16.bin ] || [ "$REBUILD_GEM" = 1 ]; then python3 tools/make_gem_models.py; fi
mkdir -p build
rm -f build/tdshud.kpf
python3 tools/pack.py build/tdshud.kpf
unzip -l build/tdshud.kpf
if [ "$1" = install ]; then
	cp build/tdshud.kpf "$GAME/mods/tdshud.kpf"
	echo "Installed to $GAME/mods/tdshud.kpf"
fi
