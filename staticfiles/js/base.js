document.addEventListener("DOMContentLoaded", () => {

  /* ==================== Mobile menu ==================== */

  const menu = document.getElementById("mobile-menu");
  const menuToggle = document.getElementById("menu-toggle");

  function syncMenuPosition() {
    if (!menu.classList.contains("open")) return;
    const rect = menuToggle.getBoundingClientRect();
    menu.style.top = `${Math.min(rect.bottom, Math.max(8, window.innerHeight - 96))}px`;
  }

  function closeMenu() {
    menu.classList.remove("open");
    menuToggle.setAttribute("aria-expanded", "false");
  }

  menuToggle.addEventListener("click", (e) => {
    const open = menu.classList.toggle("open");
    e.currentTarget.setAttribute("aria-expanded", String(open));
    if (open) syncMenuPosition();
  });

  document.addEventListener("click", (e) => {
    if (menu.classList.contains("open") && !menu.contains(e.target) && !menuToggle.contains(e.target)) {
      closeMenu();
    }
  });

  window.addEventListener("resize", syncMenuPosition);
  window.addEventListener("scroll", syncMenuPosition, { passive: true });

  /* ==================== Theme toggle ==================== */

  const MOON_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79Z"/></svg>';
  const SUN_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="w-5 h-5"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>';

  const themeToggle = document.getElementById("theme-toggle");

  function applyTheme(isDark) {
    document.documentElement.classList.toggle("dark", isDark);
    themeToggle.setAttribute("aria-pressed", String(isDark));

    const label = isDark ? "فعال‌کردن حالت روشن" : "فعال‌کردن حالت تاریک";
    themeToggle.setAttribute("aria-label", label);
    themeToggle.setAttribute("title", label);
    themeToggle.innerHTML = isDark ? SUN_SVG : MOON_SVG;
  }

  const saved = sessionStorage.getItem("bafq-theme");

  if (saved === "dark") {
    applyTheme(true);
  } else if (saved === "light") {
    applyTheme(false);
  } else {
    applyTheme(window.matchMedia("(prefers-color-scheme: dark)").matches);
  }

  themeToggle.addEventListener("click", () => {
    const isDark = !document.documentElement.classList.contains("dark");
    sessionStorage.setItem("bafq-theme", isDark ? "dark" : "light");
    applyTheme(isDark);
  });

  /* ==================== Toast ==================== */

  window.bafqToast = function (text) {
    const el = document.getElementById("toast");
    el.textContent = text;
    el.classList.add("show");
    setTimeout(() => el.classList.remove("show"), 2800);
  };

});

/* ==================== Smart scroll (category nav) ==================== */

function updateScroll(el) {
  const needScroll = el.scrollWidth > el.clientWidth;
  el.classList.toggle("is-scroll", needScroll);
}

document.querySelectorAll(".smart-scroll").forEach((el) => {
  updateScroll(el);
  const observer = new ResizeObserver(() => {
    updateScroll(el);
  });
  observer.observe(el);
});

/* ==================== Topline search (expand / collapse) ==================== */

(function () {
  const wrap = document.getElementById("header-search");
  const toggle = document.getElementById("search-toggle");
  const input = document.getElementById("site-search");
  const header = document.querySelector(".site-header");

  if (!wrap || !toggle || !input || !header) return;

  function openSearch() {
    wrap.classList.add("open");
    header.classList.add("search-open");
    toggle.setAttribute("aria-expanded", "true");
    setTimeout(() => input.focus(), 220);
  }

  function closeSearch() {
    wrap.classList.remove("open");
    header.classList.remove("search-open");
    toggle.setAttribute("aria-expanded", "false");
    input.value = "";
  }

  toggle.addEventListener("click", (e) => {
    if (!wrap.classList.contains("open")) {
      e.preventDefault();
      openSearch();
    }
  });

  document.addEventListener("click", (e) => {
    if (wrap.classList.contains("open") && !wrap.contains(e.target)) {
      closeSearch();
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && wrap.classList.contains("open")) {
      closeSearch();
      toggle.focus();
    }
  });
})();

