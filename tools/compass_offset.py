#!/usr/bin/env python3
"""Print the Compass Offset of every mission in Thief archives (.kpf / .zip).

The game's own compass turns by camera facing + a fixed amount + this per-mission offset.
TDS HUD can't read it from script, so it assumes 0. Run this on a fan mission to check:
    python3 tools/compass_offset.py <game>/fms/SomeMission.kpf
The offset is stored in the mission's "MAPISRC" tagfile chunk (int source mission, int compass
offset). Stock Thief 1 missions have no MAPISRC chunk at all (= 0).
"""
import struct, sys, zipfile

def offsets(archive):
    z = zipfile.ZipFile(archive)
    for name in sorted(z.namelist()):
        if not name.lower().endswith('.mis'):
            continue
        d = z.read(name)
        toc = struct.unpack_from('<I', d, 0)[0]
        found = None
        for i in range(struct.unpack_from('<I', d, toc)[0]):
            tag, off, size = struct.unpack_from('<12sII', d, toc + 4 + i * 20)
            if tag.startswith(b'MAPISRC\0') and size >= 8:
                found = struct.unpack_from('<ii', d, off + 24)   # 24-byte chunk header
        yield name, found

if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    bad = 0
    for a in sys.argv[1:]:
        for name, f in offsets(a):
            cmp_ = 0 if f is None else f[1]
            bad += cmp_ != 0
            print(f'{a}: {name}: compass offset {cmp_}' + ('' if f else ' (no MAPISRC chunk)')
                  + ('  <-- ring will NOT match the stock compass' if cmp_ else ''))
    sys.exit(1 if bad else 0)
