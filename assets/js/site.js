// BattleTown website: shared effects and helpers for every page.
window.BT_READY = true; // the head's safety net keeps content visible if this file never runs
// "Pause motion" (the hero button): the slideshow, ticker and embers stop; remembered on this device.
window.BT_PAUSED = (function () { try { return localStorage.getItem("bt-motion-paused") === "1"; } catch (e) { return false; } })();
(function () {
  "use strict";

  var config = window.BT_CONFIG || {};
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  // ---------------------------------------------------------------- Copy buttons
  // <button class="copy-btn" data-copy="text">

  var announcer = document.createElement("div");
  announcer.className = "sr-only";
  announcer.setAttribute("role", "status");
  document.body.appendChild(announcer);
  window.BT_ANNOUNCE = function (text) { announcer.textContent = ""; setTimeout(function () { announcer.textContent = text; }, 50); };

  document.querySelectorAll("[data-copy]").forEach(function (button) {
    var label = button.textContent;

    button.addEventListener("click", function () {
      copyText(button.getAttribute("data-copy")).then(function () {
        window.BT_ANNOUNCE("Copied " + button.getAttribute("data-copy"));
        button.textContent = "Copied!";
        button.classList.add("copied");
        burst(button);
        setTimeout(function () {
          button.textContent = label;
          button.classList.remove("copied");
        }, 1800);
      }).catch(function () {
        // Copying is blocked: select the address, so a long press can copy it.
        var code = button.parentNode.querySelector("code");
        if (code) {
          window.getSelection().selectAllChildren(code);
        }
        window.BT_ANNOUNCE("Couldn't copy. The address is " + button.getAttribute("data-copy"));
      });
    });
  });

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      // The browsers inside Instagram and TikTok can refuse this, so the older way gets a try too.
      return navigator.clipboard.writeText(text).catch(function () { return copyOldWay(text); });
    }
    return copyOldWay(text);
  }

  function copyOldWay(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "absolute";
    area.style.left = "-9999px";
    document.body.appendChild(area);
    area.select();
    var copied = document.execCommand("copy");
    document.body.removeChild(area);
    return copied ? Promise.resolve() : Promise.reject(new Error("copy blocked"));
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

    document.addEventListener("bt:motion", function () {
      if (!window.BT_PAUSED && running) {
        requestAnimationFrame(tick);
      }
    });

    function tick() {
      if (!running || document.hidden || window.BT_PAUSED) {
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

    // Slides load one ahead of the one showing (not all at once), and the show only moves on to a slide that has
    // finished loading. It pauses while the hero is off screen, so nothing downloads for a slideshow nobody sees.
    function prime(i) {
      var img = images[i % images.length];
      if (img.dataset.srcset) {
        img.srcset = img.dataset.srcset;
        img.removeAttribute("data-srcset");
      }
      if (img.dataset.src) {
        img.src = img.dataset.src;
        img.removeAttribute("data-src");
      }
      return img;
    }
    var visible = true;
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) { visible = entries[0].isIntersecting; }).observe(box);
    }
    function start() { prime(1); }
    if (document.readyState === "complete") {
      start();
    } else {
      window.addEventListener("load", start);
    }

    setInterval(function () {
      var next = images[(index + 1) % images.length];
      if (!visible || document.hidden || window.BT_PAUSED || !(next.complete && next.naturalWidth)) {
        return; // wait for it
      }
      images[index].classList.remove("is-on");
      index = (index + 1) % images.length;
      images[index].classList.add("is-on");
      prime(index + 1);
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
    // dead and "online" invites a join that bounces. The page
    // itself says when to come back.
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

  // Phones start with just the icon; bigger screens show the label first.
  if (window.innerWidth <= 820) {
    music.classList.add("is-compact");
    // On a phone the corner sits on top of the hero's Join buttons.
    var heroButtons = document.querySelector(".hero .btn-row");
    if (heroButtons && "IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) {
        music.classList.toggle("is-tucked", entries[0].isIntersecting);
        document.documentElement.classList.toggle("hero-buttons", entries[0].isIntersecting);
      }).observe(heroButtons);
    }
  } else {
    setTimeout(function () { music.classList.add("is-compact"); }, 6000);
  }
  document.body.appendChild(music); // after its size is set, so phones never see it shrink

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
    box.setAttribute("aria-label", "Photo viewer");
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
    if (e.key === "Tab") {
      var stops = box.querySelectorAll("button");
      var first = stops[0], last = stops[stops.length - 1];
      if (e.shiftKey && document.activeElement === first) { last.focus(); e.preventDefault(); }
      else if (!e.shiftKey && document.activeElement === last) { first.focus(); e.preventDefault(); }
      else if (!box.contains(document.activeElement)) { first.focus(); e.preventDefault(); }
    }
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

