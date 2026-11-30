// Theme: stored choice, else the OS setting (CSS handles that). Classic script in <head>, no inline JS (report page CSP).
(function () {
  var KEY = "esw-theme", d = document.documentElement;
  try { var t = localStorage.getItem(KEY); if (t === "light" || t === "dark") d.setAttribute("data-theme", t); } catch (e) { /* storage blocked */ }
  function cur() { var a = d.getAttribute("data-theme"); return a || (window.matchMedia && matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark"); }
  document.addEventListener("DOMContentLoaded", function () {
    var b = document.getElementById("theme");
    if (!b) return;
    b.addEventListener("click", function () {
      var n = cur() === "light" ? "dark" : "light";
      d.setAttribute("data-theme", n);
      try { localStorage.setItem(KEY, n); } catch (e) { /* ignore */ }
      document.dispatchEvent(new CustomEvent("themechange"));
    });
  });
})();
