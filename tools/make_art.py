#!/usr/bin/env python3
"""Build the HUD art: a light gem sitting in the middle of a compass ring (Deadly Shadows layout),
drawn in the Remaster's own HUD style (worn copper, green glass).

Sources, read at build time (nothing from either game is stored in this folder):
  - the Remaster's stock gem atlas (mods/thiefee.kpf obj/txt16/ND-lightgem.dds): its 16 green
    glass frames are reused for the gem, its copper tones set the colours
  - Thief: Deadly Shadows HUD_new.utx: the STMgoodnessA_D metal grain for the copper
  - the Remaster's base.kpf: Marcellus SC font for the compass letters

Writes into src/:
  intrface/tdshud_gem.png        16 gem frames, darkest first (4x4 grid)
  intrface/tdshud_cmp_back.png   64 headings (8x8): rim, face, marks behind the gem
  intrface/tdshud_cmp_front.png  64 headings (8x8): marks in front of the gem, lubber mark
  obj/txt16/ND-lightgem.dds      transparent copy of the stock gem atlas (hides it)
and build/preview.png. Sizes are canvas pixels (852x480 canvas, 2.25x on a 1080p screen) and
must match the constants in sq_scripts/tdshud.nut.
"""
import io
import math
import os
import sys
import zipfile

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(__file__))
from utx import Package  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEAM = os.path.expanduser('~/.local/share/Steam/steamapps/common')
TDS = os.environ.get('TDS_DIR', f'{STEAM}/Thief Deadly Shadows')
GAME = os.environ.get('THIEF_DIR', f'{STEAM}/Thief The Dark Project Remastered')

SS = 8                        # supersampling: geometry below is in output pixels, drawn SS times larger
CMP_W, CMP_H = 150, 74        # compass frame (output px)
CX, CY = 75, 35               # compass centre = gem centre, inside the compass frame
GEM_W, GEM_H = 100, 37        # gem frame (output px), centred on (CX, CY)
GEM_FRAMES = 16
CMP_FRAMES = 64

# copper ramp sampled from the stock gem frame (10th / 50th / 90th percentile + a highlight)
COPPER = [(0.0, (22, 14, 10)), (0.25, (41, 27, 19)), (0.5, (76, 48, 32)), (0.8, (159, 102, 57)),
          (1.0, (226, 158, 96))]
OUTLINE = (20, 12, 8, 255)
FACE = (24, 28, 21, 255)       # dark, slightly green like the stock frame's inner border
LETTER = (226, 206, 160)
NORTH = (90, 225, 255)         # bright cyan: easy to see (user found red hard to see)


def kpf_bytes(kpf, name):
    with zipfile.ZipFile(kpf) as z:
        return z.read(name)


def s(v):
    return v * SS


