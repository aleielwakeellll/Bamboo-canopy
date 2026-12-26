#!/usr/bin/env python3
"""Build a 1080x1920 reel from film scans. Photos are shown whole, with their colours untouched."""
import argparse, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps, features

W, H, FPS, R = 1080, 1920, 30, 44100
FONT = Path(__file__).resolve().parent.parent / "assets" / "Amiri-Bold.ttf"
PAPER = {"dark": ((18, 17, 16), (238, 232, 220)), "light": ((240, 236, 227), (34, 31, 28))}
BOX = (960, 1240)       # largest photo size
CENTRE = (W // 2, 900)  # above the apps' own captions and buttons
Image.MAX_IMAGE_PIXELS = 400_000_000


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def load(path):
    im = ImageOps.exif_transpose(Image.open(path))
    if im.mode in ("I", "F") or im.mode.startswith("I;16"):  # 16-bit greyscale scans
        a = np.asarray(im, dtype=float)
        im = Image.fromarray((a / (65535 if a.max() > 255 else 255) * 255).clip(0, 255).astype("uint8"))
    im = im.convert("RGB")
    s = min(BOX[0] / im.width, BOX[1] / im.height) * 1.08  # spare pixels for the slow push in
    return im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)


def negative(im):
    """How the photo would look as a colour negative, with its orange base."""
    return ImageChops.multiply(ImageOps.invert(im), Image.new("RGB", im.size, (255, 168, 108)))


def check_text(a):
    """Stop early if the font would draw a letter as an empty box or nothing."""
    font = ImageFont.truetype(str(a.font), 40)
    def shape(c):
        m = font.getmask(c)
        return m.size, bytes(m)
    missing = shape("\U0010fffe")
    words = "".join(filter(None, (a.hook, a.info, a.answer, "Guess the film 123" if a.style == "guess" else "")))
    bad = sorted({c for c in words if c.isalnum() and (shape(c) == missing or not any(shape(c)[1]))})
    if bad:
        sys.exit("This font has no letter for: " + " ".join(bad))


