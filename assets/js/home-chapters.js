(() => {
  const root = document.documentElement;
  const home = document.querySelector(".academic-home");
  const header = document.querySelector(".page-header");
  const contents = home.querySelector(".academic-home-contents");
  const menu = document.getElementById("nav-toggle");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const chapterLinks = [...contents.querySelectorAll("a")];
  const chapters = chapterLinks.map(link => document.getElementById(link.hash.slice(1)));
  const studyLinks = [...home.querySelectorAll(".academic-study-index nav a")];
  const studies = studyLinks.map(link => document.getElementById(link.hash.slice(1)));

  const edgeTolerance = 2; // Fractional CSS pixels at section boundaries.
  const gestureGap = 180;  // A trackpad continues sending wheel events after lift-off.
  let gesture;
  let turnFrame = 0;
  let indexFrame = 0;

  function markLocation(links, active) {
    links.forEach((link, index) => {
      if (link.hasAttribute("aria-current") === (index === active)) return;
      if (index === active) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    });
  }

  function lastAbove(items, line) {
    return items.reduce((active, item, index) =>
      item.getBoundingClientRect().top <= line ? index : active, 0);
  }

  function updateIndexes() {
    indexFrame = 0;
    const inset = header.offsetHeight + contents.offsetHeight;
    const readingLine = inset + (root.clientHeight - inset) * 0.35;
    const chapter = lastAbove(chapters, readingLine);
    markLocation(chapterLinks, chapter);
    let study = -1;
    if (chapters[chapter].contains(studies[0])) {
      const lastStudy = studies[studies.length - 1];
      study = lastStudy.getBoundingClientRect().bottom <= root.clientHeight
        ? studies.length - 1 : lastAbove(studies, readingLine);
    }
    markLocation(studyLinks, study);
  }

  function scheduleIndexUpdate() {
    if (!indexFrame) indexFrame = requestAnimationFrame(updateIndexes);
  }

  function stopTurn() {
    cancelAnimationFrame(turnFrame);
    turnFrame = 0;
    gesture = null;
  }

  function measureInsets() {
    if (menu?.checked) return;
    root.style.setProperty("--home-reader-inset", (header.offsetHeight + contents.offsetHeight) + "px");
    scheduleIndexUpdate();
  }

  function bounds() {
    const headerHeight = header.getBoundingClientRect().height;
    const railHeight = contents.getBoundingClientRect().height;
    return chapters.map((section, index) => {
      const rect = section.getBoundingClientRect();
      // The chapter rail sits below the cover, then sticks above the later chapters.
      const start = Math.max(0, window.scrollY + rect.top - headerHeight - (index ? railHeight : 0));
      const bottom = window.scrollY + rect.bottom - root.clientHeight + (index ? 0 : railHeight);
      return { start, end: Math.max(start, bottom) };
    });
  }

  function turnTo(destination) {
    const from = window.scrollY;
    const to = Math.min(destination, root.scrollHeight - root.clientHeight);
    const started = performance.now();
    function draw(now) {
      const progress = Math.min(1, (now - started) / 560);
      const eased = (1 - Math.cos(Math.PI * progress)) / 2;
      window.scrollTo({ top: from + (to - from) * eased, behavior: "instant" });
      turnFrame = progress < 1 ? requestAnimationFrame(draw) : 0;
    }
    turnFrame = requestAnimationFrame(draw);
  }

  function onWheel(event) {
    if (reduceMotion.matches || menu?.checked || event.defaultPrevented || !event.cancelable ||
        event.ctrlKey || event.metaKey || event.altKey || event.shiftKey ||
        !event.deltaY || Math.abs(event.deltaX) >= Math.abs(event.deltaY) ||
        event.target.closest?.("input, textarea, select, [contenteditable=true], dialog, [role=dialog]")) return;

    root.classList.add("home-wheel-input");
    const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? root.clientHeight : 1;
    const pixels = event.deltaY * unit;
    const direction = Math.sign(pixels);
    const now = performance.now();
    const y = window.scrollY;
    const stops = bounds();
    if (!gesture || now - gesture.time > gestureGap || (!gesture.used && direction !== gesture.direction)) {
      const index = stops.reduce((last, stop, i) => stop.start <= y + edgeTolerance ? i : last, 0);
      gesture = { index, direction, pixels: 0, reading: false, used: false };
    }
    gesture.time = now;

    if (turnFrame || gesture.used) {
      event.preventDefault();
      gesture.used = true;
      return;
    }

    const current = stops[gesture.index];
    const next = stops[gesture.index + direction];
    const edge = direction > 0 ? current.end : current.start;
    const remaining = (edge - y) * direction;
    const between = y > current.end + edgeTolerance;

    // Read a tall section normally. The gesture that reaches its edge ends there,
    // even if an inertial tail or a large wheel delta would carry us beyond it.
    if (gesture.reading || (!between && remaining > edgeTolerance)) {
      gesture.reading = true;
      if (remaining > Math.abs(pixels) + edgeTolerance) return;
      event.preventDefault();
      window.scrollTo({ top: edge, behavior: "instant" });
      gesture.used = true;
      return;
    }

    // A scrollbar drag or a keyboard scroll can leave the viewport between chapters.
    let destination;
    if (between && direction < 0) destination = current.end;
    else if (next) destination = direction > 0 ? next.start : next.end;
    else return; // Ordinary scrolling can reach the site footer.

    event.preventDefault();
    gesture.pixels += Math.abs(pixels);
    if (gesture.pixels < 5) return;
    gesture.used = true;
    turnTo(destination);
  }

  home.addEventListener("wheel", onWheel, { passive: false });
  window.addEventListener("scroll", scheduleIndexUpdate, { passive: true });
  window.addEventListener("pointerdown", stopTurn, { passive: true });
  window.addEventListener("keydown", stopTurn);
  window.addEventListener("touchstart", () => {
    stopTurn();
    root.classList.remove("home-wheel-input");
  }, { passive: true });
  window.addEventListener("resize", () => { stopTurn(); measureInsets(); });
  reduceMotion.addEventListener("change", () => {
    stopTurn();
    root.classList.remove("home-wheel-input");
  });
  if ("ResizeObserver" in window) {
    const observer = new ResizeObserver(measureInsets);
    observer.observe(header);
    observer.observe(contents);
  }
  measureInsets();
})();
