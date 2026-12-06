#!/usr/bin/env python3
"""Build a 25-photo collage shaped like the "18" in template.png.

Usage:
    python src/collage18/build_collage.py PHOTO_DIR [-o collage_18.png] [--title "Happy Birthday Amy"]
                            [--date "December 20th, 2026"] [--top-line TEXT] [--bottom-line TEXT]
                            [--title-font FONT.ttf] [--date-font FONT.ttf] [--cjk-font FONT.ttf] [--size 4000x5000]
                            [--shuffle] [--seed 0]

Needs mask.png (create it once with make_mask.py). 25 photos are placed in
rectangles (12 in the "1", 13 in the "8") and clipped to the numeral's silhouette.
The layout uses a 1140x1140 reference grid and is rendered to match the mask's
aspect ratio at the output size (default 4000x5000 px), centered on the page.
"""

from __future__ import annotations
import argparse
from email.mime import text
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
SIZE = 1140 # reference-grid size; layout coordinates below use this square grid
BACKGROUND = "#F0DCE5"
GAP = 5 # pale pink gutter between photos
OUTPUT_SIZE = (4000, 5000) # default output (width, height) in pixels

# (x0, y0, x1, y1) in template pixel coordinates; clipped by the mask.
RECTS_ONE = [
    (153, 205, 451, 296),
    (153, 296, 252, 417), (252, 296, 372, 417), (372, 296, 451, 417),
    (293, 417, 451, 524),
    (293, 524, 399, 580), (399, 524, 451, 635),
    (293, 580, 345, 690), (345, 580, 399, 635), (345, 635, 451, 690),
    (293, 690, 372, 800), (372, 690, 451, 800),
]
RECTS_EIGHT = [
    (540, 205, 660, 352), (660, 205, 756, 352), (756, 205, 853, 313), (853, 205, 985, 313),
    (540, 352, 702, 520),
    (780, 313, 985, 478), # overlaps the balloon tile behind the upper hole; the balloon tile is drawn after it
    (702, 402, 824, 560),
    (540, 520, 702, 688),
    (824, 478, 985, 646),
    (540, 688, 680, 800), (680, 688, 776,800), (776,646,872,800), (872,646,985, 800),
]
RECTS = RECTS_ONE + RECTS_EIGHT # 25 tiles

EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
TITLE_FONTS = [
        Path("C:/Windows/Fonts/KUNSTLER.TTF"),
        Path("C:/Windows/Fonts/FRSCRIPT.TTF"),
        Path("C:/Windows/Fonts/segoesc.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"),
]
DATE_FONTS = [
        Path("C:/Windows/Fonts/times.ttf"),
        Path("C:/Windows/Fonts/BASKVILL.TTF"),
        Path("C:/Windows/Fonts/georgia.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"),
]
CJK_FONTS = [
        Path("C:/Windows/Fonts/simkai.ttf"),
        Path("C:/Windows/Fonts/msyhbd.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simsun.ttc"),
        Path("C:/Windows/Fonts/NotoSansSC-VF.ttf"),
]

def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont. ImageFont:
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont. load_default(size)

def load_cjk_font(size: int, preferred: str | None = None) -> ImageFont.FreeTypeFont | None:
    candidates = ([(preferred, 0)] if preferred else []) + [(p, 0) for p in CJK_FONTS]
    for p, index in candidates:
        if Path(p).exists():
            return ImageFont.truetype(str(p), size, index=index)
    return None

def is_cjk(ch: str) -> bool:
    cp = ord(ch)
    return 0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF or 0x20000 <= cp <= 0x2A6DF

def pick_font(ch: str, font, cjk_font):
    return cjk_font if is_cjk(ch) and cjk_font is not None else font

