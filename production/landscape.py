"""Full-bleed 16:9 art direction and native-resolution type for Soul of Songs."""
from functools import lru_cache
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

SIZE = (1920, 1080)
WIDTH, HEIGHT = SIZE
CREAM = "#fff6e9"
PINK = "#ffad9e"
SANS = "DM Sans:style=Bold"
DISPLAY = "Playfair Display:style=Bold Italic"


@lru_cache(maxsize=8)
def font_file(face):
    return subprocess.check_output(["fc-match", "-f", "%{file}", face], text=True)


@lru_cache(maxsize=160)
def font(face, size):
    return ImageFont.truetype(font_file(face), size)


def fit_type(text, face, size, width):
    for point_size in range(size, 16, -2):
        candidate = font(face, point_size)
        if candidate.getlength(text) <= width:
            return candidate
    raise ValueError(f"Credit too long for the available width: {text}")


def smoothstep(start, end, values):
    amount = np.clip((values - start) / (end - start), 0, 1)
    return amount * amount * (3 - 2 * amount)


def grade(pixels, opacity, color=(11, 8, 10)):
    return pixels * (1 - opacity[..., None]) + np.asarray(color) * opacity[..., None]


def artboard(path, focus_y, opening=False):
    """Fill the frame without stretching the drawings or adding side bars."""
    with Image.open(path) as source:
        art = source.convert("RGB")
    art = art.filter(ImageFilter.UnsharpMask(radius=0.8, percent=70, threshold=4))
    resample = Image.Resampling.LANCZOS
    if opening:
        # Keep both faces inside the image. Extend its own colours under the title.
        backdrop = ImageOps.fit(art, SIZE, resample).filter(ImageFilter.GaussianBlur(80))
        pixels = np.asarray(backdrop, dtype=np.float32) * .28 + (6, 3, 5)
        panel_width = 1190
        panel = ImageOps.fit(art, (panel_width, HEIGHT), resample, centering=(.5, .25))
        blend = smoothstep(0, 225, np.arange(panel_width))[None, :, None]
        pixels[:, -panel_width:] = (pixels[:, -panel_width:] * (1 - blend)
                                    + np.asarray(panel) * blend)
    else:
        fitted = ImageOps.fit(art, SIZE, resample, centering=(.5, focus_y))
        pixels = np.asarray(fitted, dtype=np.float32)
    y = np.arange(HEIGHT, dtype=np.float32)[:, None]
    top = (.28 if opening else .83) * (1 - smoothstep(80, 395, y))
    bottom = .90 * smoothstep(610, 1010, y)
    pixels = grade(pixels, np.maximum(top, bottom))
    return np.clip(pixels, 0, 255).astype(np.uint8)


def blank_layer():
    return Image.new("RGBA", SIZE)


def crop_layer(layer):
    box = layer.getbbox()
    return layer.crop(box), box[:2]


def paste_layer(image, sprite):
    layer, position = sprite
    image.paste(layer, position, layer)


def header(title, author, performer, opening, logo_path):
    layer = blank_layer()
    draw = ImageDraw.Draw(layer)
    left = 96
    def label(x, y, text, size, fill=PINK):
        draw.text((x, y), text, font=font(SANS, size), fill=fill, anchor="lt")

    def value(x, y, text, face, size, width):
        draw.text((x, y), text, font=fit_type(text, face, size, width), fill=CREAM, anchor="lt")

    if opening:
        label(left, 84, "LA HISTORIA DE LA CANCIÓN", 52)
        value(left - 4, 154, title, DISPLAY, 250, 770)
        label(left, 437, "AUTOR", 35)
        value(left, 482, author, SANS, 80, 760)
        label(left, 605, "INTÉRPRETE", 35)
        value(left, 650, performer, SANS, 80, 760)
        # Reuse the site's vinyl icon, with the original background made transparent.
        with Image.open(logo_path) as source:
            rgb = source.convert("RGB")
        palette = np.asarray(rgb, dtype=np.int16)
        alpha = np.clip((palette[:, :, 0] - palette[:, :, 1]) * 2, 0, 255).astype("uint8")
        mark = Image.new("RGBA", rgb.size, "#ff766a")
        mark.putalpha(Image.fromarray(alpha))
        mark = mark.crop(mark.getbbox()).resize((38, 38), Image.Resampling.LANCZOS)
        brand = "Soul of Songs"
        brand_font = font(SANS, 32)
        brand_left = WIDTH - 90 - round(brand_font.getlength(brand))
        layer.alpha_composite(mark, (brand_left - 52, 65))
        draw.text((brand_left, 68), brand, font=brand_font, fill=CREAM, anchor="lt")
    else:
        label(left, 55, "LA HISTORIA DE LA CANCIÓN", 27)
        value(left - 2, 97, title, DISPLAY, 82, 755)
        for x, role, name in [(945, "AUTOR", author), (1390, "INTÉRPRETE", performer)]:
            label(x, 58, role, 28)
            value(x, 101, name, SANS, 52, 427)
    return crop_layer(layer)


def caption_lines(text, body_font, width):
    if body_font.getlength(text) <= width:
        return [text]
    words = text.split()
    candidates = []
    for i in range(1, len(words)):
        before, after = " ".join(words[:i]), " ".join(words[i:])
        first, second = body_font.getlength(before), body_font.getlength(after)
        if max(first, second) > width:
            continue
        # Balance two lines and prefer to keep an article with its noun.
        penalty = 150 if words[i-1].lower() in {"el","la","los","las","de","un","una","y"} else 0
        candidates.append((abs(first - second) + penalty, before, after))
    if candidates:
        _, first, second = min(candidates)
        return [first, second]
    return []


def caption(text):
    """Paint the entire visible cue as one layer and validate its ink bounds."""
    for size in range(76, 35, -2):
        body_font = font(SANS, size)
        lines = caption_lines(text, body_font, 1600)
        if lines:
            break
    else:
        raise ValueError(f"Split this subtitle at a phrase boundary: {text}")
    layer = blank_layer()
    draw = ImageDraw.Draw(layer)
    line_height = round(size * 1.18)
    first_baseline = 883 - (len(lines) - 1) * line_height // 2
    for i, line in enumerate(lines):
        baseline = first_baseline + i * line_height
        draw.text((WIDTH//2+1, baseline+3), line, anchor="ms", font=body_font,
                  fill="#100c0d", stroke_width=3, stroke_fill="#100c0d")
        draw.text((WIDTH//2, baseline), line, anchor="ms", font=body_font,
                  fill="#fffdf7", stroke_width=1, stroke_fill="#262023")
    x0, y0, x1, y1 = layer.getbbox()
    if not (140 <= x0 < x1 <= WIDTH-140 and 745 <= y0 < y1 <= HEIGHT-105):
        raise ValueError(f"Subtitle outside the title-safe region: {text}")
    return crop_layer(layer)
