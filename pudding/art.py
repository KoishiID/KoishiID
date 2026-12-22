from datetime import timedelta
from functools import lru_cache, partial

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from contributions import Day
from sweets import dessert, dessert_for_day, draw_dessert

W, H = 480, 180
PALETTE = {
    "a": "#171e38",
    "k": "#202540",
    "s": "#333e61",
    "b": "#424f76",
    "f": "#283451",
    "m": "#87dfd0",
    "g": "#50b8bf",
    "l": "#b1b1ec",
    "L": "#746da0",
    "d": "#684361",
    "r": "#c14e74",
    "p": "#ff99b3",
    "P": "#ffd3d3",
    "w": "#fff5df",
    "y": "#ffcf72",
    "o": "#e59454",
    "u": "#ad6745",
    "h": "#242d4a",
    "t": "#a9c4db",
    "B": "#96c8ef",
}


THEMES = {
    "strawberry": PALETTE,
    "mint": {
        **PALETTE,
        "a": "#102d35",
        "f": "#16414a",
        "s": "#27505a",
        "b": "#456f77",
        "p": "#77dac1",
        "P": "#aff2dc",
        "r": "#218e91",
        "l": "#a3dacf",
        "L": "#397e88",
        "m": "#ffe49c",
    },
    "twilight": {
        **PALETTE,
        "a": "#251a3c",
        "f": "#362757",
        "s": "#493469",
        "b": "#664889",
        "p": "#d499fe",
        "P": "#edd9ff",
        "r": "#9245b9",
        "l": "#c7adff",
        "L": "#835dbb",
        "m": "#ffb499",
    },
}


