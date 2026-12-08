"""Planet-fixed temperature textures, wind trajectories and static globe previews."""

import struct

import numpy as np
from PIL import Image, ImageDraw


WIDTH, HEIGHT = 864, 544
TEXTURE_WIDTH, TEXTURE_HEIGHT = 1024, 512
FPS, SEED = 24, 24317
TRACKS, SAMPLES, TAIL = 370, 80, 12
CAMERA_LON, CAMERA_LAT = 54, 9  # degrees east of the substellar meridian, north
TEMPERATURE_COLORS = {
    "rocky": ["#142439", "#203b55", "#31556d", "#487382", "#679396", "#ad806d", "#e49a57", "#ffe6a2"],
    "giant": ["#191d33", "#44334e", "#794458", "#ac5851", "#d78455", "#f3b56f", "#ffe3a8"],
}
WIND_COLORS = ["#335d8d", "#79a8bb", "#d8d6c6", "#cf8970", "#963e39"]
RADIUS_M = {"rocky": 6371000, "giant": 1.3 * 71492000}
MODEL_SECONDS_PER_SCREEN_SECOND = {"rocky": 129600, "giant": 7200}


def sample(field, lon_axis, lat_axis, lon, lat):
    """Bilinear interpolation, periodic in degrees east and constant beyond polar centers."""
    n = len(lon_axis)
    wrapped = (lon - lon_axis[0]) % 360 + lon_axis[0]
    x = np.interp(wrapped, np.append(lon_axis, lon_axis[0] + 360), np.arange(n + 1))
    y = np.interp(lat, lat_axis, np.arange(len(lat_axis)))
    i, j = x.astype(int) % n, y.astype(int)
    fx, fy = x % 1, y - j
    next_i, next_j = (i + 1) % n, np.minimum(j + 1, len(lat_axis) - 1)
    return ((1 - fy) * ((1 - fx) * field[j, i] + fx * field[j, next_i])
            + fy * ((1 - fx) * field[next_j, i] + fx * field[next_j, next_i]))


def lon_lat(xyz):
    return (np.degrees(np.arctan2(xyz[..., 1], xyz[..., 0])),
            np.degrees(np.arcsin(np.clip(xyz[..., 2], -1, 1))))


def make_texture(scene, family, limits, clouds=False):
    # Pixel centers cover the full sphere from west to east and north to south.
    lon, lat = np.meshgrid((np.arange(TEXTURE_WIDTH) + 0.5) * 360 / TEXTURE_WIDTH - 180,
                           90 - (np.arange(TEXTURE_HEIGHT) + 0.5) * 180 / TEXTURE_HEIGHT)
    cos_lat = np.cos(np.radians(lat))
    sun = cos_lat * np.cos(np.radians(lon))
    if clouds:
        cover = sample(scene.cloud, scene.lon, scene.lat, lon, lat)
        ocean, cloud = np.array([28, 67, 85]), np.array([222, 225, 210])
        color = ocean + cover[..., None] ** 1.8 * (cloud - ocean)
        color *= (0.065 + 0.935 * np.maximum(sun, 0) ** 0.68)[..., None]
    else:
        temperature = sample(scene.temperature, scene.lon, scene.lat, lon, lat)
        colors = np.array([list(bytes.fromhex(c[1:])) for c in TEMPERATURE_COLORS[family]])
        stops = np.linspace(*limits, len(colors))
        color = np.stack([np.interp(temperature, stops, c) for c in colors.T], axis=-1)
        interval = 10 if family == "rocky" else 100
        dx = (np.roll(temperature, -1, axis=1) - np.roll(temperature, 1, axis=1)) / 2
        grad = np.hypot(dx, np.gradient(temperature, axis=0))
        distance = np.abs((temperature + interval / 2) % interval - interval / 2)
        contour = np.clip(1 - distance / np.maximum(0.8 * grad, 0.001), 0, 1)
        color *= (1 - 0.17 * contour)[..., None]
        lat_line = np.abs((lat + 15) % 30 - 15)
        lon_line = np.abs((lon + 15) % 30 - 15) * cos_lat
        grid = (1 - np.minimum(lat_line, lon_line) / 0.45).clip(0, 1)[..., None] * 0.14
        color = color * (1 - grid) + grid * [216, 228, 226]
        terminator = (1 - np.abs(sun) / 0.007).clip(0, 1) * ((lat + 90) % 6 < 3.5)
        color *= (1 - 0.47 * terminator)[..., None]
    return Image.fromarray(np.rint(color).clip(0, 255).astype(np.uint8))


