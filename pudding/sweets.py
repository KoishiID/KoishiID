from functools import lru_cache

from PIL import Image, ImageDraw

FLAVORS = [
    ("#ffd77c", "#cc7e42", "#7d452e"),
    ("#ffadc2", "#dc577f", "#953f67"),
    ("#91ead2", "#38b9ae", "#256687"),
    ("#c2b2ff", "#937be5", "#6251a6"),
]


def dessert_for_day(day):
    # Keep each day’s design stable across refreshes.
    seed = day.date.toordinal()
    flavors = {1: (0, 0, 1, 0, 3), 2: (1, 2, 3), 3: (0, 2), 4: (1, 3)}
    choices = flavors[day.level]
    return day.level, choices[(seed * 11 + seed // 5) % len(choices)], (seed // 3) % 3


@lru_cache(None)
def dessert(level, flavor, variant, collected=False):
    image = Image.new("RGBA", (14, 14))
    pen = ImageDraw.Draw(image)
    cream, chocolate, white = "#fff2d8", "#7b3b4b", "#fffdf4"
    light, middle, dark = FLAVORS[flavor]

    def box(x, y, u, v, color):
        pen.rectangle((x, y, u, v), fill=color)

    def disc(x, y, r, c):
        for dy in range(-r, r + 1):
            dx = round((r * r - dy * dy) ** 0.5)
            if abs(dy) == r:
                dx = r // 3
            box(x - dx, y + dy, x + dx, y + dy, c)

    if level == 1:
        disc(7, 8, 5, dark)
        disc(7, 7, 5, middle)
        disc(7, 6, 4, light)
        box(4, 3, 6, 3, cream)
        box(3, 4, 4, 5, cream)
        spots = [
            [(7, 4), (4, 7), (8, 9), (10, 6)],
            [(5, 5), (9, 4), (8, 8), (4, 9)],
            [(7, 3), (5, 7), (9, 6), (8, 10)],
        ]
        for x, y in spots[variant]:
            box(x, y, x + 1, y + 1, chocolate)
    elif level == 2:
        disc(7, 7, 6, "#d58650")
        disc(7, 6, 6, light)
        disc(7, 6, 4, middle)
        disc(7, 7, 3, "#ad573a")
        disc(7, 7, 2, (0, 0, 0, 0))
        box(3, 2, 5, 3, white)
        box(2, 4, 3, 5, white)
        for x, y, c in [
            (8, 2, cream),
            (11, 5, "#fff385"),
            (9, 10, "#aaf4f4"),
            (3, 8, "#faec65"),
            (5, 11, white),
        ]:
            box(x, y, x + variant % 2, y + 1 - variant % 2, c)
    elif level == 3:
        box(1, 11, 12, 12, "#fffbef")
        box(3, 13, 10, 13, "#aab8df")
        box(2, 8, 11, 11, middle)
        box(3, 4, 10, 10, light)
        box(4, 5, 5, 9, cream)
        box(3, 3, 10, 5, "#aa5038")
        box(4, 2, 9, 3, "#f18b42")
        box(8, 4, 9, 6, "#aa5038")
        box(4, 3, 6, 3, "#ffe198")
        box(6, 0, 8, 2, "#ff5679")
        box(6, 0, 6, 0, white)
    else:
        box(3, 6, 10, 8, "#e2faff")
        box(4, 9, 9, 10, "#9fbff2")
        box(6, 11, 7, 12, white)
        box(4, 13, 9, 13, cream)
        box(4, 7, 9, 8, middle)
        box(6, 9, 8, 9, light)
        box(2, 6, 11, 6, white)
        box(9, 0, 10, 4, "#f5cc65")
        box(10, 1, 11, 2, "#ffe697")
        disc(4, 4, 2, light)
        disc(9, 4, 2, light)
        disc(6, 3, 2, cream)
        box(5, 0, 7, 1, "#ff4873")
        box(6, 0, 6, 0, "#ffdcc7")
        box(2, 3, 3, 4, white)
        box(1, 1, 1, 1, "#ffed87")
        box(12, 7, 12, 7, "#ffed87")
    if collected:
        alpha = image.getchannel("A")
        image = Image.blend(image, Image.new("RGBA", image.size, "#556599"), 0.39)
        image.putalpha(alpha)
    return image


@lru_cache(256)
def _scaled_dessert(design, collected, size):
    icon = dessert(*design, collected)
    if size != 14:
        icon = icon.resize((size, size), Image.Resampling.NEAREST)
    return icon


def draw_dessert(canvas, day, x, y, collected=False, size=14):
    icon = _scaled_dessert(dessert_for_day(day), collected, size)
    canvas.paste(icon, (x - size // 2, y - size // 2), icon)
