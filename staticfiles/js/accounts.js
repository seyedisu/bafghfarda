document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector("[data-resend-form]");
  if (!form) return;

  const btn = form.querySelector("[data-resend-btn]");
  const hint = form.querySelector("[data-resend-hint]");
  if (!btn || !hint) return;

  function toPersianDigits(value) {
    return String(value).replace(/\d/g, (d) => "۰۱۲۳۴۵۶۷۸۹"[d]);
  }

  let remaining = parseInt(btn.dataset.wait || "0", 10);
  if (isNaN(remaining) || remaining < 0) remaining = 0;

  function render() {
    if (remaining > 0) {
      btn.disabled = true;
      hint.textContent = `تا ${toPersianDigits(remaining)} ثانیه دیگر می‌توانید کد جدید بگیرید`;
    } else {
      btn.disabled = false;
      hint.textContent = "می‌توانید کد جدید بگیرید";
    }
  }

  render();

  if (remaining > 0) {
    const timer = setInterval(() => {
      remaining -= 1;
      if (remaining <= 0) {
        remaining = 0;
        clearInterval(timer);
      }
      render();
    }, 1000);
  }
});
