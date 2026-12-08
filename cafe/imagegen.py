"""Generates clean, on-brand illustrated product images with Pillow (Mocha Luxury palette).

Every item gets its own picture: the drawing depends on the kind of item (cup, glass, waffle,
nachos, wrap...) and the colours follow the flavour in the name (strawberry = pink, etc.).
Real photos always win: see the `menu_photos/` folder and `seed_menu --refresh-images`.
"""
import hashlib
import math
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

ESPRESSO, MOCHA, CARAMEL = (59, 36, 24), (112, 69, 43), (184, 135, 91)
GOLD, CREAM, IVORY, WHITE = (213, 173, 120), (233, 220, 203), (250, 246, 239), (255, 251, 245)
CHOC = (84, 52, 36)

FLAVOURS = [
    ("oreo", (72, 56, 52)), ("nutella", (96, 60, 38)), ("biscoff", (190, 130, 80)), ("kitkat", (88, 56, 40)),
    ("caramel", (196, 140, 70)), ("hazelnut", (160, 110, 70)), ("vanilla", (236, 214, 170)),
    ("strawberry", (226, 112, 140)), ("blue lagoon", (66, 150, 208)), ("green apple", (142, 192, 72)),
    ("watermelon", (232, 98, 112)), ("peach", (242, 158, 106)), ("passion", (246, 190, 52)),
    ("kala khatta", (84, 40, 96)), ("tamarind", (122, 72, 42)), ("imli", (122, 72, 42)),
    ("mango", (196, 204, 92)), ("jaljeera", (132, 152, 100)), ("nimbu", (206, 224, 112)),
    ("lime", (206, 224, 112)), ("lemon", (230, 190, 70)), ("guava", (232, 120, 130)),
    ("orange", (244, 150, 50)), ("kokum", (180, 50, 90)), ("hot chocolate", CHOC),
    ("chocolate", CHOC), ("mocha", CHOC), ("brownie", CHOC), ("midnight", (50, 32, 26)), ("fudge", CHOC),
    ("green tea", (150, 182, 96)), ("ginger", (200, 150, 84)), ("masala chai", (178, 122, 80)),
    ("honey", (226, 174, 64)), ("mint", (150, 200, 140)), ("spanish", (200, 160, 110)),
    ("americano", (60, 38, 28)), ("espresso", (60, 38, 28)), ("latte", (150, 100, 68)),
    ("cappuccino", (150, 100, 68)), ("club", (120, 78, 52)),
]
WARM = [(110, 72, 50), (140, 92, 62), (176, 120, 78), (96, 62, 44), (198, 150, 100)]
ANY = WARM + [(214, 120, 140), (110, 160, 120), (90, 150, 190), (225, 170, 60), (190, 80, 60), (150, 110, 170)]
WARM_CATEGORIES = {"hot-coffee", "cold-coffee", "tea-refreshments"}


def _font(size):
    for name in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf", "LiberationSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _line(d, pts, color, width):
    d.line(pts + [pts[0]], fill=color, width=width, joint="curve")


def _light(c, n=35):
    return tuple(min(255, v + n) for v in c)


def _dark(c, n=35):
    return tuple(max(0, v - n) for v in c)


def flavour_colour(name, category, digest):
    n = name.lower()
    for key, col in FLAVOURS:
        if key in n:
            return col
    pal = WARM if category in WARM_CATEGORIES else ANY
    return pal[digest % len(pal)]


