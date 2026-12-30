if ('serviceWorker' in navigator) {
  const hadController = !!navigator.serviceWorker.controller;
  let refreshing = false;

  // وقتی نسخه جدید سرویس‌ورکر کنترل صفحه را گرفت، یک بار رفرش کن
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (!hadController || refreshing) return;
    refreshing = true;
    window.location.reload();
  });

  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js', { updateViaCache: 'none' })
      .then(registration => {
        console.log('✅ ServiceWorker is done: ', registration);

        // هنگام برگشت به برنامه، دنبال نسخه جدید بگرد
        document.addEventListener('visibilitychange', () => {
          if (document.visibilityState === 'visible') {
            registration.update().catch(() => {});
          }
        });

        window.addEventListener('online', () => {
          registration.update().catch(() => {});
        });

        // هر یک ساعت هم چک کن
        setInterval(() => {
          registration.update().catch(() => {});
        }, 60 * 60 * 1000);
      })
      .catch(err => {
        console.log('❌ ServiceWorker hade ERROR: ', err);
      });
  });
} else {
  console.log('‼️ service worker are not supported');
}


(function() {
  let deferredPrompt = null;
  const DELAY_MS = 60000; // 60 ثانیه
  const banner = document.getElementById('install-banner');
  const installBtn = document.getElementById('install-btn');
  const dismissBtn = document.getElementById('dismiss-btn');

  // اگه قبلاً بسته شده، دیگه نشون نده (تا مدتی)
  function wasDismissedRecently() {
    const dismissedAt = localStorage.getItem('installBannerDismissedAt');
    if (!dismissedAt) return false;
    const daysSince = (Date.now() - Number(dismissedAt)) / (1000)// * 60 * 60 * 24);
    return daysSince < 7; // ۷ روز صبر کن قبل از نشون‌دادن دوباره
  }

  // اگه از قبل نصب شده، دیگه نشون نده
  function isAlreadyInstalled() {
    return window.matchMedia('(display-mode: standalone)').matches
      || window.navigator.standalone === true; // برای iOS
  }

  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault(); // جلوی پرامپت خودکار مرورگر رو می‌گیریم
    deferredPrompt = e;

    if (isAlreadyInstalled() || wasDismissedRecently()) return;

    setTimeout(() => {
      if (deferredPrompt) {
        banner.classList.remove('hidden');
        banner.classList.add('show');
      }
    }, DELAY_MS);
  });

  installBtn.addEventListener('click', async () => {
    banner.classList.add('hidden');
    banner.classList.remove('show');

    if (/Android/i.test(navigator.userAgent)){
        window.location.href = '/downloads/app.apk';
	    return;
    }

    if (!deferredPrompt) return;

    deferredPrompt.prompt();
    const { outcome } = await deferredPrompt.userChoice;
    console.log('نتیجه‌ی انتخاب کاربر:', outcome); // 'accepted' یا 'dismissed'
    deferredPrompt = null;
  });

  dismissBtn.addEventListener('click', () => {
    banner.classList.remove('show');
    banner.classList.add('closing');
    setTimeout(() => {
        banner.classList.remove("closing");
        banner.classList.add("hidden");
    }, 300)
    localStorage.setItem('installBannerDismissedAt', Date.now().toString());
  });

  window.addEventListener('appinstalled', () => {
    banner.classList.add('hidden'); 
    banner.classList.remove('show');
    deferredPrompt = null;
  });
})();


(function() {
  const banner = document.getElementById('connectivity-banner');
  const bannerBox = banner.firstElementChild;
  const icon = document.getElementById('connectivity-icon');
  const title = document.getElementById('connectivity-title');
  const subtitle = document.getElementById('connectivity-subtitle');
  const closeBtn = document.getElementById('connectivity-close');
  let wasOffline = false;
  let hideTimeout = null;

  function showBanner() {
    clearTimeout(hideTimeout);
    banner.classList.remove('-translate-y-full');
  }

  function hideBanner(delay) {
    hideTimeout = setTimeout(() => {
      banner.classList.add('-translate-y-full');
    }, delay);
  }

  function setColor(colorClass) {
    bannerBox.classList.remove('bg-red-500', 'bg-green-500');
    bannerBox.classList.add(colorClass);
  }

  function showOfflineBanner() {
    wasOffline = true;
    setColor('bg-red-500');
    icon.textContent = '📡';
    title.textContent = 'اتصال اینترنت قطع شده';
    subtitle.textContent = 'برخی صفحات ممکنه در دسترس نباشن';
    showBanner();
  }

  function showOfflineBannerWithoutAnimation() {
  banner.classList.remove('transition-transform', 'duration-500', 'ease-out');

  setColor('bg-red-500');
  icon.textContent = '📡';
  title.textContent = 'اتصال اینترنت قطع شده';
  subtitle.textContent = 'برخی صفحات ممکنه در دسترس نباشن';

  banner.classList.remove('-translate-y-full');

  requestAnimationFrame(() => {
    banner.classList.add('transition-transform', 'duration-500', 'ease-out');
  });
}

  function showOnlineBanner() {
    setColor('bg-green-500');
    icon.textContent = '✅';
    title.textContent = 'دوباره آنلاین شدید';
    subtitle.textContent = 'در حال به‌روزرسانی محتوا...';
    showBanner();
    hideBanner(1500);

    if (wasOffline) {
      wasOffline = false;
      setTimeout(() => {
        location.reload();
      }, 1600);
    }
  }

  closeBtn.addEventListener('click', () => {
    banner.classList.add('-translate-y-full');
    sessionStorage.setItem("closeBtn", "true");
  });

  window.addEventListener('offline', () => {
    if ((sessionStorage.getItem("firstOffline") === "true" || sessionStorage.getItem("firstOffline") === null) && (sessionStorage.getItem("closeBtn") === "false" || sessionStorage.getItem("closeBtn") === null)) {
        showOfflineBanner();
        sessionStorage.setItem("firstOffline", "false");
    } else if  ((sessionStorage.getItem("firstOffline") === "false") && (sessionStorage.getItem("closeBtn") === "false" || sessionStorage.getItem("closeBtn") === null)) {
        showOfflineBannerWithoutAnimation();
    }

  });
  window.addEventListener('online', () => {
    sessionStorage.setItem("closeBtn", "false");
    sessionStorage.setItem("firstOffline", "true");
    showOnlineBanner();
  });

  if (!navigator.onLine) {
    if ((sessionStorage.getItem("firstOffline") === "true" || sessionStorage.getItem("firstOffline") === null) && (sessionStorage.getItem("closeBtn") === "false" || sessionStorage.getItem("closeBtn") === null)) {
        showOfflineBanner();
        sessionStorage.setItem("firstOffline", "false");
    } else if  ((sessionStorage.getItem("firstOffline") === "false") && (sessionStorage.getItem("closeBtn") === "false" || sessionStorage.getItem("closeBtn") === null)) {
        showOfflineBannerWithoutAnimation();
    }
  }
})();