def parse_size(text: str) -> tuple[int, int]:
    try:
        width, height = (int(v) for v in text.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected WIDTHxHEIGHT such as 4000x5000, got {text!r}") from None
    if width < 1 or height < 1:
        raise argparse.ArgumentTypeError(f"size must be positive, got {text!r}")
    return width, height


def to_page(rect: tuple[int, int, int, int], scale: float, offset: tuple[int, int],
            crop_left: int) -> tuple[int, int, int, int]:
    """Reference-grid coordinates -> output pixels after the mask's horizontal crop."""
    ox, oy = offset
    x0, y0, x1, y1 = rect
    return (ox + round((x0 - crop_left) * scale), oy + round(y0 * scale),
            ox + round((x1 - crop_left) * scale), oy + round(y1 * scale))


def page_mask(mask: Image. Image, page_size: tuple[int, int], scale: float, offset: tuple[int, int]) -> Image. Image:
    """Resize the silhouette to the output page, keeping its curved edges smooth."""
    size = (round(mask.width * scale), round(mask.height * scale))
    big = mask.resize(size, Image.BICUBIC if scale > 1 else Image.LANCZOS)
    if scale > 1:
        # blur ~1 template pixel and re-threshold to remove upscaled stair-steps, then anti-alias the edge
        big = big.filter(ImageFilter.GaussianBlur(scale)).point(lambda v: 255 if v > 127 else 0)
        big = big.filter(ImageFilter.GaussianBlur(1))
    page = Image.new("L", page_size, 0)
    page.paste(big, offset)
    return page


def visible_box(rect: tuple[int, int, int, int], mask: Image.Image) -> tuple[int, int, int, int] | None:
    """Part of the rectangle that actually lies inside the numeral."""
    bbox = mask.crop(rect).getbbox()
    if bbox is None:
        return None
    x0, y0 = rect [:2]
    return (x0+ bbox[0], y0 + bbox[1],x0 + bbox[2], y0 + bbox[3])

    
def place_photo(canvas: Image. Image, path: Path, rect, mask: Image.Image, gap: float = GAP) -> None:
    """`rect`, `mask` and `gap` are in canvas pixels."""
    box = visible_box(rect, mask)
    if box is None:
        raise ValueError(f"tile {rect} is outside the numeral")
    h = gap / 2
    # shrink sides shared with neighbouring tiles to leave a gutter; outer edges stay flush with the mask
    x0 = box[0] + (h if box[0] == rect[0] else 0)
    y0 = box[1] + (h if box[1] == rect[1] else 0)
    x1 = box[2] - (h if box[2] == rect[2] else 0)
    y1 = box[3] - (h if box[3] == rect [3] else 0)
    x0, y0, x1, y1= round(x0), round(y0), round(x1),round(y1)
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        tile = ImageOps.fit(im,(x1-x0,y1-y0), Image.LANCZOS, centering=(0.5, 0.4))
    # pale pink border so a tile drawn over an overlapping neighbour keeps a gutter
    pad=(x0-round(h),y0-round(h),x1+round(h),y1+round(h))
    canvas.paste(BACKGROUND, pad[:2], mask.crop(pad))
    canvas.paste(tile, (x0, y0), mask.crop((x0, y0, x1, y1)))


def draw_spaced_line(d: ImageDraw. ImageDraw, text: str, font, center_x: float, y: float, spacing: float,
                     cjk_font=None) -> None:
    """Centered, upper-case, letter-spaced line (the date style)."""
    text = text.upper()
    fonts = [pick_font(ch, font, cjk_font) for ch in text]
    widths = [d.textlength(ch, font=f) for ch, f in zip(text, fonts)]
    x = center_x - (sum(widths) + spacing * (len(text) - 1)) / 2
    for ch, f, w in zip(text, fonts, widths):
        d.text((x, y), ch, font=f, fill="#111111", anchor="lm")
        x += w + spacing

def draw_mixed_text(d: ImageDraw. ImageDraw, text: str, font, cjk_font, center: tuple[float, float]) -> None:
    """Centered text where CJK characters use 'cjk_font' and everything else uses 'font'."""
    fonts = [pick_font(ch, font, cjk_font) for ch in text]
    widths = [d.textlength(ch, font=f) for ch, f in zip(text, fonts)]
    x = center[0] - sum(widths) / 2
    for ch, f, w in zip(text, fonts, widths):
        d.text((x, center[1]), ch, font=f, fill="#111111", anchor="lm")
        x += w

def draw_caption(canvas: Image.Image, title: str, date: str, top_line: str = "", bottom_line: str = "",
                 title_font: str | None = None, date_font: str | None = None, cjk_font: str | None = None,
                 scale: float = 1.0, top: float = 0) -> None:
    """Text sizes and positions are in template pixels; 'scale' and 'top' map them onto the canvas."""
    d = ImageDraw.Draw(canvas)
    cx = canvas.width / 2
    font = load_font(([title_font] if title_font else []) + TITLE_FONTS, round(98 * scale))
    draw_mixed_text(d, title, font, load_cjk_font(round(78 * scale), cjk_font), (cx, top + 880 * scale))
    font = load_font(( [date_font] if date_font else []) + DATE_FONTS, round(28 * scale))
    cjk = load_cjk_font(round(60 * scale), cjk_font)
    for text, y in ((top_line, 110), (date, 965), (bottom_line, 1030)):
        if text:
            draw_spaced_line(d, text, font, cx, top + y * scale, 5 * scale, cjk)


def main() -> int:
    ap = argparse.ArgumentParser(description =__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("photo_dir", type=Path, help="folder with at least 25 photos")
    ap.add_argument("--output", "-o", type=Path, default=Path("photos/collage_18.png"))
    ap.add_argument("--mask", type=Path, default=HERE / ".." / ".." / "photos" / "mask.png")
    ap.add_argument("--title", default="Happy Birthday Amy")
    ap.add_argument("--date", default="December 27th, 2026", help='use "" for no date line')
    ap.add_argument("--top-line", default="生日快乐", help='line above the "18", in the date style (use "" for none)')
    ap.add_argument("--bottom-line", default="艾米十八岁留念", help='line below the date, in the date style (use "" for none)')
    ap.add_argument("--title-font", help="path to a .ttf/.otf/.ttc font for the title (default: first installed from a built-in list)")
    ap.add_argument("--date-font", help="path to a .ttf/.otf/.ttc font for the date, top and bottom lines")
    ap.add_argument("--cjk-font", help="path to a .ttf/.otf/.ttc font for CJK characters")
    ap.add_argument("--size", type=parse_size, default=OUTPUT_SIZE, metavar="WxH",
                    help="output size in pixels (default 4000x5000); the mask is fit and centered on the page")
    ap.add_argument("--shuffle", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    if not args.photo_dir.is_dir():
        ap.error(f" {args.photo_dir} is not a directory")
    if not args.mask.exists():
        ap.error(f"{args.mask} not found - run make_mask.py first")
    photos = sorted(p for p in args.photo_dir.iterdir() if p.suffix. lower() in EXTS and not p.name.startswith("."))
    if len(photos) < len(RECTS) :
        ap.error(f"found {len(photos)} photos in {args.photo_dir}, need {len(RECTS)}")
    if args.shuffle:
        random. Random(args.seed) .shuffle(photos)

    for f in (args.title_font, args.date_font, args.cjk_font):
        if f and not Path(f).is_file():
            ap.error(f"font file not found: {f}")
    # Render directly at the output resolution (sharper than drawing at template size and upscaling).
    width, height = args.size
    mask_image = Image.open(args.mask).convert("L")
    scale = min(width / mask_image.width, height / mask_image.height)
    offset = (round((width - mask_image.width * scale) / 2),
              round((height - mask_image.height * scale) / 2))
    crop_left = (SIZE - mask_image.width) // 2
    mask = page_mask(mask_image, (width, height), scale, offset)
    canvas = Image.new("RGB", (width, height), BACKGROUND)
    for path, rect in zip(photos, RECTS):
        place_photo(canvas, path, to_page(rect, scale, offset, crop_left), mask, GAP * scale)
    draw_caption(canvas, args.title, args.date, top_line=args.top_line, bottom_line=args.bottom_line,
                 title_font=args.title_font, date_font=args.date_font, cjk_font=args.cjk_font, scale=scale, top=offset[1])
    canvas. save(args.output)
    print(f"Saved {args.output} {canvas.size} using {len(RECTS)} photos")
    return 0


if __name__ == "__main__":
    sys.exit(main())