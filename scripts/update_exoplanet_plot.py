#!/usr/bin/env python3
"""Redraw the website's exoplanet census from NASA Exoplanet Archive TAP data."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import os
import time
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle


TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
OVERVIEW = "https://exoplanetarchive.ipac.caltech.edu/overview/"
FIELDS = ("pl_name", "pl_rade", "pl_orbper", "pl_eqt")
QUERY = f"select {', '.join(FIELDS)} from pscomppars order by pl_name"
MAX_USP_RADIUS = 2.0  # Earth radii
MAX_USP_PERIOD = 1.0  # days
TEMPERATURE_SCALE = Normalize(vmin=0, vmax=3200)
TEMPERATURE_COLORS = LinearSegmentedColormap.from_list(
    "equilibrium_temperature", ["#627ed1", "#f5e5aa", "#d84944"]
)


@dataclass(frozen=True)
class Planet:
    name: str
    radius: float
    period: float
    temperature: float | None


def download_catalog() -> bytes:
    url = f"{TAP}?{urlencode({'query': QUERY, 'format': 'csv'})}"
    request = Request(url, headers={"User-Agent": "ruizhizhan.github.io exoplanet census"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=40) as response:
                return response.read()
        except (URLError, TimeoutError) as error:
            if attempt == 2:
                raise
            print(f"NASA TAP request failed, retrying: {error}", flush=True)
            time.sleep(2 ** (attempt + 1))


def positive_number(value: str) -> float | None:
    number = float(value or "nan")
    return number if math.isfinite(number) and number > 0 else None


def parse_catalog(payload: bytes) -> tuple[int, list[Planet]]:
    reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig")))
    if tuple(reader.fieldnames or ()) != FIELDS:
        raise ValueError(f"Unexpected NASA TAP columns: {reader.fieldnames!r}")

    names = set()
    planets = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"Malformed NASA TAP row: {row!r}")
        name = row["pl_name"].strip()
        if not name or name in names:
            raise ValueError(f"Missing or duplicate planet name: {name!r}")
        names.add(name)
        radius = positive_number(row["pl_rade"])
        period = positive_number(row["pl_orbper"])
        if radius is not None and period is not None:
            planets.append(Planet(name, radius, period, positive_number(row["pl_eqt"])))

    if not planets:
        raise ValueError("NASA TAP returned no planets with a positive radius and period")
    return len(names), sorted(planets, key=lambda planet: planet.name)


def nasa_url(name: str) -> str:
    # NASA's system overview links to each planet's parameter section by its name.
    slug = quote(name.replace(" ", "-").replace(".", "-"), safe="")
    return f"{OVERVIEW}{quote(name, safe='')}#planet_{slug}_collapsible"


def usp_limits(lower_left: tuple[float, float]) -> tuple[tuple[float, float], tuple[float, float]]:
    radius, period = lower_left
    return (radius * 0.9, MAX_USP_RADIUS * 1.04), (period * 0.9, MAX_USP_PERIOD * 1.04)


def draw_plot(
    path: Path,
    planets: list[Planet],
    radius_range: tuple[float, float],
    period_range: tuple[float, float],
    *,
    zoom_region: tuple[float, float] | None = None,
    box_color: str = "#a82929",
) -> dict:
    overview = zoom_region is not None
    marker_size = 12 if overview else 36
    figure, axes = plt.subplots(figsize=(8, 5.75), dpi=150)
    figure.subplots_adjust(left=0.135, bottom=0.145, right=0.80, top=0.89)
    axes.set(xscale="log", yscale="log", xlim=radius_range, ylim=period_range)
    axes.set_xlabel(r"Planet radius ($R_\oplus$)", fontsize=16)
    axes.set_ylabel("Orbital period (days)", fontsize=16)
    # Keep the axis names fixed when tick labels change with the plotted ranges.
    axes.xaxis.set_label_coords(0.5, -0.0822)
    axes.yaxis.set_label_coords(-0.1132, 0.5)
    title = "Confirmed exoplanets" if overview else "Small ultra-short-period planets"
    axes.set_title(title, loc="left", pad=12, fontsize=20, fontweight="semibold")
    axes.tick_params(labelsize=14)

    gray = [planet for planet in planets if planet.temperature is None]
    colored = [planet for planet in planets if planet.temperature is not None]
    axes.scatter(
        [planet.radius for planet in gray], [planet.period for planet in gray],
        s=marker_size, color="#9ca3af", alpha=0.44 if overview else 0.8,
        edgecolors="none",
    )
    axes.scatter(
        [planet.radius for planet in colored], [planet.period for planet in colored],
        c=[planet.temperature for planet in colored], s=marker_size,
        cmap=TEMPERATURE_COLORS, norm=TEMPERATURE_SCALE,
        alpha=0.56 if overview else 0.94, edgecolors="none",
    )
    color_key = figure.add_axes((0.835, 0.145, 0.023, 0.745))
    colorbar = figure.colorbar(
        matplotlib.cm.ScalarMappable(norm=TEMPERATURE_SCALE, cmap=TEMPERATURE_COLORS),
        cax=color_key, extend="max", ticks=[0, 800, 1600, 2400, 3200],
    )
    colorbar.ax.tick_params(labelsize=12)
    colorbar.set_label("Equilibrium temperature (K)", fontsize=12)

    if zoom_region is not None:
        minimum_radius, minimum_period = zoom_region
        axes.add_patch(Rectangle(
            (minimum_radius, minimum_period),
            MAX_USP_RADIUS - minimum_radius, MAX_USP_PERIOD - minimum_period,
            facecolor="none", edgecolor=box_color, linewidth=2, zorder=4,
        ))
    else:
        axes.set_xticks([0.4, 0.6, 1, 1.5, 2], ["0.4", "0.6", "1", "1.5", "2"])
        axes.set_yticks([0.2, 0.3, 0.5, 0.7, 1], ["0.2", "0.3", "0.5", "0.7", "1"])
        axes.minorticks_off()
        axes.set(xlim=radius_range, ylim=period_range)

    figure.canvas.draw()
    width, height = figure.canvas.get_width_height()
    if zoom_region is not None:
        (radius_min, radius_max), (period_min, period_max) = usp_limits(zoom_region)
        (left, bottom), (right, top) = axes.transData.transform([
            (radius_min, period_min), (radius_max, period_max),
        ])
        panel = axes.bbox
        scale_x = panel.width / (right - left)
        scale_y = panel.height / (top - bottom)
        metadata = {"panel_zoom": {
            # The 1 px inset keeps the axis frame outside the animated layer.
            "left": round(100 * (panel.x0 + 1) / width, 6),
            "right": round(100 * (panel.x1 - 1) / width, 6),
            "top": round(100 * (height - panel.y1 + 1) / height, 6),
            "bottom": round(100 * (height - panel.y0 - 1) / height, 6),
            # Map the zoomed limits in overview pixels to the fixed panel box.
            "x": round((panel.x0 - scale_x * left) / width, 6),
            "y": round((height - panel.y1 - scale_y * (height - top)) / height, 6),
            "scale_x": round(scale_x, 6),
            "scale_y": round(scale_y, 6),
        }}
    else:
        points = []
        for planet in planets:
            x, y = axes.transData.transform((planet.radius, planet.period))
            points.append({
                "name": planet.name,
                "url": nasa_url(planet.name),
                "x": round(100 * x / width, 4),
                "y": round(100 * (1 - y / height), 4),
            })
        metadata = {"points": points}
    figure.savefig(path, dpi="figure", transparent=True)
    plt.close(figure)
    return metadata


def main() -> None:
    matplotlib.rcdefaults()
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=root / "assets/exoplanet-census")
    parser.add_argument("--save-input", type=Path, help="Save the downloaded TAP response")
    parser.add_argument("--input-csv", type=Path, help="Replay a saved TAP response")
    parser.add_argument("--query-date", type=date.fromisoformat, help="UTC date of a saved TAP response")
    args = parser.parse_args()
    if bool(args.input_csv) != bool(args.query_date):
        parser.error("--input-csv and --query-date must be used together")
    if args.input_csv and args.save_input:
        parser.error("--save-input applies to live downloads")

    payload = args.input_csv.read_bytes() if args.input_csv else download_catalog()
    query_date = args.query_date or datetime.now(timezone.utc).date()
    total, planets = parse_catalog(payload)
    small_usps = [
        planet for planet in planets
        if planet.radius < MAX_USP_RADIUS and planet.period < MAX_USP_PERIOD
    ]
    if not small_usps:
        raise ValueError("NASA TAP returned no small ultra-short-period planets")

    # Keep the original box and expand its lower edges if new planets fall below them.
    zoom_radius = min(0.4, min(planet.radius for planet in small_usps))
    zoom_period = min(0.15, min(planet.period for planet in small_usps))
    radius_range = (min(0.3, zoom_radius * 0.9), 10)
    period_range = (min(0.1, zoom_period * 0.9), 100)
    zoom_region = (zoom_radius, zoom_period)
    visible = [
        planet for planet in planets
        if radius_range[0] <= planet.radius <= radius_range[1]
        and period_range[0] <= planet.period <= period_range[1]
    ]

    args.output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output_dir) as temp:
        scratch = Path(temp)
        for suffix, ink, box_color in (("", "#172032", "#a82929"), ("-dark", "#e6edf6", "#f07878")):
            # Theme variants share projection, marker colors and temperature scale.
            with plt.rc_context({
                "text.color": ink,
                "axes.labelcolor": ink,
                "axes.edgecolor": ink,
                "xtick.color": ink,
                "ytick.color": ink,
            }):
                overview_metadata = draw_plot(
                    scratch / f"overview{suffix}.png", visible, radius_range, period_range,
                    zoom_region=zoom_region, box_color=box_color,
                )
                usp_metadata = draw_plot(
                    scratch / f"usp{suffix}.png", small_usps, *usp_limits(zoom_region),
                )
        metadata = {
            "query_date": query_date.isoformat(),
            "source": TAP,
            "query": QUERY,
            "input_sha256": hashlib.sha256(payload).hexdigest(),
            "revision": os.environ.get("GITHUB_SHA"),
            "confirmed": total,
            "visible": len(visible),
            **overview_metadata,
            **usp_metadata,
        }
        (scratch / "plot.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        for file in sorted(scratch.iterdir()):
            file.replace(args.output_dir / file.name)
    if args.save_input:
        args.save_input.parent.mkdir(parents=True, exist_ok=True)
        args.save_input.write_bytes(payload)
    print(f"NASA TAP {query_date}: {total} confirmed, {len(visible)} in view, {len(metadata['points'])} small USPs")


if __name__ == "__main__":
    main()
