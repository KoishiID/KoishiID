from dataclasses import dataclass
from datetime import timedelta
from functools import lru_cache
from math import sin, pi
from pathlib import Path
import json
import sys

from PIL import Image, ImageColor, ImageDraw, ImageFont
from contributions import Day, fetch_calendar

ASSETS = Path(__file__).resolve().parent
W, H = 480, 144
p = {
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


@dataclass(frozen=True)
class Pickup:
    column: int
    visits: list[tuple[int, Day]]

    @property
    def count(self):
        return sum(day.count for _, day in self.visits)


def read_settings(path):
    settings = json.loads(path.read_text(encoding="utf-8"))
    rows = settings["rows_per_pickup"]
    if type(rows) is not int or rows not in (1, 2, 3):
        raise ValueError("rows_per_pickup must be 1, 2 or 3")
    return rows


def make_pickups(days, rows_per_pickup):
    pickups = []
    for index, day in enumerate(days):
        if not day.count:
            continue
        column, row = divmod(index, 7)
        # Empty days count toward the range, not the score.
        if (
            not pickups
            or pickups[-1].column != column
            or row - pickups[-1].visits[0][0] >= rows_per_pickup
        ):
            pickups.append(Pickup(column, []))
        pickups[-1].visits.append((row, day))
    return pickups


@dataclass(frozen=True)
class Frame:
    x: int
    stop: int
    tick: int
    score: int


def route(stops):
    frames = []
    cursor = -15
    score = 0
    pause = min(32, max(3, 260 // max(1, len(stops))))
    for index, stop in enumerate(stops):
        target = 32 + 8 * stop.column
        while cursor < target:
            frames.append(Frame(cursor, index, -1, score))
            cursor += 4
        cursor = target
        for step in range(pause):
            tick = (0, 14, 25)[step] if pause == 3 else round(step * 31 / (pause - 1))
            frames.append(
                Frame(cursor, index, tick, score + (stop.count if tick >= 20 else 0))
            )
        score += stop.count
    while cursor < 532:
        frames.append(Frame(cursor, len(stops), -1, score))
        cursor += 4
    return frames


@lru_cache(None)
def font(size):
    if sys.platform == "win32":
        return ImageFont.truetype("consolab.ttf", size)
    return ImageFont.truetype("DejaVuSansMono-Bold.ttf", size)


def label(pic, x, y, text, size, color, anchor="lm"):
    ImageDraw.Draw(pic).text(
        (x * 2, y * 2), text, font=font(size), fill=p[color], anchor=anchor
    )


def render(days, output, rows_per_pickup):
    start, end = days[0].date, days[-1].date
    stops = make_pickups(days, rows_per_pickup)
    total = sum(day.count for day in days)
    sparse = sum(len(stop.visits) for stop in stops) <= 8
    occupied = {(stop.column, row) for stop in stops for row, _ in stop.visits}
    frames = route(stops)
    tools = Image.open(ASSETS / "tools-strip.png").convert("RGB")
    base = Image.new("RGB", (W, H), p["a"])
    d = ImageDraw.Draw(base)

    def rect(x, y, u, v, c):
        d.rectangle((x, y, u, v), fill=p[c])

    def spr(x, y, s):
        for j, row in enumerate(s.split("/")):
            for i, c in enumerate(row):
                if c in p:
                    d.point((x + i, y + j), fill=p[c])

    def pill(x, y, w, h, c):
        rect(x + 1, y, x + w - 2, y + h - 1, c)
        rect(x, y + 1, x + w - 1, y + h - 2, c)

    def star(x, y, c):
        spr(x - 2, y - 2, "..q../..q../qqwqq/..q../..q..".replace("q", c))

    def heart(x, y):
        spr(x, y, ".pp.pp./pPppppp/ppppppp/.ppppp./..ppp../...p...")

    def cookie(x, y, c="y"):
        spr(
            x - 5,
            y - 5,
            "...dddd..../..dwwyydd../.dwyuyyyyd./dwy-yyyyyod/dyyyu-yuyod/dyyyyyyyyod/dyuyyy-yuod/.dyyyuyyod./.dooyyyood./..ddooodd../....ddd....".replace(
                "-", "y"
            ).replace("y", c),
        )

    def glint(x, y):
        spr(x, y, ".w./www/.w.")

    # One column per Sunday, one row per weekday. Dim tiles are empty days.
    rect(0, 0, 479, 1, "s")
    rect(0, 142, 479, 143, "s")
    rect(0, 0, 1, 143, "s")
    rect(478, 0, 479, 143, "s")
    for i in range(30):
        x = i * 16
        c = "p" if i % 2 == 0 else "w"
        shade = "r" if i % 2 == 0 else "P"
        rect(x, 0, x + 15, 4, c)
        rect(x + 1, 4, x + 14, 6, shade)
        rect(x + 2, 4, x + 13, 5, c)
        rect(x + 4, 6, x + 11, 7, shade)
    for i in range(1, 478, 8):
        rect(i, 132, i + 3, 133, "L")
        rect(i + 2, 137, i + 4, 137, "s")
    rect(1, 127, 478, 129, "l")
    rect(1, 130, 478, 131, "L")
    rect(1, 126, 478, 126, "w")
    for x in range(0, 480, 16):
        rect(x, 127, x + 5, 128, "p")
        rect(x + 6, 127, x + 9, 128, "P")
    for n in range(len(days)):
        w, r = divmod(n, 7)
        pill(29 + 8 * w, 41 + 8 * r, 6, 6, "s")
    for x in (14, 463):
        for y in (48, 70, 92):
            star(x, y, "L" if y == 70 else "b")
    for x in (17, 206, 254, 392, 459):
        spr(
            x,
            116,
            "...L.../.B.L.B./..BLB../...g.../..mgm../.mgggg./...g.../..ooo../..uyu../..uuu..",
        )
    for x in (42, 105, 184, 280, 351, 428):
        spr(x, 122, "..m.g.../.gmg..g./..gg.g../...gg...")
    for x in (155, 312, 369):
        spr(x, 108, "..l../.lll./..l..")
    # Ticket and count.
    pill(383, 12, 83, 14, "s")
    cookie(393, 19)
    spr(19, 14, "...yy.../..ywwy../.yyyyyy./.oyyyyo./oooyyooo/wwwwwwww/.pppppp.")
    fixed = base.resize((960, 288), Image.Resampling.NEAREST)
    label(fixed, 32, 19, "PUDDING EXPRESS", 21, "P")
    label(
        fixed,
        375,
        19,
        start.strftime("%Y.%m") + " - " + end.strftime("%Y.%m"),
        16,
        "t",
        "rm",
    )
    label(
        fixed,
        158,
        19,
        f"{rows_per_pickup} ROW" + ("S" if rows_per_pickup > 1 else ""),
        15,
        "m",
    )
    last = None
    for i in range(53):
        day = start + timedelta(days=i * 7 + 3)
        if last != day.month:
            label(fixed, 29 + 8 * i, 34, day.strftime("%b").upper(), 13, "l")
            last = day.month
    for row, name in [(1, "M"), (3, "W"), (5, "F")]:
        label(fixed, 20, 44 + 8 * row, name, 12, "t", "mm")

    # Pudding-cat: custard body, caramel cap, whiskers, scarf and alternating feet.
    def cat(x, y, step, paused):
        if not paused:
            y -= int(step % 6 >= 3)
        if step % 12 < 6:
            spr(
                x - 7,
                y + 13,
                "..dd.../.dyyD../.dyyd../..dyd../..dyyd./...dyyy/...ddyy".replace(
                    "D", "d"
                ),
            )
        else:
            spr(
                x - 7, y + 14, "......./......./......./.ddd.../dyyydd./dyyyyyy/.dddooy"
            )
        for j, w in enumerate(
            [
                10,
                14,
                16,
                18,
                18,
                18,
                18,
                18,
                20,
                20,
                20,
                20,
                20,
                20,
                18,
                18,
                16,
                14,
                14,
                16,
                16,
            ]
        ):
            body_color = "w"
            if j < 4:
                body_color = "o"
            elif j < 9:
                body_color = "y"
            left = x + (20 - w) // 2
            rect(left, y + j + 2, left + w - 1, y + j + 2, "d")
            rect(left + 1, y + j + 2, left + w - 2, y + j + 2, body_color)
        spr(
            x + 1,
            y,
            "..dd...........dd./.dyyd.........dyyD/.dyyyd.......dyyyd/dypHyyd.....dyyHpy/dyppyyo.....oyyppy".replace(
                "D", "d"
            ).replace("H", "P"),
        )
        spr(x + 6, y + 3, "..uuuuuu./.uuooooou/..ouuoou./...oo....")
        if paused and 12 <= step < 17:
            spr(x + 6, y + 10, ".k.....k./k.k...k.k")
        else:
            rect(x + 7, y + 10, x + 8, y + 12, "k")
            rect(x + 14, y + 10, x + 15, y + 12, "k")
        rect(x + 4, y + 13, x + 6, y + 13, "p")
        rect(x + 16, y + 13, x + 18, y + 13, "p")
        spr(x + 9, y + 13, "..d../.d.d.")
        rect(x + 2, y + 17, x + 18, y + 18, "r")
        rect(x + 4, y + 17, x + 17, y + 17, "p")
        spr(x - 5, y + 16, "pp...ppp/.ppppppp/..rrrpp./.rrr....")
        rect(x + 15, y + 19, x + 23, y + 20, "w")
        for shift in (0, 10):
            u = (
                x
                + 3
                + shift
                + (0 if paused else (1 if (step // 3 + shift // 10) % 2 else -1))
            )
            rect(u, y + 23, u + 4, y + 24, "o")
            rect(u, y + 23, u + 3, y + 23, "w")

    def cart(x, y, t, score):
        rect(x - 15, y + 114, x - 10, y + 115, "P")
        for u in (x - 7, x + 5):
            pill(u - 1, y + 121, 6, 5, "k")
            pill(u, y + 122, 4, 4, "l")
            rect(u + 1, y + 123, u + 2, y + 124, "k")
            rect(u + 1 + t % 2, y + 122, u + 1 + t % 2, y + 122, "w")
        for i, (dx, dy) in enumerate(
            [(-10, 111), (0, 111), (10, 111), (-6, 102), (5, 102)]
        ):
            if i < score:
                cookie(x + dx, y + dy, "ypymy"[i])
        pill(x - 11, y + 114, 23, 8, "r")
        rect(x - 10, y + 115, x + 10, y + 120, "p")
        rect(x - 12, y + 113, x + 12, y + 114, "w")
        rect(x - 10, y + 115, x + 10, y + 115, "P")
        spr(x - 2, y + 116, "pp.pp/ww.ww/wwwww/.www./..w..")

    def draw_frame(index):
        nonlocal d
        frame = frames[index]
        x, tick = frame.x, frame.tick
        pic = fixed.copy()
        layer = Image.new("RGBA", (W, H))
        d = ImageDraw.Draw(layer)
        for i, stop in enumerate(stops):
            tx = 32 + 8 * stop.column
            collected = i < frame.stop or (i == frame.stop and tick >= 8)
            for row, day in stop.visits:
                ty = 44 + 8 * row
                if collected:
                    pill(tx - 3, ty - 3, 6, 6, "lBgm"[day.level - 1])
                elif sparse and not any(
                    (stop.column + dx, row + dy) in occupied
                    for dx in (-1, 0, 1)
                    for dy in (-1, 0, 1)
                    if dx or dy
                ):
                    cookie(tx, ty, "yyop"[day.level - 1])
                else:
                    pill(tx - 3, ty - 3, 6, 6, "Byop"[day.level - 1])
        cat(x - 35, 101, tick if tick >= 0 else index, tick >= 0)
        cart(x, 0, index, frame.score)
        if tick >= 0:
            pickup = stops[frame.stop]
            start_row = pickup.visits[0][0]
            end_row = min(
                start_row + rows_per_pickup - 1, 6, len(days) - 1 - 7 * pickup.column
            )
            top, bottom = 44 + 8 * start_row - 5, 44 + 8 * end_row + 5
            for side in (-1, 1):
                edge = x + side * 6
                rect(edge, top, edge, bottom, "w")
                for corner in (top, bottom):
                    rect(edge - 1, corner, edge + 1, corner, "w")
            for row, day in pickup.visits:
                y = 44 + 8 * row
                visible = min(day.count, 5)
                for j in range(visible):
                    progress = (tick - 6 - j) / 10
                    if 0 <= progress < 1:
                        dx = round((j - (visible - 1) / 2) * 11 * sin(pi * progress))
                        cy = round(y + (111 - y) * progress - 10 * sin(pi * progress))
                        cookie(x + dx, cy, "ypymy"[j])
            if tick >= 20:
                heart(x - 29, 90 - (tick - 20) // 4)
                star(x + 15, 105, "y")
            pill(196, 12, 87, 14, "P")
        elif x > 15 and index % 10 < 5:
            glint(x - 42, 119)
        pic.paste(
            layer.resize(pic.size, Image.Resampling.NEAREST),
            (0, 0),
            layer.getchannel("A").resize(pic.size, Image.Resampling.NEAREST),
        )
        counter = f"{frame.score}/{total}"
        label(pic, 461, 19, counter, min(19, 192 // len(counter)), "w", "rm")
        if tick >= 0:
            caption = pickup.visits[0][1].date.strftime("%b %d").upper()
            if len(pickup.visits) > 1:
                caption = f"{len(pickup.visits)} DAYS"
            label(pic, 239, 19, f"{caption} +{pickup.count}", 17, "k", "mm")
        full = Image.new("RGB", (960, 372))
        full.paste(pic)
        full.paste(tools, (0, 288))
        return full

    first_frame = len(frames) // 2
    if stops:
        first_frame = next(
            i
            for i, frame in enumerate(frames)
            if frame.stop == len(stops) - 1 and frame.tick >= 20
        )
    poster = draw_frame(first_frame)
    colors = poster.quantize(216, method=Image.Quantize.MEDIANCUT)
    palette = colors.getpalette()[:648]
    for color in p.values():
        palette.extend(ImageColor.getrgb(color))
    colors.putpalette(palette + [0] * (768 - len(palette)))
    sequence = []
    for offset in range(len(frames)):
        pic = draw_frame((first_frame + offset) % len(frames))
        sequence.append(pic.quantize(palette=colors, dither=Image.Dither.NONE))
    output.mkdir(parents=True, exist_ok=True)
    poster.save(output / "pudding.png")
    sequence[0].save(
        output / "pudding.gif",
        save_all=True,
        append_images=sequence[1:],
        duration=70,
        loop=0,
        disposal=1,
        optimize=True,
    )
    print(
        f"{len(stops)} stops, {frames[-1].score} cookies, {len(frames)} animation steps"
    )


if __name__ == "__main__":
    rows_per_pickup = read_settings(ASSETS / "settings.json")
    render(fetch_calendar(), Path(sys.argv[1]), rows_per_pickup)
