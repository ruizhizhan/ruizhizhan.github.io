"""Build the interactive atmosphere globes from the two versioned Zenodo archives.

Extract the four NetCDF and three PTprofiles files named in data/atmospheres.json
to an input directory (subdirectories are fine), then run:
    python scripts/render_atmospheres.py --inputs /path/to/extracted/models

Requires NumPy, netCDF4, Pillow and Matplotlib. The site
serves the published products and does not run this command during deployment.
"""

import argparse
import hashlib
import io
import json
import math
import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FixedLocator, NullLocator, ScalarFormatter
import netCDF4
import numpy as np
import PIL
from PIL import Image

from atmosphere_globe import (CAMERA_LAT, CAMERA_LON, FPS, HEIGHT, MODEL_SECONDS_PER_SCREEN_SECOND,
                              RADIUS_M, SEED, TAIL, TEMPERATURE_COLORS, TEXTURE_HEIGHT,
                              TEXTURE_WIDTH, WIDTH, WIND_COLORS, make_texture, render_poster,
                              wind_tracks, write_tracks)


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "data/atmospheres.json"


@dataclass
class Scene:
    lon: np.ndarray  # east of the substellar point, in degrees
    lat: np.ndarray
    temperature: np.ndarray
    u: np.ndarray
    v: np.ndarray
    pressure: np.ndarray  # mbar, increasing downward
    section: np.ndarray  # zonal-mean eastward wind, m/s, (pressure, latitude)
    cloud: object
    diagnostics: dict


def read_rock(path):
    with netCDF4.Dataset(path) as data:
        def field(name, dims, units=None):
            var = data[name]
            if var.dimensions != dims or (units and var.units != units):
                raise ValueError(f"Unexpected coordinates or units for {name} in {path.name}")
            values = var[0] if "time" in dims else var[...]
            return np.asarray(np.ma.filled(values.astype(float), np.nan))

        if len(data.dimensions["time"]) != 1:
            raise ValueError("Expected an archived time mean")
        surface = ("time", "lat", "lon")
        volume = ("time", "lev", "lat", "lon")
        lat = field("lat", ("lat",), "degrees_north")
        lon = field("lon", ("lon",), "degrees_east") - 180
        u = field("U", volume, "m/s")
        v = field("V", volume, "m/s")
        temp = field("TS", surface, "K")
        cloud = field("CLDTOT", surface, "fraction")
        sw = field("FSDS", surface, "W/m2")
        a, b = (field(n, ("lev",)) for n in ("hyam", "hybm"))
        p = (a[:, None, None] * field("P0", (), "Pa")
             + b[:, None, None] * field("PS", surface, "Pa")) / 100
    # Check the stellar longitude against the illuminated half of the archive.
    if not np.all(sw[:, np.abs(lon) > 90] < 1) or not np.any(sw[:, np.abs(lon) < 10] > 10):
        raise ValueError("Unexpected substellar longitude")
    if not np.all(np.diff(p, axis=0) > 0) or not np.all((cloud >= 0) & (cloud <= 1)):
        raise ValueError("Invalid hybrid pressure grid or cloud fraction")
    # Interpolate each column to the same log-pressure grid before averaging.
    # A level below the lowest mass point provides no wind sample in that column.
    levels = np.geomspace(50, 1000, 90)
    log_levels = np.log(levels)
    zonal = np.empty((len(levels), len(lat)))
    for j in range(len(lat)):
        cols = [np.interp(log_levels, np.log(p[:, j, i]), u[:, j, i], left=np.nan, right=np.nan)
                for i in range(len(lon))]
        cols = np.asarray(cols)
        count = np.isfinite(cols).sum(axis=0)
        # Plot a zonal mean only where a majority of longitudes are sampled.
        zonal[:, j] = np.divide(np.nansum(cols, axis=0), count,
                                out=np.full(len(count), np.nan), where=count > len(lon)/2)
    equator = np.abs(lat) == min(abs(lat))
    def equatorial_wind(pressure):
        index = np.abs(levels - pressure).argmin()
        return round(float(zonal[index, equator].mean()), 2)
    diag = {"native_substellar_longitude_deg_east": 180, "near_surface_model_level": len(a),
            "equatorial_zonal_wind_m_s": {"near_300_mbar": equatorial_wind(300),
                                          "near_850_mbar": equatorial_wind(850)}}
    return Scene(lon, lat, temp, u[-1], v[-1], levels, zonal, cloud, diag)


