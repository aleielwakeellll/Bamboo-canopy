#!/usr/bin/env python3
"""Photography ASMR reel: each scene comes into focus, the shutter clicks, the whole photo appears.

usage: make_asmr_reel.py story.json --out reel.mp4      (the JSON format is in SKILL.md)
"""
import argparse, json, re, subprocess, sys, tempfile, wave
from multiprocessing import get_context
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, features
from palette import for_text, palette

W, H, FPS, R = 1080, 1920, 30, 48000
EDGE = 100  # keep words and photos this far from the sides: tall phones zoom in and hide about 51 px on each
BLACKOUT = .1  # seconds of black at each click
ASSETS = Path(__file__).resolve().parent.parent / "assets"
SHOTS, HOOK, SUBTITLE, INFO, STARTS, RESULTS = [], None, None, None, [0], []
# every look setting and its default; a story file can change any of them under "style"
STYLE = {"frame": "thin", "numbers": True, "font": None, "font_weight": 500, "arabic_font": None,
         "cover_size": 136, "subtitle_size": 54, "title_size": 76, "note_size": 40, "number_size": 34}
FRAMES = {"none": (0, 0), "thin": (20, 20), "polaroid": (26, 150)}  # white border: sides and top, bottom


def font(size, words):
    if any("\u0590" <= c <= "\u08ff" for c in words):
        if not features.check("raqm"):
            sys.exit("Arabic text needs Pillow with raqm support, or the letters come out disconnected.")
        return ImageFont.truetype(str(STYLE["arabic_font"] or ASSETS / "Amiri-Bold.ttf"), round(size * .85))
    f = ImageFont.truetype(str(STYLE["font"] or ASSETS / "CormorantGaramond.ttf"), size)
    try:
        axes = f.get_variation_axes()
    except OSError:
        return f  # not a variable font, so it has one weight
    f.set_variation_by_axes([STYLE["font_weight"] if x["name"] in (b"Weight", "Weight") else x["default"] for x in axes])
    return f


