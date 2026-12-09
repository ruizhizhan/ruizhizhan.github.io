import { AtmosphereGlobe, loadTexture, loadTracks } from './atmosphere-globe.js';

const dwell = 7200;

function setup(panel) {
  const get = (name) => panel.querySelector(`[data-atmo-${name}]`);
  const chart = panel.closest('[data-planet-population]');
  const open = chart?.querySelector('[data-atmo-open]');
  const back = get('back'), still = get('image'), sphere = get('sphere');
  const motion = get('motion'), sequence = get('sequence'), inside = get('inside');
  const sources = panel.querySelector('.atmo__sources');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const groups = [...panel.querySelectorAll('[data-periods]')];
  const families = [...panel.querySelectorAll('[data-family]')];
  const cases = [...panel.querySelectorAll('[data-case]')];
  let selected = cases.find((b) => b.getAttribute('aria-pressed') === 'true');
  let group = selected.closest('[data-periods]');
  let section = false, looping = !reduced.matches, moving = !reduced.matches;
  let inView = !('IntersectionObserver' in window), dragging = false;
  let requested = false, ready = false, interactive = false, revision = 0;
  let offerCloud = true, cloudTimer = 0;
  let remaining = dwell, deadline = 0, timer = 0;
  let globe;

  function visible() { return !panel.hidden && !document.hidden && inView; }

  function pauseClock() {
    if (timer) {
      remaining = Math.max(0, deadline - performance.now());
      clearTimeout(timer);
      timer = 0;
    }
  }

  function renewClock() { pauseClock(); remaining = dwell; }

  function showGlobe(show) {
    interactive = show;
    sphere.hidden = motion.hidden = get('reset').hidden = get('hint').hidden = !show;
    still.hidden = show;
  }

  function endCloud() {
    clearTimeout(cloudTimer);
    cloudTimer = 0;
    if (!panel.classList.contains('is-cloudy')) return;
    panel.classList.remove('is-cloudy');
    globe.setCloud(null);
    get('field').textContent = group.dataset.field;
  }

  function syncPlayback() {
    const on = visible();
    if (!on) endCloud();
    globe?.setActive(on && interactive && !section, moving);
    sequence.textContent = looping ? 'Pause sequence' : 'Play sequence';
    motion.classList.toggle('is-playing', moving);
    motion.setAttribute('aria-label', moving ? 'Pause winds' : 'Play winds');
    motion.title = motion.getAttribute('aria-label');
    if (!on || !ready || !looping || dragging || sources.open) { pauseClock(); return; }
    if (!timer) {
      deadline = performance.now() + remaining;
      timer = setTimeout(() => {
        timer = 0;
        const series = [...group.querySelectorAll('[data-case]')];
        selected = series[(series.indexOf(selected) + 1) % series.length];
        display();
      }, remaining);
    }
  }

  function refreshVisibility() {
    syncPlayback();
    if (visible() && !requested) loadScene();
  }

  async function loadScene() {
    const current = revision;
    requested = true;
    if (section) {
      await still.decode().catch(() => {});
    } else {
      try {
        if (!globe) {
          const [lon, lat] = panel.dataset.camera.split(',').map(Number);
          globe = new AtmosphereGlobe(sphere, { lon, lat, fps: +panel.dataset.fps, tail: +panel.dataset.tail }, (held) => {
            dragging = held;
            endCloud();
            renewClock();
            syncPlayback();
          });
        }
        const scene = selected.dataset;
        const intro = offerCloud && scene.cloud && moving && !reduced.matches;
        const [texture, tracks, cloud] = await Promise.all([
          loadTexture(scene.map), loadTracks(scene.tracks), intro ? loadTexture(scene.cloud).catch(() => null) : null,
        ]);
        if (current !== revision) return;
        globe.setWorld(texture, tracks);
        showGlobe(true);
        get('field').textContent = group.dataset.field;
        get('caption').textContent = scene.globeCaption;
        if (cloud && visible() && moving && !reduced.matches) {
          globe.setCloud(cloud);
          panel.classList.add('is-cloudy');
          get('field').textContent = 'Total cloud fraction';
          cloudTimer = setTimeout(endCloud, 1100);
        }
      } catch {
        if (current !== revision) return;
        showGlobe(false);
        get('field').textContent = group.dataset.field;
        get('caption').textContent = selected.dataset.globeCaption;
        panel.querySelector('[data-star-label]').textContent = 'Substellar point';
        get('fallback').hidden = false;
      }
      if (current === revision) offerCloud = false;
    }
    if (current !== revision) return;
    ready = true;
    syncPlayback();
  }

  function display() {
    revision++;
    renewClock();
    endCloud();
    // Keep the current hemisphere on screen while the next model downloads.
    // The projected canvas also retains keyboard focus across automatic case changes.
    const keepGlobe = interactive && !section && !sphere.hidden;
    requested = ready = dragging = false;
    showGlobe(keepGlobe);
    const data = group.dataset, scene = selected.dataset;
    for (const item of groups) item.hidden = item !== group;
    for (const b of families) b.setAttribute('aria-pressed', b.dataset.family === data.periods);
    for (const b of cases) b.setAttribute('aria-pressed', b === selected);
    for (const node of panel.querySelectorAll('[data-sources]')) node.hidden = node.dataset.sources !== data.periods;
    inside.setAttribute('aria-pressed', section);
    inside.textContent = section ? 'View globe' : 'Look inside';
    get('actions').hidden = false;
    get('fallback').hidden = true;
    panel.querySelector('.atmo__frame').classList.toggle('is-section', section);
    if (!keepGlobe) panel.querySelector('[data-star-label]').textContent = 'Substellar point';
    get('star').hidden = section;
    get('field').textContent = keepGlobe ? 'Loading model…' : section ? 'Zonal mean zonal wind' : data.field;
    get('legend-label').textContent = section ? 'Westward ↔ Eastward' : data.winds;
    get('min').textContent = section ? `−${data.windMax}` : data.min;
    get('max').textContent = section ? `+${data.windMax} ${data.windUnit}` : `${data.max} K`;
    get('gradient').style.background = `linear-gradient(90deg, ${section ? panel.dataset.windColors : data.colors})`;
    if (!keepGlobe) get('caption').textContent = section ? scene.insideCaption : scene.globeCaption;
    still.alt = `${data.name}, ${selected.textContent} rotation. ${section ? 'Latitude–pressure section of the zonal mean zonal wind.' : data.field + ' and horizontal winds.'}`;
    still.src = section ? scene.section : scene.poster;
    refreshVisibility();
  }

  if (open) {
    open.hidden = false;
    open.addEventListener('click', () => {
      chart.dataset.exploring = 'true';
      panel.hidden = false;
      back.focus({ preventScroll: true });
      const top = panel.getBoundingClientRect().top;
      const rail = document.querySelector('.academic-home-contents');
      if (top < (rail?.getBoundingClientRect().bottom ?? 0) || top >= innerHeight) {
        panel.scrollIntoView({ block: 'start', behavior: 'instant' });
      }
      display();
    });
    const close = () => {
      panel.hidden = true;
      revision++;
      delete chart.dataset.exploring;
      syncPlayback();
      open.focus();
    };
    back.addEventListener('click', close);
    panel.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') { event.preventDefault(); close(); }
    });
  }
  for (const b of cases) b.addEventListener('click', () => {
    selected = b;
    display();
  });
  for (const b of families) b.addEventListener('click', () => {
    if (b.dataset.family === group.dataset.periods) return;
    // Switch to the new family's poster and attribution together while its globe loads.
    showGlobe(false);
    group = groups.find((g) => g.dataset.periods === b.dataset.family);
    selected = group.querySelector('[data-case]');
    display();
  });
  sequence.addEventListener('click', () => { looping = !looping; syncPlayback(); });
  motion.addEventListener('click', () => { endCloud(); moving = !moving; syncPlayback(); });
  inside.addEventListener('click', () => { section = !section; display(); });
  get('reset').addEventListener('click', () => { endCloud(); globe.reset(); renewClock(); syncPlayback(); });
  sources.addEventListener('toggle', syncPlayback);
  reduced.addEventListener('change', () => {
    endCloud();
    looping = moving = !reduced.matches;
    syncPlayback();
  });
  document.addEventListener('visibilitychange', refreshVisibility);
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting;
      refreshVisibility();
    }).observe(panel.querySelector('.atmo__frame'));
  }
  if (!panel.hidden) display();
}

document.querySelectorAll('[data-atmo-explorer]').forEach(setup);