document.addEventListener("contextmenu", (event) => {
    event.preventDefault();
});


const date = new Date();
  const formatter = new Intl.DateTimeFormat("fa-IR-u-ca-persian", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric"
  });
  const parts = formatter.formatToParts(date);
  const getPart = (type) => parts.find(p => p.type === type)?.value;
  document.getElementById("persian-date").textContent = `${getPart("weekday")}، ${getPart("day")} ${getPart("month")} ${getPart("year")}`;

function convertToPersianDigits(root = document.body) {
    const persianDigits = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹'];
    
    // تگ‌هایی که نباید داخلشون تغییر ایجاد بشه
    const excludedTags = new Set(['SCRIPT', 'STYLE', 'INPUT', 'TEXTAREA', 'CODE', 'PRE']);

    const walker = document.createTreeWalker(
        root,
        NodeFilter.SHOW_TEXT,
        {
            acceptNode(node) {
                const parentTag = node.parentElement?.tagName;
                if (excludedTags.has(parentTag)) {
                    return NodeFilter.FILTER_REJECT;
                }
                return NodeFilter.FILTER_ACCEPT;
            }
        }
    );

    const nodesToUpdate = [];
    let currentNode;
    while ((currentNode = walker.nextNode())) {
        if (/[0-9]/.test(currentNode.nodeValue)) {
            nodesToUpdate.push(currentNode);
        }
    }

    nodesToUpdate.forEach((node) => {
        node.nodeValue = node.nodeValue.replace(/[0-9]/g, (digit) => persianDigits[digit]);
    });
}

function convertTitleToPersianDigits() {
    const persianDigits = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹'];
    document.title = document.title.replace(/[0-9]/g, (digit) => persianDigits[digit]);
}

document.addEventListener('DOMContentLoaded', () => {
    convertToPersianDigits();
    convertTitleToPersianDigits();
});

function persianDigits(value) {
    return String(value).replace(
        /\d/g,
        digit => "۰۱۲۳۴۵۶۷۸۹"[digit]
    );
}


function formatPostDate(element) {
    const value = element.dataset.date;

    if (!value) {
        return;
    }

    // دریافت تاریخ میلادی
    // مثال: 2026/09/09
    const match = value.match(
        /^(\d{4})\/(\d{2})\/(\d{2})$/
    );

    if (!match) {
        return;
    }

    const [
        ,
        year,
        month,
        day
    ] = match;

    // ساخت تاریخ میلادی
    const postDate = new Date(
        Number(year),
        Number(month) - 1,
        Number(day)
    );

    // اگر تاریخ نامعتبر بود
    if (isNaN(postDate.getTime())) {
        return;
    }

    const now = new Date();

    // امروز
    const today = new Date(
        now.getFullYear(),
        now.getMonth(),
        now.getDate()
    );

    // دیروز
    const yesterday = new Date(today);

    yesterday.setDate(
        yesterday.getDate() - 1
    );

    // فقط روز انتشار پست
    const postDay = new Date(
        postDate.getFullYear(),
        postDate.getMonth(),
        postDate.getDate()
    );

    let dateText;

    // امروز
    if (postDay.getTime() === today.getTime()) {
        dateText = "امروز";
    }

    // دیروز
    else if (postDay.getTime() === yesterday.getTime()) {
        dateText = "دیروز";
    }

    // روزهای قبل
    else {
        const formatter = new Intl.DateTimeFormat(
            "fa-IR-u-ca-persian",
            {
                year: "numeric",
                month: "long",
                day: "numeric"
            }
        );

        dateText = formatter.format(postDate);
    }

    // نمایش تاریخ
    element.textContent = persianDigits(dateText);
}


// پیدا کردن تمام تاریخ‌های صفحه
document
    .querySelectorAll(".post-date")
    .forEach(formatPostDate);

const nowYearEl = document.getElementById("now-year");
if (nowYearEl) {
    nowYearEl.textContent = new Intl.DateTimeFormat("fa-IR-u-ca-persian", {year: "numeric"}).format(new Date());
}