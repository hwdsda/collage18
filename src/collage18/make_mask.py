#!/usr/bin/env python3
"""Extract the "18" silhouette from the template image into photos/mask.png (white = photo area).

Usage: python src/collage18/make_mask.py [photos/template.png] [photos/mask.png]
"""
import sys
from pathlib import Path
from PIL import Image, ImageFilter

CAPTION_TOP = 820 # everything below this row is caption text, not part of the figure

def main() -> None:
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "photos/template.png")
    dst = Path(sys.argv[2] if len(sys.argv) > 2 else "photos/mask.png")
    im = Image.open(src).convert("L")
    ink = im.point(lambda v: 255 if v < 246 else 0) # non-white pixels = photos
    ink.paste(0, (0, CAPTION_TOP, ink.width, ink.height))
    k = 15 # morphological closing: fills the thin white gaps between photos
    mask = ink.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.MinFilter(k))
    mask = mask. filter(ImageFilter.GaussianBlur(2)).point(lambda v: 255 if v > 127 else 0)
    mask.save(dst)
    print(f"Saved {dst} {mask.size}")

if __name__ == "__main__":
    main()