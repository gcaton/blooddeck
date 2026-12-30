"""Writes src/looks/typeface.blood and src/looks/outlines.blood from the Sofia Sans fonts.

    python3 -I packaging/fonts/make.py SofiaSans[wght].ttf SofiaSansSemiCondensed[wght].ttf

Both are at https://github.com/google/fonts, in ofl/sofiasans and ofl/sofiasanssemicondensed. Needs hb-subset
from HarfBuzz. The app contains only the letters and weights that it uses.
"""
import base64
import pathlib
import struct
import subprocess
import sys
import tempfile
import zlib

OUT = pathlib.Path(__file__).resolve().parents[2] / "src/looks"
WINDOW = "U+0020-007E,U+00A0-017F,U+2010-2026,U+2039,U+203A,U+20AC,U+2212"
# What drawings on keys can say.
DRAWN = [*range(33, 127), *range(0xA1, 0xAD), *range(0xAE, 0x100)]


def cut(font, weight, letters):
    with tempfile.TemporaryDirectory() as folder:
        out = pathlib.Path(folder) / "out.ttf"
        subprocess.run(["hb-subset", font, f"--unicodes={letters}", f"--variations=wght={weight}", "--no-hinting",
                        "--layout-features=kern", "-o", out], check=True)
        return out.read_bytes()


class Font:
    """Just enough of TrueType to get outlines."""

    def __init__(self, data):
        self.data = data
        self.tables = {}
        for i in range(struct.unpack_from(">H", data, 4)[0]):
            tag, _, at, size = struct.unpack_from(">4sIII", data, 12 + 16 * i)
            self.tables[tag.decode()] = at
        self.units = struct.unpack_from(">H", data, self.tables["head"] + 18)[0]
        self.long = struct.unpack_from(">h", data, self.tables["head"] + 50)[0]
        self.metrics = struct.unpack_from(">H", data, self.tables["hhea"] + 34)[0]
        self.letters = self._cmap()

    def _cmap(self):
        d, top = self.data, self.tables["cmap"]
        for i in range(struct.unpack_from(">H", d, top + 2)[0]):
            at = top + struct.unpack_from(">HHI", d, top + 4 + 8 * i)[2]
            if struct.unpack_from(">H", d, at)[0] != 4:
                continue
            n = struct.unpack_from(">H", d, at + 6)[0] // 2
            ends = struct.unpack_from(f">{n}H", d, at + 14)
            starts = struct.unpack_from(f">{n}H", d, at + 16 + 2 * n)
            deltas = struct.unpack_from(f">{n}H", d, at + 16 + 4 * n)
            ranges = at + 16 + 6 * n
            out = {}
            for s in range(n):
                offset = struct.unpack_from(">H", d, ranges + 2 * s)[0]
                for c in range(starts[s], min(ends[s], 0xFFFE) + 1):
                    glyph = c if not offset else struct.unpack_from(">H", d, ranges + 2 * s + offset + 2 * (c - starts[s]))[0]
                    if not offset or glyph:
                        out[c] = (glyph + deltas[s]) & 0xFFFF
            return out
        raise SystemExit("no usable cmap")

    def width(self, glyph):
        return struct.unpack_from(">H", self.data, self.tables["hmtx"] + 4 * min(glyph, self.metrics - 1))[0]

    def contours(self, glyph):
        d, loca = self.data, self.tables["loca"]
        a, b = struct.unpack_from(">II", d, loca + 4 * glyph) if self.long else [2 * x for x in struct.unpack_from(">HH", d, loca + 2 * glyph)]
        if a == b:
            return []
        at = self.tables["glyf"] + a
        count = struct.unpack_from(">h", d, at)[0]
        at += 10
        if count < 0:
            return self._parts(at)
        ends = struct.unpack_from(f">{count}H", d, at)
        at += 2 * count
        at += 2 + struct.unpack_from(">H", d, at)[0]
        flags = []
        while len(flags) <= ends[-1]:
            flag = d[at]
            at += 1
            flags.append(flag)
            if flag & 8:
                flags += [flag] * d[at]
                at += 1
        axes = []
        for short, same in ((2, 16), (4, 32)):
            value, out = 0, []
            for flag in flags:
                if flag & short:
                    value += d[at] if flag & same else -d[at]
                    at += 1
                elif not flag & same:
                    value += struct.unpack_from(">h", d, at)[0]
                    at += 2
                out.append(value)
            axes.append(out)
        points = [(x, y, flag & 1) for x, y, flag in zip(*axes, flags)]
        return [points[s:e + 1] for s, e in zip((0, *[e + 1 for e in ends]), ends)]

    def _parts(self, at):
        out, more = [], True
        while more:
            flags, glyph = struct.unpack_from(">HH", self.data, at)
            at += 4
            dx, dy = struct.unpack_from(">hh" if flags & 1 else ">bb", self.data, at)
            at += 4 if flags & 1 else 2
            scale = [1, 0, 0, 1]
            if flags & 8:
                scale[0] = scale[3] = struct.unpack_from(">h", self.data, at)[0] / 16384
                at += 2
            elif flags & 0x40:
                scale[0], scale[3] = (v / 16384 for v in struct.unpack_from(">hh", self.data, at))
                at += 4
            elif flags & 0x80:
                scale = [v / 16384 for v in struct.unpack_from(">hhhh", self.data, at)]
                at += 8
            a, b, c, e = scale
            out += [[(x * a + y * c + dx, x * b + y * e + dy, on) for x, y, on in part] for part in self.contours(glyph)]
            more = flags & 0x20
        return out