# ------------------------------------------------------------------ drawings
def cup(d, cx, cy, fill, tag=False, heart=False, cream=False):
    d.ellipse([cx - 185, cy + 100, cx + 185, cy + 158], fill=WHITE, outline=GOLD, width=3)
    d.arc([cx + 90, cy - 35, cx + 185, cy + 65], 270, 90, fill=GOLD, width=16)
    body = [(cx - 125, cy - 60), (cx + 125, cy - 60), (cx + 92, cy + 118), (cx - 92, cy + 118)]
    d.polygon(body, fill=WHITE)
    _line(d, body, GOLD, 4)
    d.rectangle([cx - 40, cy + 10, cx + 40, cy + 50], fill=CREAM)  # logo patch
    d.ellipse([cx - 125, cy - 82, cx + 125, cy - 38], fill=fill, outline=GOLD, width=4)
    if cream:
        d.ellipse([cx - 108, cy - 112, cx + 108, cy - 52], fill=CREAM)
        d.ellipse([cx - 55, cy - 140, cx + 55, cy - 84], fill=WHITE)
        for dx in (-45, 0, 45):
            d.line([(cx + dx, cy - 130), (cx + dx + 14, cy - 96)], fill=CHOC, width=5)
    else:
        d.ellipse([cx - 60, cy - 74, cx + 60, cy - 50], fill=_light(fill))
        if heart:
            d.ellipse([cx - 34, cy - 74, cx - 2, cy - 52], fill=CREAM)
            d.ellipse([cx + 2, cy - 74, cx + 34, cy - 52], fill=CREAM)
            d.polygon([(cx - 34, cy - 60), (cx + 34, cy - 60), (cx, cy - 40)], fill=CREAM)
    for dx in (-45, 0, 45):
        d.arc([cx + dx - 16, cy - 195, cx + dx + 16, cy - 125], 270, 90, fill=GOLD, width=5)
    if tag:
        d.line([(cx - 20, cy - 60), (cx - 70, cy - 120)], fill=MOCHA, width=3)
        d.rectangle([cx - 95, cy - 150, cx - 55, cy - 115], fill=GOLD)


def glass(d, cx, cy, fill, h, topping=None, fizz=False, lime=False, mint=False, ice=False, bands=None, crumbs=False, stick=False):
    outer = [(cx - 105, cy - 130), (cx + 105, cy - 130), (cx + 78, cy + 155), (cx - 78, cy + 155)]
    d.polygon(outer, fill=WHITE)
    top_y, bot_y = cy - 70, cy + 146
    d.polygon([(cx - 96, top_y), (cx + 96, top_y), (cx + 73, bot_y), (cx - 73, bot_y)], fill=fill)
    if bands:
        n = len(bands)
        for i, col in enumerate(bands):
            y0, y1 = top_y + (bot_y - top_y) * i / n, top_y + (bot_y - top_y) * (i + 1) / n
            hw = lambda y: 96 - (y - top_y) * (23 / (bot_y - top_y))
            d.polygon([(cx - hw(y0), y0), (cx + hw(y0), y0), (cx + hw(y1), y1), (cx - hw(y1), y1)], fill=col)
    if ice:
        for i, (dx, dy) in enumerate([(-55, -45), (10, -30), (-20, 20), (45, 5)]):
            d.rounded_rectangle([cx + dx, cy + dy, cx + dx + 46, cy + dy + 46], radius=9, fill=(236, 244, 248), outline=(206, 224, 232), width=2)
    if topping == "cream":
        d.ellipse([cx - 100, cy - 165, cx + 100, cy - 70], fill=CREAM)
        d.ellipse([cx - 55, cy - 200, cx + 55, cy - 120], fill=WHITE)
        d.ellipse([cx - 14, cy - 214, cx + 14, cy - 186], fill=(190, 40, 50))
        if crumbs:
            for i in range(9):
                x, y = cx - 70 + (h * (i + 2) * 11) % 140, cy - 150 + (h * (i + 1) * 7) % 70
                d.ellipse([x - 7, y - 5, x + 7, y + 5], fill=(60, 44, 40))
        if stick:
            d.rounded_rectangle([cx - 80, cy - 215, cx - 60, cy - 120], radius=4, fill=(70, 44, 32), outline=GOLD, width=2)
    d.line([(cx + 35, cy - 215), (cx + 8, cy + 70)], fill=MOCHA, width=11)
    if fizz or ice:
        for i in range(7 if fizz else 0):
            x, y = cx - 55 + (h * (i + 3)) % 110, cy - 20 + (h * (i + 5)) % 140
            r = 6 + (i * 3) % 9
            d.ellipse([x - r, y - r, x + r, y + r], outline=WHITE, width=3)
    if lime:
        d.pieslice([cx + 55, cy - 175, cx + 135, cy - 95], 0, 360, fill=(150, 190, 70), outline=(110, 150, 50), width=4)
    if mint:
        for dx, ang in [(-40, 0), (-10, 1), (20, 2)]:
            d.ellipse([cx + dx - 26, cy - 160 - ang * 8, cx + dx + 26, cy - 126 - ang * 8], fill=(86, 150, 82))
    _line(d, outer, GOLD, 4)


