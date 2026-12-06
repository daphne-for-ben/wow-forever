// Theme switcher: light / dark / horde / barbie. Sets data-theme on <html>
// before first paint (this file is loaded in <head>) and remembers the
// choice in localStorage. Buttons carry data-settheme="<name>".
(function () {
  var KEY = "wow-theme";
  function current() {
    try { return localStorage.getItem(KEY) || "light"; } catch (e) { return "light"; }
  }
  document.documentElement.setAttribute("data-theme", current());
  function mark() {
    var cur = document.documentElement.getAttribute("data-theme");
    var btns = document.querySelectorAll("[data-settheme]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].classList.toggle("active", btns[i].getAttribute("data-settheme") === cur);
    }
  }
  document.addEventListener("DOMContentLoaded", mark);
  document.addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest("[data-settheme]") : null;
    if (!b) return;
    var v = b.getAttribute("data-settheme");
    document.documentElement.setAttribute("data-theme", v);
    try { localStorage.setItem(KEY, v); } catch (err) {}
    mark();
  });
})();
