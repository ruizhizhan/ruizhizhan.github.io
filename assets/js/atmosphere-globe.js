// Maps and trajectories are fixed to the planet: +X faces the star, +Y is east, +Z is north.
const radians = Math.PI / 180;
const turn = 2 * Math.PI;
const diameter = 476; // Logical drawing units, also used by the static previews.
const cache = new Map();

function cached(url, read) {
  if (!cache.has(url)) {
    cache.set(url, read(url).catch((error) => { cache.delete(url); throw error; }));
  }
  return cache.get(url);
}

export function loadTexture(url) {
  return cached(url, async (src) => {
    const image = new Image();
    image.src = src;
    await image.decode();
    const canvas = document.createElement('canvas');
    canvas.width = image.naturalWidth;
    canvas.height = image.naturalHeight;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(image, 0, 0);
    const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
    return { width: canvas.width, height: canvas.height, pixels: new Uint32Array(pixels.buffer) };
  });
}

export function loadTracks(url) {
  return cached(url, async (src) => {
    const response = await fetch(src);
    if (!response.ok) throw new Error(`Wind trajectories: HTTP ${response.status}`);
    const bytes = new DataView(await response.arrayBuffer());
    const count = bytes.getUint16(0, true), samples = bytes.getUint16(2, true);
    if (!count || samples < 2 || bytes.byteLength !== 4 + count * samples * 6) {
      throw new Error('Invalid wind trajectory dimensions');
    }
    const xyz = new Float32Array(count * samples * 3);
    for (let i = 0; i < xyz.length; i++) xyz[i] = bytes.getInt16(4 + i * 2, true) / 32767;
    return { count, samples, xyz };
  });
}

// Each screen pixel intersects the visible unit hemisphere at (x, y, mu).
// Rotating that point into model coordinates gives the longitude and latitude to sample.
function paintSurface(ctx, texture, yaw, sinPitch, cosPitch) {
  const size = ctx.canvas.width;
  const frame = ctx.createImageData(size, size);
  const out = new Uint32Array(frame.data.buffer);
  const { width, height, pixels } = texture;
  for (let j = 0; j < size; j++) {
    const y = 1 - (2 * j + 1) / size;
    const span = Math.sqrt(1 - y * y);
    const left = Math.ceil((1 - span) * size / 2 - 0.5);
    const right = Math.floor((1 + span) * size / 2 - 0.5);
    for (let i = left; i <= right; i++) {
      const x = (2 * i + 1) / size - 1;
      const mu = Math.sqrt(Math.max(0, 1 - x*x - y*y));
      const lon = yaw + Math.atan2(x, mu*cosPitch - y*sinPitch);
      const lat = Math.asin(Math.max(-1, Math.min(1, mu*sinPitch + y*cosPitch)));
      const col = Math.floor((1.5 + lon/turn) * width) % width;
      const row = Math.min(height - 1, Math.floor((0.5 - lat/Math.PI) * height));
      out[j*size + i] = pixels[row*width + col];
    }
  }
  ctx.putImageData(frame, 0, 0);
}

function projectTracks(xyz, camera, screen) {
  const { cosYaw, sinYaw, cosPitch, sinPitch } = camera;
  for (let i = 0; i < xyz.length; i += 3) {
    const x = xyz[i], y = xyz[i+1], z = xyz[i+2];
    const meridian = x*cosYaw + y*sinYaw;
    screen[i] = (1 - x*sinYaw + y*cosYaw) * diameter/2;
    screen[i+1] = (1 - z*cosPitch + meridian*sinPitch) * diameter/2;
    screen[i+2] = meridian*cosPitch + z*sinPitch;
  }
}

function drawWinds(ctx, tracks, screen, tick, tail) {
  const { count, samples } = tracks;
  const faint = new Path2D(), bright = new Path2D(), arrows = new Path2D();
  for (let line = 0; line < count; line++) {
    // Stagger reseeding. A streak shrinks to zero before returning to its seed.
    const head = (tick + line * 37) % samples;
    const length = Math.min(tail, head, samples - 1 - head);
    if (!length) continue;
    const end = (line*samples + head) * 3;
    const start = end - length*3;
    let previousVisible = false;
    for (let i = start; i <= end; i += 3) {
      const visible = screen[i+2] > 0.012;
      if (visible) {
        const x = screen[i], y = screen[i+1];
        if (previousVisible) {
          faint.lineTo(x, y);
          if (end - i < length * 1.5) {
            bright.moveTo(screen[i-3], screen[i-2]);
            bright.lineTo(x, y);
          }
        } else faint.moveTo(x, y);
      }
      previousVisible = visible;
    }
    if (line % 4 || length <= 5 || screen[end+2] < 0.03 || screen[end-1] < 0.03) continue;
    const x = screen[end], y = screen[end+1];
    const dx = x - screen[end-3], dy = y - screen[end-2];
    const speed = Math.hypot(dx, dy);
    if (speed < 0.45) continue;
    const u = dx/speed, v = dy/speed;
    arrows.moveTo(x, y);
    arrows.lineTo(x - 6*u + 2.8*v, y - 6*v - 2.8*u);
    arrows.lineTo(x - 6*u - 2.8*v, y - 6*v + 2.8*u);
    arrows.closePath();
  }
  const scale = ctx.canvas.width / diameter;
  ctx.setTransform(scale, 0, 0, scale, 0, 0);
  ctx.clearRect(0, 0, diameter, diameter);
  ctx.lineCap = ctx.lineJoin = 'round';
  ctx.lineWidth = 2.7; ctx.strokeStyle = 'rgba(27,40,51,.44)'; ctx.stroke(faint);
  ctx.lineWidth = 1.1; ctx.strokeStyle = 'rgba(255,247,220,.56)'; ctx.stroke(faint);
  ctx.lineWidth = 1.5; ctx.strokeStyle = 'rgba(255,250,231,.84)'; ctx.stroke(bright);
  ctx.fillStyle = 'rgba(255,249,224,.92)'; ctx.fill(arrows);
}