def write(d, words, left, right, y, size, colour):
    """Up to two balanced lines between left and right; y is the first baseline."""
    rtl = any("\u0590" <= c <= "\u08ff" for c in words)
    extra = {"direction": "rtl"} if rtl else {"features": ["lnum"]} if features.check("raqm") else {}
    while True:
        f = font(size, words)
        # the font's hyphen is slanted and low in names like X-M5, so a short straight one is drawn there
        parts = lambda s: [s] if rtl else re.split(r"(?<=[A-Z0-9])-(?=[A-Z0-9])", s)
        gap = size * .28
        wide = lambda s: sum(d.textlength(q, font=f, **extra) for q in parts(s)) + gap * (len(parts(s)) - 1)
        lines = words.split("\n")
        if len(lines) == 1 and wide(words) > right - left:
            w = words.split()
            cuts = [(" ".join(w[:i]), " ".join(w[i:])) for i in range(1, len(w))]
            lines = min(cuts, key=lambda c: max(map(wide, c))) if cuts else lines
        if size <= 40 or max(map(wide, lines)) <= right - left:
            break
        size -= 4
    for i, s in enumerate(lines):
        x, base = right if rtl else left, y + i * round(size * .95)
        if not rtl:  # start every size of text at the same visible edge, not at the font's built-in gap
            ink = Image.new("L", (size * 2, size * 2))
            ImageDraw.Draw(ink).text((size // 2, size * 3 // 2), parts(s)[0][:1], font=f, fill=255, anchor="ls", **extra)
            box = ink.point(lambda v: 255 * (v > 100)).getbbox()
            x -= box[0] - size // 2 if box else 0
        for n, q in enumerate(parts(s)):
            if n:
                d.rectangle((round(x + size * .05), round(base - size * .34), round(x + size * .23), round(base - size * .34) + max(1, round(size * .038))), fill=colour)
                x += gap
            d.text((x, base), q, font=f, fill=colour, anchor="rs" if rtl else "ls", **extra)
            x += d.textlength(q, font=f, **extra)
    return y + (len(lines) - 1) * round(size * .95)


def view(s, t):
    """The full-screen crop, with the small sway of someone holding a camera."""
    im, q = s["im"], t + s["n"] * 5.1
    w = min(im.width, im.height * W / H) / s["zoom"]
    m = w / 690
    cx = s["center"][0] * im.width + m * (3 * np.sin(2.07 * q) + 1.4 * np.sin(5.47 * q + 1))
    cy = s["center"][1] * im.height + m * (2.6 * np.sin(1.76 * q + 2) + 1.2 * np.sin(4.65 * q))
    h = w * H / W
    x, y = max(0, min(cx - w / 2, im.width - w)), max(0, min(cy - h / 2, im.height - h))
    return x, y, min(x + w, im.width), min(y + h, im.height)


def soft(im, box, blur):
    if blur < .6:
        return im.resize((W, H), Image.BICUBIC, box=box)
    d = 4 if blur > 9 else 2 if blur > 3 else 1
    return im.resize((W // d, H // d), Image.BICUBIC, box=box).filter(ImageFilter.GaussianBlur(float(blur) / d)).resize((W, H), Image.BICUBIC)


def result(s, last):
    im = s["im"]
    c = soft(im, view(s, 0), 46).point(lambda v: int(v * .42))
    d = ImageDraw.Draw(c)
    side, foot = FRAMES[STYLE["frame"]]
    k = min((W - 2 * EDGE - 2 * side) / im.width, (960 - side - foot) / im.height)
    pw, ph = round(im.width * k), round(im.height * k)
    w, h = pw + 2 * side, ph + side + foot
    x, y = (W - w) // 2, 800 - h // 2
    if side:  # a white border like a print; the text lines up with its outer edge
        d.rectangle((x, y, x + w - 1, y + h - 1), fill=(246, 244, 239))
    c.paste(im.resize((pw, ph), Image.LANCZOS), (x + side, y + side))
    title, number = STYLE["title_size"], STYLE["number_size"]
    base, right, l, m, ink = y + h + 6 + title, W - min(x, EDGE), x, x + w, s["color"]
    inside = STYLE["frame"] == "polaroid"
    if inside:  # title and number go on the white part, in a dark shade of the photo's colour
        base, l, m = y + h - foot // 2 + round(title * .32), x + side, x + w - side
        ink = tuple(round(v * .32) for v in s["color"])
    flip = any("\u0590" <= ch <= "\u08ff" for ch in s.get("text", ""))  # Arabic titles start on the right
    room = 120 if STYLE["numbers"] else 0
    if STYLE["numbers"]:
        count = f"{s['n'] + 1}/{len(SHOTS)}"
        d.text((l if flip else m, base), count, font=font(number, count), fill=ink, anchor="ls" if flip else "rs", **({"features": ["lnum"]} if features.check("raqm") else {}))
    if s.get("text"):
        base = write(d, s["text"], l + (room if flip else 0), m - (0 if flip else room), base, title, ink) + 18 + STYLE["note_size"]
    if inside:
        base = y + h + 32 + STYLE["note_size"]
    quiet = tuple(round(v + (255 - v) * .25) for v in s["color"])
    if s.get("note"):
        base = write(d, s["note"], x, right, base, STYLE["note_size"], quiet) + 66
    if last and INFO:
        write(d, INFO, x, right, base, 34, quiet)
    return c


def cover(c, colour):
    """The opening title and its small subtitle, low enough to survive the crop on a profile grid."""
    shade = Image.fromarray(np.tile(np.interp(np.arange(H), [0, 500, 800], [110, 85, 0]).astype("uint8")[:, None], (1, W)))
    c.paste((8, 6, 5), mask=shade)
    d = ImageDraw.Draw(c)
    base = write(d, HOOK, EDGE, W - EDGE, 440, STYLE["cover_size"], colour)
    if SUBTITLE:
        write(d, SUBTITLE, EDGE, W - EDGE, base + 26 + STYLE["subtitle_size"], STYLE["subtitle_size"], colour)


def frame(k):
    t = k / FPS
    i = max(j for j in range(len(SHOTS)) if t >= STARTS[j] - 1e-6)
    s, u = SHOTS[i], t - STARTS[i]
    if u >= s["at"][-1] + BLACKOUT - 1e-6:
        return RESULTS[i].tobytes()
    if any(c - 1e-6 <= u < c + BLACKOUT - 1e-6 for c in s["at"]):
        return Image.new("RGB", (W, H), (6, 5, 5)).tobytes()
    z = (u - (s["at"][0] - .68)) / .42  # focus rolls in, slips a little, then locks
    most = 16 if i == 0 else 30  # the first frame is often the cover, so keep its subject recognisable
    blur = most if z <= 0 else 0 if z >= 1 else most * (1 - z / .55) ** 1.5 if z < .55 else 7 * np.sin(np.pi * (z - .55) / .45)
    c = soft(s["im"], view(s, u), blur)
    if i == 0 and HOOK:
        cover(c, s["hook_color"])
    return c.tobytes()


def soundtrack(path, n):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ASSETS / "camera-shutter.oga"), "-ac", "2", "-ar", str(R), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    rec = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)

    def cut(a, b, fade, f0=1800, gain=1.6):
        """One part of the recording, with its close, crisp detail brought forward."""
        z = rec[int(a * R):int(b * R)].copy()
        f, g = int(fade * R), int(.0015 * R)
        z[-f:] *= np.linspace(1, 0, f)[:, None]
        z[:g] *= np.linspace(0, 1, g)[:, None]
        q = np.fft.rfftfreq(len(z), 1 / R)[:, None]
        z = np.fft.irfft(np.fft.rfft(z, axis=0) * (1 + gain * (q / f0) ** 2 / (1 + (q / f0) ** 2)) / (1 + (q / 15000) ** 8), len(z), axis=0)
        return z / abs(z).max()

    def pitch(z, r):
        q = np.arange(0, len(z) - 1, r)
        return np.stack([np.interp(q, np.arange(len(z)), z[:, c]) for c in (0, 1)], 1)

    full, short = cut(.062, .385, .03), cut(.062, .236, .012)
    tick_a, tick_b = cut(.078, .1, .014, 3000, 2), cut(.196, .214, .012, 3000, 2)
    rng, x = np.random.default_rng(12), np.zeros((n + R, 2))

    def add(z, t, gain, pan=0.):
        i = int(t * R)
        z = z[:max(0, len(x) - i)]
        x[i:i + len(z)] += z * gain * np.array([1 - max(0, pan), 1 + min(0, pan)])

    m = int(.4 * R)
    q, f = np.arange(m) / R, np.maximum(np.fft.rfftfreq(m, 1 / R), 1)
    for i, s in enumerate(SHOTS):
        t0, c0, side = STARTS[i], s["at"][0], -.55 if i % 2 else .5
        t = t0 + .08
        while t < t0 + c0 - .7:  # dial
            add(pitch(tick_a if rng.random() < .6 else tick_b, rng.uniform(1.25, 1.7)), t, rng.uniform(.22, .33), side)
            t += rng.uniform(.1, .17)
        ring = np.fft.irfft(np.fft.rfft(rng.normal(size=(m, 2)), axis=0) * np.exp(-(np.log(f / 1500) / .6) ** 2)[:, None], m, axis=0)
        add(ring / abs(ring).max() * (np.sin(np.pi * q / .4) ** 1.5 * (1 + .5 * np.sin(2 * np.pi * 27 * q)))[:, None], t0 + c0 - .68, .1, -side * .4)
        add(pitch(tick_b, 1.1), t0 + c0 - .25, .38)  # half press
        for j, c in enumerate(s["at"]):
            add(full if j == len(s["at"]) - 1 else short, t0 + c - .012, rng.uniform(.78, .86), rng.uniform(-.08, .08))
        if s["seconds"] - s["at"][-1] > 1.7:  # a small extra sound on the long ones
            for d in (.9, 1.03):
                add(pitch(tick_a, .82), t0 + s["at"][-1] + d, .24, -side)
    f = np.fft.rfftfreq(n, 1 / R)[:, None]
    room = np.fft.irfft(np.fft.rfft(rng.normal(size=(n, 2)), axis=0) / (1 + (f / 220) ** 1.3) * (f > 40), n, axis=0)
    x = x[:n] + room / room.std() * 10 ** (-47 / 20)
    k = int(.6 * R)
    x[-k:] *= np.linspace(1, 0, k)[:, None]
    x = np.tanh(1.25 * x)
    x *= .89 / abs(x).max()
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(R)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def main():
    global HOOK, SUBTITLE, INFO
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("story", type=Path)
    p.add_argument("--out", default="reel.mp4")
    p.add_argument("--cover", help="also save the sharp opening frame as a picture")
    p.add_argument("--preview", help="only save one picture of the cover and every page, to check quickly before making the video")
    p.add_argument("--silent", action="store_true", help="no sound, for when a song will be added in the app")
    a = p.parse_args()
    j = json.loads(a.story.read_text(encoding="utf-8"))
    HOOK, SUBTITLE, INFO = j.get("hook"), j.get("subtitle"), j.get("info")
    style = j.get("style", {})
    if set(style) - set(STYLE):
        sys.exit(f"unknown style setting: {', '.join(set(style) - set(STYLE))}; choose from {', '.join(STYLE)}")
    if style.get("frame", "thin") not in FRAMES:
        sys.exit(f"frame must be one of {', '.join(FRAMES)}")
    STYLE.update({k: a.story.parent / v if k in ("font", "arabic_font") and v else v for k, v in style.items()})
    for n, s in enumerate(j["shots"]):
        s["n"], s["im"] = n, ImageOps.exif_transpose(Image.open(a.story.parent / s["photo"])).convert("RGB")
        s["im"].thumbnail((4000, 4000), Image.LANCZOS)
        s.setdefault("center", [.5, .5]); s.setdefault("zoom", 1.08); s.setdefault("seconds", 2.7)
        first = 1.35 if n == 0 and HOOK else 1.0 if s["seconds"] >= 3 else .8
        s["at"] = [first + .3 * i for i in range(s.get("clicks", 1))]
        if s["seconds"] < s["at"][-1] + 1:
            sys.exit(f"{s['photo']}: too short to see the photo; use at least {s['at'][-1] + 1:.1f} seconds")
        s["color"] = tuple(int(s["color"].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) if s.get("color") else for_text(palette(s["im"].copy()))
        s["hook_color"] = tuple(round(v + (255 - v) * .45) for v in s["color"])
        SHOTS.append(s)
        STARTS.append(STARTS[-1] + s["seconds"])
    RESULTS.extend(result(s, s is SHOTS[-1]) for s in SHOTS)
    N = round(STARTS[-1] * FPS)
    if a.cover:
        Image.frombytes("RGB", (W, H), frame(round((SHOTS[0]["at"][0] - .1) * FPS))).save(a.cover)
    if a.preview:
        pages = [Image.frombytes("RGB", (W, H), frame(round((SHOTS[0]["at"][0] - .1) * FPS)))] + RESULTS
        sheet = Image.new("RGB", (366 * len(pages) - 6, 640), (128, 128, 128))
        for n, c in enumerate(pages):
            sheet.paste(c.resize((360, 640), Image.LANCZOS), (366 * n, 0))
        sheet.save(a.preview)
        return print(a.preview)
    with tempfile.TemporaryDirectory() as d:
        soundtrack(d + "/s.wav", round(N / FPS * R))
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", d + "/s.wav",
                               "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-crf", "10", "-preset", "medium", "-maxrate", "30M", "-bufsize", "60M", "-pix_fmt", "yuv420p",
                               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", *(["-an"] if a.silent else ["-c:a", "aac", "-b:a", "256k"]), "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
        with get_context("fork").Pool() as pool:  # workers are forked, so they share the loaded photos
            for b in pool.imap(frame, range(N), 4):
                ff.stdin.write(b)
        ff.stdin.close()
        if ff.wait():
            sys.exit("ffmpeg could not write the video")
    print(f"{a.out}: {N / FPS:.1f} seconds; text colours " + " ".join("#%02x%02x%02x" % s["color"] for s in SHOTS))


if __name__ == "__main__":
    main()
