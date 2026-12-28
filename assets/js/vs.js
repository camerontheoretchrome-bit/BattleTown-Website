// BattleTown website: an invite from a player, /vs/?NAME. The name only ever fills in text and a skin picture.
(function () {
  "use strict";

  var name = location.search.slice(1).split("&")[0];

  if (!document.getElementById("vs") || !/^[A-Za-z0-9_]{2,16}$/.test(name)) {
    return;
  }

  var find = function (what) { return document.querySelector("[data-vs-" + what + "]"); };
  find("title").textContent = name + " wants to fight you";
  find("command").textContent = "/friends add " + name;
  find("friend").hidden = false;

  var skin = find("skin");
  skin.onload = function () { skin.hidden = false; };
  skin.alt = name + "'s Minecraft skin";
  // Skin render by mc-heads.net (third party, see Privacy).
  skin.src = "https://mc-heads.net/body/" + encodeURIComponent(name) + "/300";
})();
