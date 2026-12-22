import json
import sys
from math import pi, sin
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from art import PALETTE, THEMES, Canvas, background, label, outlined_icon
from contributions import Day, fetch_calendar
from gif import encode_gif
from route import FLIGHT, FRAME_MS, plan_route, position, timeline
from sweets import draw_dessert


def highlight_pickup(canvas, x):
    canvas.rect(x - 12, 40, x + 11, 95, "f")
    canvas.rect(x - 4, 40, x + 3, 95, "s")
    for y in range(40, 96, 8):
        for dx in (-8, 0, 8):
            canvas.pill(x + dx - 3, y + 1, 6, 6, "b" if not dx else "s")
    for side in [-1, 1]:
        edge = x + 12 * side
        canvas.rect(edge, 39, edge, 96, "m")
        canvas.rect(edge - 1, 39, edge + 1, 40, "w")
        canvas.rect(edge - 1, 95, edge + 1, 96, "w")
    canvas.sprite(x - 3, 34, "yyyyyyy/.yyyyy./..yyy../...y...")
    for y in range(99, 134, 6):
        canvas.rect(x, y, x, y + 1, "g")
    canvas.pill(130, 12, 133, 14, "k")
    canvas.pill(150, 12, 95, 14, "P")


def draw_calendar(layer, pickups, station, tick):
    landed = []
    flying = []
    score = 0
    for i, stop in enumerate(pickups):
        for drop in stop.drops:
            tx, ty = 32 + 8 * drop.column, 44 + 8 * drop.row
            arrived = i < station or (i == station and tick >= drop.arrival)
            taken = i < station or (i == station and tick >= drop.launch)
            # Only count a dessert after it lands.
            if arrived:
                landed.append(drop.day)
                score += drop.day.count
            if i == station and tick >= drop.launch and not arrived:
                flying.append((drop, tick - drop.launch))
            draw_dessert(layer, drop.day, tx, ty, taken, size=7)
    return landed, flying, score


def draw_frame(index, frame, fixed, pickups, total, palette=PALETTE):
    station, tick, x = frame
    pic = fixed.copy()
    canvas = Canvas(palette=palette)
    layer = canvas.image
    if tick >= 0:
        pickup = pickups[station]
        highlight_pickup(canvas, x)
    landed, flying, score = draw_calendar(layer, pickups, station, tick)
    impact = None
    if tick >= 0:
        impact = next(
            (
                tick - drop.arrival
                for drop in pickup.drops
                if 0 <= tick - drop.arrival <= 9
            ),
            None,
        )
    bounce = [2, 2, 1, -1, 0][impact] if impact is not None and impact < 5 else 0
    canvas.cat(x - 36, 137, tick if tick >= 0 else index, tick >= 0)
    canvas.cart(x, 0 if tick >= 0 else index, landed, bounce)
    if impact is not None:
        canvas.heart(x - 30, 129 - impact // 2)
        for side in (-1, 1):
            canvas.star(x + side * (14 + impact), 142 - impact, "y")
            canvas.glint(x + side * 17, 145 - impact)
    for drop, age in flying:
        for dt, c in [(5, "L"), (3, "p"), (1, "w")]:
            if age >= dt:
                px, py = position(drop, pickup, age - dt)
                canvas.pill(px - 1, py - 1, 3, 3, c)
    pic.paste(
        layer.resize(pic.size, Image.Resampling.NEAREST),
        (0, 0),
        layer.getchannel("A").resize(pic.size, Image.Resampling.NEAREST),
    )
    if tick >= 0:
        caption = f"STOP {station + 1:02}/{len(pickups):02}  +{sum(drop.day.count for drop in pickup.drops)}"
        label(pic, 197, 19, caption, 16, "k", "mm")
        if impact is not None:
            count = sum(
                drop.day.count for drop in pickup.drops if tick - drop.arrival == impact
            )
            label(pic, x, 122 - impact, "+" + str(count), 23, "y", "mm")
    for drop, age in flying:
        px, py = position(drop, pickup, age)
        size = 16 + round(22 * sin(pi * age / FLIGHT))
        icon = outlined_icon(drop.day, size)
        pic.paste(icon, (px * 2 - icon.width // 2, py * 2 - icon.height // 2), icon)
    counter = f"{score}/{total}"
    label(pic, 461, 19, counter, min(19, 185 // len(counter)), "w", "rm")
    return pic, score


def render(days: list[Day], output: Path, *, mode="auto", theme="strawberry") -> None:
    """Produce a looping GIF and a still without modifying existing files on render failure."""
    if not days:
        raise ValueError(
            "A calendar needs dates, even if all contribution counts are zero"
        )
    pickups = plan_route(days)
    frames = timeline(pickups)
    compact = mode == "compact" or (mode == "auto" and len(frames) > 900)
    if compact:
        frames = timeline(pickups, compact=True)
    frame_delay_ms = 70 if compact else FRAME_MS
    palette = THEMES[theme]
    total = sum(day.count for day in days)
    fixed = background(days, palette)
    poster_index = len(frames) // 2
    if pickups:
        poster_index = next(
            i
            for i, (station, tick, _) in enumerate(frames)
            if station == len(pickups) - 1 and tick == pickups[-1].last_tick - 5
        )
    poster, score = draw_frame(
        poster_index, frames[poster_index], fixed, pickups, total, palette
    )
    if score != total:
        raise ValueError("Route did not collect every contribution")

    with Image.open(Path(__file__).with_name("tools-strip.png")) as strip:
        tools = strip.convert("RGB")

    def with_tools(pic):
        banner = Image.new("RGB", (pic.width, pic.height + tools.height))
        banner.paste(pic)
        banner.paste(tools, (0, pic.height))
        return banner

    poster = with_tools(poster)

    def animation():
        for offset in range(len(frames)):
            index = (poster_index + offset) % len(frames)
            yield with_tools(
                draw_frame(index, frames[index], fixed, pickups, total, palette)[0]
            )

    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as directory:
        staging = Path(directory)
        poster.save(staging / "pudding.png")
        encode_gif(
            staging / "pudding.gif",
            animation(),
            poster,
            palette.values(),
            frame_delay_ms,
        )
        for name in ("pudding.png", "pudding.gif"):
            (staging / name).replace(output / name)


if __name__ == "__main__":
    settings = json.loads(
        Path(__file__).with_name("settings.json").read_text(encoding="utf-8")
    )
    if (
        settings["mode"] not in ("auto", "compact", "full")
        or settings["theme"] not in THEMES
    ):
        raise ValueError("Invalid Pudding Express theme or mode")
    render(
        fetch_calendar(),
        Path(sys.argv[1]),
        mode=settings["mode"],
        theme=settings["theme"],
    )