def fries(d, cx, cy, fill, h):
    for i in range(9):
        x, top = cx - 100 + i * 24, cy - 70 - (h * (i + 2)) % 60
        d.rounded_rectangle([x, top, x + 17, cy + 40], radius=5, fill=(238, 196, 92), outline=(205, 160, 60), width=2)
    box = [(cx - 112, cy + 20), (cx + 112, cy + 20), (cx + 86, cy + 175), (cx - 86, cy + 175)]
    d.polygon(box, fill=fill)
    _line(d, box, ESPRESSO, 3)
    d.rectangle([cx - 38, cy + 70, cx + 38, cy + 120], fill=CREAM)


def nachos(d, cx, cy, fill, h):
    d.ellipse([cx - 200, cy + 40, cx + 200, cy + 170], fill=WHITE, outline=GOLD, width=3)
    for i in range(10):
        x, y = cx - 120 + (h * (i + 1) * 13) % 240, cy - 40 + (i * 29) % 110
        s = 56
        d.polygon([(x, y - s), (x - s, y + s * 0.6), (x + s, y + s * 0.6)], fill=(238, 190, 80), outline=(205, 150, 50))
    d.ellipse([cx - 60, cy - 10, cx + 60, cy + 50], fill=(245, 200, 70))
    d.ellipse([cx - 22, cy - 30, cx + 22, cy + 6], fill=fill)
    for dx in (-40, 40):
        d.ellipse([cx + dx - 11, cy + 10, cx + dx + 11, cy + 32], fill=(110, 170, 80))


def rings(d, cx, cy, fill, h):
    d.ellipse([cx - 200, cy + 70, cx + 200, cy + 175], fill=WHITE, outline=GOLD, width=3)
    for dx, dy, r in [(-90, 40, 80), (60, 30, 85), (-10, -50, 80)]:
        d.ellipse([cx + dx - r, cy + dy - r * .6, cx + dx + r, cy + dy + r * .6], fill=(228, 170, 80), outline=(190, 130, 50), width=4)
        d.ellipse([cx + dx - r * .5, cy + dy - r * .3, cx + dx + r * .5, cy + dy + r * .3], fill=WHITE)
    d.ellipse([cx + 90, cy + 90, cx + 170, cy + 130], fill=fill)


def bites(d, cx, cy, fill, h):
    d.ellipse([cx - 190, cy + 30, cx + 190, cy + 175], fill=WHITE, outline=GOLD, width=3)
    for i in range(11):
        x, y = cx - 120 + (h * (i + 1) * 17) % 240, cy - 50 + (i * 31) % 120
        d.ellipse([x - 40, y - 40, x + 40, y + 40], fill=(232, 176, 84), outline=(196, 136, 52), width=3)
        d.ellipse([x - 16, y - 20, x + 6, y - 4], fill=_light((232, 176, 84), 18))
    d.ellipse([cx + 90, cy + 90, cx + 170, cy + 130], fill=fill)


def sandwich(d, cx, cy, fill):
    tri = [(cx - 170, cy + 130), (cx + 170, cy + 130), (cx, cy - 130)]
    d.polygon(tri, fill=(226, 190, 140))
    _line(d, tri, (160, 118, 78), 5)
    d.polygon([(cx - 128, cy + 105), (cx + 128, cy + 105), (cx, cy - 78)], fill=fill)
    for i, c in enumerate([(120, 165, 90), (205, 72, 60), (245, 215, 120)]):
        y = cy + 78 - i * 34
        d.line([(cx - 105 + i * 20, y), (cx + 105 - i * 20, y)], fill=c, width=14)


