"""Render both records from source values, retaining visible-field coordinates."""

from functools import lru_cache
from math import cos, sin, radians, floor, ceil
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance
from .science import FIELDS, LABELS

SIZE = (1000, 510)


@lru_cache
def font(size):
    return ImageFont.load_default(size=size)


def render(c):
    effects = c["transforms"]
    bg = (
        "#cddfd7"
        if c["alternate_background"]
        else ("#d7dde6" if "background variation" in effects else "#e6ecea")
    )
    im = Image.new("RGB", SIZE, bg)
    d = ImageDraw.Draw(im)
    boxes = {}
    for col, side in enumerate(["reference", "package"]):
        x = 28 + 484 * col
        d.rounded_rectangle(
            (x, 24, x + 458, 486), 12, fill="#fffefa", outline="#aebdb6", width=2
        )
        accent = "#163e3c" if col else "#24354b"
        d.rectangle((x + 1, 44, x + 9, 89), fill=accent)
        d.text(
            (x + 25, 45),
            ["Reference order", "Package label"][col],
            font=font(28),
            fill=accent,
        )
        d.text((x + 26, 82), "SYNTHETIC SPECIMEN", font=font(13), fill="#526961")
        for row, key in enumerate(FIELDS):
            y = 125 + row * 49
            d.line((x + 24, y - 10, x + 433, y - 10), fill="#d3dcd8")
            d.text((x + 25, y + 3), LABELS[key], fill="#41554f", font=font(16))
            area = [x + 179, y - 4, x + 435, y + 35]
            if col:
                boxes[key] = area
            if col and key == c["hidden"]:
                d.rectangle(area, fill="#293937")
            else:
                size = 16 if "small text" in effects else 22
                d.text(
                    (x + 185, y),
                    c[side][key],
                    font=font(size),
                    fill=accent,
                    stroke_width=int("font variation" in effects),
                    stroke_fill=accent,
                )
        footer = (
            f"LOT {c['seed'] % 100000:05d}   /   SERIES K"
            if "distracting text" in effects
            else "RESEARCH USE ONLY"
        )
        d.text((x + 25, 450), footer, font=font(13), fill="#51675d")
    if "partial occlusion" in effects:
        d.rectangle((785, 445, 947, 475), fill="#9baba7")
    if "glare" in effects:
        overlay = Image.new("RGBA", SIZE)
        ImageDraw.Draw(overlay).polygon(
            [(630, 0), (695, 0), (880, 510), (813, 510)], fill=(255, 255, 255, 54)
        )
        im = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
    if "blur" in effects:
        im = im.filter(ImageFilter.GaussianBlur(0.65))
    if "low contrast" in effects:
        im = ImageEnhance.Contrast(im).enhance(0.65)
    if "rotation" in effects:
        angle = 1.4
        im = im.rotate(angle, Image.Resampling.BICUBIC, fillcolor=bg)
        a = radians(angle)
        for k, (x1, y1, x2, y2) in boxes.items():
            corners = [
                (
                    500 + (x - 500) * cos(a) + (y - 255) * sin(a),
                    255 - (x - 500) * sin(a) + (y - 255) * cos(a),
                )
                for x in (x1, x2)
                for y in (y1, y2)
            ]
            boxes[k] = [
                floor(min(x for x, y in corners)),
                floor(min(y for x, y in corners)),
                ceil(max(x for x, y in corners)),
                ceil(max(y for x, y in corners)),
            ]
    return im, {k: boxes[k] for k in c["fields"]}
