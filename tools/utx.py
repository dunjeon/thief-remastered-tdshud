"""Read textures from a Thief: Deadly Shadows .utx package (Unreal Engine 2, version 88/95).

Only what this project needs: list exports and return mip 0 of a Texture as a PIL image.
Usage: python3 utx.py PACKAGE.utx [OUTDIR]   (lists textures, optionally saves PNGs)
"""
import io
import struct
import sys

from PIL import Image


class Package:
    def __init__(self, path):
        self.d = d = open(path, 'rb').read()
        if d[:4] != b'\xc1\x83\x2a\x9e':
            raise ValueError(f'{path}: not an Unreal package')
        (self.ver, self.lic, _flags, nn, no, en, eo, im, io_) = struct.unpack_from('<HHIIIIIII', d, 4)
        self.names = []
        p = no
        for _ in range(nn):
            n, p = self._ci(p)
            self.names.append(d[p:p + n].rstrip(b'\0').decode('latin1'))
            p += n + 4
        imports = []
        p = io_
        for _ in range(im):
            _, p = self._ci(p)
            _, p = self._ci(p)
            p += 4
            on, p = self._ci(p)
            imports.append(self.names[on])
        self.exports = []
        p = eo
        for _ in range(en):
            cls, p = self._ci(p)
            _, p = self._ci(p)
            p += 4
            on, p = self._ci(p)
            p += 4
            size, p = self._ci(p)
            off = 0
            if size > 0:
                off, p = self._ci(p)
            cname = imports[-cls - 1] if cls < 0 else ''
            self.exports.append((self.names[on], cname, size, off))

    def _ci(self, p):
        """Unreal compact index."""
        d = self.d
        b = d[p]
        p += 1
        neg = b & 0x80
        v = b & 0x3f
        if b & 0x40:
            shift = 6
            while True:
                b = d[p]
                p += 1
                v |= (b & 0x7f) << shift
                shift += 7
                if not b & 0x80:
                    break
        return (-v if neg else v), p

    def textures(self):
        return [e[0] for e in self.exports if e[1] == 'Texture']

    def texture(self, name):
        """Mip 0 of texture `name` as an RGBA image."""
        for ename, cname, size, off in self.exports:
            if ename == name and cname == 'Texture':
                break
        else:
            raise KeyError(name)
        d = self.d
        # Mip layout: u32 end-of-data offset, compact size, data, u32 USize, u32 VSize, ...
        for q in range(off, off + size - 8):
            end, = struct.unpack_from('<I', d, q)
            n, q2 = self._ci(q + 4)
            if n > 64 and end == q2 + n and end + 8 <= off + size:
                u, v = struct.unpack_from('<II', d, end)
                if 0 < u <= 4096 and 0 < v <= 4096:
                    break
        else:
            raise ValueError(f'{name}: no mip data found')
        data = d[q2:q2 + n]
        bpp = n / (u * v)
        if bpp == 4:
            return Image.frombytes('RGBA', (u, v), data, 'raw', 'BGRA')
        fourcc = b'DXT1' if bpp == 0.5 else b'DXT5'
        hdr = (b'DDS ' + struct.pack('<IIIIIII', 124, 0x81007, v, u, n, 0, 1) + b'\0' * 44
               + struct.pack('<II4sIIIII', 32, 4, fourcc, 0, 0, 0, 0, 0)
               + struct.pack('<IIIII', 0x1000, 0, 0, 0, 0))
        return Image.open(io.BytesIO(hdr + data)).convert('RGBA')


if __name__ == '__main__':
    pkg = Package(sys.argv[1])
    for t in pkg.textures():
        im = pkg.texture(t)
        print(t, im.size)
        if len(sys.argv) > 2:
            im.save(f'{sys.argv[2]}/{t}.png')
