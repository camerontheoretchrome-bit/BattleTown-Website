// BattleTown website: shared effects and helpers for every page.
(function () {
  "use strict";

  var config = window.BT_CONFIG || {};
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  // ---------------------------------------------------------------- Copy buttons
  // <button class="copy-btn" data-copy="text">

  document.querySelectorAll("[data-copy]").forEach(function (button) {
    var label = button.textContent;

    button.addEventListener("click", function () {
      copyText(button.getAttribute("data-copy")).then(function () {
        button.textContent = "Copied!";
        button.classList.add("copied");
        burst(button);
        setTimeout(function () {
          button.textContent = label;
          button.classList.remove("copied");
        }, 1800);
      });
    });
  });

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }

    // Fallback for old browsers and plain http previews.
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "absolute";
    area.style.left = "-9999px";
    document.body.appendChild(area);
    area.select();
    document.execCommand("copy");
    document.body.removeChild(area);
    return Promise.resolve();
  }

  // A small shower of gold sparks from an element.
  function burst(element) {
    if (reduceMotion) {
      return;
    }

    var box = element.getBoundingClientRect();
    var cx = box.left + box.width / 2;
    var cy = box.top + box.height / 2;

    for (var i = 0; i < 18; i++) {
      var spark = document.createElement("span");
      var angle = Math.random() * Math.PI * 2;
      var distance = 40 + Math.random() * 70;
      spark.style.cssText = "position:fixed;z-index:50;pointer-events:none;width:6px;height:6px;border-radius:1px;" +
        "background:" + (i % 3 ? "#ffd45c" : "#e0313a") + ";left:" + cx + "px;top:" + cy + "px;";
      document.body.appendChild(spark);
      spark.animate([
        { transform: "translate(-50%,-50%) rotate(0deg)", opacity: 1 },
        { transform: "translate(" + (Math.cos(angle) * distance - 3) + "px," + (Math.sin(angle) * distance - 3) + "px) rotate(" + (Math.random() * 360) + "deg)", opacity: 0 }
      ], { duration: 700 + Math.random() * 300, easing: "cubic-bezier(.16,1,.3,1)" }).onfinish = (function (s) {
        return function () { s.remove(); };
      })(spark);
    }
  }

  window.BT_BURST = burst;

  // ---------------------------------------------------------------- Nav and header

  (function () {
    var here = location.pathname.replace(/index\.html$/, "");

    document.querySelectorAll(".nav a:not(.nav-play)").forEach(function (link) {
      var path = new URL(link.href).pathname;

      if (path === here || (path !== "/" && here.indexOf(path) === 0)) {
        link.setAttribute("aria-current", "page");
      }
    });
  })();

  // Phone menu.
  var menuBtn = document.querySelector(".menu-btn");
  var nav = document.querySelector(".nav");

  function setMenu(open) {
    menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    nav.classList.toggle("is-open", open);
    document.body.classList.toggle("menu-open", open);
  }

  if (menuBtn && nav) {
    menuBtn.addEventListener("click", function () {
      setMenu(menuBtn.getAttribute("aria-expanded") !== "true");
    });
    nav.addEventListener("click", function (event) {
      if (event.target.closest("a")) {
        setMenu(false);
      }
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        setMenu(false);
      }
    });
  }

  var header = document.querySelector(".site-header");
  var progress = document.querySelector(".progress");

  function onScroll() {
    var y = window.scrollY;
    var max = document.documentElement.scrollHeight - window.innerHeight;

    if (header) {
      header.classList.toggle("is-scrolled", y > 10);
    }

    if (progress) {
      progress.style.setProperty("--progress", max > 0 ? Math.min(1, y / max) : 0);
    }
  }

  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // ---------------------------------------------------------------- Scroll reveal

  var revealables = document.querySelectorAll(".reveal");

  if ("IntersectionObserver" in window && !reduceMotion) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-in");
          observer.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });

    revealables.forEach(function (el) { observer.observe(el); });
  } else {
    revealables.forEach(function (el) { el.classList.add("is-in"); });
  }

  // ---------------------------------------------------------------- Pointer tilt

  window.BT_TILT = function (root) {
    if (!finePointer || reduceMotion) {
      return;
    }

    (root || document).querySelectorAll(".tilt").forEach(function (card) {
      if (card.dataset.tilt) {
        return;
      }
      card.dataset.tilt = "1";

      card.addEventListener("pointermove", function (event) {
        var box = card.getBoundingClientRect();
        var x = (event.clientX - box.left) / box.width;
        var y = (event.clientY - box.top) / box.height;
        card.style.setProperty("--ry", ((x - 0.5) * 10).toFixed(2) + "deg");
        card.style.setProperty("--rx", ((0.5 - y) * 10).toFixed(2) + "deg");
        card.style.setProperty("--mx", (x * 100).toFixed(1) + "%");
        card.style.setProperty("--my", (y * 100).toFixed(1) + "%");
      });

      card.addEventListener("pointerleave", function () {
        card.style.setProperty("--rx", "0deg");
        card.style.setProperty("--ry", "0deg");
      });
    });
  };

  window.BT_TILT();

  // ---------------------------------------------------------------- Embers
  // <canvas class="embers"> inside a positioned section.

  document.querySelectorAll("canvas.embers").forEach(function (canvas) {
    if (reduceMotion) {
      return;
    }

    var ctx = canvas.getContext("2d");
    var sparks = [];
    var width = 0;
    var height = 0;
    var ratio = Math.min(window.devicePixelRatio || 1, 2);
    var running = true;

    function resize() {
      width = canvas.clientWidth;
      height = canvas.clientHeight;
      canvas.width = width * ratio;
      canvas.height = height * ratio;
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    }

    function spawn(anywhere) {
      return {
        x: Math.random() * width,
        y: anywhere ? Math.random() * height : height + 10,
        r: 0.6 + Math.random() * 2.2,
        vy: 0.25 + Math.random() * 0.9,
        vx: (Math.random() - 0.5) * 0.3,
        wobble: Math.random() * Math.PI * 2,
        life: 0.4 + Math.random() * 0.6,
        hue: Math.random() < 0.15 ? 355 : 38 + Math.random() * 12
      };
    }

    resize();
    var count = Math.round(Math.min(90, width / 14));
    for (var i = 0; i < count; i++) {
      sparks.push(spawn(true));
    }

    window.addEventListener("resize", resize);

    new IntersectionObserver(function (entries) {
      running = entries[0].isIntersecting;
      if (running) {
        requestAnimationFrame(tick);
      }
    }).observe(canvas);

    function tick() {
      if (!running || document.hidden) {
        return;
      }

      ctx.clearRect(0, 0, width, height);
      ctx.globalCompositeOperation = "lighter";

      sparks.forEach(function (s, index) {
        s.y -= s.vy;
        s.wobble += 0.03;
        s.x += s.vx + Math.sin(s.wobble) * 0.25;

        var fade = Math.max(0, Math.min(1, s.y / height)) * s.life;
        var glow = ctx.createRadialGradient(s.x, s.y, 0, s.x, s.y, s.r * 4);
        glow.addColorStop(0, "hsla(" + s.hue + ",100%,70%," + fade + ")");
        glow.addColorStop(1, "hsla(" + s.hue + ",100%,50%,0)");
        ctx.fillStyle = glow;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r * 4, 0, Math.PI * 2);
        ctx.fill();

        if (s.y < -10) {
          sparks[index] = spawn(false);
        }
      });

      requestAnimationFrame(tick);
    }

    document.addEventListener("visibilitychange", function () {
      if (!document.hidden && running) {
        requestAnimationFrame(tick);
      }
    });
  });

  // ---------------------------------------------------------------- Hero slideshow
  // <div class="hero-bg"><img>…</div>: crossfades the images.

  document.querySelectorAll(".hero-bg").forEach(function (box) {
    var images = box.querySelectorAll("img");
    var index = 0;

    if (!images.length) {
      return;
    }

    images[0].classList.add("is-on");

    if (reduceMotion || images.length < 2) {
      return;
    }

    // The later slides load only after the page has, to keep the first paint quick.
    function loadRest() {
      images.forEach(function (img) {
        if (img.dataset.srcset) {
          img.srcset = img.dataset.srcset;
          img.removeAttribute("data-srcset");
        }
        if (img.dataset.src) {
          img.src = img.dataset.src;
          img.removeAttribute("data-src");
        }
      });
    }

    if (document.readyState === "complete") {
      loadRest();
    } else {
      window.addEventListener("load", loadRest);
    }

    setInterval(function () {
      images[index].classList.remove("is-on");
      index = (index + 1) % images.length;
      images[index].classList.add("is-on");
    }, 5000);
  });

  // ---------------------------------------------------------------- Refresh timer
  // BT_every(ms, fn): runs fn now, then every ms while the tab is visible.
  // A hidden tab makes no requests; coming back to a stale one runs fn at once.

  window.BT_every = function (ms, fn) {
    var last = 0;
    var timer = null;

    function schedule() {
      clearTimeout(timer);
      if (!document.hidden) {
        timer = setTimeout(function () {
          last = Date.now();
          fn();
          schedule();
        }, Math.max(0, last + ms - Date.now()));
      }
    }

    document.addEventListener("visibilitychange", schedule);
    last = Date.now();
    fn();
    schedule();
  };

  // ---------------------------------------------------------------- Pre-launch
  // BT_prelaunch(): true until config.alphaStart. [data-prelaunch] shows only
  // before it, [data-postlaunch] only after, so launch day needs no edit.

  var alphaStart = new Date(config.alphaStart || 0).getTime();

  window.BT_prelaunch = function () {
    return Date.now() < alphaStart;
  };

  document.querySelectorAll("[data-prelaunch]").forEach(function (el) {
    el.hidden = !window.BT_prelaunch();
  });
  document.querySelectorAll("[data-postlaunch]").forEach(function (el) {
    el.hidden = window.BT_prelaunch();
  });

  // ---------------------------------------------------------------- Server status
  // [data-server-status]: a pill filled from two sources, checked every minute.
  // The plugin's own feed (stats.js calls BT_feedStatus) answers only while the
  // server is up, so an answer means online with an exact count. The public
  // checker api.mcsrvstat.us covers the feed being unreachable; it caches, so
  // it can trail a start or stop by a minute or so.

  var statusEl = document.querySelector("[data-server-status]");
  var checker = null; // { online, players } once the public checker answers
  var feed = null;    // { online, players } while the plugin's feed answers

  function drawStatus() {
    var now = feed || checker;
    if (!statusEl || !now) {
      return;
    }
    var dot = statusEl.querySelector(".dot");
    var text = statusEl.querySelector(".status-text");
    // Before the public alpha the server is whitelisted: "offline" reads as
    // dead and "online" invites a join that bounces. The countdown pill
    // beside it already says when to come back.
    if (BT_prelaunch()) {
      statusEl.hidden = !now.online;
      dot.classList.toggle("is-online", now.online);
      dot.classList.remove("is-offline");
      text.innerHTML = now.players > 0
        ? "<strong>" + now.players + "</strong> playtesting now"
        : "Invite-only playtest";
      return;
    }
    statusEl.hidden = false;
    dot.classList.toggle("is-online", now.online);
    dot.classList.toggle("is-offline", !now.online);
    if (!now.online) {
      text.textContent = "Server offline";
    } else if (now.players > 0) {
      text.innerHTML = "<strong>" + now.players + "</strong> playing now";
    } else {
      text.innerHTML = "Server <strong>online</strong>";
    }
  }

  // players: the feed's online count, or null when the feed didn't answer.
  window.BT_feedStatus = function (players) {
    feed = players === null ? null : { online: true, players: players };
    drawStatus();
  };

  if (statusEl && config.serverAddress) {
    window.BT_every(60000, function () {
      fetch("https://api.mcsrvstat.us/3/" + encodeURIComponent(config.serverAddress))
        .then(function (response) { return response.json(); })
        .then(function (data) {
          var online = !!(data && data.online);
          checker = { online: online, players: online && data.players ? data.players.online : 0 };
          drawStatus();
        })
        .catch(function () {
          if (!checker && !feed) {
            statusEl.hidden = true;
          }
        });
    });
  }

  // ---------------------------------------------------------------- Countdown
  // [data-countdown="ISO date"]

  document.querySelectorAll("[data-countdown]").forEach(function (el) {
    var target = new Date(el.getAttribute("data-countdown")).getTime();
    var out = el.querySelector(".countdown");
    var label = el.querySelector(".countdown-label");

    function pad(n) { return (n < 10 ? "0" : "") + n; }

    function draw() {
      var left = Math.max(0, target - Date.now());

      if (!left) {
        label.textContent = "Public alpha is";
        out.innerHTML = "<span>LIVE</span>";
        return;
      }

      var s = Math.floor(left / 1000);
      var d = Math.floor(s / 86400);
      var h = Math.floor((s % 86400) / 3600);
      var m = Math.floor((s % 3600) / 60);
      out.innerHTML = "<span>" + d + "d</span><span>" + pad(h) + "h</span><span>" + pad(m) + "m</span><span>" + pad(s % 60) + "s</span>";
      setTimeout(draw, 1000);
    }

    draw();
  });

  // ---------------------------------------------------------------- Music
  // Opt-in only: nothing plays until the visitor taps the button. The track
  // and position carry over between pages within the same visit.

  var TRACKS = [
    { title: "Welcome to BattleTown", src: "/assets/audio/welcome-to-battletown.mp3" },
    { title: "Choose Your Fighter", src: "/assets/audio/choose-your-fighter.mp3" },
    { title: "Built for Battle", src: "/assets/audio/built-for-battle.mp3" },
    { title: "Winners' Walk", src: "/assets/audio/winners-walk.mp3" }
  ];

  var KEY = "bt-music";
  var music = document.createElement("button");
  music.type = "button";
  music.className = "music";
  music.setAttribute("aria-label", "Play BattleTown music");
  music.innerHTML = '<span class="music-icon"><span class="bars"><i></i><i></i><i></i><i></i></span></span>' +
    '<span class="music-label"><b>Play the soundtrack</b><small>BattleTown Hub music</small></span>';
  document.body.appendChild(music);

  // Phones start with just the icon; bigger screens show the label first.
  if (window.innerWidth <= 820) {
    music.classList.add("is-compact");
    // On a phone the corner sits on top of the hero's Join buttons.
    var heroButtons = document.querySelector(".hero .btn-row");
    if (heroButtons && "IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) {
        music.classList.toggle("is-tucked", entries[0].isIntersecting);
      }).observe(heroButtons);
    }
  } else {
    setTimeout(function () { music.classList.add("is-compact"); }, 6000);
  }

  var audio = new Audio();
  audio.preload = "none";
  audio.volume = 0.45;

  var saved = readSaved();
  var current = saved.track || 0;

  function readSaved() {
    try {
      return JSON.parse(sessionStorage.getItem(KEY) || "{}");
    } catch (ignored) {
      return {};
    }
  }

  function writeSaved(on) {
    try {
      sessionStorage.setItem(KEY, JSON.stringify({ on: on, track: current, time: audio.currentTime || 0 }));
    } catch (ignored) {
      // Storage blocked: music just won't carry over between pages.
    }
  }

  function label(title, sub) {
    music.querySelector("b").textContent = title;
    music.querySelector("small").textContent = sub;
  }

  function play(time) {
    var track = TRACKS[current];

    if (audio.getAttribute("data-src") !== track.src) {
      audio.src = track.src;
      audio.setAttribute("data-src", track.src);
    }

    if (time) {
      audio.currentTime = time;
    }

    return audio.play().then(function () {
      document.dispatchEvent(new Event("bt:music")); // a video with sound goes quiet
      music.classList.add("is-playing");
      music.setAttribute("aria-label", "Pause BattleTown music");
      label(track.title, "Now playing · tap to pause");
      writeSaved(true);
    });
  }

  function pause() {
    audio.pause();
    music.classList.remove("is-playing");
    music.setAttribute("aria-label", "Play BattleTown music");
    label("Play the soundtrack", TRACKS[current].title);
    writeSaved(false);
  }

  music.addEventListener("click", function () {
    if (audio.paused) {
      play().catch(function () {
        label("Couldn't play music", "Tap to try again");
      });
    } else {
      pause();
    }
  });

  document.addEventListener("bt:quiet", function () {
    if (!audio.paused) {
      pause(); // a video asked for sound
    }
  });

  audio.addEventListener("ended", function () {
    current = (current + 1) % TRACKS.length;
    play();
  });

  window.addEventListener("pagehide", function () {
    if (!audio.paused) {
      writeSaved(true);
    }
  });

  // Music was on when the visitor left the last page: try to carry on.
  // Browsers may block this until the next tap, so fall back to a prompt.
  if (saved.on) {
    play(saved.time).catch(function () {
      label("Tap to resume music", TRACKS[current].title);
    });
  }
})();

