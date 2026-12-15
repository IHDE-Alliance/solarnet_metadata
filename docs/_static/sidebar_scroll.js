// Preserve the left sidebar scroll position across page navigations.
document.addEventListener("DOMContentLoaded", function () {
  var sidebar = document.querySelector("div.sphinxsidebar");
  if (!sidebar) {
    return;
  }
  var key = "solarnet-sidebar-scrolltop";
  var saved = sessionStorage.getItem(key);
  if (saved !== null) {
    sidebar.scrollTop = parseInt(saved, 10);
  }
  window.addEventListener("pagehide", function () {
    sessionStorage.setItem(key, String(sidebar.scrollTop));
  });
});
