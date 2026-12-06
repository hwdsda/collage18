#!/usr/bin/env python3
"""Generate 25 synthetic test "photos" (varized sizes/orientations) for trying build_collage.py.

Usage: python src/collage18/make_sample_photos.py [out_dir=photos/sample_photos]
"""
import colorsys
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "photos/sample_photos")
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(1)
    for i in range(25):
        w, h= rng.choice([(800,600),(600,800),(900,900),(1000,600)])
        hue = i / 25
        im = Image.new("RGB", (w, h))
        px = im.load()
        top = tuple(int(255 * v) for v in colorsys.hsv_to_rgb(hue, 0.7, 1.0))
        bot = tuple(int(255 * v) for v in colorsys.hsv_to_rgb((hue + 0.15) % 1, 0.9, 0.5))
        for y in range(h):
            t = y / (h - 1)
            row = tuple(int(a + (b - a) * t) for a, b in zip(top, bot))
            for x in range(w):
                px[x, y] = row
        d = ImageDraw.Draw(im)
        d.ellipse((w *0.3, h*0.3, w*0.7, h*0.7), outline="white", width=8)
        d.text((w*0.47, h*0.47), f"{i+1:02d}", fill="white", font_size=max(40, h // 8))
        im.save(out / f"photo_{i+1:02d}.jpg", quality=90)
    print(f"Wrote 25 sample photos to {out}")

if __name__ == "__main__":
    main()