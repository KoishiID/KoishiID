"""Write changed rectangles with one fixed palette instead of buffering a full year of frames."""

from PIL import GifImagePlugin, Image, ImageChops, ImageColor


def encode_gif(path, frames, poster, colors, frame_ms):
    palette = poster.quantize(216, method=Image.Quantize.MEDIANCUT)
    entries = palette.getpalette()[:648]
    for color in colors:
        entries.extend(ImageColor.getrgb(color))
    # Reserve index 255 for transparent pixels in delta frames.
    palette.putpalette(entries + entries[:3] * (256 - len(entries) // 3))
    opaque_indices = [*range(255), 0]
    unchanged = [255] + [0] * 255
    previous = None
    with path.open("wb") as stream:
        for image in frames:
            current = image.quantize(palette=palette, dither=Image.Dither.NONE)
            if current.getextrema()[1] == 255:
                current = current.point(opaque_indices)
            params = {}
            if previous is None:
                header, _ = GifImagePlugin.getheader(
                    current, info={"loop": 0, "optimize": False}
                )
                stream.writelines(header)
                bounds = (0, 0, *current.size)
                patch = current
            else:
                # A one-pixel repeat preserves the timing of idle frames.
                diff = ImageChops.difference(previous, current)
                bounds = diff.getbbox() or (0, 0, 1, 1)
                patch = current.crop(bounds)
                mask = diff.crop(bounds).point(unchanged, mode="L")
                patch.paste(255, mask=mask)
                params["transparency"] = 255
            stream.writelines(
                GifImagePlugin.getdata(
                    patch, offset=bounds[:2], duration=frame_ms, disposal=1, **params
                )
            )
            previous = current
        stream.write(b";")
