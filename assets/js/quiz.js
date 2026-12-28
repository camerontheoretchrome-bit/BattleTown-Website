// BattleTown website: "Which class are you?". One question shows at a time; the third tap opens that class's result page.
// Without this script the questions stack and every last answer is still a link.
(function () {
  "use strict";

  var quiz = document.querySelector("[data-quiz]");

  if (quiz) {
    var steps = quiz.querySelectorAll(".quiz-step");
    var trail = ["q"];

    var show = function (id, move) {
      Array.prototype.forEach.call(steps, function (step) { step.hidden = step.id !== id; });
      var step = document.getElementById(id);
      if (move) { step.querySelector("h2").focus({ preventScroll: true }); }
    };

    quiz.addEventListener("click", function (e) {
      var a = e.target.closest("a, button");
      if (!a) { return; }
      if (a.hasAttribute("data-quiz-back")) {
        trail.pop();
        show(trail[trail.length - 1], true);
        return;
      }
      var to = a.getAttribute("href") || "";
      if (to.charAt(0) === "#") {
        e.preventDefault();
        trail.push(to.slice(1));
        show(to.slice(1), true);
      } else {
        try { sessionStorage.setItem("bt-quiz", to); } catch (err) { /* private window: the page still opens */ }
      }
    });

    show("q", false);
  }

  // A result page: your own answer says "You're the …"; a friend's link says "Which class are you?".
  var result = document.querySelector("[data-quiz-result]");

  if (result) {
    var mine = false;
    try { mine = sessionStorage.getItem("bt-quiz") === location.pathname; } catch (err) { /* private window */ }
    if (mine) { result.classList.add("is-mine"); }

    var share = result.querySelector("[data-share]");
    if (share && navigator.share) {
      share.hidden = false;
      result.querySelector("[data-share-copy]").hidden = true;
      share.addEventListener("click", function () {
        navigator.share({ text: share.getAttribute("data-share"), url: location.origin + location.pathname }).catch(function () { /* closed the sheet */ });
      });
    }
  }
})();