def ramp(lum):
    """Grey 0..255 -> copper RGB."""
    t = lum / 255.0
    for (t0, c0), (t1, c1) in zip(COPPER, COPPER[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0)
            return tuple(int(a + (b - a) * f) for a, b in zip(c0, c1))
    return COPPER[-1][1]


def copper_texture(grain, w, h, contrast=1.0, bias=0):
    """Tile the TDS metal grain over w x h and colour it copper."""
    g = grain.convert('L').resize((grain.width * SS // 4, grain.height * SS // 4), Image.LANCZOS)
    tiled = Image.new('L', (w, h))
    for y in range(0, h, g.height):
        for x in range(0, w, g.width):
            tiled.paste(g, (x, y))
    tiled = tiled.point(lambda v: max(0, min(255, int((v - 128) * contrast + 128 + bias))))
    lut = [ramp(i) for i in range(256)]
    r = tiled.point([c[0] for c in lut])
    gch = tiled.point([c[1] for c in lut])
    b = tiled.point([c[2] for c in lut])
    return Image.merge('RGBA', (r, gch, b, Image.new('L', (w, h), 255)))


def mask(w, h, fn):
    m = Image.new('L', (w, h), 0)
    fn(ImageDraw.Draw(m))
    return m


def almond_pts(cx, cy, rx, ry, n=96):
    """Pointed oval (eye shape): two circular arcs meeting at the left and right tips."""
    R = (rx * rx + ry * ry) / (2 * ry)
    a0 = math.asin(rx / R)
    pts = []
    for i in range(n + 1):
        a = -a0 + 2 * a0 * i / n
        pts.append((cx + R * math.sin(a), cy - ry + R - R * math.cos(a)))
    for i in range(n + 1):
        a = a0 - 2 * a0 * i / n
        pts.append((cx + R * math.sin(a), cy + ry - R + R * math.cos(a)))
    return pts


def bevel(img, m, light, dark, width):
    """Lighten the top edge and darken the bottom edge of mask m (blended, alpha kept)."""
    w, h = img.size
    alpha = img.split()[3]
    bl = m.filter(ImageFilter.GaussianBlur(width))
    up = ImageChops.subtract(m, ImageChops.offset(bl, 0, int(width)))
    dn = ImageChops.subtract(m, ImageChops.offset(bl, 0, -int(width)))
    for edge, col in ((up, light), (dn, dark)):
        layer = Image.new('RGBA', (w, h), col[:3] + (0,))
        layer.putalpha(edge.point(lambda v, a=col[3]: v * a // 255))
        img = Image.alpha_composite(img, layer)
    img.putalpha(alpha)
    return img


def outline(img, m, px, col=OUTLINE):
    edge = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(int(px) | 1)))
    layer = Image.new('RGBA', img.size, col)
    layer.putalpha(ImageChops.multiply(edge, img.split()[3]))
    return Image.alpha_composite(img, layer)


def layer_draw(img, fn):
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    fn(ImageDraw.Draw(lay))
    return Image.alpha_composite(img, lay)


def stud(d, x, y, r):
    d.ellipse((x - r * 1.2, y - r * 1.0, x + r * 1.2, y + r * 1.5), fill=(15, 9, 6, 170))
    d.ellipse((x - r, y - r, x + r, y + r), fill=ramp(150) + (255,))
    d.ellipse((x - r * 0.7, y - r * 0.75, x + r * 0.4, y + r * 0.35), fill=ramp(215) + (255,))
    d.ellipse((x - r * 0.4, y - r * 0.5, x - r * 0.05, y - r * 0.15), fill=(255, 220, 170, 255))


# ---------------------------------------------------------------------------------------------
# stock gem glass

def stock_glass_frames():
    """The 16 glass panels from the Remaster's stock gem atlas, darkest first."""
    dds = kpf_bytes(f'{GAME}/mods/thiefee.kpf', 'obj/txt16/ND-lightgem.dds')
    atlas = Image.open(io.BytesIO(dds)).convert('RGBA')
    cells = [(4, 4 + k * 98) for k in range(10)] + [(253, 4 + k * 98) for k in range(6)]
    glass = [atlas.crop((x + 24, y + 22, x + 204, y + 74)) for x, y in cells]   # brightest first
    return glass[::-1]


# ---------------------------------------------------------------------------------------------
# gem: copper eye-shaped case holding the green glass

def make_gem_frames(grain):
    w, h = s(GEM_W), s(GEM_H)
    cx, cy = w / 2, h / 2
    outer = mask(w, h, lambda d: d.polygon(almond_pts(cx, cy, w * 0.49, h * 0.46), fill=255))
    recess = mask(w, h, lambda d: d.polygon(almond_pts(cx, cy, w * 0.40, h * 0.33), fill=255))
    glass_m = mask(w, h, lambda d: d.polygon(almond_pts(cx, cy, w * 0.37, h * 0.28), fill=255))

    case = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    case.paste(copper_texture(grain, w, h, 1.3, 10), (0, 0), outer)
    case = bevel(case, outer, (255, 200, 140, 150), (0, 0, 0, 190), s(2.2))
    # dark grime toward the edges, like the stock frame
    grime = outer.filter(ImageFilter.MinFilter(int(s(3)) | 1)).filter(ImageFilter.GaussianBlur(s(2)))
    dark = Image.new('RGBA', (w, h), (15, 8, 5, 0))
    dark.putalpha(ImageChops.subtract(outer, grime).point(lambda v: v * 120 // 255))
    case = Image.alpha_composite(case, dark)
    case.paste(Image.new('RGBA', (w, h), FACE), (0, 0), recess)
    case = bevel(case, recess, (0, 0, 0, 200), (255, 190, 130, 110), s(1.2))
    case = outline(case, outer, s(1.3))
    case = layer_draw(case, lambda d: [stud(d, w * fx, cy, s(2.2)) for fx in (0.10, 0.90)])

    bbox = glass_m.getbbox()
    frames = []
    for i, g in enumerate(stock_glass_frames()):
        t = i / (GEM_FRAMES - 1)
        gl = g.resize((bbox[2] - bbox[0], bbox[3] - bbox[1]), Image.LANCZOS)
        panel = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        panel.paste(gl, bbox[:2])
        # facet lines so the glass reads as a cut gem
        def facets(d):
            tw, th = w * 0.16, h * 0.10
            table = [(cx - tw, cy), (cx - tw * 0.6, cy - th), (cx + tw * 0.6, cy - th), (cx + tw, cy),
                     (cx + tw * 0.6, cy + th), (cx - tw * 0.6, cy + th)]
            rx, ry = w * 0.37, h * 0.28
            outer_pts = [(cx - rx, cy), (cx - rx * 0.55, cy - ry * 0.9), (cx + rx * 0.55, cy - ry * 0.9),
                         (cx + rx, cy), (cx + rx * 0.55, cy + ry * 0.9), (cx - rx * 0.55, cy + ry * 0.9)]
            shadeval = [40, 10, 25, 70, 90, 60]
            for k in range(6):
                a, b = outer_pts[k], outer_pts[(k + 1) % 6]
                c, e = table[k], table[(k + 1) % 6]
                d.polygon([a, b, e, c], fill=(0, 0, 0, shadeval[k]))
                d.line([a, c], fill=(255, 255, 230, int(25 + 70 * t)), width=max(1, SS // 2))
            d.polygon(table, fill=(255, 255, 235, int(10 + 40 * t)))
            d.ellipse((cx - rx * 0.6, cy - ry * 0.75, cx - rx * 0.3, cy - ry * 0.45), fill=(255, 255, 255, 70))
        panel = layer_draw(panel, facets)
        frame = case.copy()
        frame.paste(panel, (0, 0), glass_m)
        frame = bevel(frame, glass_m, (0, 0, 0, 150), (255, 255, 220, 50), s(1.5))
        if t > 0.5:   # light spilling onto the copper when you're lit
            glow = Image.new('RGBA', (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(glow).polygon(almond_pts(cx, cy, w * 0.40, h * 0.36),
                                         fill=(240, 250, 200, int(150 * (t - 0.5))))
            glow = glow.filter(ImageFilter.GaussianBlur(s(3)))
            glow.putalpha(ImageChops.multiply(glow.split()[3], frame.split()[3]))
            frame = Image.alpha_composite(frame, glow)
        frames.append(frame.resize((GEM_W, GEM_H), Image.LANCZOS))
    return frames


# ---------------------------------------------------------------------------------------------
# compass: a copper ring lying flat around the gem, seen from the front and a little above.
# The letter in front (bottom centre) is the way you face.

def make_compass_frames(grain, font_path):
    w, h = s(CMP_W), s(CMP_H)
    cx, cy = s(CX), s(CY)
    rx, ry = s(72), s(28)            # outer rim
    frx, fry = s(66), s(25.5)        # dark face inside the rim
    mrx, mry = s(59), s(22)      # where the marks sit
    wall = s(5)                      # rim thickness seen from the front
    big = ImageFont.truetype(font_path, int(s(12.5)))
    small = ImageFont.truetype(font_path, int(s(9)))

    rim_m = mask(w, h, lambda d: d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255))
    wall_m = mask(w, h, lambda d: d.ellipse((cx - rx, cy - ry + wall, cx + rx, cy + ry + wall), fill=255))
    face_m = mask(w, h, lambda d: d.ellipse((cx - frx, cy - fry, cx + frx, cy + fry), fill=255))
    body = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    body.paste(copper_texture(grain, w, h, 1.1, -45), (0, 0), wall_m)       # darker side wall
    body = outline(body, wall_m, s(1.3))
    body.paste(copper_texture(grain, w, h, 1.3, 10), (0, 0), rim_m)
    body = bevel(body, rim_m, (255, 200, 140, 160), (0, 0, 0, 150), s(1.5))
    body.paste(Image.new('RGBA', (w, h), FACE), (0, 0), face_m)
    body = bevel(body, face_m, (0, 0, 0, 220), (255, 190, 130, 90), s(1.8))
    body = outline(body, rim_m, s(1.0))

    names = {0: 'N', 90: 'E', 180: 'S', 270: 'W'}
    back, front = [], []
    for i in range(CMP_FRAMES):
        heading = 360.0 * i / CMP_FRAMES
        bk = body.copy()
        fr = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        marks = []
        for deg in range(0, 360, 15):
            a = math.radians(deg - heading)   # 0 = straight ahead = far (top) side of the ring
            depth = (1 - math.cos(a)) / 2     # 1 front (near, bottom), 0 back (far, top)
            marks.append((depth, deg, cx + mrx * math.sin(a), cy - mry * math.cos(a), math.cos(a)))
        marks.sort()
        for depth, deg, x, y, ahead in marks:
            # letters always on top (legible even where they touch the gem); dots by depth
            target = fr if (depth >= 0.5 or deg in names) else bk
            shadeval = 0.6 + 0.4 * (ahead + 1) / 2        # brightest straight ahead
            if deg in names:
                fnt = big if (ahead > -0.35 or deg == 0) else small
                col = NORTH if deg == 0 else LETTER
                col = tuple(int(c * shadeval) for c in col) + (255,)
                d0 = ImageDraw.Draw(target)
                bb = d0.textbbox((0, 0), names[deg], font=fnt)
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
                lay = Image.new('RGBA', (tw + s(4), th + s(4)), (0, 0, 0, 0))
                ld = ImageDraw.Draw(lay)
                ld.text((s(2) - bb[0] + SS // 2, s(2) - bb[1] + SS // 2), names[deg], font=fnt, fill=(0, 0, 0, 200))
                ld.text((s(2) - bb[0], s(2) - bb[1]), names[deg], font=fnt, fill=col)
                lay = lay.resize((lay.width, max(1, int(lay.height * 0.78))), Image.LANCZOS)
                target.alpha_composite(lay, (int(x - lay.width / 2), int(y - lay.height / 2)))
            else:
                r = s(1.1 if deg % 45 == 0 else 0.7)
                col = tuple(int(c * shadeval) for c in ramp(200)) + (255,)
                ImageDraw.Draw(target).ellipse((x - r * 1.4, y - r, x + r * 1.4, y + r), fill=col)
        # lubber mark: a small copper pointer above the far rim, pointing down at the heading
        fr = layer_draw(fr, lambda d: d.polygon(
            [(cx, cy - ry + s(1.5)), (cx - s(3.5), cy - ry - s(4.5)), (cx + s(3.5), cy - ry - s(4.5))],
            fill=ramp(220) + (255,), outline=OUTLINE))
        back.append(bk.resize((CMP_W, CMP_H), Image.LANCZOS))
        front.append(fr.resize((CMP_W, CMP_H), Image.LANCZOS))
    return back, front


# ---------------------------------------------------------------------------------------------
# Arc layout (v0.11): the game's own 3D gem stays where it is, and only the far half of a compass
# ring is drawn over it, its ends coming down beside the gem. The game draws its gem UNDER the
# script HUD, so the gem's box is left empty.
ARC_W, ARC_H = 138, 48        # arc frame (output px)
ACX, ACY = 69, 39             # stock gem centre inside the arc frame (goes on the gem's centre on screen)
ARC_HR = 3                    # scale of the high-resolution sheet
ARC_RAISE = 5                 # ring centre sits this far above the gem centre, so the gem's top
                              # corners don't cut into the band
STOCK_GEM_W, STOCK_GEM_H = 70, 24   # stock gem on the canvas (UICRY bbox 1.31 x 0.44 units, ~53 px/unit)


def make_arc_frames(grain, font_path, headings=None, out_scale=1.0):
    """Far half of a compass ring over the stock gem: a copper band (outer lip, dark engraved
    track, inner lip) whose open middle wraps the gem's top, ends capped beside the gem."""
    w, h = s(ARC_W), s(ARC_H)
    cx, cy = s(ACX), s(ACY)          # gem centre
    rcy = cy - s(ARC_RAISE)          # ring centre
    orx, ory = s(63), s(28)          # outer edge of the band
    irx, iry = s(45), s(15)          # inner edge: clears the gem's chamfered top corners
    lip_o, lip_i = s(2.6), s(1.6)    # copper lips (outer, inner)
    trx, try_ = (orx + irx) / 2, (ory + iry) / 2     # middle of the track: marks sit here
    cut_y = rcy + s(8)               # ends of the arc, beside the gem: the inner edge there is
                                     # still ~2 px clear of the gem's sides
    big = ImageFont.truetype(font_path, int(s(12.5)))   # same letter sizes as the full ring
    small = ImageFont.truetype(font_path, int(s(9)))

    def ell(rx, ry):
        return lambda d: d.ellipse((cx - rx, rcy - ry, cx + rx, rcy + ry), fill=255)

    def above_cut(m):
        cutm = mask(w, h, lambda d: d.rectangle((0, 0, w, cut_y), fill=255))
        return ImageChops.multiply(m, cutm)

    outer = mask(w, h, ell(orx, ory))
    inner = mask(w, h, ell(irx, iry))
    band = above_cut(ImageChops.subtract(outer, inner))
    track = above_cut(ImageChops.subtract(mask(w, h, ell(orx - lip_o, ory - lip_o)),
                                          mask(w, h, ell(irx + lip_i, iry + lip_i))))
    # the track stops a little short of the cut so the lips close the ends like a cap
    track = ImageChops.multiply(track, mask(w, h, lambda d: d.rectangle((0, 0, w, cut_y - s(1.6)), fill=255)))
    # never cover the gem (the game draws it under the HUD)
    gem_m = mask(w, h, lambda d: d.rounded_rectangle(
        (cx - s(STOCK_GEM_W / 2 + 1.5), cy - s(STOCK_GEM_H / 2 + 0.5),
         cx + s(STOCK_GEM_W / 2 + 1.5), cy + s(STOCK_GEM_H / 2 + 6)), radius=s(5), fill=255))
    keep = ImageOps.invert(gem_m)
    band = ImageChops.multiply(band, keep)
    track = ImageChops.multiply(track, keep)

    body = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    # soft drop shadow so the ring reads on bright, busy walls
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sh.paste(Image.new('RGBA', (w, h), (0, 0, 0, 150)), (0, 0), band)
    sh = sh.filter(ImageFilter.GaussianBlur(s(1.2)))
    body.alpha_composite(sh, (0, s(1)))
    # copper band, lit from above: brighter on the far (top) side
    metal = copper_texture(grain, w, h, 1.3, 40)
    light = Image.linear_gradient('L').resize((w, h)).point(lambda v: int(255 - v * 0.35))
    metal = ImageChops.multiply(metal, Image.merge('RGBA', (light, light, light, Image.new('L', (w, h), 255))))
    body.paste(metal, (0, 0), band)
    body = bevel(body, band, (255, 214, 160, 190), (0, 0, 0, 170), s(1.2))
    # engraved track: dark, with a shadowed top edge and a lit bottom edge (sunk into the metal)
    body.paste(Image.new('RGBA', (w, h), (18, 20, 16, 255)), (0, 0), track)
    body = bevel(body, track, (0, 0, 0, 230), (255, 190, 130, 110), s(1.4))
    body = outline(body, band, s(0.9))

    names = {0: 'N', 90: 'E', 180: 'S', 270: 'W'}
    frames = []
    for i in (range(CMP_FRAMES) if headings is None else headings):
        heading = 360.0 * i / CMP_FRAMES
        fr = body.copy()
        marks = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        md = ImageDraw.Draw(marks)
        for deg in range(0, 360, 15):
            a = math.radians(deg - heading)       # 0 = straight ahead = far (top) side
            ca, sa = math.cos(a), math.sin(a)
            # fade marks out toward the ends of the arc instead of cutting them off
            vis = min(1.0, max(0.0, (ca + 0.28) / 0.22))   # full strength down to the arc's ends
            if vis <= 0.0:
                continue
            x, y = cx + trx * sa, rcy - try_ * ca
            shadeval = 0.55 + 0.45 * (ca + 1) / 2  # brightest straight ahead
            if deg in names:
                fnt = big if (ca > -0.1 or deg == 0) else small
                col = NORTH if deg == 0 else LETTER
                col = tuple(int(c * shadeval) for c in col) + (int(255 * vis),)
                bb = md.textbbox((0, 0), names[deg], font=fnt)
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
                lay = Image.new('RGBA', (tw + s(4), th + s(4)), (0, 0, 0, 0))
                ld = ImageDraw.Draw(lay)
                ld.text((s(2) - bb[0], s(2) - bb[1] + SS // 2), names[deg], font=fnt, fill=(0, 0, 0, int(230 * vis)))
                ld.text((s(2) - bb[0], s(2) - bb[1]), names[deg], font=fnt, fill=col)
                lay = lay.resize((lay.width, max(1, int(lay.height * 0.8))), Image.LANCZOS)
                marks.alpha_composite(lay, (int(x - lay.width / 2), int(y - lay.height / 2)))
            else:
                col = tuple(int(c * shadeval) for c in ramp(215)) + (int(255 * vis),)
                if deg % 45 == 0:
                    # tick across the track every 45 degrees, pointing at the centre
                    ox, oy = sa * (orx - irx) * 0.3, -ca * (ory - iry) * 0.3
                    md.line([(x - ox, y - oy), (x + ox, y + oy)], fill=col, width=int(s(1.1)))
                else:
                    # small notch in between
                    r = s(0.75)
                    md.ellipse((x - r * 1.3, y - r, x + r * 1.3, y + r), fill=col)
        # marks stay inside the track (letters may overlap its edges a little, never the gem)
        widen = track.filter(ImageFilter.MaxFilter(int(s(1.5)) | 1))
        marks.putalpha(ImageChops.multiply(marks.getchannel('A'), widen))
        fr.alpha_composite(marks)
        # pointer: a small copper jewel above the outer rim, pointing down at the heading
        top = rcy - ory
        jew = [(cx, top + s(2.6)), (cx - s(4.2), top - s(5.4)), (cx + s(4.2), top - s(5.4))]
        fr = layer_draw(fr, lambda d: d.polygon(jew, fill=ramp(215) + (255,), outline=OUTLINE))
        # lit left face of the pointer (a plain bevel, so it doesn't read as a 'T')
        fr = layer_draw(fr, lambda d: d.polygon([(cx, top + s(1.6)), (cx - s(3.0), top - s(4.6)), (cx, top - s(4.6))],
                                                fill=ramp(250) + (110,)))
        frames.append(fr.resize((round(ARC_W * out_scale), round(ARC_H * out_scale)), Image.LANCZOS))
    return frames

def sheet(frames, cols):
    fw, fh = frames[0].size
    rows = (len(frames) + cols - 1) // cols
    out = Image.new('RGBA', (fw * cols, fh * rows), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        out.paste(fr, ((i % cols) * fw, (i // cols) * fh))
    return out


def blank_lightgem(dst):
    """Same header as the stock ND-lightgem.dds (BC7, DX10 header), every block transparent.

    BC7 mode 6 block with all endpoints zero = RGBA (0,0,0,0). (An all-zero block is the
    reserved mode; the game drew that as opaque black.)
    """
    src = kpf_bytes(f'{GAME}/mods/thiefee.kpf', 'obj/txt16/ND-lightgem.dds')
    hdr_len = 4 + 124 + 20
    nblocks = (len(src) - hdr_len) // 16
    with open(dst, 'wb') as f:
        f.write(src[:hdr_len] + (bytes([0x40]) + bytes(15)) * nblocks)


def compose(back, gem, front):
    out = back.copy()
    out.alpha_composite(gem, (CX - GEM_W // 2, CY - GEM_H // 2))
    out.alpha_composite(front)
    return out


def stock_gem_preview(index, width, height):
    """A stock gem frame (brightest = 0), for previews only: the game draws the real 3D gem."""
    dds = kpf_bytes(f'{GAME}/mods/thiefee.kpf', 'obj/txt16/ND-lightgem.dds')
    atlas = Image.open(io.BytesIO(dds)).convert('RGBA')
    cells = [(4, 4 + k * 98) for k in range(10)] + [(253, 4 + k * 98) for k in range(6)]
    x, y = cells[index]
    return atlas.crop((x, y, x + 248, y + 92)).resize((width, height), Image.LANCZOS)


def make_stock_gem_frames():
    """The Remaster's own gem art (the texture its 3D gem model shows), darkest first.

    Each cell of ND-lightgem.dds is the whole gem seen face-on, with its painted lighting:
    cut out its eight-sided copper frame (the cell background is grey) and add a soft shadow
    so it sits in the ring.
    """
    dds = kpf_bytes(f'{GAME}/mods/thiefee.kpf', 'obj/txt16/ND-lightgem.dds')
    atlas = Image.open(io.BytesIO(dds)).convert('RGBA')
    cells = [(4, 4 + k * 98) for k in range(10)] + [(253, 4 + k * 98) for k in range(6)]
    cw, ch, cut = 243, 89, 19                 # frame inside a cell, corner chamfer (texture px)
    m = Image.new('L', (cw * 4, ch * 4), 0)
    k = cut * 4
    W, H = cw * 4 - 1, ch * 4 - 1
    ImageDraw.Draw(m).polygon([(k, 0), (W - k, 0), (W, k), (W, H - k), (W - k, H), (k, H), (0, H - k), (0, k)], fill=255)
    m = m.resize((cw, ch), Image.LANCZOS)
    pad = 2
    frames = []
    for x, y in reversed(cells):              # brightest first in the texture
        g = atlas.crop((x + 1, y + 1, x + 1 + cw, y + 1 + ch))
        g.putalpha(m)
        g = g.resize((GEM_W - 2 * pad, GEM_H - 2 * pad), Image.LANCZOS)
        out = Image.new('RGBA', (GEM_W, GEM_H), (0, 0, 0, 0))
        sh = Image.new('RGBA', g.size, (0, 0, 0, 170))
        sh.putalpha(ImageChops.multiply(g.getchannel('A'), sh.getchannel('A')))
        out.alpha_composite(sh, (pad, pad + 1))
        out = out.filter(ImageFilter.GaussianBlur(1))
        out.alpha_composite(g, (pad, pad))
        frames.append(out)
    return frames


def main():
    grain = Package(f'{TDS}/Content/T3/UTX/HUD_new.utx').texture('STMgoodnessA_D').crop((0, 90, 256, 256))
    os.makedirs(f'{ROOT}/build', exist_ok=True)
    os.makedirs(f'{ROOT}/src/intrface', exist_ok=True)
    # files from earlier versions that must not ship any more
    olds = ['intrface/tdshud_compass.png', 'intrface/tdshud_gem.png', 'intrface/tdshud_cmp_back.png',
            'intrface/tdshud_cmp_front.png', 'obj/txt16/ND-lightgem.dds', 'obj/txt16/ND-lightgem.mtl']
    olds += [f'obj/UICRY{i:02d}.{e}' for i in range(1, 17) for e in ('bin', 'txt')]   # stock gem is back
    for old in olds:
        if os.path.exists(f'{ROOT}/src/{old}'):
            os.remove(f'{ROOT}/src/{old}')
    font_path = f'{ROOT}/build/MarcellusSC-Regular.ttf'
    with open(font_path, 'wb') as f:
        f.write(kpf_bytes(f'{GAME}/base.kpf', 'fonts/MarcellusSC-Regular.ttf'))

    arcs = make_arc_frames(grain, font_path)
    sheet(arcs, 8).save(f'{ROOT}/src/intrface/tdshud_arc.png')
    # high-resolution sheet (ARC_HR x, 4 columns) for the scaled overlay, so the arc stays sharp
    # after the game stretches its 853x480 HUD canvas to the screen
    sheet(make_arc_frames(grain, font_path, None, ARC_HR), 4).save(f'{ROOT}/src/intrface/tdshud_arc_hr.png')

    # previews (Workshop / Mods menu art): the arc over the stock gem's own art at 4 light levels,
    # rendered at high resolution, transparent background
    atlas = Image.open(io.BytesIO(kpf_bytes(f'{GAME}/mods/thiefee.kpf', 'obj/txt16/ND-lightgem.dds'))).convert('RGBA')

    def stock_gem(col, k, scale):
        cw, ch, cut = 242, 94, 19
        m = Image.new('L', (cw * 4, ch * 4), 0)
        K, W4, H4 = cut * 4, cw * 4 - 1, ch * 4 - 1
        ImageDraw.Draw(m).polygon([(K, 0), (W4 - K, 0), (W4, K), (W4, H4 - K), (W4 - K, H4), (K, H4), (0, H4 - K), (0, K)], fill=255)
        g = atlas.crop((5 + 249 * col, 4 + 98 * k, 5 + 249 * col + cw, 4 + 98 * k + ch))
        g.putalpha(m.resize((cw, ch), Image.LANCZOS))
        return g.resize((round(72 * scale), round(26 * scale)), Image.LANCZOS)

    def tile(ci, gem, scale):
        arc = make_arc_frames(grain, font_path, [ci], scale)[0]
        t = Image.new('RGBA', arc.size, (0, 0, 0, 0))
        t.alpha_composite(gem, (round(ACX * scale - gem.width / 2), round(ACY * scale - gem.height / 2)))
        t.alpha_composite(arc)
        return t

    levels = [(1, 5), (1, 1), (0, 6), (0, 0)]          # darkest .. brightest (atlas column, row)
    picks = [0, 8, 20, 40]
    sc = 2.25 * 2
    tiles = [tile(ci, stock_gem(c, k, sc), sc) for ci, (c, k) in zip(picks, levels)]
    strip = Image.new('RGBA', (sum(t.width for t in tiles), tiles[0].height), (0, 0, 0, 0))
    for n, t in enumerate(tiles):
        strip.alpha_composite(t, (n * t.width, 0))
    strip.save(f'{ROOT}/build/preview_tiles.png')
    tile(56, stock_gem(0, 2, 9.0), 9.0).save(f'{ROOT}/build/preview_hero.png')
    flat = Image.new('RGBA', strip.size, (38, 34, 32, 255))
    flat.alpha_composite(strip)
    flat.save(f'{ROOT}/build/preview_screen.png')
    print(f'arc {ARC_W}x{ARC_H} x{CMP_FRAMES}, ring centre {ACX},{ACY}')

if __name__ == '__main__':
    main()