export class AtmosphereGlobe {
  constructor(element, parameters, onGesture) {
    this.el = element;
    this.surface = element.querySelector('[data-surface]').getContext('2d');
    this.ink = element.querySelector('[data-winds]').getContext('2d');
    if (!this.surface || !this.ink) throw new Error('Canvas unavailable');
    this.mark = element.querySelector('[data-substellar]');
    this.starLabel = element.parentElement.querySelector('[data-star-label]');
    this.parameters = parameters;
    this.yaw = parameters.lon;
    this.pitch = parameters.lat;
    this.elapsed = 0;
    this.frame = 0;
    this.draw = this.draw.bind(this);
    let origin;
    element.addEventListener('pointerdown', (event) => {
      if (origin || event.button !== 0 || !event.isPrimary) return;
      origin = { id: event.pointerId, x: event.clientX, y: event.clientY, yaw: this.yaw, pitch: this.pitch };
      element.setPointerCapture(event.pointerId);
      element.classList.add('is-dragging');
      onGesture(true);
    });
    element.addEventListener('pointermove', (event) => {
      if (origin?.id !== event.pointerId) return;
      const scale = 160 / element.offsetWidth;
      this.orient(origin.yaw - (event.clientX - origin.x)*scale, origin.pitch + (event.clientY - origin.y)*scale);
    });
    const finish = (event) => {
      if (origin?.id !== event.pointerId) return;
      origin = null;
      element.classList.remove('is-dragging');
      this.invalidate();
      onGesture(false);
    };
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) element.addEventListener(type, finish);
    element.addEventListener('keydown', (event) => {
      const step = event.shiftKey ? 45 : 15;
      const moves = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, step], ArrowDown: [0, -step] };
      if (event.key === 'Home') this.reset();
      else if (moves[event.key]) this.orient(this.yaw + moves[event.key][0], this.pitch + moves[event.key][1]);
      else return;
      event.preventDefault();
      onGesture(false);
    });
    new ResizeObserver(() => this.invalidate()).observe(element);
  }

  reset() { this.orient(this.parameters.lon, this.parameters.lat); }

  orient(yaw, pitch) {
    this.yaw = ((yaw + 180) % 360 + 360) % 360 - 180;
    this.pitch = Math.max(-90, Math.min(90, pitch));
    this.invalidate();
  }

  setWorld(texture, tracks) {
    this.texture = texture;
    this.tracks = tracks;
    this.screen = new Float32Array(tracks.xyz.length);
    this.elapsed = 0;
    this.cloud = null;
    this.invalidate();
  }

  setCloud(texture) {
    this.cloud = texture;
    this.invalidate();
  }

  setActive(visible, moving) {
    this.visible = visible;
    this.moving = moving;
    this.previousTime = null;
    if (visible) this.invalidate();
    else { cancelAnimationFrame(this.frame); this.frame = 0; }
  }

  invalidate() {
    this.dirty = true;
    if (this.visible && this.texture && !this.frame) this.frame = requestAnimationFrame(this.draw);
  }

  draw(now) {
    this.frame = 0;
    if (!this.visible || !this.texture) return;
    if (this.moving && this.previousTime != null) this.elapsed += Math.min(100, now - this.previousTime);
    this.previousTime = now;
    const tick = Math.floor(this.elapsed * this.parameters.fps / 1000);
    if (this.dirty) {
      const size = Math.max(1, Math.min(768, Math.round(this.el.offsetWidth * Math.min(2, devicePixelRatio))));
      const detail = this.el.classList.contains('is-dragging') ? Math.min(320, size) : size;
      if (this.surface.canvas.width !== detail) this.surface.canvas.width = this.surface.canvas.height = detail;
      if (this.ink.canvas.width !== size) this.ink.canvas.width = this.ink.canvas.height = size;
      const yaw = this.yaw*radians, pitch = this.pitch*radians;
      const camera = { cosYaw: Math.cos(yaw), sinYaw: Math.sin(yaw), cosPitch: Math.cos(pitch), sinPitch: Math.sin(pitch) };
      paintSurface(this.surface, this.cloud || this.texture, yaw, camera.sinPitch, camera.cosPitch);
      projectTracks(this.tracks.xyz, camera, this.screen);
      this.mark.hidden = camera.cosPitch * camera.cosYaw <= 0.001;
      this.starLabel.textContent = this.mark.hidden ? 'Substellar point on far side' : 'Substellar point';
      this.mark.style.left = `${(1 - camera.sinYaw) * 50}%`;
      this.mark.style.top = `${(1 + camera.sinPitch * camera.cosYaw) * 50}%`;
      this.el.setAttribute('aria-label', `Atmosphere globe centered at ${Math.abs(Math.round(this.yaw))}° ${this.yaw < 0 ? 'west' : 'east'}, ${Math.abs(Math.round(this.pitch))}° ${this.pitch < 0 ? 'south' : 'north'}. Use arrow keys to turn or Home to reset.`);
      this.ink.canvas.hidden = Boolean(this.cloud);
    }
    if (!this.cloud && (this.dirty || tick !== this.lastTick)) drawWinds(this.ink, this.tracks, this.screen, tick, this.parameters.tail);
    this.dirty = false;
    this.lastTick = tick;
    if (this.moving && !this.cloud) this.frame = requestAnimationFrame(this.draw);
  }
}