def unit(xyz):
    return xyz / np.linalg.norm(xyz, axis=-1, keepdims=True)


def wind_tracks(scene, family):
    """Integrate the archived east/north winds with midpoint steps on the unit sphere."""
    step = MODEL_SECONDS_PER_SCREEN_SECOND[family] / (FPS * RADIUS_M[family])

    def delta(xyz):
        lon, lat = lon_lat(xyz)
        angle = np.radians(lon)
        east = np.column_stack((-np.sin(angle), np.cos(angle), np.zeros(len(angle))))
        north = np.cross(xyz, east)
        u = sample(scene.u, scene.lon, scene.lat, lon, lat)
        v = sample(scene.v, scene.lon, scene.lat, lon, lat)
        return step * (u[:, None] * east + v[:, None] * north)

    points = np.empty((TRACKS, SAMPLES, 3))
    points[:, 0] = unit(np.random.default_rng(SEED).normal(size=(TRACKS, 3)))
    for i in range(1, SAMPLES):
        start = points[:, i - 1]
        midpoint = unit(start + delta(start) / 2)
        points[:, i] = unit(start + delta(midpoint))
    return points


def write_tracks(path, points):
    # Little-endian uint16 track/sample counts, then signed int16 unit XYZ per vertex.
    packed = np.rint(points * 32767).astype('<i2')
    if not np.allclose(packed / 32767, points, rtol=0, atol=0.5 / 32767):
        raise ValueError('Wind trajectory outside the packed unit sphere')
    path.write_bytes(struct.pack('<HH', *points.shape[:2]) + packed.tobytes())


def render_poster(texture, points):
    lon, lat = np.radians([CAMERA_LON, CAMERA_LAT])
    right = np.array([-np.sin(lon), np.cos(lon), 0])
    up = np.array([-np.sin(lat)*np.cos(lon), -np.sin(lat)*np.sin(lon), np.cos(lat)])
    front = np.cross(right, up)
    radius = HEIGHT * 0.4375
    py, px = np.indices((HEIGHT, WIDTH))
    x, y = (px + 0.5 - WIDTH / 2) / radius, (HEIGHT / 2 - py - 0.5) / radius
    r = np.hypot(x, y)
    disk = r <= 1
    mu = np.sqrt(1 - r[disk]**2)
    longitude, latitude = lon_lat(x[disk, None]*right + y[disk, None]*up + mu[:, None]*front)
    tx = ((longitude + 180) * texture.width / 360).astype(int) % texture.width
    ty = np.clip(((90 - latitude) * texture.height / 180).astype(int), 0, texture.height-1)
    halo = np.exp(-np.abs(r - 1) / 0.025)
    rgb = np.array([13, 23, 35]) + np.exp(-r**2)[..., None] * [8, 15, 18] + halo[..., None] * [38, 55, 61]
    rgb[disk] = np.asarray(texture)[ty, tx]
    image = Image.fromarray(rgb.astype(np.uint8))
    draw = ImageDraw.Draw(image, 'RGBA')
    sx = WIDTH/2 + radius * (points @ right)
    sy = HEIGHT/2 - radius * (points @ up)
    visible = points @ front > 0.012
    for i in range(TRACKS):
        head = (i * 37) % SAMPLES
        length = min(TAIL, head, SAMPLES - 1 - head)
        start = head - length
        if length < 1 or not visible[i, start:head+1].all():
            continue
        line = list(zip(sx[i, start:head+1], sy[i, start:head+1]))
        draw.line(line, fill=(30, 42, 50, 125), width=3)
        draw.line(line, fill=(255, 247, 220, 140), width=1)
        draw.line(line[len(line)//2-1:], fill=(255, 250, 231, 220), width=2)
        dx, dy = np.subtract(line[-1], line[-2])
        speed = np.hypot(dx, dy)
        if i % 4 == 0 and speed > 0.45 and length > 5:
            dx, dy = dx/speed, dy/speed
            a, b = line[-1]
            draw.polygon([(a,b), (a-6*dx+2.8*dy,b-6*dy-2.8*dx),
                          (a-6*dx-2.8*dy,b-6*dy+2.8*dx)], fill=(255, 249, 224, 235))
    x, y = WIDTH/2 + radius*right[0], HEIGHT/2 - radius*up[0]
    for size, color, width in [(7, '#263442', 3), (6, '#fff8df', 2)]:
        draw.ellipse((x-size, y-size, x+size, y+size), outline=color, width=width)
    draw.ellipse((x-1.5, y-1.5, x+1.5, y+1.5), fill='#fff8df')
    return image