class Canvas:
    """Low-resolution sprite layer. Text is drawn separately at display size."""

    def __init__(self, background=None, palette=PALETTE):
        self.palette = palette
        self.image = Image.new("RGBA", (W, H), background)
        self.draw = ImageDraw.Draw(self.image)

    def rect(self, x, y, u, v, c):
        self.draw.rectangle((x, y, u, v), fill=self.palette[c])

    def sprite(self, x, y, s):
        for j, row in enumerate(s.split("/")):
            for i, c in enumerate(row):
                if c != ".":
                    self.draw.point((x + i, y + j), fill=self.palette[c])

    def pill(self, x, y, w, h, c):
        self.rect(x + 1, y, x + w - 2, y + h - 1, c)
        self.rect(x, y + 1, x + w - 1, y + h - 2, c)

    def star(self, x, y, c):
        self.sprite(x - 2, y - 2, "..q../..q../qqwqq/..q../..q..".replace("q", c))

    def heart(self, x, y):
        self.sprite(x, y, ".pp.pp./pPppppp/ppppppp/.ppppp./..ppp../...p...")

    def cookie(self, x, y):
        self.sprite(
            x - 5,
            y - 5,
            "...dddd..../..dwwyydd../.dwyuyyyyd./dwyyyyyyyod/dyyyuyyuyod/dyyyyyyyyod/dyuyyyyyuod/.dyyyuyyod./.dooyyyood./..ddooodd../....ddd....",
        )

    def glint(self, x, y):
        self.sprite(x, y, ".w./www/.w.")

    def cat(self, x, y, step, paused):
        if not paused:
            y -= int(step % 6 >= 3)
        if step % 12 < 6:
            self.sprite(
                x - 7,
                y + 13,
                "..dd.../.dyyd../.dyyd../..dyd../..dyyd./...dyyy/...ddyy",
            )
        else:
            self.sprite(
                x - 7, y + 14, "......./......./......./.ddd.../dyyydd./dyyyyyy/.dddooy"
            )
        widths = [10, 14, 16] + [18] * 5 + [20] * 6 + [18, 18, 16, 14, 14, 16, 16]
        for j, w in enumerate(widths):
            body_color = "w"
            if j < 4:
                body_color = "o"
            elif j < 9:
                body_color = "y"
            left = x + (20 - w) // 2
            self.rect(left, y + j + 2, left + w - 1, y + j + 2, "d")
            self.rect(left + 1, y + j + 2, left + w - 2, y + j + 2, body_color)
        self.sprite(
            x + 1,
            y,
            "..dd...........dd./.dyyd.........dyyd/.dyyyd.......dyyyd/dypPyyd.....dyyPpy/dyppyyo.....oyyppy",
        )
        self.sprite(x + 6, y + 3, "..uuuuuu./.uuooooou/..ouuoou./...oo....")
        if paused and 12 <= step < 17:
            self.sprite(x + 6, y + 10, ".k.....k./k.k...k.k")
        else:
            self.rect(x + 7, y + 10, x + 8, y + 12, "k")
            self.rect(x + 14, y + 10, x + 15, y + 12, "k")
        self.rect(x + 4, y + 13, x + 6, y + 13, "p")
        self.rect(x + 16, y + 13, x + 18, y + 13, "p")
        self.sprite(x + 9, y + 13, "..d../.d.d.")
        self.rect(x + 2, y + 17, x + 18, y + 18, "r")
        self.rect(x + 4, y + 17, x + 17, y + 17, "p")
        self.sprite(x - 5, y + 16, "pp...ppp/.ppppppp/..rrrpp./.rrr....")
        self.rect(x + 15, y + 19, x + 23, y + 20, "w")
        for shift in (0, 10):
            u = (
                x
                + 3
                + shift
                + (0 if paused else (1 if (step // 3 + shift // 10) % 2 else -1))
            )
            self.rect(u, y + 23, u + 4, y + 24, "o")
            self.rect(u, y + 23, u + 3, y + 23, "w")

    def cart(self, x, step, landed, bounce):
        y = 36 + bounce
        self.rect(x - 15, y + 114, x - 10, y + 115, "P")
        for u in (x - 7, x + 5):
            self.pill(u - 1, 157, 6, 5, "k")
            self.pill(u, 158, 4, 4, "l")
            self.rect(u + 1, 159, u + 2, 160, "k")
            self.rect(u + 1 + step % 2, 158, u + 1 + step % 2, 158, "w")
        for day, (dx, dy) in zip(
            reversed(landed),
            [(0, 108), (-8, 109), (8, 109), (-4, 101), (5, 101)],
            strict=False,
        ):
            draw_dessert(self.image, day, x + dx, y + dy, size=10)
        self.pill(x - 12, y + 114, 25, 8, "r")
        self.rect(x - 11, y + 115, x + 11, y + 120, "p")
        self.rect(x - 13, y + 113, x + 13, y + 114, "w")
        self.rect(x - 11, y + 115, x + 11, y + 115, "P")
        self.sprite(x - 2, y + 116, "pp.pp/ww.ww/wwwww/.www./..w..")


@lru_cache(128)
def outlined_icon(day, size):
    img = dessert(*dessert_for_day(day)).resize((size, size), Image.Resampling.NEAREST)
    alpha = Image.new("L", (size + 8, size + 8))
    alpha.paste(img.getchannel("A"), (4, 4))
    tile = Image.new("RGBA", alpha.size, "#171e38")
    tile.putalpha(alpha.filter(ImageFilter.MaxFilter(9)))
    tile.paste("#fff1c8", (0, 0, *alpha.size), alpha.filter(ImageFilter.MaxFilter(5)))
    tile.paste(img, (4, 4), img)
    return tile


@lru_cache(32)
def font(size):
    return ImageFont.load_default(size=size)


def label(pic, x, y, text, size, color, anchor="lm", *, palette=PALETTE):
    ImageDraw.Draw(pic).text(
        (x * 2, y * 2), text, font=font(size), fill=palette[color], anchor=anchor
    )


def background(days: list[Day], palette=PALETTE):
    write = partial(label, palette=palette)
    start, end = days[0].date, days[-1].date
    canvas = Canvas(palette["a"], palette)
    # One column per Sunday, one row per weekday. Dim tiles are empty days.
    canvas.rect(0, 0, 479, 1, "s")
    canvas.rect(0, 178, 479, 179, "s")
    canvas.rect(0, 0, 1, 179, "s")
    canvas.rect(478, 0, 479, 179, "s")
    for i in range(30):
        x = i * 16
        c = "p" if i % 2 == 0 else "w"
        shade = "r" if i % 2 == 0 else "P"
        canvas.rect(x, 0, x + 15, 4, c)
        canvas.rect(x + 1, 4, x + 14, 6, shade)
        canvas.rect(x + 2, 4, x + 13, 5, c)
        canvas.rect(x + 4, 6, x + 11, 7, shade)
    for i in range(1, 478, 8):
        canvas.rect(i, 168, i + 3, 169, "L")
        canvas.rect(i + 2, 173, i + 4, 173, "s")
    canvas.rect(1, 163, 478, 165, "l")
    canvas.rect(1, 166, 478, 167, "L")
    canvas.rect(1, 162, 478, 162, "w")
    for x in range(0, 480, 16):
        canvas.rect(x, 163, x + 5, 164, "p")
        canvas.rect(x + 6, 163, x + 9, 164, "P")
    for n in range(len(days)):
        w, r = divmod(n, 7)
        canvas.pill(29 + 8 * w, 41 + 8 * r, 6, 6, "s")
    for x in (14, 463):
        for y in (48, 70, 92):
            canvas.star(x, y, "L" if y == 70 else "b")
    for x in (17, 206, 254, 392, 459):
        canvas.sprite(
            x,
            152,
            "...L.../.B.L.B./..BLB../...g.../..mgm../.mgggg./...g.../..ooo../..uyu../..uuu..",
        )
    for x in (42, 105, 184, 280, 351, 428):
        canvas.sprite(x, 158, "..m.g.../.gmg..g./..gg.g../...gg...")
    for x in (155, 312, 369):
        canvas.sprite(x, 144, "..l../.lll./..l..")
    canvas.pill(383, 12, 83, 14, "s")
    canvas.cookie(393, 19)
    canvas.sprite(
        19, 14, "...yy.../..ywwy../.yyyyyy./.oyyyyo./oooyyooo/wwwwwwww/.pppppp."
    )
    fixed = canvas.image.resize((960, 360), Image.Resampling.NEAREST)
    write(fixed, 32, 19, "PUDDING EXPRESS", 21, "P")
    write(
        fixed,
        378,
        19,
        start.strftime("%Y.%m") + " - " + end.strftime("%Y.%m"),
        13,
        "t",
        "rm",
    )
    write(
        fixed,
        266,
        19,
        "3 COLS",
        15,
        "m",
    )
    last = None
    for i in range((len(days) + 6) // 7):
        day = min(end, start + timedelta(days=i * 7 + 3))
        if last != day.month:
            write(
                fixed,
                29 + 8 * i,
                34,
                "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()[
                    day.month - 1
                ],
                13,
                "l",
            )
            last = day.month
    for row, name in [(1, "M"), (3, "W"), (5, "F")]:
        write(fixed, 20, 44 + 8 * row, name, 12, "t", "mm")

    counts = [sum(day.level == level for day in days) for level in range(1, 5)]
    for i, (count, flavor) in enumerate(zip(counts, (0, 1, 0, 3), strict=True)):
        icon = dessert(i + 1, flavor, 0).resize((20, 20), Image.Resampling.NEAREST)
        fixed.paste(icon, (266 + i * 71, 28), icon)
        write(fixed, 146 + i * 35.5, 19, str(count), 15, "w")

    return fixed.convert("RGB")
