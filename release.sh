#!/bin/sh
# Make the release zip dist/TDS-HUD-v<version>.zip: mods/tdshud.kpf + installers + INSTALL.txt + LICENSE.
# Packs src/ fresh (no art/model regeneration), version comes from src/modinfo.json.
set -e
cd "$(dirname "$0")"
VER=$(python3 -c 'import json; print(json.load(open("src/modinfo.json"))["version"])')
mkdir -p build dist
rm -f build/tdshud.kpf
python3 tools/pack.py build/tdshud.kpf
STAGE=dist/TDS-HUD-v$VER
rm -rf "$STAGE" "$STAGE.zip"
mkdir -p "$STAGE/mods"
cp build/tdshud.kpf "$STAGE/mods/"
cp -r release/INSTALL.txt release/INSTALL.bat release/UNINSTALL.bat release/install_linux.sh release/uninstall_linux.sh release/installer LICENSE "$STAGE/"
rm -rf "$STAGE/installer/__pycache__"
(cd "$STAGE" && python3 -m zipfile -c "../TDS-HUD-v$VER.zip" INSTALL.txt INSTALL.bat UNINSTALL.bat install_linux.sh uninstall_linux.sh installer LICENSE mods)
rm -rf "$STAGE"
python3 -m zipfile -l "dist/TDS-HUD-v$VER.zip"
echo "Release: $PWD/dist/TDS-HUD-v$VER.zip"