// Lightbox: a link with data-lightbox="group" opens its picture full screen; arrows and keys step through its group.
(function () {
  "use strict";
  var links = document.querySelectorAll("a[data-lightbox]");
  if (!links.length) {
    return;
  }
  var box = null, group = [], at = 0, lastFocus = null;

  function render() {
    var a = group[at];
    var img = box.querySelector("img");
    img.src = a.getAttribute("href");
    img.alt = (a.querySelector("img") || {}).alt || "";
    box.querySelector("p").textContent = (a.querySelector("span") || {}).textContent || "";
  }

  function close() {
    if (!box) { return; }
    box.classList.remove("is-open");
    var b = box; box = null;
    setTimeout(function () { b.remove(); }, 250);
    document.documentElement.style.overflow = "";
    if (lastFocus) { lastFocus.focus(); }
  }

  function step(d) { at = (at + d + group.length) % group.length; render(); }

  function open(a) {
    lastFocus = a;
    group = Array.prototype.slice.call(document.querySelectorAll('a[data-lightbox="' + a.getAttribute("data-lightbox") + '"]'));
    at = group.indexOf(a);
    box = document.createElement("div");
    box.className = "lightbox";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.innerHTML = '<figure style="margin:0;text-align:center"><img alt=""><p></p></figure>' +
      '<button class="lb-close" type="button" aria-label="Close">×</button>' +
      (group.length > 1 ? '<button class="lb-prev" type="button" aria-label="Previous">‹</button><button class="lb-next" type="button" aria-label="Next">›</button>' : "");
    document.body.appendChild(box);
    render();
    document.documentElement.style.overflow = "hidden";
    requestAnimationFrame(function () { box.classList.add("is-open"); });
    box.addEventListener("click", function (e) {
      if (e.target.closest(".lb-prev")) { step(-1); }
      else if (e.target.closest(".lb-next")) { step(1); }
      else if (!e.target.closest("img")) { close(); }
    });
    box.querySelector(".lb-close").focus();
  }

  Array.prototype.forEach.call(links, function (a) {
    a.addEventListener("click", function (e) {
      if (e.metaKey || e.ctrlKey || e.shiftKey) { return; }
      e.preventDefault();
      open(a);
    });
  });
  document.addEventListener("keydown", function (e) {
    if (!box) { return; }
    if (e.key === "Escape") { close(); }
    if (e.key === "ArrowRight") { step(1); e.stopPropagation(); }
    if (e.key === "ArrowLeft") { step(-1); e.stopPropagation(); }
  }, true);
})();

