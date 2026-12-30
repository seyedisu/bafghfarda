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
