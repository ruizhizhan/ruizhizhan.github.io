document.querySelectorAll("[data-planet-stage]").forEach((stage) => {
  if (stage.dataset.interactive) return;
  stage.dataset.interactive = "true";

  const view = stage.closest(".planet-population__view");
  const summary = view.querySelector(".planet-population__summary");
  const overview = view.querySelector(".planet-population__overview-plot");
  const tooltip = stage.querySelector("[data-planet-tooltip]");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const { zoomX, zoomY, zoomScaleX, zoomScaleY } = view.dataset;
  const points = Array.from(stage.querySelectorAll("[data-planet-name]"), (link) => {
    link.removeAttribute("title");
    return {
      link,
      x: parseFloat(link.style.left) / 100,
      y: parseFloat(link.style.top) / 100,
    };
  });
  let highlighted = null;
  let clearTransition = () => {};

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

  function setZoom(open) {
    clearTransition();
    view.open = open;
    if (!zoomScaleX || reduceMotion.matches || typeof stage.animate !== "function") return;

    const overviewImage = [...overview.querySelectorAll("img")]
      .find((image) => getComputedStyle(image).display !== "none");
    const detailImage = [...stage.querySelectorAll("img")]
      .find((image) => getComputedStyle(image).display !== "none");
    if (open) detailImage.loading = "eager";
    const nextPlot = open ? stage : overview;

    // Animate the panel on its own layer so the axis names and colorbar stay fixed.
    const overlay = document.createElement("span");
    overlay.className = "planet-population__transition";
    overlay.setAttribute("aria-hidden", "true");
    const [overviewPanel, detailPanel] = [overviewImage, detailImage].map((image) => {
      const panel = image.cloneNode();
      panel.className = "planet-population__chart";
      panel.loading = "eager";
      return panel;
    });
    overlay.append(overviewPanel, detailPanel);
    nextPlot.append(overlay);
    nextPlot.classList.add("is-zooming");

    const { width, height } = nextPlot.getBoundingClientRect();
    const focused = `translate(${zoomX * width}px, ${zoomY * height}px) scale(${zoomScaleX}, ${zoomScaleY})`;
    const timing = { duration: 300, easing: "ease-in-out", direction: open ? "normal" : "reverse", fill: "both" };
    const overviewAnimation = overviewPanel.animate([
      { opacity: 1, transform: "none", transformOrigin: "top left" },
      { opacity: 1, offset: 0.5 },
      { opacity: 0, transform: focused, transformOrigin: "top left" },
    ], timing);
    const detailAnimation = detailPanel.animate([
      { opacity: 0 },
      { opacity: 0, offset: 0.5 },
      { opacity: 1 },
    ], timing);

    clearTransition = () => {
      overviewAnimation.cancel();
      detailAnimation.cancel();
      overlay.remove();
      nextPlot.classList.remove("is-zooming");
    };
    overviewAnimation.onfinish = clearTransition;
  }

  summary.addEventListener("click", (event) => {
    event.preventDefault();
    setZoom(!view.open);
  });
  view.addEventListener("toggle", () => showPoint(null));
  stage.addEventListener("pointermove", (event) => showPoint(nearestPoint(event)));
  stage.addEventListener("pointerleave", () => showPoint(null));
  stage.addEventListener("click", (event) => {
    if (!event.detail || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    const nearest = nearestPoint(event)?.link ?? null;
    const clicked = event.target.closest("[data-planet-name]");
    if (!nearest) {
      event.preventDefault();
      setZoom(false);
      summary.focus({ preventScroll: true });
      return;
    }
    if (nearest === clicked) return;
    event.preventDefault();
    nearest.click();
  });
});
