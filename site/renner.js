/* Menu bovenaan dat verschijnt na de gele kop. Het logo rent zolang je scrolt.
   Bij "verminder beweging" (prefers-reduced-motion) staat het logo stil. */
(function () {
  var el = document.getElementById("renner");
  if (!el) return;
  var achter = el.querySelector(".been-a"),
      voor = el.querySelector(".been-v"),
      lijf = el.querySelector(".lijf"),
      hero = document.querySelector(".sun"),
      stil = window.matchMedia("(prefers-reduced-motion: reduce)"),
      bezig = false;

  function teken() {
    bezig = false;
    var y = window.scrollY;
    el.classList.toggle("aan", y > (hero ? hero.offsetHeight - 60 : 200));
    if (stil.matches) return;
    var a = Math.sin(y / 45) * 28;
    achter.setAttribute("transform", "rotate(" + a + " 25 40)");
    voor.setAttribute("transform", "rotate(" + -a + " 41 38)");
    lijf.setAttribute("transform", "translate(0 " + (-Math.abs(Math.sin(y / 45)) * 2.5).toFixed(2) + ")");
  }

  window.addEventListener("scroll", function () {
    if (!bezig) { bezig = true; window.requestAnimationFrame(teken); }
  }, { passive: true });
  teken();
})();
