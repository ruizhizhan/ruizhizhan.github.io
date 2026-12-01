"""Build transparent website previews from the original research figures.

Run from the repository root with python scripts/theme_research_figures.py.
The source PNGs in static/images remain the full-size figures.
"""

from pathlib import Path

import numpy as np
from PIL import Image


# Keep the white dwarf maps, wind contours, and color scales opaque. Their
# white and near-white pixels encode data. Coordinates refer to the source PNG.
WHITE_DWARF_PANELS = (
    (287, 333, 1704, 1044), (1883, 333, 3300, 1044),
    (3478, 333, 4896, 1044), (5074, 333, 6492, 1044),
    (287, 1461, 1704, 2453), (1883, 1461, 3300, 2453),
    (3478, 1461, 4896, 2453), (5074, 1461, 6492, 2453),
    (6580, 348, 6665, 1045), (6580, 1484, 6665, 2437),
)


def prepare(source, destination, opaque_regions=()):
    with Image.open(source) as image:
        original_width, original_height = image.size
        image.thumbnail((2000, 2000), Image.Resampling.LANCZOS)
        rgb = np.asarray(image.convert("RGB"), dtype=np.float32)

    height, width = rgb.shape[:2]
    protected = np.zeros((height, width), dtype=bool)
    for left, top, right, bottom in opaque_regions:
        x0, x1 = (round(x * width / original_width) for x in (left, right))
        y0, y1 = (round(y * height / original_height) for y in (top, bottom))
        protected[y0:y1, x0:x1] = True

    # Unmatte the white canvas so labels and antialiased lines blend cleanly.
    minimum = rgb.min(axis=-1, keepdims=True)
    opacity = 255 - minimum
    divisor = np.maximum(opacity, 1)
    light_ink = 255 * (rgb - minimum) / divisor
    # Strengthen fine strokes against dark paper while keeping hue differences.
    dark_ink = 252 - 82 * (rgb.max(axis=-1, keepdims=True) - rgb) / divisor
    dark_opacity = opacity * (2 - opacity / 255)

    for suffix, ink, alpha in (("", light_ink, opacity), ("-dark", dark_ink, dark_opacity)):
        ink[protected] = rgb[protected]
        alpha[protected] = 255
        pixels = np.rint(np.concatenate((ink, alpha), axis=-1)).astype(np.uint8)
        Image.fromarray(pixels).save(destination / f"{source.stem}{suffix}.webp", lossless=True)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    output = root / "assets/research-figures"
    output.mkdir(parents=True, exist_ok=True)
    prepare(root / "static/images/4rotatorTS.png", output, WHITE_DWARF_PANELS)
    prepare(root / "static/images/GCMfit.png", output)