def read_giant(path):
    with path.open() as stream:
        dims = tuple(map(int, stream.readline().split(",")))
        values = np.loadtxt((line for line in stream if line.strip()), delimiter=",",
                            usecols=(1, 2, 3, 4, 6, 7))
    if dims != (64, 32, 53) or len(values) != math.prod(dims) or not np.isfinite(values).all():
        raise ValueError(f"Incomplete PT profile in {path.name}")
    lon, lat, p = (np.unique(values[:, i]) for i in range(3))
    if tuple(map(len, (lon, lat, p))) != dims:
        raise ValueError("Unexpected grid")
    i, j, k = (np.searchsorted(axis, values[:, col]) for col, axis in enumerate((lon, lat, p)))
    if len(np.unique((k*len(lat) + j)*len(lon) + i)) != len(values):
        raise ValueError("Duplicate spatial cell in PT profile")
    layer = np.flatnonzero(np.isclose(p, 0.11542)).item()
    use = k == layer
    temp, u_slice, v_slice = np.empty((3, len(lat), len(lon)))
    for array, col in zip((temp, u_slice, v_slice), (3, 4, 5)):
        array[j[use], i[use]] = values[use, col]
    wind = np.empty(dims[::-1])
    wind[k, j, i] = values[:, 4]
    zonal = wind.mean(axis=2)
    p_mbar = p * 1000
    selected = (p_mbar >= 0.8) & (p_mbar <= 1100)
    profile = zonal[layer]
    equator = np.abs(lat) == min(abs(lat))
    half_speed = profile[equator].mean() / 2
    equator_index = np.flatnonzero(equator)[0]
    left = np.flatnonzero(profile[:equator_index] < half_speed)[-1]
    right = np.flatnonzero(profile[equator_index:] < half_speed)[0] + equator_index
    south = np.interp(half_speed, profile[left:left+2], lat[left:left+2])
    north = np.interp(half_speed, profile[[right, right-1]], lat[[right, right-1]])
    diag = {"native_substellar_longitude_deg_east": 0, "map_pressure_mbar": float(p_mbar[layer]),
            "half_speed_jet_width_deg": round(float(north-south), 2),
            "equatorial_zonal_wind_m_s": round(float(half_speed*2), 2)}
    return Scene(lon, lat, temp, u_slice, v_slice, p_mbar[selected], zonal[selected], None, diag)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_family(family, cases, inputs):
    scenes = []
    for case in cases:
        matches = list(inputs.rglob(case["file"]))
        if len(matches) != 1:
            raise ValueError(f"Expected one copy of {case['file']} under {inputs}")
        path = matches[0]
        scene = (read_rock if family == "rocky" else read_giant)(path)
        if not (np.all(np.diff(scene.lon) > 0) and np.all(np.diff(scene.lat) > 0)):
            raise ValueError("Nonmonotonic horizontal coordinates")
        for field in (scene.temperature, scene.u, scene.v):
            if field.shape != (len(scene.lat), len(scene.lon)) or not np.isfinite(field).all():
                raise ValueError(f"Missing or misplaced map samples in {path.name}")
        j, i = np.unravel_index(scene.temperature.argmax(), scene.temperature.shape)
        scene.diagnostics.update(file=path.name, sha256=sha256(path),
                                 hottest_cell_lon_lat_deg=[float(scene.lon[i]), float(scene.lat[j])],
                                 map_range_K=[round(float(scene.temperature.min()), 2),
                                              round(float(scene.temperature.max()), 2)])
        scenes.append(scene)
    return scenes