def wrap(d, cx, cy, fill):
    d.rounded_rectangle([cx - 90, cy - 150, cx + 90, cy + 140], radius=44, fill=(232, 200, 150), outline=(170, 128, 84), width=5)
    d.ellipse([cx - 78, cy - 160, cx + 78, cy - 100], fill=fill)
    d.ellipse([cx - 50, cy - 156, cx + 20, cy - 120], fill=(110, 170, 80))
    d.polygon([(cx - 92, cy + 20), (cx + 92, cy + 20), (cx + 82, cy + 150), (cx - 82, cy + 150)], fill=(206, 190, 168), outline=(150, 135, 115))
    d.line([(cx - 92, cy + 20), (cx + 92, cy + 20)], fill=(150, 135, 115), width=4)


def toast(d, cx, cy, fill):
    for i, (dx, dy) in enumerate([(-90, 20), (30, -10)]):
        d.rounded_rectangle([cx + dx - 85, cy + dy - 80, cx + dx + 85, cy + dy + 90], radius=22, fill=(226, 184, 120), outline=(170, 124, 70), width=4)
        d.rounded_rectangle([cx + dx - 66, cy + dy - 60, cx + dx + 66, cy + dy + 70], radius=14, fill=(246, 212, 110))
        for k in range(3):
            d.ellipse([cx + dx - 40 + k * 34, cy + dy - 20 + (k * 17) % 40, cx + dx - 24 + k * 34, cy + dy - 6 + (k * 17) % 40], fill=fill)


def pizza(d, cx, cy, fill, h):
    d.polygon([(cx - 175, cy - 90), (cx + 175, cy - 90), (cx, cy + 180)], fill=(242, 204, 118))
    d.rounded_rectangle([cx - 185, cy - 125, cx + 185, cy - 80], radius=22, fill=(208, 148, 80))
    for i in range(7):
        x, y = cx - 110 + (h * (i + 1) * 7) % 220, cy - 55 + i * 26
        if abs(x - cx) < 165 - (y - (cy - 90)) * 0.9:
            d.ellipse([x - 17, y - 17, x + 17, y + 17], fill=fill if i % 2 else (196, 66, 54))
    d.ellipse([cx - 8, cy + 85, cx + 8, cy + 101], fill=(110, 170, 80))


def bread(d, cx, cy, fill):
    for i, dx in enumerate((-110, 0, 110)):
        pts = [(cx + dx - 60, cy + 120), (cx + dx + 20, cy - 120), (cx + dx + 86, cy - 100), (cx + dx + 8, cy + 135)]
        d.polygon(pts, fill=(228, 176, 96), outline=(176, 124, 56))
        d.polygon([(cx + dx - 40, cy + 100), (cx + dx + 22, cy - 96), (cx + dx + 66, cy - 82), (cx + dx + 2, cy + 112)], fill=(246, 214, 130))
        for k in range(4):
            d.ellipse([cx + dx - 18 + k * 12, cy - 60 + k * 44, cx + dx - 6 + k * 12, cy - 48 + k * 44], fill=(100, 160, 70))


def burger(d, cx, cy, fill):
    d.pieslice([cx - 160, cy - 170, cx + 160, cy + 40], 180, 360, fill=(214, 150, 72))
    for dx, dy in [(-70, -95), (-15, -125), (50, -100), (95, -70), (-100, -55)]:
        d.ellipse([cx + dx - 9, cy + dy - 5, cx + dx + 9, cy + dy + 5], fill=IVORY)
    d.rounded_rectangle([cx - 168, cy + 38, cx + 168, cy + 66], radius=14, fill=(110, 170, 80))
    d.polygon([(cx - 150, cy + 66), (cx + 150, cy + 66), (cx + 120, cy + 102), (cx - 120, cy + 102)], fill=(245, 205, 80))
    d.rounded_rectangle([cx - 160, cy + 92, cx + 160, cy + 138], radius=22, fill=fill)
    d.rounded_rectangle([cx - 150, cy + 138, cx + 150, cy + 178], radius=20, fill=(214, 150, 72))


def brownie(d, cx, cy, fill, h, scoop=False):
    d.ellipse([cx - 200, cy + 60, cx + 200, cy + 170], fill=WHITE, outline=GOLD, width=3)
    d.rounded_rectangle([cx - 120, cy - 70, cx + 100, cy + 100], radius=16, fill=(70, 44, 32))
    for i in range(5):
        x = cx - 100 + i * 42
        d.line([(x, cy - 70), (x + 14, cy - 10 + (h * i) % 30)], fill=_light(CHOC, 25), width=14)
    if scoop or h % 2:
        d.ellipse([cx + 20, cy - 130, cx + 140, cy - 10], fill=CREAM, outline=GOLD, width=3)
        d.ellipse([cx + 70, cy - 155, cx + 92, cy - 133], fill=(190, 40, 50))


