document.addEventListener("DOMContentLoaded", () => {
  const sections = document.querySelectorAll("[data-interactions]");
  if (!sections.length) return;

  function getCookie(name) {
    const match = document.cookie.match(new RegExp("(^|;\\s*)" + name + "=([^;]+)"));
    return match ? decodeURIComponent(match[2]) : "";
  }

  function toast(text) {
    if (window.bafqToast) {
      window.bafqToast(text);
    }
  }

  function goToLogin(data) {
    const loginUrl = (data && data.login_url) || "/account/";
    window.location.href = loginUrl + "?next=" + encodeURIComponent(window.location.pathname + window.location.search);
  }

  let confirmResolve = null;

  function closeConfirm(result) {
    const overlay = document.querySelector("[data-bf-confirm]");
    if (!overlay) return;
    overlay.hidden = true;
    if (confirmResolve) {
      const done = confirmResolve;
      confirmResolve = null;
      done(result);
    }
  }

  function showConfirmDialog(message, title) {
    return new Promise((resolve) => {
      let overlay = document.querySelector("[data-bf-confirm]");
      if (!overlay) {
        overlay = document.createElement("div");
        overlay.className = "bf-modal-overlay";
        overlay.setAttribute("data-bf-confirm", "");
        overlay.hidden = true;
        overlay.innerHTML =
          '<div class="bf-modal" role="dialog" aria-modal="true" aria-labelledby="bf-confirm-title">' +
            '<div class="bf-modal-icon" aria-hidden="true">' +
              '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg>' +
            '</div>' +
            '<h3 class="bf-modal-title" id="bf-confirm-title">حذف نظر</h3>' +
            '<p class="bf-modal-text" data-bf-confirm-text></p>' +
            '<div class="bf-modal-actions">' +
              '<button type="button" class="bf-modal-btn bf-modal-cancel" data-bf-confirm-cancel>انصراف</button>' +
              '<button type="button" class="bf-modal-btn bf-modal-confirm" data-bf-confirm-ok>حذف</button>' +
            '</div>' +
          '</div>';
        document.body.appendChild(overlay);
        overlay.querySelector("[data-bf-confirm-cancel]").addEventListener("click", () => closeConfirm(false));
        overlay.querySelector("[data-bf-confirm-ok]").addEventListener("click", () => closeConfirm(true));
        overlay.addEventListener("click", (event) => {
          if (event.target === overlay) closeConfirm(false);
        });
        document.addEventListener("keydown", (event) => {
          if (event.key === "Escape" && !overlay.hidden) closeConfirm(false);
        });
      }
      const titleEl = overlay.querySelector("#bf-confirm-title");
      const textEl = overlay.querySelector("[data-bf-confirm-text]");
      if (titleEl && title) titleEl.textContent = title;
      if (textEl) textEl.textContent = message;
      confirmResolve = resolve;
      overlay.hidden = false;
      overlay.querySelector("[data-bf-confirm-ok]").focus();
    });
  }

  async function postForm(url, fields) {
    const body = new FormData();
    Object.keys(fields).forEach((key) => body.append(key, fields[key]));
    const response = await fetch(url, {
      method: "POST",
      body,
      headers: {
        "X-CSRFToken": getCookie("csrftoken"),
        "X-Requested-With": "XMLHttpRequest",
      },
      credentials: "same-origin",
    });
    let data = {};
    try {
      data = await response.json();
    } catch (error) {
      data = { ok: false, error: "خطا در ارتباط با سرور. دوباره امتحان کنید." };
    }
    return { response, data };
  }

  sections.forEach((section) => {
    const kind = section.dataset.kind;
    const objectId = section.dataset.objectId;

    section.querySelectorAll("[data-comments-page]").forEach((link) => {
      link.addEventListener("click", (event) => {
        event.preventDefault();
        const url = new URL(window.location.href);
        url.searchParams.set("comments_page", link.dataset.commentsPage);
        url.hash = "comments";
        window.location.href = url.toString();
      });
    });

    /* ==================== Reactions ==================== */

    const buttons = section.querySelectorAll("[data-reaction]");
    const likeCount = section.querySelector("[data-like-count]");
    const dislikeCount = section.querySelector("[data-dislike-count]");

    function applyReaction(data) {
      if (likeCount) likeCount.textContent = data.likes;
      if (dislikeCount) dislikeCount.textContent = data.dislikes;
      buttons.forEach((btn) => {
        const active = Number(btn.dataset.reaction) === Number(data.user_reaction);
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      });
    }

    buttons.forEach((btn) => {
      btn.addEventListener("click", async () => {
        btn.disabled = true;
        try {
          const { response, data } = await postForm("/interactive/api/reaction/", {
            kind,
            object_id: objectId,
            value: btn.dataset.reaction,
          });
          if (response.status === 401) {
            goToLogin(data);
            return;
          }
          if (!data.ok) {
            toast(data.error || "ثبت ریکشن انجام نشد.");
            return;
          }
          applyReaction(data);
        } catch (error) {
          toast("خطا در ارتباط با سرور. دوباره امتحان کنید.");
        } finally {
          btn.disabled = false;
        }
      });
    });

    /* ==================== Comments ==================== */

    const form = section.querySelector("[data-comment-form]");
    if (!form) return;

    const list = section.querySelector("[data-comments-list]");
    const countEl = section.querySelector("[data-comments-count]");
    const errorEl = section.querySelector("[data-comment-error]");
    const textarea = form.querySelector("textarea[name='body']");
    const submit = form.querySelector("button[type='submit']");

    /* ==================== Comment owner edit / delete ==================== */

    if (list) {
      list.addEventListener("click", async (event) => {
        const item = event.target.closest("[data-comment-item]");
        if (!item) return;
        const id = item.dataset.commentId;
        const bodyEl = item.querySelector("[data-comment-body]");
        const editForm = item.querySelector("[data-comment-edit-form]");

        if (event.target.closest("[data-comment-edit-btn]")) {
          if (editForm) {
            editForm.hidden = false;
            if (bodyEl) bodyEl.hidden = true;
            const area = editForm.querySelector("textarea[name='body']");
            if (area) area.focus();
          }
          return;
        }

        if (event.target.closest("[data-comment-edit-cancel]")) {
          if (editForm) editForm.hidden = true;
          if (bodyEl) bodyEl.hidden = false;
          return;
        }

        if (event.target.closest("[data-comment-delete-btn]")) {
          const btn = event.target.closest("[data-comment-delete-btn]");
          const confirmed = await showConfirmDialog(
            "آیا مطمئن هستید که این نظر حذف شود؟ بعد از حذف در بخش «کامنت‌های من» نمایش داده نمی‌شود.",
            "حذف نظر"
          );
          if (!confirmed) return;
          btn.disabled = true;
          try {
            const { response, data } = await postForm("/interactive/api/comment/" + id + "/delete/", {});
            if (response.status === 401) {
              goToLogin(data);
              return;
            }
            if (!data.ok) {
              toast(data.error || "حذف نظر انجام نشد.");
              return;
            }
            item.remove();
            if (countEl) countEl.textContent = data.count;
            toast("نظر شما حذف شد.");
          } catch (error) {
            toast("خطا در ارتباط با سرور. دوباره امتحان کنید.");
          } finally {
            btn.disabled = false;
          }
        }
      });

      list.addEventListener("submit", async (event) => {
        const editForm = event.target.closest("[data-comment-edit-form]");
        if (!editForm) return;
        event.preventDefault();
        const item = editForm.closest("[data-comment-item]");
        if (!item) return;
        const id = item.dataset.commentId;
        const area = editForm.querySelector("textarea[name='body']");
        const errEl = editForm.querySelector("[data-comment-edit-error]");
        const text = (area ? area.value : "").trim();
        if (errEl) errEl.textContent = "";
        if (!text) {
          if (errEl) errEl.textContent = "متن نظر را وارد کنید.";
          if (area) area.focus();
          return;
        }
        const saveBtn = editForm.querySelector("button[type='submit']");
        if (saveBtn) saveBtn.disabled = true;
        try {
          const { response, data } = await postForm("/interactive/api/comment/" + id + "/edit/", { body: text });
          if (response.status === 401) {
            goToLogin(data);
            return;
          }
          if (!data.ok) {
            if (errEl) errEl.textContent = data.error || "ویرایش نظر انجام نشد.";
            return;
          }
          const tmp = document.createElement("div");
          tmp.innerHTML = data.html;
          const newItem = tmp.firstElementChild;
          if (newItem) item.replaceWith(newItem);
          toast("نظر شما ویرایش شد.");
        } catch (error) {
          toast("خطا در ارتباط با سرور. دوباره امتحان کنید.");
        } finally {
          if (saveBtn) saveBtn.disabled = false;
        }
      });
    }

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (errorEl) errorEl.textContent = "";
      const text = textarea.value.trim();
      if (!text) {
        if (errorEl) errorEl.textContent = "متن نظر را وارد کنید.";
        textarea.focus();
        return;
      }

      submit.disabled = true;
      try {
        const { response, data } = await postForm("/interactive/api/comment/", {
          kind,
          object_id: objectId,
          body: text,
        });
        if (response.status === 401) {
          goToLogin(data);
          return;
        }
        if (!data.ok) {
          if (errorEl) errorEl.textContent = data.error || "ثبت نظر انجام نشد.";
          return;
        }
        const empty = list.querySelector("[data-comments-empty]");
        if (empty) empty.remove();
        list.insertAdjacentHTML("beforeend", data.html);
        if (countEl) countEl.textContent = data.count;
        textarea.value = "";
        toast("نظر شما ثبت شد.");
      } catch (error) {
        if (errorEl) errorEl.textContent = "خطا در ارتباط با سرور. دوباره امتحان کنید.";
      } finally {
        submit.disabled = false;
      }
    });
  });
});
