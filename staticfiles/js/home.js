document.addEventListener("DOMContentLoaded", () => {
  const slider = document.querySelector("[data-hero-slider]");
  if (!slider) return;

  const track = slider.querySelector("[data-hero-track]");
  const slides = Array.from(slider.querySelectorAll("[data-hero-slide]"));
  if (!track || slides.length === 0) return;

  const dots = Array.from(slider.querySelectorAll("[data-hero-dot]"));
  const prevBtn = slider.querySelector("[data-hero-prev]");
  const nextBtn = slider.querySelector("[data-hero-next]");
  const pauseBtn = slider.querySelector("[data-hero-pause]");
  const currentEl = slider.querySelector("[data-hero-current]");
  const progressEl = slider.querySelector("[data-hero-progress]");

  const AUTOPLAY_MS = 6000;
  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const faDigits = (value) => String(value).replace(/\d/g, (d) => "۰۱۲۳۴۵۶۷۸۹"[d]);

  let index = 0;
  let timer = null;
  let paused = false;
  let pointerStartX = null;

  if (slides.length <= 1) {
    slider.querySelector(".hero-controls")?.remove();
  }

  function restartProgress() {
    if (!progressEl) return;
    progressEl.classList.remove("is-running");
    void progressEl.offsetWidth;
    if (!paused && !reducedMotion && slides.length > 1) {
      progressEl.classList.add("is-running");
    }
  }

  function goToSlide(nextIndex, restart = true) {
    index = (nextIndex + slides.length) % slides.length;
    track.style.transform = `translateX(-${index * 100}%)`;
    slides.forEach((slide, i) => {
      slide.setAttribute("aria-hidden", i === index ? "false" : "true");
    });
    dots.forEach((dot, i) => {
      const active = i === index;
      dot.classList.toggle("is-active", active);
      dot.setAttribute("aria-selected", active ? "true" : "false");
    });
    if (currentEl) currentEl.textContent = faDigits(index + 1);
    if (restart) restartProgress();
  }

  function stopAuto() {
    if (timer) {
      clearInterval(timer);
      timer = null;
    }
  }

  function startAuto() {
    stopAuto();
    if (paused || reducedMotion || slides.length <= 1 || document.hidden) return;
    timer = setInterval(() => goToSlide(index + 1), AUTOPLAY_MS);
  }

  function setPaused(value) {
    paused = value;
    if (pauseBtn) {
      pauseBtn.setAttribute("aria-pressed", String(paused));
      pauseBtn.textContent = paused ? "پخش" : "توقف";
      pauseBtn.setAttribute("aria-label", paused ? "شروع پخش خودکار" : "توقف پخش خودکار");
    }
    if (paused) {
      stopAuto();
      progressEl?.classList.remove("is-running");
    } else {
      restartProgress();
      startAuto();
    }
  }

  if (prevBtn) prevBtn.addEventListener("click", () => { goToSlide(index - 1); startAuto(); });
  if (nextBtn) nextBtn.addEventListener("click", () => { goToSlide(index + 1); startAuto(); });
  if (pauseBtn) pauseBtn.addEventListener("click", () => setPaused(!paused));
  dots.forEach((dot) => {
    dot.addEventListener("click", () => {
      goToSlide(Number(dot.dataset.heroDot || 0));
      startAuto();
    });
  });

  slider.addEventListener("mouseenter", () => { if (!paused) stopAuto(); });
  slider.addEventListener("mouseleave", () => { if (!paused) startAuto(); });
  slider.addEventListener("focusin", () => { if (!paused) stopAuto(); });
  slider.addEventListener("focusout", () => { if (!paused) startAuto(); });

  slider.addEventListener("keydown", (event) => {
    if (event.key === "ArrowLeft") { goToSlide(index - 1); startAuto(); }
    if (event.key === "ArrowRight") { goToSlide(index + 1); startAuto(); }
  });

  slider.addEventListener("pointerdown", (event) => {
    pointerStartX = event.clientX;
  });
  slider.addEventListener("pointerup", (event) => {
    if (pointerStartX === null) return;
    const diff = pointerStartX - event.clientX;
    pointerStartX = null;
    if (Math.abs(diff) < 50) return;
    goToSlide(index + (diff > 0 ? 1 : -1));
    startAuto();
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stopAuto();
    else if (!paused) startAuto();
  });

  slider.addEventListener("touchstart", () => { if (!paused) stopAuto(); }, { passive: true });
  slider.addEventListener("touchend", () => { if (!paused) startAuto(); }, { passive: true });

  // گالری: گرادیان فقط روی خود تصویر
  if (slider.classList.contains("gallery-slider")) {
    const fitOverlays = () => {
      const box = slider.getBoundingClientRect();
      if (!box.width || !box.height) return;
      slider.querySelectorAll(".hero").forEach((hero) => {
        const img = hero.querySelector(".hero-photo");
        const overlay = hero.querySelector(".hero-overlay");
        if (!img || !overlay) return;
        const apply = () => {
          const iw = img.naturalWidth;
          const ih = img.naturalHeight;
          if (!iw || !ih) return;
          const boxRatio = box.width / box.height;
          const imgRatio = iw / ih;
          let w, h;
          if (imgRatio > boxRatio) {
            w = box.width;
            h = box.width / imgRatio;
          } else {
            h = box.height;
            w = box.height * imgRatio;
          }
          const left = (box.width - w) / 2;
          const top = (box.height - h) / 2;
          img.style.position = "absolute";
          img.style.width = w + "px";
          img.style.height = h + "px";
          img.style.left = left + "px";
          img.style.top = top + "px";
          img.style.right = "auto";
          img.style.bottom = "auto";
          img.style.objectFit = "fill";
          overlay.style.width = w + "px";
          overlay.style.height = h + "px";
          overlay.style.left = left + "px";
          overlay.style.top = top + "px";
        };
        if (img.complete && img.naturalWidth) apply();
        else img.addEventListener("load", apply, { once: true });
      });
    };
    fitOverlays();
    window.addEventListener("resize", fitOverlays);
    if ("ResizeObserver" in window) {
      const ro = new ResizeObserver(fitOverlays);
      ro.observe(slider);
    }
  }

  goToSlide(0, false);
  if (!reducedMotion && slides.length > 1) {
    restartProgress();
    startAuto();
  }
});
