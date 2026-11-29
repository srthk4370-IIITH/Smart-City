// Theme before first paint (classic script, no inline JS under the CSP). Stored choice, else the OS setting.
(function () {
  var t = null;
  try { t = localStorage.getItem('site-theme'); } catch (e) { /* storage blocked */ }
  if (t !== 'light' && t !== 'dark') t = (window.matchMedia && matchMedia('(prefers-color-scheme: light)').matches) ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', t);
})();
