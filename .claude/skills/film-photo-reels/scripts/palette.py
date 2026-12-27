#!/usr/bin/env python3
"""Find the main colours of photos, and which of them read well as text on the dark blurred background.

usage: palette.py photo.jpg [more.jpg ...] [--colors 6] [--chart palette.png] [--json]
"""
import argparse, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps


def to_lab(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    xyz = c @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]]) / [.9505, 1, 1.089]
    f = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def palette(im, count=6):
    """[(rgb, share of the photo)], largest first. Small vivid details count too, not only big areas."""
    im = im.convert("RGB")
    im.thumbnail((160, 160))
    rgb = np.asarray(im, float).reshape(-1, 3)
    lab = to_lab(rgb)
    weight = 1 + np.hypot(lab[:, 1], lab[:, 2]) / 12  # vivid colours weigh more
    seeds = [int(np.argmax(weight))]
    near = ((lab - lab[seeds[0]]) ** 2).sum(1)
    while len(seeds) < count * 2:  # start from colours that are far apart, so results never change between runs
        seeds.append(int(np.argmax(near * weight)))
        near = np.minimum(near, ((lab - lab[seeds[-1]]) ** 2).sum(1))
    mid = lab[seeds]
    for _ in range(25):
        own = ((lab[:, None] - mid[None]) ** 2).sum(-1).argmin(1)
        mid = np.stack([np.average(lab[own == k], axis=0, weights=weight[own == k]) if (own == k).any() else mid[k] for k in range(len(mid))])
    own = ((lab[:, None] - mid[None]) ** 2).sum(-1).argmin(1)
    groups = [(np.average(rgb[own == k], axis=0, weights=weight[own == k]), (own == k).mean()) for k in range(len(mid)) if (own == k).any()]
    while len(groups) > 1:  # join the two most alike until few enough, and all clearly different
        labs = np.stack([to_lab(c) for c, _ in groups])
        gap = np.sqrt(((labs[:, None] - labs[None]) ** 2).sum(-1)) + np.eye(len(groups)) * 1e9
        i, j = sorted(np.unravel_index(gap.argmin(), gap.shape))
        if len(groups) <= count and gap[i, j] > 12:
            break
        (a, m), (b, n) = groups[i], groups.pop(j)
        groups[i] = ((a * m + b * n) / (m + n), m + n)
    return [(tuple(int(round(v)) for v in c), float(n)) for c, n in sorted(groups, key=lambda g: -g[1])]


def name(rgb):
    light, a, b = to_lab(rgb)
    vivid, hue = np.hypot(a, b), np.degrees(np.arctan2(b, a)) % 360
    if light < 12:
        return "black"
    if vivid < 8:
        return "white" if light > 90 else "light grey" if light > 65 else "grey" if light > 35 else "dark grey"
    kind = ("red" if hue < 40 or hue >= 345 else "orange" if hue < 68 else "yellow" if hue < 105 else "green" if hue < 175
            else "teal" if hue < 220 else "blue" if hue < 300 else "purple")
    if kind == "orange" and light < 55:
        kind = "brown"
    elif kind in ("orange", "yellow") and vivid < 30:
        kind = "cream" if light > 75 else "beige" if light > 50 else "brown"
    elif kind == "yellow" and light < 80:
        kind = "gold" if light > 45 else "olive"
    return ("dark " if light < 30 else "light " if light > 75 and kind != "cream" else "") + kind


def for_text(colours):
    """The most colourful one that is a real part of the photo, lightened only as much as reading needs."""
    def score(c):
        light, a, b = to_lab(c[0])
        return np.hypot(a, b) * min(1, c[1] / .03) + .6 * light
    c = np.array(max(colours, key=score)[0], float)
    while c @ [.299, .587, .114] < 175:
        c += (255 - c) * .06
    return tuple(int(v) for v in c)


def code(rgb):
    return "#%02x%02x%02x" % tuple(rgb)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("photos", nargs="+", type=Path)
    p.add_argument("--colors", type=int, default=6, choices=range(2, 11), metavar="2-10")
    p.add_argument("--chart", help="save a picture of the photos with their colours, for the user to look at")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    found = []
    for path in a.photos:
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        im.thumbnail((600, 400))
        colours = palette(im.copy(), a.colors)
        found.append((path, im, colours, for_text(colours)))
    if a.json:
        print(json.dumps([{"photo": str(q), "text_color": code(t), "palette": [{"color": code(c), "name": name(c), "share": round(n, 3)} for c, n in cs]} for q, _, cs, t in found], indent=1))
    else:
        for q, _, cs, t in found:
            print(f"{q.name}: text {code(t)} | " + ", ".join(f"{code(c)} {name(c)} {n:.0%}" for c, n in cs))
    if a.chart:
        c = Image.new("RGB", (1240, 440 * len(found) + 20), (24, 22, 20))
        d = ImageDraw.Draw(c)
        for r, (_, im, cs, t) in enumerate(found):
            y = 20 + 440 * r
            c.paste(im, (20 + (600 - im.width) // 2, y + (400 - im.height) // 2))
            step = 400 / len(cs)
            for i, (rgb, n) in enumerate(cs):
                d.rectangle((640, y + i * step, 760, y + (i + 1) * step - 4), fill=rgb)
                d.text((780, y + i * step + step / 2), f"{code(rgb)}  {name(rgb)}  {n:.0%}", fill=(225, 220, 212), anchor="lm", font_size=24)
            d.text((1220, y + 200), "text\n" + code(t), fill=t, anchor="rm", font_size=30, align="right")
        c.save(a.chart)


if __name__ == "__main__":
    main()
