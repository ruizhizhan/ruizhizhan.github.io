document.querySelectorAll("[data-planet-population]").forEach((figure) => {
  const toggle = figure.querySelector("[data-planet-toggle]");
  if (!toggle || !toggle.hidden) return;

  const overview = figure.querySelector("[data-planet-overview]");
  const detail = figure.querySelector("[data-planet-detail]");
  const overviewCaption = figure.querySelector("[data-planet-overview-caption]");
  const detailCaption = figure.querySelector("[data-planet-detail-caption]");
  const stage = figure.querySelector("[data-planet-stage]");
  const tooltip = figure.querySelector("[data-planet-tooltip]");
  const points = Array.from(stage.querySelectorAll("[data-planet-name]"), (link) => ({
    link,
    x: parseFloat(link.style.left) / 100,
    y: parseFloat(link.style.top) / 100,
  }));
  let highlighted = null;

  function showPoint(point) {
    if (point === highlighted) return;
    highlighted?.link.classList.remove("is-nearest");
    highlighted = point;
    tooltip.hidden = !point;
    if (!point) return;

    point.link.classList.add("is-nearest");
    tooltip.textContent = point.link.dataset.planetName;
    const inset = tooltip.offsetWidth / 2 + 4;
    const x = Math.max(inset, Math.min(point.x * stage.clientWidth, stage.clientWidth - inset));
    tooltip.style.left = `${x}px`;
    tooltip.style.top = `${point.y * 100}%`;
  }

  function nearestPoint(event) {
    // Resolve overlapping hit areas by distance to the actual plotted centers.
    const { left, top, width, height } = stage.getBoundingClientRect();
    let nearest = null;
    let minimum = 12 ** 2;
    for (const point of points) {
      const dx = event.clientX - left - point.x * width;
      const dy = event.clientY - top - point.y * height;
      const distance = dx * dx + dy * dy;
      if (distance < minimum) {
        minimum = distance;
        nearest = point;
      }
    }
    return nearest;
  }

  function setZoom(zoomed) {
    overview.hidden = zoomed;
    overviewCaption.hidden = zoomed;
    detail.hidden = !zoomed;
    detailCaption.hidden = !zoomed;
    toggle.setAttribute("aria-expanded", String(zoomed));
    toggle.textContent = zoomed ? "Back to overview" : "Zoom to small USPs";
    showPoint(null);
  }

  toggle.hidden = false;
  toggle.addEventListener("click", () => setZoom(detail.hidden));
  overview.addEventListener("click", (event) => {
    if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    setZoom(true);
    toggle.focus({ preventScroll: true });
  });
  stage.addEventListener("pointermove", (event) => showPoint(nearestPoint(event)));
  stage.addEventListener("pointerleave", () => showPoint(null));
  stage.addEventListener("click", (event) => {
    if (!event.detail || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    const nearest = nearestPoint(event)?.link ?? null;
    const clicked = event.target.closest("[data-planet-name]");
    if (nearest === clicked) return;
    event.preventDefault();
    nearest?.click();
  });
});
