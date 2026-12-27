// BattleTown web store (phase 2): Tebex Headless.
//
// Lists the Tebex packages, keeps a basket, and hands checkout to Tebex
// (pay.tebex.io). Tebex is the merchant of record: card details never
// touch this site. Only the PUBLIC webstore token is used here.
//
// Flow: the player types their Minecraft name -> we create a Tebex basket
// for that name -> packages are added one at a time -> CHECKOUT opens the
// basket's Tebex checkout link. Tebex then runs the same package commands
// as an in-game purchase, so delivery is unchanged.
(function () {
  "use strict";

  var config = window.BT_CONFIG || {};
  var token = config.tebexWebstoreToken;
  var app = document.getElementById("store-app");
  var soon = document.getElementById("store-coming-soon");

  if (!token || !app) {
    return;
  }

  var API = "https://headless.tebex.io/api";
  var ACCOUNT = API + "/accounts/" + encodeURIComponent(token);
  var SAVED = "bt-store-basket";
  var NAME_RULE = /^[A-Za-z0-9_]{3,16}$/;

  // Display names for Tebex categories, where the game words differ.
  var CATEGORY_NAMES = { "Battle Bucks": "BattleBucks" };

  // Banner art for the categories that have painted title art (the
  // heading stays for screen readers). Bundles have none: their shelf is a
  // big feature card built from the bundle's own picture.
  var CATEGORY_ART = {
    "Battle Bucks": "/assets/img/art/cat-bucks",
    "XP Boosts": "/assets/img/art/cat-xp",
    "Collections": "/assets/img/art/cat-collections"
  };

  // Web-sized copies of the Tebex pictures (tools/store-art.py), by Tebex URL.
  var ART = {};
  try {
    ART = JSON.parse((document.getElementById("store-art") || {}).textContent || "{}");
  } catch (ignored) {
    ART = {};
  }

  var state = {
    categories: [],
    username: "",
    basket: null,
    busy: false
  };

  app.hidden = false;
  if (soon) {
    soon.hidden = true;
  }

  var els = {
    nameForm: app.querySelector("#store-name-form"),
    nameInput: app.querySelector("#store-name"),
    nameStatus: app.querySelector("#store-name-status"),
    catNav: app.querySelector("#store-cats"),
    shelves: app.querySelector("#store-shelves"),
    basketList: app.querySelector("#basket-items"),
    basketTotal: app.querySelector("#basket-total"),
    basketNote: app.querySelector("#basket-note"),
    checkout: app.querySelector("#basket-checkout"),
    message: app.querySelector("#store-message"),
    head: app.querySelector("#store-head"),
    count: app.querySelector("#basket-count"),
    save: app.querySelector("#basket-save"),
    dialog: app.querySelector("#product-dialog"),
    deal: document.getElementById("store-deal"),
    basket: app.querySelector("#basket"),
    basketBar: app.querySelector("#basket-bar")
  };

  // ---------------------------------------------------------------- API

  function request(method, url, body) {
    var options = { method: method, headers: { "Accept": "application/json" } };

    if (body) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }

    return fetch(url, options).then(function (response) {
      return response.json().catch(function () { return {}; }).then(function (json) {
        if (!response.ok) {
          var error = new Error(json.title || json.detail || ("HTTP " + response.status));
          error.status = response.status;
          throw error;
        }
        return json;
      });
    });
  }

  function loadCategories() {
    return request("GET", ACCOUNT + "/categories?includePackages=1").then(function (json) {
      state.categories = (json.data || [])
        .filter(function (category) { return (category.packages || []).length > 0; })
        .sort(byOrder);
      state.categories.forEach(function (category) {
        category.packages.sort(byOrder);
        category.packages.forEach(withoutEndedSale);
      });
    });
  }

  function createBasket(username) {
    var here = location.origin;

    return request("POST", ACCOUNT + "/baskets", {
      username: username,
      complete_url: here + "/store/thanks/",
      cancel_url: here + "/store/",
      complete_auto_redirect: true
    }).then(function (json) {
      return json.data;
    });
  }

  function fetchBasket(ident) {
    return request("GET", ACCOUNT + "/baskets/" + encodeURIComponent(ident)).then(function (json) {
      return json.data;
    });
  }

  function addPackage(ident, packageId) {
    return request("POST", API + "/baskets/" + encodeURIComponent(ident) + "/packages", {
      package_id: String(packageId),
      quantity: 1
    }).then(function (json) {
      return json.data;
    });
  }

  function removePackage(ident, packageId) {
    return request("POST", API + "/baskets/" + encodeURIComponent(ident) + "/packages/remove", {
      package_id: String(packageId)
    }).then(function (json) {
      return json.data;
    });
  }

  // ---------------------------------------------------------------- Saved basket

  function save() {
    try {
      if (state.basket) {
        localStorage.setItem(SAVED, JSON.stringify({ ident: state.basket.ident, username: state.username }));
      } else if (state.username) {
        localStorage.setItem(SAVED, JSON.stringify({ username: state.username }));
      } else {
        localStorage.removeItem(SAVED);
      }
    } catch (ignored) {
      // Private mode or blocked storage: the basket just won't survive a reload.
    }
  }

  function restore() {
    var saved = null;

    try {
      saved = JSON.parse(localStorage.getItem(SAVED) || "null");
    } catch (ignored) {
      saved = null;
    }

    if (!saved || !saved.username) {
      return Promise.resolve();
    }

    state.username = saved.username;
    els.nameInput.value = saved.username;

    if (!saved.ident) {
      return Promise.resolve();
    }

    return fetchBasket(saved.ident).then(function (basket) {
      if (basket && !basket.complete) {
        state.basket = basket;
      }
    }).catch(function () {
      // Expired or unknown basket: start fresh on the next add.
      state.basket = null;
    });
  }

  // ---------------------------------------------------------------- Actions

  function setName(event) {
    event.preventDefault();
    var name = els.nameInput.value.trim();

    if (!NAME_RULE.test(name)) {
      nameStatus("That doesn't look like a Minecraft name: 3 to 16 letters, numbers or _.", true);
      return;
    }

    if (name === state.username && state.basket) {
      nameStatus("Buying for " + name + ".", false);
      return;
    }

    busy(true);
    createBasket(name).then(function (basket) {
      state.username = basket.username || name;
      state.basket = basket;
      els.nameInput.value = state.username;
      nameStatus("Buying for " + state.username + ".", false);
      save();
      render();
    }).catch(function (error) {
      if (error.status === 404) {
        nameStatus("We couldn't find the Minecraft account \"" + name + "\". Check the spelling.", true);
      } else {
        nameStatus("Something went wrong. Please try again.", true);
      }
    }).then(function () {
      busy(false);
    });
  }

  function add(packageId, from) {
    if (!state.username) {
      nameStatus("Type your Minecraft name first, so we know who to deliver to.", true);
      if (els.dialog.open) {
        els.dialog.close();
      }
      els.nameInput.scrollIntoView({ behavior: "smooth", block: "center" });
      els.nameInput.focus({ preventScroll: true });
      return;
    }

    if (from) {
      from.textContent = "Adding";
    }
    busy(true);
    var ready = state.basket ? Promise.resolve(state.basket) : createBasket(state.username);

    ready.then(function (basket) {
      state.basket = basket;
      return addPackage(basket.ident, packageId);
    }).catch(function (error) {
      // The basket may have expired. Make a new one for the same name and retry once.
      if (error.status === 422 || error.status === 404) {
        return createBasket(state.username).then(function (basket) {
          state.basket = basket;
          return addPackage(basket.ident, packageId);
        });
      }
      throw error;
    }).then(function (basket) {
      state.basket = basket;
      save();
      message("");
      if (els.dialog.open && from && els.dialog.contains(from)) {
        els.dialog.close();
        from = null;
      }
      render();
      celebrate(from);
    }).catch(function (error) {
      message("Couldn't add that: " + error.message, true);
      syncButtons();
    }).then(function () {
      busy(false);
    });
  }

  function remove(packageId) {
    busy(true);
    removePackage(state.basket.ident, packageId).then(function (basket) {
      state.basket = basket;
      save();
      render();
    }).catch(function (error) {
      message("Couldn't remove that: " + error.message, true);
    }).then(function () {
      busy(false);
    });
  }

  function checkout() {
    var link = state.basket && state.basket.links && state.basket.links.checkout;

    if (!link) {
      message("Your basket is empty.", true);
      return;
    }

    location.href = link;
  }

  // ---------------------------------------------------------------- Rendering

  // ---------------------------------------------------------------- Rendering

  function render() {
    if (!state.built) {
      buildShelves();
      state.built = true;
    }
    syncButtons();
    renderHead();
    renderBasket();
  }

  // What kind of shelf a Tebex category is, from its name.
  function kindOf(category) {
    var name = category.name || "";
    if (/bundle|deal/i.test(name)) { return "bundle"; }
    if (/bucks/i.test(name)) { return "bucks"; }
    if (/xp/i.test(name)) { return "xp"; }
    if (/collection/i.test(name)) { return "collection"; }
    return "other";
  }

  function displayName(category) {
    return CATEGORY_NAMES[category.name] || category.name;
  }

  // The first line of a category's Tebex description, as its tagline.
  function tagline(category) {
    var first = cleanHtml((category.description || "").split(/<br\b/i)[0]).querySelector("p");
    var text = first ? first.textContent.trim() : "";
    return text.replace(/Battle Bucks/g, "BattleBucks");
  }

  function buildShelves() {
    els.catNav.innerHTML = "";
    els.shelves.innerHTML = "";

    state.categories.forEach(function (category) {
      var kind = kindOf(category);
      var name = displayName(category);
      var anchor = "cat-" + category.id;

      // Sticky chip: a small round picture, the name and how many are inside.
      var chip = document.createElement("a");
      chip.href = "#" + anchor;
      chip.className = "store-chip";
      chip.dataset.target = anchor;
      var first = category.packages[0];
      if (first && first.image) {
        var dot = picture(first.image, "40px");
        dot.className = "store-chip-pic";
        chip.appendChild(dot);
      }
      chip.appendChild(text("span", name));
      chip.appendChild(text("small", String(category.packages.length)));
      els.catNav.appendChild(chip);

      var section = document.createElement("section");
      section.className = "shelf shelf-" + kind;
      section.id = anchor;

      var heading = text("h2", name);
      var art = CATEGORY_ART[category.name];

      if (art) {
        var banner = document.createElement("div");
        banner.className = "shelf-banner";
        var img = document.createElement("img");
        img.src = art + "-sm.webp";
        img.srcset = art + "-sm.webp 840w, " + art + ".webp 1672w";
        img.sizes = "(max-width: 700px) 270px, (max-width: 900px) 100vw, 860px"; // 840 is sharp on a phone
        img.alt = "";
        img.loading = "lazy";
        img.width = 1672;
        img.height = 941;
        banner.appendChild(img);
        heading.className = "sr-only";
        banner.appendChild(heading);
        section.appendChild(banner);
      } else {
        var head = document.createElement("div");
        head.className = "shelf-head";
        head.appendChild(heading);
        if (kind === "bundle" && category.packages.some(wasPrice)) {
          head.appendChild(text("span", "Limited time", "shelf-tag"));
        }
        section.appendChild(head);
      }

      var line = tagline(category);
      if (line) {
        section.appendChild(text("p", line, "shelf-line"));
      }

      var grid = document.createElement("div");
      grid.className = "grid shelf-grid shelf-grid-" + kind;
      var extras = badgesFor(kind, category.packages);

      category.packages.forEach(function (pkg) {
        grid.appendChild(kind === "bundle" ? featureCard(pkg) : productCard(pkg, kind, extras[pkg.id] || {}));
      });

      section.appendChild(grid);
      els.shelves.appendChild(section);
    });

    if (window.BT_TILT) {
      window.BT_TILT(els.shelves);
    }

    showDeal();
    watchShelves();
  }

  // Value badges worked out from the prices themselves, never typed by hand.
  function badgesFor(kind, packages) {
    var out = {};

    if (kind === "bucks") {
      var rates = packages.map(function (pkg) {
        var amount = bucksAmount(pkg);
        return amount && nowPrice(pkg) ? amount / nowPrice(pkg) : 0;
      });
      var low = Math.min.apply(null, rates.filter(Boolean));
      var high = Math.max.apply(null, rates);
      packages.forEach(function (pkg, i) {
        var bonus = Math.round((rates[i] / low - 1) * 100);
        out[pkg.id] = {
          badge: rates[i] === high && bonus > 0 ? "Best value" : "",
          bonus: bonus >= 5 ? "+" + bonus + "% bonus" : ""
        };
      });
    }

    if (kind === "xp") {
      var single = {};
      packages.forEach(function (pkg) {
        var boost = xpBoost(pkg);
        if (boost && boost.pack === 1) {
          single[boost.times] = nowPrice(pkg);
        }
      });
      packages.forEach(function (pkg) {
        var boost = xpBoost(pkg);
        if (!boost) {
          return;
        }
        var full = single[boost.times] * boost.pack;
        var saving = full ? Math.round((1 - nowPrice(pkg) / full) * 100) : 0;
        out[pkg.id] = {
          bonus: boost.pack > 1 && saving >= 5 ? "Save " + saving + "%" : "",
          meta: boost.times + "× XP · " + (boost.pack * 5) + " matches"
        };
      });
    }

    if (kind === "collection") {
      packages.forEach(function (pkg) {
        var items = /(\d+)\s+items/i.exec(textOf(pkg.description));
        var who = /^(\w+) Collection$/i.exec(pkg.name || "");
        out[pkg.id] = {
          meta: items ? items[1] + " items: armour, weapons, effects and a companion" : "",
          link: who ? { href: "/classes/" + who[1].toLowerCase() + "/", label: "Meet the " + who[1] } : null
        };
      });
    }

    return out;
  }

  function productCard(pkg, kind, extra) {
    var card = document.createElement("article");
    card.className = "card product tilt product-" + kind;

    var media = document.createElement("button");
    media.type = "button";
    media.className = "product-media";
    media.setAttribute("aria-label", "More about " + productName(pkg));
    if (pkg.image) {
      media.appendChild(picture(pkg.image, kind === "collection" ? "(max-width: 700px) 100vw, 420px" : "(max-width: 700px) 40vw, 280px"));
    }
    if (extra.badge) {
      media.appendChild(text("span", extra.badge, "product-flag"));
    }
    if (extra.bonus) {
      media.appendChild(text("span", extra.bonus, "product-bonus"));
    }
    media.addEventListener("click", function () { openProduct(pkg); });
    card.appendChild(media);

    var body = document.createElement("div");
    body.className = "product-body";
    body.appendChild(text("h3", productName(pkg)));

    if (extra.meta) {
      body.appendChild(text("p", extra.meta, "product-meta"));
    }

    var links = document.createElement("p");
    links.className = "product-links";
    var more = text("button", kind === "collection" ? "What's inside" : "Details", "link-btn");
    more.type = "button";
    more.addEventListener("click", function () { openProduct(pkg); });
    links.appendChild(more);
    if (extra.link) {
      var go = text("a", extra.link.label + " →");
      go.href = extra.link.href;
      links.appendChild(go);
    }
    body.appendChild(links);

    var foot = document.createElement("div");
    foot.className = "product-foot";
    foot.appendChild(priceTag(pkg));
    foot.appendChild(buyButton(pkg));
    body.appendChild(foot);

    card.appendChild(body);
    return card;
  }

  // A bundle gets the whole shelf: the full picture, the deal line, what's inside.
  function featureCard(pkg) {
    var card = document.createElement("article");
    card.className = "feature";

    var media = document.createElement("button");
    media.type = "button";
    media.className = "feature-media";
    media.setAttribute("aria-label", "More about " + productName(pkg));
    if (pkg.image) {
      media.appendChild(picture(pkg.image, "(max-width: 900px) 100vw, 860px", true));
    }
    media.addEventListener("click", function () { openProduct(pkg); });
    card.appendChild(media);

    var body = document.createElement("div");
    body.className = "feature-body";
    var paras = paragraphs(pkg.description);
    var deal = dealLine(pkg);

    if (deal) {
      body.appendChild(text("p", deal, "feature-ribbon"));
    }
    body.appendChild(text("h3", productName(pkg)));

    var list = paras.filter(function (p) { return p !== deal && /:/.test(p) && /,/.test(p); })[0];
    if (list) {
      var split = list.indexOf(":");
      body.appendChild(text("p", list.slice(0, split + 1), "feature-lede"));
      body.appendChild(chips(list.slice(split + 1)));
    }

    var foot = document.createElement("div");
    foot.className = "product-foot";
    foot.appendChild(priceTag(pkg));
    var buy = buyButton(pkg);
    buy.classList.add("btn");
    foot.appendChild(buy);
    body.appendChild(foot);

    var more = text("button", "Full details", "link-btn");
    more.type = "button";
    more.addEventListener("click", function () { openProduct(pkg); });
    body.appendChild(more);

    card.appendChild(body);
    return card;
  }

  // "A (armor), B (weapon) and C." as chips with a small type label.
  function chips(source) {
    var list = document.createElement("ul");
    list.className = "item-chips";
    source.replace(/\.\s*$/, "").split(/,\s*|\s+and\s+(?=[^,]*$)/).forEach(function (part) {
      part = part.trim();
      if (!part) {
        return;
      }
      var li = document.createElement("li");
      var typed = /^(.*?)\s*\(([^)]+)\)$/.exec(part);
      li.appendChild(document.createTextNode(typed ? typed[1] : part.replace(/^the\s+/i, "")));
      if (typed) {
        li.appendChild(text("small", typed[2]));
      }
      list.appendChild(li);
    });
    return list;
  }

  function priceTag(pkg) {
    var tag = document.createElement("p");
    tag.className = "price";
    var was = wasPrice(pkg);
    if (was) {
      tag.appendChild(text("s", money(was)));
      tag.appendChild(text("span", "-" + Math.round((1 - nowPrice(pkg) / was) * 100) + "%", "price-off"));
    }
    tag.appendChild(text("strong", money(nowPrice(pkg))));
    return tag;
  }

  function buyButton(pkg) {
    var button = document.createElement("button");
    button.type = "button";
    button.className = "copy-btn buy-btn";
    button.dataset.pkg = pkg.id;
    button.addEventListener("click", function () {
      if (!basketIds()[pkg.id]) {
        add(pkg.id, button);
      }
    });
    return button;
  }

  // Every Add button follows the basket.
  function syncButtons() {
    var inBasket = basketIds();
    app.querySelectorAll("[data-pkg]").forEach(function (button) {
      var added = !!inBasket[button.dataset.pkg];
      button.classList.toggle("is-added", added);
      button.setAttribute("aria-disabled", added ? "true" : "false");
      button.textContent = added ? "✓ In basket" : "Add to basket";
    });
  }

  // The buyer's Minecraft head beside the name box.
  function renderHead() {
    els.head.innerHTML = "";
    els.head.classList.toggle("has-head", !!state.username);
    if (state.username) {
      var img = document.createElement("img");
      img.src = "https://mc-heads.net/avatar/" + encodeURIComponent(state.username) + "/64";
      img.alt = "";
      img.width = 56;
      img.height = 56;
      els.head.appendChild(img);
    }
  }

  function renderBasket() {
    var packages = (state.basket && state.basket.packages) || [];
    var saved = 0;

    els.basketList.innerHTML = "";

    packages.forEach(function (pkg) {
      var full = findPackage(pkg.id) || pkg;
      var row = document.createElement("li");

      if (full.image) {
        var thumb = picture(full.image, "56px");
        thumb.className = "basket-thumb";
        row.appendChild(thumb);
      }

      var name = text("span", productName(full), "basket-name");
      row.appendChild(name);
      row.appendChild(text("span", money(pkg.in_basket && pkg.in_basket.price), "basket-price"));

      var drop = text("button", "×", "basket-drop");
      drop.type = "button";
      drop.setAttribute("aria-label", "Remove " + productName(full));
      drop.addEventListener("click", function () { remove(pkg.id); });
      row.appendChild(drop);

      var was = wasPrice(full);
      if (was) {
        saved += was - nowPrice(full);
      }

      els.basketList.appendChild(row);
    });

    if (!packages.length) {
      var empty = document.createElement("li");
      empty.className = "basket-empty";
      empty.textContent = "Nothing here yet. Pick something you like!";
      els.basketList.appendChild(empty);
    }

    var currency = state.basket && state.basket.currency;
    els.count.textContent = String(packages.length);
    els.count.classList.toggle("has-items", packages.length > 0);
    els.save.hidden = saved < 0.01;
    els.save.textContent = "You save " + money(saved) + " with the sale";
    els.basketTotal.textContent = packages.length ? money(state.basket.total_price, currency) : "";
    els.basketNote.textContent = state.username ? "For " + state.username + " on play.battletown.store" : "Type a Minecraft name above to start.";
    els.checkout.disabled = !packages.length || state.busy;

    els.basketBar.classList.toggle("has-items", packages.length > 0);
    els.basketBar.textContent = "Basket (" + packages.length + ") · " + money(state.basket ? state.basket.total_price : 0);
  }

  // ---------------------------------------------------------------- Product window

  function openProduct(pkg) {
    var box = els.dialog;
    box.innerHTML = "";

    var close = text("button", "×", "product-dialog-close");
    close.type = "button";
    close.setAttribute("aria-label", "Close");
    close.addEventListener("click", function () { box.close(); });
    box.appendChild(close);

    if (pkg.image) {
      var img = picture(pkg.image, "(max-width: 700px) 100vw, 640px", true);
      img.className = "product-dialog-pic";
      box.appendChild(img);
    }

    var body = document.createElement("div");
    body.className = "product-dialog-body";
    var title = text("h2", productName(pkg));
    title.id = "product-dialog-title";
    body.appendChild(title);
    body.appendChild(priceTag(pkg));

    cleanHtml(pkg.description || "").querySelectorAll("p").forEach(function (node) {
      var para = node.textContent.replace(/\s+/g, " ").trim();
      if (!para) {
        return;
      }
      // "Armor: a, b, c" becomes a heading and chips; "Companion: X. Victory: Y." becomes pairs.
      var listed = /^([A-Z][A-Za-z ]{1,24}):\s+(.+,.+)$/.exec(para);
      var pairs = para.match(/([A-Z][a-z]+):\s+[^.]+\./g);
      if (listed && !/\(/.test(listed[2])) {
        body.appendChild(text("h3", listed[1]));
        body.appendChild(chips(listed[2]));
      } else if (pairs && pairs.length > 1 && pairs.join(" ").length >= para.length - 2) {
        var row = document.createElement("ul");
        row.className = "item-chips";
        pairs.forEach(function (pair) {
          var bits = /^([A-Z][a-z]+):\s+(.+)\.$/.exec(pair);
          var li = document.createElement("li");
          li.appendChild(document.createTextNode(bits[2]));
          li.appendChild(text("small", bits[1]));
          row.appendChild(li);
        });
        body.appendChild(text("h3", "Extras"));
        body.appendChild(row);
      } else if (/:/.test(para) && /\(/.test(para)) {
        var split = para.indexOf(":");
        body.appendChild(text("p", para.slice(0, split + 1)));
        body.appendChild(chips(para.slice(split + 1)));
      } else {
        body.appendChild(node);
      }
    });

    var buy = buyButton(pkg);
    buy.classList.add("btn");
    body.appendChild(buy);
    box.appendChild(body);

    syncButtons();
    box.showModal();
  }

  els.dialog.addEventListener("click", function (event) {
    // A click on the dark backdrop (the dialog box itself, not its content) closes it.
    if (event.target === els.dialog) {
      els.dialog.close();
    }
  });

  // ---------------------------------------------------------------- Deal pill and chips

  function showDeal() {
    if (!els.deal) {
      return;
    }
    var found = null;
    state.categories.forEach(function (category) {
      category.packages.forEach(function (pkg) {
        if (!found && wasPrice(pkg) && dealLine(pkg)) {
          found = { pkg: pkg, anchor: "cat-" + category.id };
        }
      });
    });
    if (!found) {
      return;
    }
    els.deal.textContent = "";
    els.deal.appendChild(text("b", "Limited time"));
    els.deal.appendChild(text("span", dealLine(found.pkg).replace(/^[^A-Za-z0-9]+|[^A-Za-z0-9]+$/g, "")));
    els.deal.href = "#" + found.anchor;
    els.deal.hidden = false;
  }

  // Lights up the chip of the shelf in view.
  function watchShelves() {
    if (!("IntersectionObserver" in window)) {
      return;
    }
    var chipsByTarget = {};
    els.catNav.querySelectorAll(".store-chip").forEach(function (chip) {
      chipsByTarget[chip.dataset.target] = chip;
    });
    var seen = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          Object.keys(chipsByTarget).forEach(function (id) {
            chipsByTarget[id].classList.toggle("is-active", id === entry.target.id);
          });
        }
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    els.shelves.querySelectorAll(".shelf").forEach(function (shelf) { seen.observe(shelf); });
  }

  // A gold coin flies from the button to the basket, which bumps.
  function celebrate(from) {
    var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var target = window.innerWidth <= 900 && els.basketBar.offsetParent ? els.basketBar : els.basket;

    function bump() {
      target.classList.remove("is-bumped");
      void target.offsetWidth;
      target.classList.add("is-bumped");
    }

    if (reduce || !from || !from.getBoundingClientRect) {
      bump();
      return;
    }

    var a = from.getBoundingClientRect();
    var b = target.getBoundingClientRect();
    var coin = document.createElement("span");
    coin.className = "fly";
    coin.style.left = (a.left + a.width / 2 - 13) + "px";
    coin.style.top = (a.top + a.height / 2 - 13) + "px";
    document.body.appendChild(coin);

    var dx = b.left + b.width / 2 - (a.left + a.width / 2);
    var dy = Math.max(20, b.top + 40) - (a.top + a.height / 2);

    coin.animate([
      { transform: "translate(0, 0) scale(1)", opacity: 1 },
      { transform: "translate(" + dx * 0.5 + "px," + (dy * 0.5 - 120) + "px) scale(1.4)", opacity: 1, offset: 0.5 },
      { transform: "translate(" + dx + "px," + dy + "px) scale(0.6)", opacity: 0.2 }
    ], { duration: 750, easing: "cubic-bezier(.5,0,.3,1)" }).onfinish = function () {
      coin.remove();
      bump();
      if (window.BT_BURST) {
        window.BT_BURST(target);
      }
    };
  }

  // ---------------------------------------------------------------- Helpers

  function basketIds() {
    var ids = {};
    ((state.basket && state.basket.packages) || []).forEach(function (pkg) {
      ids[pkg.id] = true;
    });
    return ids;
  }

  // Every BattleBucks package is called "Battle Bucks" in Tebex, so name it
  // by its amount; "x2 XP Boost - 3Pack" reads as "x2 XP Boost · 3-Pack".
  function productName(pkg) {
    var name = pkg.name || "";
    if (/^battle ?bucks$/i.test(name)) {
      var amount = bucksAmount(pkg);
      if (amount) {
        return amount.toLocaleString("en-US") + " BattleBucks";
      }
    }
    return name.replace(/\s*-\s*(\d+)\s*-?\s*pack$/i, " · $1-Pack");
  }

  function bucksAmount(pkg) {
    var amount = /\$([\d,]+)/.exec(textOf(pkg.description));
    return amount ? Number(amount[1].replace(/,/g, "")) : 0;
  }

  // {times: 10, pack: 3} for "x10 XP Boost - 3Pack".
  function xpBoost(pkg) {
    var times = /x(\d+)\s*XP/i.exec(pkg.name || "");
    if (!times) {
      return null;
    }
    var pack = /(\d+)\s*-?\s*pack/i.exec(pkg.name || "");
    return { times: Number(times[1]), pack: pack ? Number(pack[1]) : 1 };
  }

  // The price before a Tebex sale discount, or 0 when there is no sale.
  // The price the basket will charge before tax (Tebex's total_price is rounded for display: 49.995 shows as 50).
  function nowPrice(pkg) {
    return typeof pkg.base_price === "number" ? pkg.base_price : pkg.total_price;
  }

  function wasPrice(pkg) {
    if (!pkg || !(pkg.discount > 0) || typeof pkg.base_price !== "number") {
      return 0;
    }
    return Math.round((pkg.base_price + pkg.discount) * 100) / 100;
  }

  // Once Tebex takes the discount off, the words about the sale go too, even if the description still has them.
  function withoutEndedSale(pkg) {
    if (!wasPrice(pkg) && pkg.description) {
      pkg.description = pkg.description
        .replace(/^\s*<p>[^<]*(?:% off|\bsale\b)[^<]*<\/p>\s*/i, "")
        .replace(/After the sale, (\w)/g, function (all, letter) { return letter.toUpperCase(); });
    }
    return pkg;
  }

  // The sale line a bundle's description opens with ("Winterfest Sale: 50% OFF, ...").
  function dealLine(pkg) {
    var first = paragraphs(pkg.description)[0] || "";
    return /sale|% off|limited/i.test(first) ? first : "";
  }

  function findPackage(id) {
    var hit = null;
    state.categories.forEach(function (category) {
      category.packages.forEach(function (pkg) {
        if (String(pkg.id) === String(id)) {
          hit = pkg;
        }
      });
    });
    return hit;
  }

  // The plain text of each paragraph of a Tebex description.
  function paragraphs(source) {
    var out = [];
    cleanHtml(source || "").querySelectorAll("p").forEach(function (p) {
      var line = p.textContent.replace(/\s+/g, " ").trim();
      if (line) {
        out.push(line);
      }
    });
    return out;
  }

  function textOf(source) {
    return cleanHtml(source || "").textContent;
  }

  function text(tag, value, className) {
    var el = document.createElement(tag);
    el.textContent = value;
    if (className) {
      el.className = className;
    }
    return el;
  }

  // A product picture: the site's own web-sized copy when there is one, else Tebex's file.
  function picture(url, sizes, eager) {
    var img = document.createElement("img");
    var copy = ART[url];
    img.alt = "";
    img.decoding = "async";
    if (!eager) {
      img.loading = "lazy";
    }
    if (copy) {
      img.src = copy.sm;
      img.srcset = copy.sm + " 480w, " + copy.lg + " 960w";
      img.sizes = sizes;
      img.width = copy.w;
      img.height = copy.h;
    } else {
      img.src = url;
    }
    return img;
  }

  function money(amount, currency) {
    if (typeof amount !== "number") {
      return "";
    }
    return "$" + amount.toFixed(2) + (currency ? " " + currency : "");
  }

  function byOrder(a, b) {
    return (a.order || 0) - (b.order || 0);
  }

  // Package descriptions come from the Tebex panel as HTML. Keep only
  // simple text tags so nothing else can run on this page.
  var ALLOWED = { P: 1, STRONG: 1, B: 1, EM: 1, I: 1, BR: 1, UL: 1, OL: 1, LI: 1 };

  function cleanHtml(source) {
    var parsed = new DOMParser().parseFromString(source, "text/html");
    var out = document.createElement("div");
    out.className = "product-details";

    function copy(from, to) {
      from.childNodes.forEach(function (node) {
        if (node.nodeType === 3) {
          to.appendChild(document.createTextNode(node.textContent));
        } else if (node.nodeType === 1) {
          if (ALLOWED[node.tagName]) {
            var el = document.createElement(node.tagName.toLowerCase());
            copy(node, el);
            to.appendChild(el);
          } else {
            copy(node, to);
          }
        }
      });
    }

    copy(parsed.body, out);
    return out;
  }

  function busy(on) {
    state.busy = on;
    app.classList.toggle("is-busy", on);
    els.checkout.disabled = on || !(state.basket && state.basket.packages && state.basket.packages.length);
  }

  function nameStatus(text, isError) {
    els.nameStatus.textContent = text;
    els.nameStatus.classList.toggle("is-error", !!isError);
  }

  function message(text, isError) {
    els.message.textContent = text;
    els.message.hidden = !text;
    els.message.classList.toggle("is-error", !!isError);
  }

  // ---------------------------------------------------------------- Start

  els.nameForm.addEventListener("submit", setName);
  els.checkout.addEventListener("click", checkout);

  // From an in-game BUY button: /store/?name=PLAYER&add=PACKAGE. Make the
  // basket for that player, add the package, and show the basket ready to
  // check out. The link is cleaned up so a reload doesn't add it again.
  function openFromGame() {
    var params = new URLSearchParams(location.search);
    var name = (params.get("name") || "").trim();
    var add = (params.get("add") || "").trim();

    if (!NAME_RULE.test(name)) {
      return Promise.resolve(false);
    }

    if (history.replaceState) {
      history.replaceState(null, "", location.pathname + location.hash);
    }

    els.nameInput.value = name;

    var sameBuyer = state.basket && state.username.toLowerCase() === name.toLowerCase();
    var ready = sameBuyer ? Promise.resolve(state.basket) : createBasket(name).then(function (basket) {
      state.username = basket.username || name;
      state.basket = basket;
      save();
      return basket;
    });

    return ready.then(function (basket) {
      var already = (basket.packages || []).some(function (p) { return String(p.id) === add; });
      if (!/^[0-9]{1,12}$/.test(add) || already) {
        return basket;
      }
      return addPackage(basket.ident, add).then(function (updated) {
        state.basket = updated;
        save();
        return updated;
      });
    }).then(function () {
      nameStatus("Buying for " + state.username + ". Your item is in the basket.", false);
      return true;
    }).catch(function (error) {
      nameStatus(error.status === 404
        ? "We couldn't find the Minecraft account \"" + name + "\"."
        : "We couldn't add that item. Please try again.", true);
      return false;
    });
  }

  busy(true);
  Promise.all([loadCategories(), restore()]).then(function () {
    return openFromGame();
  }).then(function (fromGame) {
    if (state.username && !fromGame) {
      nameStatus("Buying for " + state.username + ".", false);
    }
    render();
    if (fromGame) {
      // Bring the ready basket into view and give it a little bounce.
      setTimeout(function () {
        els.basket.scrollIntoView({ behavior: "smooth", block: "center" });
        els.basket.classList.add("is-bumped");
      }, 300);
    }
  }).catch(function () {
    message("The store couldn't load. Refresh the page, or type /store in game.", true);
    // Nothing to buy without the shelves: leave only the message.
    [els.nameForm, els.catNav, app.querySelector(".store-layout")].forEach(function (part) { part.hidden = true; });
  }).then(function () {
    busy(false);
  });
})();