def waffle(d, cx, cy, fill):
    d.ellipse([cx - 210, cy + 50, cx + 210, cy + 175], fill=WHITE, outline=GOLD, width=3)
    d.rounded_rectangle([cx - 140, cy - 100, cx + 140, cy + 100], radius=28, fill=(226, 172, 90), outline=(180, 122, 52), width=5)
    for k in range(1, 5):
        d.line([(cx - 140 + k * 56, cy - 96), (cx - 140 + k * 56, cy + 96)], fill=(190, 130, 60), width=5)
        d.line([(cx - 136, cy - 100 + k * 40), (cx + 136, cy - 100 + k * 40)], fill=(190, 130, 60), width=5)
    d.ellipse([cx - 90, cy - 70, cx + 70, cy + 50], fill=fill)
    d.rounded_rectangle([cx - 20, cy - 40, cx + 30, cy], radius=6, fill=(250, 226, 130))


def pancakes(d, cx, cy, fill):
    d.ellipse([cx - 210, cy + 70, cx + 210, cy + 175], fill=WHITE, outline=GOLD, width=3)
    for i in range(4):
        y = cy + 60 - i * 38
        d.rounded_rectangle([cx - 130 + i % 2 * 8, y - 22, cx + 130 - i % 2 * 8, y + 28], radius=24, fill=(226, 178, 104), outline=(184, 130, 64), width=3)
    d.ellipse([cx - 100, cy - 130, cx + 100, cy - 70], fill=fill)
    for dx in (-110, 110, 0):
        d.line([(cx + dx, cy - 90), (cx + dx, cy + 40)], fill=fill, width=14)
    d.ellipse([cx - 14, cy - 160, cx + 14, cy - 130], fill=(190, 40, 50))


def lava(d, cx, cy, fill):
    d.ellipse([cx - 200, cy + 70, cx + 200, cy + 175], fill=WHITE, outline=GOLD, width=3)
    d.pieslice([cx - 130, cy - 130, cx + 130, cy + 120], 180, 360, fill=(70, 44, 32))
    d.rectangle([cx - 130, cy - 5, cx + 130, cy + 110], fill=(70, 44, 32))
    d.polygon([(cx - 50, cy - 60), (cx + 50, cy - 60), (cx + 80, cy + 110), (cx - 80, cy + 110)], fill=fill)
    d.ellipse([cx - 90, cy + 90, cx + 90, cy + 135], fill=fill)
    d.ellipse([cx - 14, cy - 80, cx + 14, cy - 52], fill=(190, 40, 50))


def box(d, cx, cy, fill):
    d.rounded_rectangle([cx - 150, cy - 40, cx + 150, cy + 150], radius=14, fill=fill)
    d.rounded_rectangle([cx - 165, cy - 80, cx + 165, cy - 30], radius=12, fill=MOCHA)
    d.rectangle([cx - 20, cy - 80, cx + 20, cy + 150], fill=GOLD)
    d.ellipse([cx - 70, cy - 135, cx, cy - 78], outline=GOLD, width=10)
    d.ellipse([cx, cy - 135, cx + 70, cy - 78], outline=GOLD, width=10)


def star(d, cx, cy, r, color):
    pts = []
    for i in range(10):
        a, rr = math.pi / 5 * i - math.pi / 2, (r if i % 2 == 0 else r * 0.45)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=color)