// Phones: the game is on a computer, so the address needs sending there (AirDrop, Messages, an email to yourself).
(function () {
  "use strict";
  if (!navigator.share || !window.matchMedia("(hover: none) and (pointer: coarse)").matches) { return; }
  document.querySelectorAll("[data-send-pc]").forEach(function (button) {
    button.hidden = false;
    button.addEventListener("click", function () {
      var invite = location.pathname.indexOf("/vs/") === 0;
      navigator.share({
        title: "BattleTown",
        text: "Minecraft Java server: play.battletown.store",
        url: invite ? location.href : location.origin + "/#join"
      }).catch(function () { /* closed the sheet */ });
    });
  });
})();

// Deferred backgrounds: <div data-bg-style="background-image: ..."> gets its style when it comes near the screen.
(function () {
  "use strict";
  var els = document.querySelectorAll("[data-bg-style]");
  var small = window.innerWidth <= 700;
  var apply = function (el) {
    el.setAttribute("style", (small && el.getAttribute("data-bg-phone")) || el.getAttribute("data-bg-style"));
    el.removeAttribute("data-bg-style");
  };
  if (!("IntersectionObserver" in window)) { els.forEach(apply); return; }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) { if (e.isIntersecting) { apply(e.target); io.unobserve(e.target); } });
  }, { rootMargin: "800px 0px" });
  els.forEach(function (el) { io.observe(el); });
})();