def path(font, letter):
    """The outline with 100 units to the em, y down from the baseline, in tenths, as relative steps."""
    scale = 1000 / font.units
    out = ""
    for part in font.contours(font.letters[letter]):
        points = []
        for i, p in enumerate(part):
            before = part[i - 1]
            if not p[2] and not before[2]:
                points.append(((p[0] + before[0]) / 2, (p[1] + before[1]) / 2, 1))
            points.append(p)
        while not points[0][2]:
            points.append(points.pop(0))
        points = [(round(x * scale), round(-y * scale), on) for x, y, on in points]
        x, y, _ = points[0]
        out += f"M{x} {y}"
        i = 1
        points.append(points[0])
        while i < len(points):
            px, py, on = points[i]
            if on:
                if i < len(points) - 1 and (px, py) != (x, y):
                    out += f"h{px - x}" if py == y else f"v{py - y}" if px == x else f"l{px - x} {py - y}"
                x, y = px, py
                i += 1
            else:
                ex, ey, _ = points[i + 1]
                out += f"q{px - x} {py - y} {ex - x} {ey - y}"
                x, y = ex, ey
                i += 2
        out += "z"
    return out.replace(" -", "-")


def main(sans, semi):
    text = "/// Sofia Sans for the window, under the SIL Open Font License, see packaging/fonts/OFL.txt.\n" \
           "/// Made by packaging/fonts/make.py: each is a font file, compressed and in base64.\nnamespace blooddeck.typeface\n"
    for name, font, weight in (("REGULAR", sans, 400), ("MEDIUM", sans, 500), ("STRONG", sans, 600), ("BOLD", sans, 700), ("KEY", semi, 600)):
        packer = zlib.compressobj(9, zlib.DEFLATED, -15)
        packed = packer.compress(cut(font, weight, WINDOW)) + packer.flush()
        text += f"\npub const {name}: str = \"{base64.b64encode(packed).decode()}\"\n"
    (OUT / "typeface.blood").write_text(text)
    text = "/// The letters of Sofia Sans Semi Condensed as outlines, for drawings on keys. Under the SIL Open Font\n" \
           "/// License, see packaging/fonts/OFL.txt. Made by packaging/fonts/make.py.\nnamespace blooddeck.outlines\n"
    for name, weight in (("semibold", 600), ("bold", 700)):
        font = Font(cut(semi, weight, WINDOW))
        text += f"\n/// The outline of a letter, 1000 units to the em and down from the baseline, and its width.\npub fn {name}(letter: u32) -> (str, f64) {{\n    match letter {{\n"
        for c in DRAWN:
            if c in font.letters:
                text += f"        {c} => (\"{path(font, c)}\", {font.width(font.letters[c]) * 1000 / font.units:.1f})\n"
        text += f"        _ => (\"\", {font.width(font.letters[32]) * 1000 / font.units:.1f})\n    }}\n}}\n"
    (OUT / "outlines.blood").write_text(text)


main(*sys.argv[1:])
