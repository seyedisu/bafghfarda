document.addEventListener("DOMContentLoaded", () => {
    const btn = document.getElementById("share-button");

    if (!btn) return;

    btn.addEventListener("click", async () => {

        const title = btn.dataset.title || document.title;
        const summary = btn.dataset.text || "";
        const url = window.location.href;

	let short_url = url;
        const pathParts = new URL(url).pathname.split("/").filter(Boolean);
        if ((pathParts[0] === "news" || pathParts[0] === "polls") && pathParts[1] && !isNaN(pathParts[1])) {
            short_url = `${window.location.origin}/${pathParts[0]}/${pathParts[1]}/`;
        } else if (pathParts[0] === "interactive" && pathParts[1] === "report" && pathParts[2] && !isNaN(pathParts[2])) {
            short_url = `${window.location.origin}/interactive/report/${pathParts[2]}/`;
        }

        const shareMessage =
            `📰 بافق فردا\n\n` +
            `${title}\n\n` +
            `${summary}\n\n` +
            `🔗 مطالعه کامل خبر:\n${short_url}`;


        const isMobile =
            /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);
        const isTouchDevice =
            isMobile ||
            (navigator.maxTouchPoints > 1 && /Macintosh/i.test(navigator.userAgent)) ||
            (typeof window.matchMedia === "function" && window.matchMedia("(pointer: coarse)").matches);

        // Share menu inside the Android app (WebView has no navigator.share).
        if (window.AndroidShare && typeof window.AndroidShare.share === "function") {
            try {
                if (window.AndroidShare.share(shareMessage)) {
                    return;
                }
            } catch (error) {
                console.error(error);
            }
        }

        if (isTouchDevice && typeof navigator.share === "function") {
            try {
                await navigator.share({
                    text: shareMessage
                });
            } catch (error) {
                if (error.name !== "AbortError") {
                    console.error(error);
                }
            }

            return;
        }

        try {
            await navigator.clipboard.writeText(shareMessage);

            if (window.bafqToast) {
                window.bafqToast("متن اشتراک گذاری کپی شد");
            }

        } catch (error) {
            console.error("Clipboard error:", error);

            const textarea = document.createElement("textarea");

            textarea.value = shareMessage;
            textarea.style.position = "fixed";
            textarea.style.left = "-9999px";

            document.body.appendChild(textarea);

            textarea.select();

            try {
                document.execCommand("copy");

                if (window.bafqToast) {
                    window.bafqToast("متن اشتراک گذاری کپی شد");
                }

            } catch (copyError) {
                console.error(copyError);

                if (window.bafqToast) {
                    window.bafqToast("کپی انجام نشد");
                }
            }

            document.body.removeChild(textarea);
        }
    });
});

function persianDigits(value) {
    return String(value).replace(
        /\d/g,
        digit => "۰۱۲۳۴۵۶۷۸۹"[digit]
    );
}

function formatPostDate() {
    const element = document.getElementById("post-date");

    if (!element) return;

    const value = element.dataset.date;

    if (!value) return;

    // مثال:
    // 2023/01/31 23:48
    const match = value.match(
        /^(\d{4})\/(\d{2})\/(\d{2}) (\d{2}):(\d{2})$/
    );

    if (!match) return;

    const [
        ,
        year,
        month,
        day,
        hour,
        minute
    ] = match;

    // ساخت تاریخ میلادی
    const postDate = new Date(
        Number(year),
        Number(month) - 1,
        Number(day),
        Number(hour),
        Number(minute)
    );

    const now = new Date();

    // تاریخ امروز
    const today = new Date(
        now.getFullYear(),
        now.getMonth(),
        now.getDate()
    );

    // تاریخ دیروز
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);

    // فقط روز پست
    const postDay = new Date(
        postDate.getFullYear(),
        postDate.getMonth(),
        postDate.getDate()
    );

    let dateText;

    // اگر پست امروز منتشر شده
    if (postDay.getTime() === today.getTime()) {

        dateText = "امروز";

    // اگر پست دیروز منتشر شده
    } else if (postDay.getTime() === yesterday.getTime()) {

        dateText = "دیروز";

    // اگر مربوط به روز دیگری است
    } else {

        const formatter = new Intl.DateTimeFormat(
            "fa-IR-u-ca-persian",
            {
                year: "numeric",
                month: "long",
                day: "numeric"
            }
        );

        const parts = formatter.formatToParts(postDate);

        const jalaliYear =
            parts.find(part => part.type === "year").value;

        const jalaliMonth =
            parts.find(part => part.type === "month").value;

        const jalaliDay =
            parts.find(part => part.type === "day").value;

        dateText =
            `${jalaliDay} ${jalaliMonth} ${jalaliYear}`;
    }

    const timeText = `${hour}:${minute}`;

    element.textContent =
        `منتشرشده در: ${dateText}، ساعت ${persianDigits(timeText)}`;
}

formatPostDate();