// Motion: the interactive layer. Every effect checks reduced motion and pointer type, and none blocks content.
(function () {
  "use strict";
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var fine = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  // ---------------------------------------------------------------- Count-up numbers
  // .feature .big with digits counts up the first time it shows: "16", "$1,000", "1 → 100".
  function countUp(el) {
    var text = el.textContent;
    var m = text.match(/^(.*?)([\d,]+)(\D*)$/);
    if (!m || reduce) { return; }
    var end = parseInt(m[2].replace(/,/g, ""), 10);
    if (!end || end < 2) { return; }
    var comma = m[2].indexOf(",") >= 0;
    var t0 = null;
    var fmt = function (n) { return comma ? n.toLocaleString("en-US") : String(n); };
    el.textContent = m[1] + fmt(0) + m[3];
    requestAnimationFrame(function step(t) {
      t0 = t0 || t;
      var k = Math.min(1, (t - t0) / 1300);
      var e = 1 - Math.pow(1 - k, 4);
      el.textContent = m[1] + fmt(Math.round(end * e)) + m[3];
      if (k < 1) { requestAnimationFrame(step); }
    });
  }
  if ("IntersectionObserver" in window) {
    var counter = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { countUp(e.target); counter.unobserve(e.target); }
      });
    }, { threshold: 0.6 });
    document.querySelectorAll(".feature .big, .mode-tile .big").forEach(function (el) { counter.observe(el); });
  }

  // ---------------------------------------------------------------- Class rail: arrows and drag
  document.querySelectorAll("[data-rail]").forEach(function (rail) {
    var wrap = rail.parentNode;
    var prev = wrap.querySelector(".rail-prev");
    var next = wrap.querySelector(".rail-next");
    var update = function () {
      var max = rail.scrollWidth - rail.clientWidth - 4;
      if (prev) { prev.disabled = rail.scrollLeft <= 4; }
      if (next) { next.disabled = rail.scrollLeft >= max; }
      wrap.classList.toggle("at-start", rail.scrollLeft <= 4);
      wrap.classList.toggle("at-end", rail.scrollLeft >= max);
    };
    var page = function (dir) {
      rail.scrollBy({ left: dir * rail.clientWidth * 0.8, behavior: reduce ? "auto" : "smooth" });
    };
    if (prev) { prev.addEventListener("click", function () { page(-1); }); }
    if (next) { next.addEventListener("click", function () { page(1); }); }
    rail.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();

    if (!fine) { return; }
    var down = false, moved = 0, startX = 0, startLeft = 0, lastX = 0, vel = 0, lastT = 0;
    rail.addEventListener("pointerdown", function (e) {
      if (e.button !== 0) { return; }
      down = true; moved = 0; startX = lastX = e.clientX; startLeft = rail.scrollLeft; vel = 0; lastT = performance.now();
    });
    window.addEventListener("pointermove", function (e) {
      if (!down) { return; }
      var dx = e.clientX - startX;
      moved = Math.max(moved, Math.abs(dx));
      if (moved > 6) {
        rail.classList.add("is-dragging");
        rail.scrollLeft = startLeft - dx;
        var now = performance.now();
        vel = (e.clientX - lastX) / Math.max(1, now - lastT);
        lastX = e.clientX; lastT = now;
      }
    });
    window.addEventListener("pointerup", function () {
      if (!down) { return; }
      down = false;
      if (moved > 6) {
        // A flick carries on a little, then snapping takes over again.
        rail.scrollBy({ left: -vel * 260, behavior: "smooth" });
        setTimeout(function () { rail.classList.remove("is-dragging"); }, 380);
      }
    });
    rail.addEventListener("click", function (e) {
      if (moved > 6) { e.preventDefault(); e.stopPropagation(); }
    }, true);
  });

  if (reduce) {
    return; // everything below is pure motion
  }

  // ---------------------------------------------------------------- Pixel block break on buttons
  // Clicking a button knocks loose a handful of little blocks that tumble and fall, like breaking one in game.
  var PALETTES = {
    gold: ["#ffe9a8", "#ffd45c", "#f5b82e", "#c98a12", "#8a5a12"],
    discord: ["#c9d0ff", "#8c9bff", "#5865f2", "#3c45a5"]
  };
  function breakBlocks(x, y, palette) {
    for (var i = 0; i < 14; i++) {
      var b = document.createElement("span");
      var size = 5 + Math.round(Math.random() * 5);
      b.className = "block-bit";
      b.style.cssText = "left:" + x + "px;top:" + y + "px;width:" + size + "px;height:" + size + "px;background:" +
        palette[i % palette.length] + ";";
      document.body.appendChild(b);
      var vx = (Math.random() - 0.5) * 220;
      var vy = -120 - Math.random() * 160;
      var spin = (Math.random() - 0.5) * 540;
      var frames = [];
      for (var f = 0; f <= 10; f++) {
        var t = f / 10 * 0.9;
        frames.push({
          transform: "translate(" + (vx * t - size / 2).toFixed(1) + "px," + (vy * t + 520 * t * t - size / 2).toFixed(1) + "px) rotate(" + (spin * t).toFixed(0) + "deg)",
          opacity: f < 7 ? 1 : 1 - (f - 6) / 4
        });
      }
      b.animate(frames, { duration: 900, easing: "linear" }).onfinish = (function (el) { return function () { el.remove(); }; })(b);
    }
  }
  document.addEventListener("click", function (e) {
    var btn = e.target.closest && e.target.closest(".btn, .nav-cta, .rail-btn");
    if (!btn) { return; }
    var x = e.clientX, y = e.clientY;
    if (!x && !y) { var r = btn.getBoundingClientRect(); x = r.left + r.width / 2; y = r.top + r.height / 2; }
    breakBlocks(x, y, btn.classList.contains("btn-discord") ? PALETTES.discord : PALETTES.gold);
  });

  // ---------------------------------------------------------------- Ticker follows the scroll
  // Scrolling speeds the ticker up; scrolling back up runs it backwards for a moment.
  var track = document.querySelector(".ticker-track");
  var tickerAnim = track && track.getAnimations ? track.getAnimations()[0] : null;
  var lastY = window.scrollY, boost = 0;

  // ---------------------------------------------------------------- Hero depth and exit
  var hero = document.querySelector(".hero");
  var px = 0, py = 0, tx = 0, ty = 0;
  if (hero && fine) {
    hero.addEventListener("pointermove", function (e) {
      tx = e.clientX / window.innerWidth - 0.5;
      ty = e.clientY / window.innerHeight - 0.5;
    });
    hero.addEventListener("pointerleave", function () { tx = 0; ty = 0; });
  }

  // ---------------------------------------------------------------- The block grid lights up under the cursor
  var cx = -999, cy = -999, gx = -999, gy = -999, light = null;
  if (fine) {
    light = document.createElement("div");
    light.className = "grid-light";
    light.setAttribute("aria-hidden", "true");
    document.body.appendChild(light);
    window.addEventListener("pointermove", function (e) { cx = e.clientX; cy = e.clientY; if (gx < -900) { gx = cx; gy = cy; } }, { passive: true });
    document.addEventListener("pointerleave", function () { cx = cy = -999; });
  }

  // ---------------------------------------------------------------- Magnetic buttons
  if (fine) {
    document.querySelectorAll(".btn").forEach(function (btn) {
      btn.addEventListener("pointermove", function (e) {
        var r = btn.getBoundingClientRect();
        var dx = (e.clientX - (r.left + r.width / 2)) / r.width;
        var dy = (e.clientY - (r.top + r.height / 2)) / r.height;
        btn.style.setProperty("--mgx", (dx * 10).toFixed(1) + "px");
        btn.style.setProperty("--mgy", (dy * 8).toFixed(1) + "px");
      });
      btn.addEventListener("pointerleave", function () {
        btn.style.setProperty("--mgx", "0px");
        btn.style.setProperty("--mgy", "0px");
      });
    });
  }

  // One frame loop drives the smooth (eased) values. It writes a value only when it has moved, and only to the
  // element that uses it, so an idle page does no style work.
  var last = {};
  function put(el, name, value) {
    var key = name + (el === hero ? "h" : "l");
    if (last[key] !== value) { last[key] = value; el.style.setProperty(name, value); }
  }
  var running = false, still = 0;
  function kick() {
    still = 0;
    if (!running) { running = true; requestAnimationFrame(frame); }
  }
  window.addEventListener("scroll", kick, { passive: true });
  window.addEventListener("pointermove", kick, { passive: true });
  function frame() {
    var y = window.scrollY;
    var dy = y - lastY;
    lastY = y;
    if (tickerAnim && !window.BT_PAUSED) {
      boost += (dy * 0.06 - boost) * 0.08;
      var rate = 1 + boost;
      if (Math.abs(rate) < 0.25) { rate = rate < 0 ? -0.25 : 0.25; }
      rate = Math.round(Math.max(-6, Math.min(8, rate)) * 20) / 20;
      if (tickerAnim.playbackRate !== rate) { tickerAnim.playbackRate = rate; }
    }
    if (hero) {
      px += (tx - px) * 0.06;
      py += (ty - py) * 0.06;
      var h = hero.offsetHeight || 1;
      var exit = Math.min(1, Math.max(0, y / h));
      if (exit < 1 || last["--exith"] !== "1.000") {
        put(hero, "--px", px.toFixed(3));
        put(hero, "--py", py.toFixed(3));
        put(hero, "--exit", exit.toFixed(3));
      }
    }
    if (light && cx > -900) {
      gx += (cx - gx) * 0.18;
      gy += (cy - gy) * 0.18;
      put(light, "--gx", Math.round(gx) + "px");
      put(light, "--gy", Math.round(gy) + "px");
    }
    var settled = Math.abs(boost) < 0.01 && Math.abs(tx - px) < 0.001 && Math.abs(ty - py) < 0.001 &&
      (cx < -900 || (Math.abs(cx - gx) < 0.5 && Math.abs(cy - gy) < 0.5));
    still = settled && dy === 0 ? still + 1 : 0;
    if (still > 30) { running = false; return; } // asleep until the next scroll or pointer move
    requestAnimationFrame(frame);
  }
  kick();
})();