class Reel:
    def __init__(self, a, pipe):
        self.a, (self.bg, self.ink) = a, PAPER[a.paper]
        self.pipe, self.count, self.sounds = pipe, 0, []

    def text(self, canvas, words, y, size):
        if not words:
            return
        rtl = any("\u0590" <= c <= "\u08ff" for c in words)
        if rtl and not features.check("raqm"):
            sys.exit("Arabic text needs Pillow with raqm support, or the letters come out disconnected.")
        d, extra = ImageDraw.Draw(canvas), {"direction": "rtl"} if rtl else {}
        while True:
            font = ImageFont.truetype(str(self.a.font), size)
            if size <= 24 or d.textlength(words, font=font, **extra) <= W - 140:
                break
            size -= 4
        d.text((W // 2, y), words, font=font, fill=self.ink, anchor="mm", **extra)

    def page(self, im, zoom=0.0, hook=None, info=True, shift=0):
        """One frame: the whole photo on plain paper. zoom runs from 0 to 1."""
        c = Image.new("RGB", (W, H), self.bg)
        s = (1 + 0.05 * zoom) / 1.08
        w, h = im.width * s, im.height * s
        x, y = CENTRE[0] - w / 2, CENTRE[1] - h / 2 + shift
        # sub-pixel placement, so the slow push in doesn't shake
        c.paste(im.transform((W, H), Image.AFFINE, (1 / s, 0, -x / s, 0, 1 / s, -y / s), Image.BICUBIC, fillcolor=self.bg))
        self.text(c, hook, 170, 92)
        if info:
            self.text(c, self.a.info, 1620, 46)
        return c

    def add(self, frame, n=1):
        self.pipe.write(frame.tobytes() * n)  # straight to ffmpeg, so memory stays small
        self.count += n

    def now(self):
        return self.count / FPS

    def sound(self, kind, at=None):
        self.sounds.append((self.now() if at is None else at, kind))


def hold(r, im, seconds, hook=None, hook_for=None, start=0.0, end=1.0):
    n = round(seconds * FPS)
    for i in range(n):
        r.add(r.page(im, start + (end - start) * i / n, hook if hook_for is None or i < hook_for * FPS else None))


def roll(r, ims):
    gaps = [max(2, round(11 * 0.86 ** i)) for i in range(max(len(ims) - 1, 16))]
    r.sound("wind")
    for i, gap in enumerate(gaps):
        im = ims[i % (len(ims) - 1)] if len(ims) > 1 else ims[0]
        r.sound("tick")
        for k in range(gap):
            r.add(r.page(im, 0, r.a.hook, info=False, shift=-70 * (1 - ease((k + 1) / min(gap, 4)))))
    r.sound("shutter")
    r.add(Image.new("RGB", (W, H), (255, 250, 240)), 1)
    hold(r, ims[-1], 4)


def story(r, ims):
    for i, im in enumerate(ims):
        r.sound("shutter")
        hold(r, im, 3.4 if i == len(ims) - 1 else 2.1, r.a.hook if i == 0 else None)


def negatives(r, ims):
    for i, im in enumerate(ims):
        neg, hook = negative(im), r.a.hook if i == 0 else None
        hold(r, neg, 1.1, hook, end=0.2)
        r.sound("wind")
        n = round(0.9 * FPS)
        for k in range(n):
            z, x = 0.2 + 0.2 * k / n, round(W * ease((k + 1) / n))
            f = r.page(neg, z, hook)
            f.paste(r.page(im, z, hook).crop((0, 0, x, H)), (0, 0))
            if x < W:
                ImageDraw.Draw(f).line([(x, 0), (x, H)], fill=(255, 250, 240), width=6)
            r.add(f)
        r.sound("shutter")
        hold(r, im, 3 if i == len(ims) - 1 else 1.6, start=0.4)


def guess(r, ims):
    im, r.a.info = ims[-1], None
    question = r.a.hook or "Guess the film"
    for i, n in enumerate("321"):
        r.sound("tick")
        for k in range(FPS):
            f = r.page(im, (i + k / FPS) / 5, question)
            r.text(f, n, 1620, 150)
            r.add(f)
    r.sound("shutter")
    for k in range(round(2.6 * FPS)):
        f = r.page(im, 0.6 + 0.4 * k / (2.6 * FPS), question)
        r.text(f, r.a.answer, 1620, 96)
        r.add(f)


def make_sound(kind, rng):
    t = lambda d: np.arange(int(R * d)) / R
    if kind == "tick":
        q = t(.05)
        return .35 * (rng.normal(size=len(q)) * np.exp(-q * 160) + np.sin(2 * np.pi * 1900 * q) * np.exp(-q * 130))
    if kind == "shutter":  # mirror up, curtain, mirror down
        out = np.zeros(int(R * .3))
        for at, v, k in ((0, .8, 90), (.035, .5, 150), (.13, .7, 80)):
            q = t(.12)
            x = v * (.6 * rng.normal(size=len(q)) * np.exp(-q * k) + .7 * np.sin(2 * np.pi * 150 * q) * np.exp(-q * 45))
            i = int(at * R)
            out[i:i + len(x)] += x
        return out * .7
    out = np.zeros(int(R * .9))  # wind: the advance lever's ratchet
    for k in range(22):
        q = t(.02)
        i = int((.02 + k * .034) * R)
        out[i:i + len(q)] += rng.normal(size=len(q)) * np.exp(-q * 300) * .2
    return out


def soundtrack(r, seconds, path):
    rng = np.random.default_rng(5)
    x = np.convolve(rng.normal(size=int(seconds * R)), np.ones(24) / 24, "same") * .02  # quiet room tone
    for at, kind in r.sounds:
        s, i = make_sound(kind, rng), int(at * R)
        s = s[:max(0, len(x) - i)]
        x[i:i + len(s)] += s
    n = min(len(x), int(.3 * R))
    x[-n:] *= np.linspace(1, 0, n)
    x = np.tanh(x) * .8
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
        w.writeframes((x * 32767).astype("<i2").tobytes())


STYLES = {"roll": roll, "story": story, "negative": negatives, "guess": guess}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("style", choices=STYLES)
    p.add_argument("photos", nargs="+")
    p.add_argument("--out", default="reel.mp4")
    p.add_argument("--hook")
    p.add_argument("--info")
    p.add_argument("--answer")
    p.add_argument("--paper", choices=PAPER, default="dark")
    p.add_argument("--font", type=Path, default=FONT)
    p.add_argument("--silent", action="store_true")
    a = p.parse_intermixed_args()
    if a.style == "guess" and not a.answer:
        p.error("guess needs --answer")
    check_text(a)
    photos = [load(f) for f in a.photos]
    with tempfile.TemporaryDirectory() as d:
        video, audio = str(Path(d) / "v.mp4"), Path(d) / "s.wav"
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-tune", "grain",
                               "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", video], stdin=subprocess.PIPE)
        r = Reel(a, ff.stdin)
        STYLES[a.style](r, photos)
        ff.stdin.close()
        if ff.wait():
            sys.exit("ffmpeg could not write the video")
        seconds, extra = r.now(), []
        if not a.silent:
            soundtrack(r, seconds, audio)
            extra = ["-i", str(audio), "-c:a", "aac", "-b:a", "192k"]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, *extra, "-c:v", "copy", "-movflags", "+faststart", a.out], check=True)
    print(f"{a.out}: {seconds:.1f} seconds")


if __name__ == "__main__":
    main()
