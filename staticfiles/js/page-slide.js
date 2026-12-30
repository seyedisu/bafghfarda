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

  // Swipe left/right on mobile to move between the three main tabs.
  if (!tab) return;

  var startX = 0;
  var startY = 0;
  var tracking = false;

  document.addEventListener("touchstart", function (event) {
    if (!isMobile() || event.touches.length !== 1) return;
    var target = event.target;
    if (target.closest && target.closest("input, textarea, select, button, a, .smart-scroll, .interactive-tabs, .mobile-bottom-nav")) {
      tracking = false;
      return;
    }
    startX = event.touches[0].clientX;
    startY = event.touches[0].clientY;
    tracking = true;
  }, { passive: true });

  document.addEventListener("touchend", function (event) {
    if (!tracking || !event.changedTouches.length) return;
    tracking = false;
    var dx = event.changedTouches[0].clientX - startX;
    var dy = event.changedTouches[0].clientY - startY;
    if (Math.abs(dx) < 65 || Math.abs(dx) < Math.abs(dy) * 1.6) return;

    var pos = VISUAL_ORDER.indexOf(tab);
    // Swipe left reveals the tab on the right (interactive), swipe right reveals profile.
    var nextPos = dx < 0 ? pos + 1 : pos - 1;
    if (nextPos < 0 || nextPos >= VISUAL_ORDER.length) return;
    var url = tabUrl(VISUAL_ORDER[nextPos]);
    if (url) window.location.href = url;
  }, { passive: true });
})();