// The Blockling: an opt-in mini game. A tiny crowned block sleeps in a bed in the corner. Click the bed and it wakes,
// follows your cursor and collects BattleBucks; dodge the TNT. Click the bed again (or press Esc) and it goes home to
// sleep. Asleep it costs nothing: no loop runs. Awake it is one small sprite and at most five pickups, never in the
// way of a click (pointer-events: none).
(function () {
  "use strict";
  var store = window.localStorage, session = window.sessionStorage;
  function get(s, k) { try { return s.getItem(k); } catch (e) { return null; } }
  function set(s, k, v) { try { s.setItem(k, v); } catch (e) { /* storage blocked: the game just won't remember */ } }
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var R = function (x, y, w, h, c) { return '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" fill="' + c + '"/>'; };
  var SPRITE = '<svg viewBox="0 0 12 13" shape-rendering="crispEdges" aria-hidden="true">' +
    R(2, 1, 1, 2, "#ffd45c") + R(5, 0, 2, 3, "#ffd45c") + R(9, 1, 1, 2, "#ffd45c") + R(2, 3, 8, 1, "#ffd45c") + R(5, 3, 2, 1, "#e0313a") +
    R(1, 4, 10, 8, "#f5b82e") + R(1, 4, 10, 1, "#ffe9a8") + R(1, 5, 1, 6, "#ffd45c") + R(10, 4, 1, 8, "#c98a12") + R(1, 11, 10, 1, "#8a5a12") +
    '<g class="bl-eyes">' + R(3, 6, 2, 2, "#1a1206") + R(7, 6, 2, 2, "#1a1206") + R(3, 6, 1, 1, "#fff") + R(7, 6, 1, 1, "#fff") + '</g>' +
    R(2, 8, 1, 1, "#ff9a6a") + R(9, 8, 1, 1, "#ff9a6a") + R(5, 9, 2, 1, "#8a5a12") + '</svg>';
  var BED = '<svg viewBox="0 0 20 14" shape-rendering="crispEdges" aria-hidden="true">' +
    R(0, 2, 2, 10, "#7a4a22") + R(0, 2, 2, 1, "#9a6232") + R(18, 6, 2, 6, "#7a4a22") + R(18, 6, 2, 1, "#9a6232") +
    R(2, 8, 16, 2, "#ececec") + R(2, 10, 16, 1, "#5b3518") + R(0, 12, 2, 2, "#5b3518") + R(18, 12, 2, 2, "#5b3518") +
    R(2, 6, 5, 2, "#ffffff") +
    '<g class="bl-sleeper">' + R(3, 3, 5, 4, "#f5b82e") + R(3, 3, 5, 1, "#ffe9a8") + R(3, 2, 5, 1, "#ffd45c") + R(3, 1, 1, 1, "#ffd45c") +
    R(5, 0, 1, 2, "#ffd45c") + R(7, 1, 1, 1, "#ffd45c") + R(5, 2, 1, 1, "#e0313a") + R(4, 5, 1, 1, "#1a1206") + R(6, 5, 1, 1, "#1a1206") + '</g>' +
    R(8, 6, 10, 3, "#c62f3a") + R(8, 6, 10, 1, "#e0484f") + '</svg>';

  var bed = document.createElement("button");
  bed.type = "button";
  bed.className = "bl-bed";
  bed.innerHTML = BED + '<span class="bl-z" aria-hidden="true"><i>z</i><i>z</i><i>Z</i></span><span class="bl-tip">Wake me up!</span>';
  var hud = document.createElement("div");
  hud.className = "bl-hud";
  hud.setAttribute("aria-hidden", "true");
  hud.innerHTML = '<b class="bl-score">$0</b><i class="bl-combo"></i><small class="bl-best"></small>';
  var buddy = document.createElement("div");
  buddy.className = "bl-buddy";
  buddy.setAttribute("aria-hidden", "true");
  buddy.innerHTML = '<div class="bl-body">' + SPRITE + '</div>';
  document.body.appendChild(bed);
  document.body.appendChild(hud);
  document.body.appendChild(buddy);
  var body = buddy.firstChild;
  var scoreEl = hud.querySelector(".bl-score"), comboEl = hud.querySelector(".bl-combo"), bestEl = hud.querySelector(".bl-best");

  var awake = false, going = false, running = false;
  var x = 0, y = 0, tx = window.innerWidth * 0.7, ty = window.innerHeight * 0.6, face = 1, lastT = 0;
  var score = parseInt(get(session, "bt-blockling-score"), 10) || 0;
  var best = parseInt(get(store, "bt-blockling-best"), 10) || 0;
  var combo = 0, lastPick = 0, nextCoin = 0, nextTnt = 0;
  var items = [];

  function label() {
    bed.setAttribute("aria-pressed", awake ? "true" : "false");
    bed.setAttribute("aria-label", awake ? "Put the Blockling to bed (stops the mini game)" : "Wake the Blockling: a mini game that follows your cursor");
    bed.title = awake ? "Put me to bed (Esc)" : "Wake the Blockling";
  }
  function showScore() {
    scoreEl.textContent = "$" + score;
    comboEl.textContent = combo > 1 ? "×" + combo : "";
    bestEl.textContent = "Best $" + best;
  }
  function bedPoint() {
    var r = bed.getBoundingClientRect();
    return { x: r.left + r.width * 0.32, y: r.top + r.height * 0.3 };
  }
  function pop(px, py, text, cls) {
    var p = document.createElement("span");
    p.className = "bl-pop " + (cls || "");
    p.textContent = text;
    p.style.left = px + "px";
    p.style.top = py + "px";
    document.body.appendChild(p);
    p.animate([{ transform: "translate(-50%,-50%)", opacity: 1 }, { transform: "translate(-50%,-160%)", opacity: 0 }],
      { duration: 800, easing: "cubic-bezier(.16,1,.3,1)" }).onfinish = function () { p.remove(); };
  }
  function spawn(kind) {
    var el = document.createElement("span");
    el.className = "bl-item bl-" + kind;
    if (kind === "tnt") { el.innerHTML = "<b>TNT</b>"; }
    var w = window.innerWidth, h = window.innerHeight, ix, iy, tries = 0;
    do {
      ix = 40 + Math.random() * (w - 80);
      iy = 100 + Math.random() * (h - 180);
      tries++;
    } while (tries < 8 && Math.hypot(ix - x, iy - y) < 160);
    el.style.left = ix + "px";
    el.style.top = iy + "px";
    document.body.appendChild(el);
    items.push({ el: el, kind: kind, x: ix, y: iy, born: performance.now(), life: kind === "tnt" ? 6500 : 9000 });
  }
  function clearItems() {
    items.forEach(function (it) { it.el.remove(); });
    items = [];
  }
  function boom(it) {
    for (var i = 0; i < 10; i++) {
      var b = document.createElement("span");
      b.className = "bl-bit";
      b.style.left = it.x + "px";
      b.style.top = it.y + "px";
      b.style.background = ["#e0313a", "#ffd45c", "#3a3a3a", "#f5f5f5"][i % 4];
      document.body.appendChild(b);
      var a = Math.random() * Math.PI * 2, d = 30 + Math.random() * 60;
      b.animate([{ transform: "translate(-50%,-50%)", opacity: 1 },
        { transform: "translate(" + (Math.cos(a) * d - 4) + "px," + (Math.sin(a) * d - 4) + "px) rotate(" + (Math.random() * 300) + "deg)", opacity: 0 }],
        { duration: 650, easing: "cubic-bezier(.16,1,.3,1)" }).onfinish = (function (n) { return function () { n.remove(); }; })(b);
    }
    var lost = Math.min(score, 5);
    score -= lost;
    combo = 0;
    pop(it.x, it.y - 10, lost ? "BOOM! −$" + lost : "BOOM!", "is-boom");
    var dx = x - it.x || 1, dy = y - it.y || 1, n = Math.hypot(dx, dy);
    x += dx / n * 70; y += dy / n * 70;
    if (!reduce) { buddy.classList.remove("is-hit"); void buddy.offsetWidth; buddy.classList.add("is-hit"); }
  }

  function loop(t) {
    if (!running) { return; }
    var dt = Math.min(50, t - (lastT || t));
    lastT = t;
    var gx = tx, gy = ty;
    if (going) { var bp = bedPoint(); gx = bp.x; gy = bp.y; }
    var k = 1 - Math.exp(-dt * (going ? 0.008 : 0.0055));
    var dx = gx - x, dy = gy - y;
    x += dx * k; y += dy * k;
    if (dx > 3) { face = 1; } else if (dx < -3) { face = -1; }
    var speed = Math.hypot(dx, dy) * k;
    var hop = speed > 0.4 && !reduce ? Math.abs(Math.sin(t * 0.018)) * 6 : 0;
    var squash = speed > 0.4 && !reduce ? 1 + Math.sin(t * 0.036) * 0.06 : 1;
    buddy.style.transform = "translate3d(" + x.toFixed(1) + "px," + (y - hop).toFixed(1) + "px,0)";
    body.style.transform = "scale(" + (face * (2 - squash)).toFixed(3) + "," + squash.toFixed(3) + ")";

    if (going) {
      if (Math.hypot(dx, dy) < 10) { tuckIn(); }
      requestAnimationFrame(loop);
      return;
    }

    if (t > nextCoin && items.filter(function (i) { return i.kind !== "tnt"; }).length < 4) {
      spawn(Math.random() < 0.12 ? "gem" : "coin");
      nextCoin = t + 1400 + Math.random() * 1800;
    }
    if (t > nextTnt) {
      if (nextTnt) { spawn("tnt"); }
      nextTnt = t + 14000 + Math.random() * 9000;
    }
    for (var i = items.length - 1; i >= 0; i--) {
      var it = items[i], age = t - it.born;
      if (Math.hypot(it.x - x, it.y - y) < (it.kind === "tnt" ? 26 : 24)) {
        it.el.remove();
        items.splice(i, 1);
        if (it.kind === "tnt") {
          boom(it);
        } else {
          combo = t - lastPick < 1800 ? Math.min(5, combo + 1) : 1;
          lastPick = t;
          var gain = (it.kind === "gem" ? 5 : 1) * combo;
          score += gain;
          pop(it.x, it.y, "+$" + gain + (combo > 1 ? " ×" + combo : ""), it.kind === "gem" ? "is-gem" : "");
        }
        if (score > best) { best = score; set(store, "bt-blockling-best", String(best)); }
        set(session, "bt-blockling-score", String(score));
        showScore();
      } else if (age > it.life) {
        it.el.remove();
        items.splice(i, 1);
      } else if (age > it.life - 2000 && !it.fading) {
        it.fading = true;
        it.el.classList.add("is-fading");
      }
    }
    if (combo > 1 && t - lastPick > 1800) { combo = 0; showScore(); }
    requestAnimationFrame(loop);
  }

  function wake(silent) {
    awake = true; going = false;
    var bp = bedPoint();
    x = bp.x; y = bp.y;
    document.documentElement.classList.add("bl-awake");
    buddy.classList.add("is-on");
    if (!silent) { set(store, "bt-blockling", "1"); }
    set(store, "bt-blockling-met", "1");
    nextCoin = 0; nextTnt = 0; combo = 0;
    showScore();
    label();
    if (!running) { running = true; lastT = 0; requestAnimationFrame(loop); }
  }
  function sleep() {
    awake = false; going = true;
    clearItems();
    set(store, "bt-blockling", "0");
    label();
  }
  function tuckIn() {
    going = false; running = false;
    buddy.classList.remove("is-on");
    document.documentElement.classList.remove("bl-awake");
    combo = 0;
  }

  bed.addEventListener("click", function () { if (awake) { sleep(); } else { wake(); } });
  window.addEventListener("keydown", function (e) { if (e.key === "Escape" && awake) { sleep(); } });
  window.addEventListener("pointermove", function (e) { tx = e.clientX + 22; ty = e.clientY + 26; }, { passive: true });
  window.addEventListener("pointerdown", function (e) { tx = e.clientX + 22; ty = e.clientY + 26; }, { passive: true });

  label();
  showScore();
  if (get(store, "bt-blockling") === "1") {
    wake(true);
  } else if (!get(store, "bt-blockling-met")) {
    // A first-time visitor hears about it once, a few seconds in.
    setTimeout(function () {
      if (awake) { return; }
      set(store, "bt-blockling-met", "1"); // the bubble shows once per browser, not on every page
      bed.classList.add("show-tip");
      setTimeout(function () { bed.classList.remove("show-tip"); }, 5000);
    }, 4500);
  }
})();

(function () {
  "use strict";
  // The hero's "Pause motion" button: one switch for everything that moves on its own (WCAG 2.2.2).
  var button = document.querySelector("[data-motion-toggle]");
  if (!button) {
    return;
  }
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    button.hidden = true; // nothing moves on its own already
    return;
  }
  function show() {
    var paused = !!window.BT_PAUSED;
    button.setAttribute("aria-pressed", paused ? "true" : "false");
    button.textContent = paused ? "Play motion" : "Pause motion";
    document.documentElement.classList.toggle("motion-paused", paused);
    var track = document.querySelector(".ticker-track");
    var anim = track && track.getAnimations ? track.getAnimations()[0] : null;
    if (anim) {
      if (paused) { anim.pause(); } else { anim.playbackRate = 1; anim.play(); }
    }
  }
  button.addEventListener("click", function () {
    window.BT_PAUSED = !window.BT_PAUSED;
    try { localStorage.setItem("bt-motion-paused", window.BT_PAUSED ? "1" : "0"); } catch (e) {}
    show();
    document.dispatchEvent(new Event("bt:motion"));
  });
  show();
})();