def draw_icon(d, category, name, cx, cy, fill, h):
    n = name.lower()
    if category == "hot-coffee":
        cup(d, cx, cy, fill, heart=any(k in n for k in ("latte", "cappuccino", "mocha", "macchiato")), cream="hot chocolate" in n)
    elif category == "tea-refreshments":
        if "iced" in n:
            glass(d, cx, cy, fill, h, ice=True, lime="lemon" in n, mint="mint" in n)
        else:
            cup(d, cx, cy, fill, tag=True)
    elif category == "cold-coffee":
        glass(d, cx, cy, fill, h, ice=True, topping="cream" if any(k in n for k in ("frappe", "frappé", "oreo", "brownie")) else None, crumbs="oreo" in n)
    elif category == "milkshakes":
        glass(d, cx, cy, fill, h, topping="cream", crumbs=any(k in n for k in ("oreo", "biscoff", "brownie")), stick="kitkat" in n)
    elif category in ("mocktails", "khatta-meetha"):
        bands = [(226, 98, 120), (246, 190, 52), (110, 190, 130), (80, 150, 210)] if "rainbow" in n else None
        glass(d, cx, cy, fill, h, fizz=True, bands=bands, lime=any(k in n for k in ("lime", "khatta", "nimbu", "kokum")), mint="mint" in n or "pudina" in n)
    elif category == "signature-specials":
        if "fries" in n:
            fries(d, cx, cy, fill, h)
        elif "sundae" in n:
            brownie(d, cx, cy, fill, h, scoop=True)
        elif "rainbow" in n:
            glass(d, cx, cy, fill, h, fizz=True, bands=[(226, 98, 120), (246, 190, 52), (110, 190, 130), (80, 150, 210)])
        else:
            glass(d, cx, cy, fill, h, topping="cream", crumbs="biscoff" in n, ice="guava" in n or "imli" in n)
        star(d, cx - 170, cy - 150, 34, GOLD)
    elif category == "fries-snacks":
        if "ring" in n:
            rings(d, cx, cy, fill, h)
        elif "nacho" in n:
            nachos(d, cx, cy, fill, h)
        elif any(k in n for k in ("popper", "nugget", "bites")):
            bites(d, cx, cy, fill, h)
        else:
            fries(d, cx, cy, fill, h)
    elif category == "sandwiches-wraps":
        wrap(d, cx, cy, fill) if "wrap" in n else toast(d, cx, cy, fill) if "toast" in n else sandwich(d, cx, cy, fill)
    elif category == "pizza-garlic-bread":
        bread(d, cx, cy, fill) if "bread" in n else pizza(d, cx, cy, fill, h)
    elif category == "burgers":
        burger(d, cx, cy, fill)
    elif category == "desserts":
        if "waffle" in n:
            waffle(d, cx, cy, fill)
        elif "pancake" in n:
            pancakes(d, cx, cy, fill)
        elif "lava" in n:
            lava(d, cx, cy, fill)
        else:
            brownie(d, cx, cy, fill, h, scoop="ice cream" in n or "mode" in n or "sizzling" in n)
    else:
        box(d, cx, cy, fill)


def _wrap_title(d, name, w):
    for size in range(44, 29, -2):
        if d.textlength(name, font=_font(size)) <= w - 60:
            return [name], size
    words = name.split()
    best = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:])))) if len(words) > 1 else 1
    return [" ".join(words[:best]), " ".join(words[best:])], 30


def scene(category, name="", w=800, h=600, cx=400, cy=270, dark=False, label=True):
    digest = int(hashlib.md5(name.encode()).hexdigest(), 16)
    fill = flavour_colour(name, category, digest)
    top, bottom = (ESPRESSO, (92, 58, 38)) if dark else (IVORY, CREAM)
    img = Image.new("RGB", (w, h), top)
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    ring = MOCHA if dark else (224, 204, 176)
    d.ellipse([cx - 250, cy - 230, cx + 250, cy + 270], fill=ring)
    d.ellipse([cx - 215, cy + 175, cx + 215, cy + 215], fill=_dark(ring, 14))
    draw_icon(d, category, name, cx, cy, fill, digest % 97)
    if label:
        d.text((28, 24), "COFFEE CLUB", fill=CARAMEL, font=_font(20))
        lines, size = _wrap_title(d, name, w)
        f = _font(size)
        y = h - 52 - 38 * len(lines)
        for ln in lines:
            d.text(((w - d.textlength(ln, font=f)) / 2, y), ln, fill=ESPRESSO, font=f)
            y += size + 4
    return img


def product_image_bytes(name, category_slug):
    buf = BytesIO()
    scene(category_slug, name).save(buf, "JPEG", quality=86)
    return buf.getvalue()
