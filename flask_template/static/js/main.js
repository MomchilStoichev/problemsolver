// Site-wide JavaScript. Loaded on every page by base.html (with `defer`).
// Page-specific scripts go in their own file, e.g. js/<feature>.js.

document.documentElement.classList.add("js");

// Phone app (PWA): register the helper that makes "Add to Home screen" work.
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

// Filter forms: apply the filter as soon as a choice changes,
// so the "Покажи" button is only needed without JavaScript.
for (const form of document.querySelectorAll("[data-auto-submit]")) {
  for (const button of form.querySelectorAll("[data-hide-with-js]")) {
    button.hidden = true;
  }
  form.addEventListener("change", () => form.submit());
}

// ---------- Futuristic effects (all skipped when the visitor asks for less motion) ----------

const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// Animated counters: numbers count up from 0 when they come into view.
function countUp(element) {
  const target = Number(element.dataset.count) || 0;
  if (calm || target === 0) return;
  const start = performance.now();
  const duration = 1200;
  function step(now) {
    const t = Math.min((now - start) / duration, 1);
    const eased = 1 - (1 - t) ** 3;
    element.textContent = String(Math.round(target * eased));
    if (t < 1) requestAnimationFrame(step);
  }
  element.textContent = "0";
  requestAnimationFrame(step);
}

// Scroll reveal: sections and cards fade in when scrolled into view.
if ("IntersectionObserver" in window) {
  const reveal = document.querySelectorAll(
    ".bento > *, .ticker, .section, .card-list > li, .panel, .breakdown > *, .stats > *",
  );
  const observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        entry.target.classList.add("is-visible");
        for (const number of entry.target.querySelectorAll("[data-count]")) countUp(number);
        observer.unobserve(entry.target);
      }
    },
    // Threshold 0: very tall sections (long lists) must still appear.
    { threshold: 0, rootMargin: "0px 0px -8% 0px" },
  );
  reveal.forEach((element, index) => {
    element.classList.add("reveal");
    element.style.setProperty("--reveal-delay", `${(index % 6) * 0.07}s`);
    observer.observe(element);
  });
}

if (!calm) {
  // Parallax: background layers move slower than the page.
  let ticking = false;
  const layers = document.querySelectorAll("[data-parallax]");
  function onScroll() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => {
      const y = window.scrollY;
      document.documentElement.style.setProperty("--scroll", String(y));
      for (const layer of layers) {
        layer.style.transform = `translate3d(0, ${y * Number(layer.dataset.parallax)}px, 0)`;
      }
      ticking = false;
    });
  }
  window.addEventListener("scroll", onScroll, { passive: true });

  // 3D tilt: cards lean slightly towards the mouse (only with a real mouse).
  if (window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
    for (const card of document.querySelectorAll("[data-tilt], .card, .stat")) {
      card.addEventListener("pointermove", (event) => {
        const box = card.getBoundingClientRect();
        const x = (event.clientX - box.left) / box.width - 0.5;
        const y = (event.clientY - box.top) / box.height - 0.5;
        card.style.setProperty("--rx", `${(-y * 6).toFixed(2)}deg`);
        card.style.setProperty("--ry", `${(x * 6).toFixed(2)}deg`);
      });
      card.addEventListener("pointerleave", () => {
        card.style.setProperty("--rx", "0deg");
        card.style.setProperty("--ry", "0deg");
      });
    }
  }
}
