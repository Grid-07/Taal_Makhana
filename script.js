/* ═══ TAAL — interactions ═══ */

(function () {
  "use strict";

  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ─── loader ─── */
  const loader = document.getElementById("loader");
  window.addEventListener("load", () => {
    setTimeout(() => {
      loader.classList.add("is-done");
      document.body.classList.remove("is-locked");
    }, reduced ? 0 : 1250);
  });
  document.body.classList.add("is-locked");

  /* ─── nav state ─── */
  const nav = document.getElementById("nav");
  const onScroll = () => {
    nav.classList.toggle("is-stuck", window.scrollY > 40);
  };
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  /* ─── mobile menu ─── */
  const burger = document.getElementById("burger");
  const menu = document.getElementById("menu");

  const setMenu = (open) => {
    burger.classList.toggle("is-open", open);
    burger.setAttribute("aria-expanded", String(open));
    menu.classList.toggle("is-open", open);
    menu.setAttribute("aria-hidden", String(!open));
    document.body.classList.toggle("is-locked", open);
  };

  burger.addEventListener("click", () => {
    setMenu(!menu.classList.contains("is-open"));
  });
  menu.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => setMenu(false)));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && menu.classList.contains("is-open")) setMenu(false);
  });

  /* ─── reveal on scroll ─── */
  const reveals = document.querySelectorAll(".reveal");
  const staticMode = /[?&]static/.test(location.search);
  if (staticMode) {
    reveals.forEach((el) => el.classList.add("in"));
  }
  const revealObs = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        const el = entry.target;
        const d = Number(el.dataset.delay || 0);
        el.style.transitionDelay = `${d * 90}ms`;
        el.classList.add("in");
        revealObs.unobserve(el);
      });
    },
    { threshold: 0.12, rootMargin: "0px 0px -8% 0px" }
  );
  reveals.forEach((el) => revealObs.observe(el));

  /* ─── donut chart trigger ─── */
  const chart = document.querySelector(".nutrition__chart");
  if (chart) {
    new IntersectionObserver(
      (entries, obs) => {
        entries.forEach((e) => {
          if (e.isIntersecting) {
            chart.classList.add("is-on");
            obs.disconnect();
          }
        });
      },
      { threshold: 0.4 }
    ).observe(chart);
  }

  /* ─── craft progress rail ─── */
  const steps = document.getElementById("steps");
  const fill = document.getElementById("stepsFill");
  if (steps && fill) {
    const updateRail = () => {
      const r = steps.getBoundingClientRect();
      const vh = window.innerHeight;
      const total = r.height;
      const passed = Math.min(Math.max(vh * 0.62 - r.top, 0), total);
      fill.style.height = `${(passed / total) * 100}%`;
    };
    updateRail();
    window.addEventListener("scroll", updateRail, { passive: true });
    window.addEventListener("resize", updateRail);
  }

  /* ─── pack size selector ─── */
  const sizes = document.querySelectorAll(".size");
  const packSize = document.getElementById("packSize");
  const packPrice = document.getElementById("packPrice");
  sizes.forEach((btn) => {
    btn.addEventListener("click", () => {
      sizes.forEach((b) => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      packSize.textContent = btn.dataset.size;
      packPrice.textContent = btn.dataset.price;
      const img = document.getElementById("packImg");
      if (img && !reduced) {
        img.animate(
          [
            { transform: "translateY(0) scale(1)" },
            { transform: "translateY(-10px) scale(1.02)", offset: 0.5 },
            { transform: "translateY(0) scale(1)" },
          ],
          { duration: 620, easing: "cubic-bezier(.2,.7,.2,1)" }
        );
      }
    });
  });

  /* ─── accordion ─── */
  const items = document.querySelectorAll(".acc__item");
  items.forEach((item) => {
    const q = item.querySelector(".acc__q");
    const a = item.querySelector(".acc__a");
    q.addEventListener("click", () => {
      const isOpen = q.getAttribute("aria-expanded") === "true";
      items.forEach((other) => {
        const oq = other.querySelector(".acc__q");
        const oa = other.querySelector(".acc__a");
        oq.setAttribute("aria-expanded", "false");
        oa.style.height = "0px";
      });
      if (!isOpen) {
        q.setAttribute("aria-expanded", "true");
        a.style.height = `${a.scrollHeight}px`;
      }
    });
  });

  /* ─── enquiry form (front-end only) ─── */
  const form = document.getElementById("enquiry");
  const ok = document.getElementById("formOk");
  if (form) {
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const name = form.querySelector("#f-name");
      const mail = form.querySelector("#f-mail");
      let valid = true;
      [name, mail].forEach((f) => {
        const bad = !f.value.trim() || (f.type === "email" && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(f.value));
        f.style.borderColor = bad ? "#d98b8b" : "";
        if (bad) valid = false;
      });
      if (!valid) return;
      ok.hidden = false;
      form.reset();
      setTimeout(() => (ok.hidden = true), 7000);
    });
  }

  /* ─── year ─── */
  const y = document.getElementById("year");
  if (y) y.textContent = new Date().getFullYear();
})();
