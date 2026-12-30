(function () {
  "use strict";

  var VISUAL_ORDER = ["profile", "home", "interactive"];
  var STORAGE_KEY = "bf-current-tab";

  function currentTab(pathname) {
    if (pathname.indexOf("/interactive") === 0) return "interactive";
    if (pathname.indexOf("/account") === 0) return "profile";
    if (pathname === "/" || pathname === "") return "home";
    return "";
  }

  function tabUrl(tab) {
    var link = document.querySelector('.mobile-bottom-link[data-tab="' + tab + '"]');
    return link ? link.getAttribute("href") : "";
  }

  function isMobile() {
    return window.innerWidth < 1024;
  }

  var tab = currentTab(window.location.pathname);
  var previous = "";
  try {
    previous = sessionStorage.getItem(STORAGE_KEY) || "";
    if (tab) sessionStorage.setItem(STORAGE_KEY, tab);
  } catch (error) {
    previous = "";
  }

  // Slide the page in from the side the user is moving toward.
  if (tab && previous && previous !== tab && isMobile()) {
    var oldPos = VISUAL_ORDER.indexOf(previous);
    var newPos = VISUAL_ORDER.indexOf(tab);
    if (oldPos !== -1 && newPos !== -1) {
      var main = document.querySelector(".page-shell");
      if (main) {
        var cls = newPos > oldPos ? "slide-from-right" : "slide-from-left";
        main.classList.add(cls);
        main.addEventListener("animationend", function () {
          main.classList.remove(cls);
        }, { once: true });
      }
    }
  }

})();
