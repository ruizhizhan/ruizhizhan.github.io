document.querySelectorAll("[data-planet-stage]").forEach((stage) => {
  if (stage.dataset.interactive) return;
  stage.dataset.interactive = "true";

  const tooltip = stage.querySelector("[data-planet-tooltip]");
  const points = Array.from(stage.querySelectorAll("[data-planet-name]"), (link) => {
    link.removeAttribute("title");
    return {
      link,
      x: parseFloat(link.style.left) / 100,
      y: parseFloat(link.style.top) / 100,
    };
  });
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

  stage.closest(".planet-population__view").addEventListener("toggle", () => showPoint(null));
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