(function () {
  "use strict";
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // The homepage match video: loads only when it scrolls near, plays muted while on screen,
  // pauses off screen. Phones and data-saver get 720p. Reduced motion: a play button instead of autoplay.
  var watch = document.querySelector("[data-watch]");
  if (watch) {
    var frame = watch.parentNode;
    var playBtn = frame.querySelector(".watch-play");
    var soundBtn = frame.querySelector(".watch-sound");
    var conn = navigator.connection || {};
    var load = function () {
      if (!watch.src) {
        var hd = window.innerWidth * (window.devicePixelRatio || 1) >= 1400 && !conn.saveData;
        watch.src = watch.getAttribute(hd ? "data-hd" : "data-sd");
      }
    };
    var start = function () {
      load();
      var p = watch.play();
      if (p && p.catch) {
        p.catch(function () { playBtn.hidden = false; });
      }
    };
    watch.addEventListener("play", function () { playBtn.hidden = true; frame.classList.add("is-playing"); });
    watch.addEventListener("pause", function () { frame.classList.remove("is-playing"); });
    playBtn.addEventListener("click", start);
    watch.addEventListener("click", function () {
      if (watch.paused) { start(); } else { watch.pause(); playBtn.hidden = false; }
    });
    var setSound = function (on) {
      watch.muted = !on;
      soundBtn.setAttribute("aria-pressed", on ? "true" : "false");
      soundBtn.textContent = on ? "Sound off" : "Sound on";
      if (on) {
        document.dispatchEvent(new Event("bt:quiet"));
        if (watch.paused) { start(); }
      }
    };
    soundBtn.addEventListener("click", function () { setSound(watch.muted); });
    document.addEventListener("bt:music", function () { if (!watch.muted) { setSound(false); } });

    if (reduceMotion || !("IntersectionObserver" in window)) {
      playBtn.hidden = false;
    } else {
      new IntersectionObserver(function (entries) {
        var e = entries[0];
        if (e.intersectionRatio >= 0.35) {
          start();
        } else if (!watch.paused) {
          watch.pause();
        }
      }, { threshold: [0, 0.35] }).observe(frame);
    }
  }
})();