def render_section(scene, family, limit, path):
    scale = 1000 if family == "giant" else 1
    cmap = LinearSegmentedColormap.from_list("east-west", WIND_COLORS)
    fig = plt.figure(figsize=(WIDTH/100, HEIGHT/100), dpi=100, facecolor="#101c29")
    ax = fig.add_axes([0.17, 0.19, 0.78, 0.66], facecolor="#101c29")
    levels = np.linspace(-limit, limit, 81)
    ax.contourf(scene.lat, scene.pressure, scene.section / scale, levels=levels, cmap=cmap)
    ax.contour(scene.lat, scene.pressure, scene.section, levels=[0], colors="#455866",
               linewidths=1.05, alpha=0.85)
    ax.set_yscale("log")
    bounds = (1000, 1 if family == "giant" else 50)
    ax.set_ylim(*bounds)
    ax.set_xlim(-86, 86)
    ticks = [1, 10, 100, 1000] if family == "giant" else [50, 100, 200, 500, 1000]
    ax.yaxis.set_major_locator(FixedLocator(ticks))
    ax.yaxis.set_major_formatter(ScalarFormatter())
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_xticks([-60, -30, 0, 30, 60], ["60°S", "30°S", "0°", "30°N", "60°N"])
    ax.axvline(0, color="#ebeff1", alpha=0.4, lw=1, ls=(0,(3,5)))
    if family == "giant":
        ax.axhline(scene.diagnostics["map_pressure_mbar"], color="#fff1c5", lw=1.4, ls=(0,(4,4)))
    ax.set_xlabel("Latitude", color="#dae3e9", fontsize=19, labelpad=7)
    ax.set_ylabel("Pressure (mbar)", color="#dae3e9", fontsize=19, labelpad=8)
    ax.tick_params(colors="#d9e1e8", labelsize=16, length=4)
    for spine in ax.spines.values():
        spine.set_edgecolor("#526272")
    data = io.BytesIO()
    fig.savefig(data, format="png", dpi=100)
    plt.close(fig)
    data.seek(0)
    with Image.open(data) as image:
        image.convert("RGB").save(path, quality=94, method=6)


def build(inputs, target):
    spec = json.loads(CONFIG.read_text())
    script = Path(__file__).resolve()
    revision = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    manifest = {
        "command": "python scripts/render_atmospheres.py --inputs <extracted-model-directory>",
        "git_revision": revision, "source_sha256": {p.name: sha256(p) for p in
            (script, script.with_name("atmosphere_globe.py"), CONFIG)},
        "software": {"numpy": np.__version__, "netCDF4": netCDF4.__version__, "Pillow": PIL.__version__,
                     "matplotlib": matplotlib.__version__},
        "camera_lon_lat_deg": [CAMERA_LON, CAMERA_LAT], "tracer_seed": SEED, "fps": FPS,
        "tail_samples": TAIL, "texture_size": [TEXTURE_WIDTH, TEXTURE_HEIGHT],
        "coordinates": "Planet-fixed. X points to the star, Y is 90 degrees east, Z is north.",
        "texture": "Equirectangular pixel centers, west to east and north to south. Bilinear model sampling with periodic longitude and clamped polar rows.",
        "tracks": "Spherical midpoint integration of eastward and northward model winds. Little-endian uint16 track and sample counts, then int16 XYZ divided by 32767, in track/sample/component order.",
        "wind_colors": WIND_COLORS, "families": {}}
    for family, series in spec.items():
        scenes = read_family(family, series["cases"], inputs)
        step = 10 if family == "rocky" else 100
        limits = [math.floor(min(s.temperature.min() for s in scenes)/step)*step,
                  math.ceil(max(s.temperature.max() for s in scenes)/step)*step]
        divisor = 1000 if family == "giant" else 1
        increment = 1 if family == "giant" else 10
        limit = math.ceil(max(np.nanmax(abs(s.section)) for s in scenes)/divisor/increment)*increment
        family_data = {"dataset": series["dataset"], "archive": series["archive"],
                       "temperature_limits": limits, "temperature_colors": TEMPERATURE_COLORS[family],
                       "wind_limit": limit, "wind_unit": "km/s" if family == "giant" else "m/s",
                       "radius_m": RADIUS_M[family], "model_seconds_per_screen_second":
                       MODEL_SECONDS_PER_SCREEN_SECOND[family], "cases": {}}
        for case, scene in zip(series["cases"], scenes):
            name = case["id"]
            print(f"Rendering {name}  {scene.diagnostics}", flush=True)
            texture = make_texture(scene, family, limits)
            texture.save(target / (name + "-map.webp"), lossless=True, method=6)
            points = wind_tracks(scene, family)
            write_tracks(target / (name + "-wind.bin"), points)
            render_poster(texture, points).save(target / (name + ".webp"), quality=93, method=6)
            render_section(scene, family, limit, target / (name + "-section.webp"))
            if name == "ocean-half":
                cloud = make_texture(scene, family, limits, clouds=True)
                cloud.save(target / "ocean-half-cloud-map.webp", lossless=True, method=6)
            family_data["cases"][name] = scene.diagnostics
        manifest["families"][family] = family_data
    (target / "provenance.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "assets/atmospheres")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as staging:
        build(args.inputs, Path(staging))
        args.output.mkdir(exist_ok=True)
        for product in Path(staging).iterdir():
            os.replace(product, args.output / product.name)
