// BattleTown website: the Classes page showcase.
//
// The page lists every class as a slide inside .stage, with a picker of
// thumbnails linking to #<class id>. This script shows one slide at a time,
// recolours the page in the class accent, and supports arrows, keys,
// swipes and deep links. Without it the slides simply stack.
(function () {
  "use strict";

  var showcase = document.querySelector(".showcase");

  if (!showcase) {
    return;
  }

  var slides = Array.prototype.slice.call(showcase.querySelectorAll(".class-slide"));
  var picks = Array.prototype.slice.call(showcase.querySelectorAll(".picker a"));
  var stage = showcase.querySelector(".stage");
  var index = 0;
  var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var VIEW_MS = 4500;
  var timer = null;
  var pausedUntil = 0;

  // Each class slide holds several views (up close, armour, weapons, class pad, shrine). Their pictures load only when
  // the class is shown (data-src), and they crossfade on their own until the visitor picks one.
  function load(slide) {
    if (!slide) {
      return;
    }
    Array.prototype.forEach.call(slide.querySelectorAll("img[data-src]"), function (img) {
      if (img.hasAttribute("data-srcset")) { img.srcset = img.getAttribute("data-srcset"); img.removeAttribute("data-srcset"); }
      img.src = img.getAttribute("data-src");
      img.removeAttribute("data-src");
    });
  }

  function setView(slide, v) {
    var imgs = slide.querySelectorAll(".slide-media img");
    var buttons = slide.querySelectorAll(".slide-views button");
    if (!imgs.length) {
      return;
    }
    v = (v + imgs.length) % imgs.length;
    Array.prototype.forEach.call(imgs, function (img, i) { img.classList.toggle("is-on", i === v); });
    Array.prototype.forEach.call(buttons, function (b, i) { b.setAttribute("aria-pressed", i === v ? "true" : "false"); });
    slide.dataset.view = v;
  }

  function tick() {
    if (calm || document.hidden || Date.now() < pausedUntil || stage.matches(":hover")) {
      return;
    }
    var slide = slides[index];
    setView(slide, (+slide.dataset.view || 0) + 1);
  }

  slides.forEach(function (slide) {
    Array.prototype.forEach.call(slide.querySelectorAll(".slide-views button"), function (b, i) {
      b.addEventListener("click", function () {
        setView(slide, i);
        pausedUntil = Date.now() + 15000;   // the visitor chose a view: let them look
      });
    });
  });

  function show(next, fromHash) {
    index = (next + slides.length) % slides.length;

    slides.forEach(function (slide, i) {
      slide.classList.toggle("is-active", i === index);
      slide.setAttribute("aria-hidden", i === index ? "false" : "true");
    });

    picks.forEach(function (pick, i) {
      pick.setAttribute("aria-current", i === index ? "true" : "false");
    });

    var slide = slides[index];
    showcase.style.setProperty("--accent", slide.style.getPropertyValue("--accent"));
    load(slide);
    setView(slide, 0);
    // the neighbours' first pictures, so the arrows feel instant
    [slides[(index + 1) % slides.length], slides[(index - 1 + slides.length) % slides.length]].forEach(function (n) {
      var first = n.querySelector(".slide-media img[data-src]");
      if (first) {
        if (first.hasAttribute("data-srcset")) { first.srcset = first.getAttribute("data-srcset"); first.removeAttribute("data-srcset"); }
        first.src = first.getAttribute("data-src"); first.removeAttribute("data-src");
      }
    });
    if (timer) { clearInterval(timer); }
    timer = setInterval(tick, VIEW_MS);

    if (!fromHash && history.replaceState) {
      history.replaceState(null, "", "#" + slide.dataset.id);
    }
  }

  function fromHash() {
    var id = location.hash.slice(1);

    for (var i = 0; i < slides.length; i++) {
      if (slides[i].dataset.id === id) {
        return i;
      }
    }
    return 0;
  }

  picks.forEach(function (pick, i) {
    pick.addEventListener("click", function (event) {
      event.preventDefault();
      show(i);
      if (window.innerWidth < 900) {
        stage.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    });
  });

  showcase.querySelector(".stage-arrow.prev").addEventListener("click", function () { show(index - 1); });
  showcase.querySelector(".stage-arrow.next").addEventListener("click", function () { show(index + 1); });

  document.addEventListener("keydown", function (event) {
    if (event.target.closest && event.target.closest("input, textarea, select, [role=tablist], .lightbox")) {
      return;
    }
    // Arrow keys move the carousel only while it is on screen, so they still scroll the rest of the page.
    var box = showcase.getBoundingClientRect();
    if (box.bottom < 0 || box.top > window.innerHeight) {
      return;
    }
    if (event.key === "ArrowRight") { show(index + 1); }
    if (event.key === "ArrowLeft") { show(index - 1); }
  });

  // Swipe on touch screens.
  var startX = null;
  stage.addEventListener("touchstart", function (event) { startX = event.touches[0].clientX; }, { passive: true });
  stage.addEventListener("touchend", function (event) {
    if (startX === null) {
      return;
    }
    var dx = event.changedTouches[0].clientX - startX;
    if (Math.abs(dx) > 40) {
      show(index + (dx < 0 ? 1 : -1));
    }
    startX = null;
  });

  window.addEventListener("hashchange", function () { show(fromHash(), true); });

  show(fromHash(), true);
})();
