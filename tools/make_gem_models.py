#!/usr/bin/env python3
"""Hide the Remaster's own 3D light gem: move it out of the little box the game draws it in.

The game only draws the gem inside a fixed box at the bottom of the screen, under the script
HUD; the mod draws its own gem (same art) in the compass ring instead.

The stock gem is 16 models obj/UICRY01..16.bin (one per brightness level) in mods/thiefee.kpf,
all the same shape with UVs pointing at different frames of obj/txt16/ND-lightgem.dds.
The engine draws them over the script HUD, lit like the rest of the 3D HUD.

For each model: BintoE (.bin -> .e text) -> scale + raise the points -> BSP (.e -> .bin) ->
restore the stock material flags. Tools come from the Thief Gold install's "3ds to bin"
Workshop folder and run under Wine in a private prefix in build/.

Writes src/obj/UICRY01..16.bin and .txt.
"""
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEAM = os.path.expanduser('~/.local/share/Steam/steamapps/common')
GAME = os.environ.get('THIEF_DIR', f'{STEAM}/Thief The Dark Project Remastered')
WORKSHOP = os.environ.get('WORKSHOP_DIR', os.path.expanduser(
    '~/Games/thief-gold/drive_c/GOG Games/Thief/Thief Gold/tools/3ds to bin/3ds/Workshop'))

# Placement. The model is a thin plate facing +X; Y = screen right, Z = screen up.
# Stock size: 1.34 x 0.47 units, about 53 canvas px per unit on screen.
SCALE = float(os.environ.get("GEM_SCALE", 1.0))
RAISE_Z = float(os.environ.get("GEM_RAISE", 3.0))     # units up: far above the box, so nothing shows

WS = f'{ROOT}/build/ws'
PREFIX = f'{ROOT}/build/wineprefix'


def wine(*args):
    env = dict(os.environ, WINEPREFIX=PREFIX, WINEDEBUG='-all')
    r = subprocess.run(['wine', *args], cwd=WS, env=env, capture_output=True, text=True, timeout=120)
    return r.stdout + r.stderr


def fix_e(text):
    """Transform points; make the .e readable by BSP (BintoE writes things BSP mis-reads)."""
    head, rest = text.split('POINTS{', 1)
    pts, rest = rest.split('}', 1)
    out = []
    for line in pts.strip().splitlines():
        x, y, z = (float(v) for v in line.strip().rstrip(';').split(','))
        out.append(f'{x * SCALE:.6f},{y * SCALE:.6f},{z * SCALE + RAISE_Z:.6f};')
    text = head + 'POINTS{\n' + '\n'.join(out) + '\n}' + rest
    # BSP drops a material line that has TRANSP 100; the stock flags are restored afterwards
    text = re.sub(r',TRANSP \d+,', ',', text)
    # BintoE numbers polygon materials from 0, BSP wants the MATERIALS numbers (from 1)
    a, b = text.split('PARTS{', 1)
    parts, rest = b.split('}', 1)
    parts = re.sub(r'^(4,N,\d+,\s+)(\d+)', lambda m: m.group(1) + str(int(m.group(2)) + 1), parts, flags=re.M)
    return a + 'PARTS{' + parts + '}' + rest


def mat_info(d):
    nmat = d[66]
    flags, off, size = struct.unpack_from('<3I', d, 110)
    return nmat, flags, off, size


def restore_materials(new, stock):
    """Copy the stock trans/illum values and flags into the BSP output."""
    new = bytearray(new)
    n, _, s_off, s_size = mat_info(stock)
    n2, _, off, size = mat_info(new)
    assert n == n2, (n, n2)
    struct.pack_into('<I', new, 110, mat_info(stock)[1])
    for i in range(n):
        trans, illum = struct.unpack_from('<ff', stock, s_off + i * s_size)
        struct.pack_into('<ff', new, off + i * size, trans, illum)
    # BSP shifts V by a whole number (stock 0.39 -> 1.39); same texel when wrapping, wrong when
    # clamped, so shift every UV back into the stock range
    uv_off, vhot_off = struct.unpack_from('<2I', new, 78)
    uvs = [struct.unpack_from('<ff', new, uv_off + i * 8) for i in range((vhot_off - uv_off) // 8)]
    du = math.floor(min(u for u, v in uvs))
    dv = math.floor(min(v for u, v in uvs))
    for i, (u, v) in enumerate(uvs):
        struct.pack_into('<ff', new, uv_off + i * 8, u - du, v - dv)
    return bytes(new)


def main():
    os.makedirs(WS, exist_ok=True)
    os.makedirs(f'{ROOT}/src/obj', exist_ok=True)
    for exe in ('BintoE.exe', 'BSP.exe'):
        shutil.copy(f'{WORKSHOP}/{exe}', WS)
    z = zipfile.ZipFile(f'{GAME}/mods/thiefee.kpf')
    for k in range(1, 17):
        name = f'UICRY{k:02d}'
        stock = z.read(f'obj/{name}.bin')
        open(f'{WS}/{name}.bin', 'wb').write(stock)
        wine('BintoE.exe', f'{name}.bin', f'{name}.e')
        e = open(f'{WS}/{name}.e', encoding='latin1').read()
        open(f'{WS}/{name}_new.e', 'w', encoding='latin1').write(fix_e(e))
        log = wine('BSP.exe', f'{name}_new.e', f'{name}_new.bin', f'-n{name.lower()}')
        out = f'{WS}/{name}_new.bin'
        if not os.path.exists(out) or open(out, 'rb').read(4) != b'LGMD':
            sys.exit(f'{name}: BSP failed\n{log}')
        open(f'{ROOT}/src/obj/{name}.bin', 'wb').write(restore_materials(open(out, 'rb').read(), stock))
        # Nightdive's sidecar file: keep it, scale the bounding box
        txt = z.read(f'obj/{name}.txt').decode()
        txt = re.sub(r'vector\(([^)]*)\)', lambda m: 'vector(' + ','.join(
            repr(float(v) * SCALE) for v in m.group(1).split(',')) + ')', txt)
        open(f'{ROOT}/src/obj/{name}.txt', 'w').write(txt)
        print(name, 'ok', os.path.getsize(f'{ROOT}/src/obj/{name}.bin'), 'bytes')


if __name__ == '__main__':
    main()
