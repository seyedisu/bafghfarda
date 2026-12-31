const CACHE_NAME = "bafgh-farda-v14";

const CACHE_MAX_AGE = 1000 * 60 * 60 * 24 * 7;


// -----------------------------------------
// Offline page
// -----------------------------------------

const OFFLINE_URL = "/offline-page";


// -----------------------------------------
// Metadata
// -----------------------------------------

const METADATA_URL = "/__pwa_metadata__/page-access";


// -----------------------------------------
// Precache
// -----------------------------------------

const PRECACHE_URLS = [
    OFFLINE_URL,
    "/static/manifest.json"
];


// -----------------------------------------
// Static assets
// -----------------------------------------

const STATIC_ASSET_REGEX =
    /\.(css|js|png|jpg|jpeg|gif|svg|webp|ico|woff|woff2|ttf|otf|json)(\?.*)?$/i;


// =========================================================
// INSTALL
// =========================================================

self.addEventListener("install", (event) => {

    console.log("[SW] Installing:", CACHE_NAME);

    self.skipWaiting();

    event.waitUntil(

        caches.open(CACHE_NAME)
            .then((cache) => {

                return cache.addAll(PRECACHE_URLS);

            })

    );

});


// =========================================================
// ACTIVATE
// =========================================================

self.addEventListener("activate", (event) => {

    console.log("[SW] Activating:", CACHE_NAME);

    event.waitUntil(

        (async () => {

            // حذف cache نسخه‌های قدیمی
            const cacheNames = await caches.keys();

            await Promise.all(

                cacheNames
                    .filter((name) => name !== CACHE_NAME)
                    .map((name) => caches.delete(name))

            );


            // پاک کردن صفحات منقضی
            await cleanupOldPages();


            // کنترل تمام صفحات
            await self.clients.claim();

        })()

    );

});


// =========================================================
// FETCH
// =========================================================

self.addEventListener("fetch", (event) => {

    const request = event.request;

    // فقط GET
    if (request.method !== "GET") {
        return;
    }


    const url = new URL(request.url);

    // -----------------------------------------
    // admin page
    // -----------------------------------------

    if (url.pathname.startsWith('/admin')) {
        return;
    }

    // -----------------------------------------
    // ckeditor page
    // -----------------------------------------

    if (url.pathname.startsWith('/ckeditor')) {
        return;
    }
    
    // -----------------------------------------
    // HTML navigation
    // -----------------------------------------

    if (request.mode === "navigate") {

        const networkPromise = refreshNavigation(request);

        event.waitUntil(
            networkPromise.catch(() => {})
        );

        event.respondWith(

            respondWithNavigation(request, networkPromise)

        );

        return;
    }


    // -----------------------------------------
    // Static assets
    // -----------------------------------------

    if (
        url.origin === self.location.origin &&
        STATIC_ASSET_REGEX.test(
            url.pathname + url.search
        )
    ) {

        const assetPromise = refreshStaticAsset(request);

        event.waitUntil(
            assetPromise.catch(() => {})
        );

        event.respondWith(

            respondWithStaticAsset(request, assetPromise)

        );

        return;
    }


    // -----------------------------------------
    // Other GET requests
    // -----------------------------------------

    event.respondWith(

        fetch(request)
            .catch(() => caches.match(request))

    );

});


// =========================================================
// NAVIGATION
// =========================================================

async function respondWithNavigation(request, networkPromise) {
    const cache = await caches.open(CACHE_NAME);

    // =========================================
    // اول شبکه (صفحات شخصی‌سازی‌شده و پویا نباید کهنه بمانند)
    // =========================================

    try {
        const networkResponse = await networkPromise;

        if (networkResponse && networkResponse.ok) {
            updateLastAccess(request.url).catch(() => {});
            return networkResponse;
        }

        const cachedResponse = await cache.match(request);

        if (cachedResponse) {
            console.log(
                "[SW] 📦 Serving cached page:",
                request.url
            );
            updateLastAccess(request.url).catch(() => {});
            return cachedResponse;
        }

        return networkResponse;
    } catch (networkError) {

        // =========================================
        // شبکه در دسترس نیست → نسخه کش‌شده
        // =========================================

        const cachedResponse = await cache.match(request);

        if (cachedResponse) {
            console.log(
                "[SW] 📦 Serving cached page (offline):",
                request.url
            );
            updateLastAccess(request.url).catch(() => {});
            return cachedResponse;
        }

        console.log(
            "[SW] 🌐 Server unavailable:",
            request.url
        );

        // =========================================
        // OFFLINE + NOT CACHED
        // =========================================

        const offlinePage =
            await cache.match(OFFLINE_URL);

        if (offlinePage) {
            return offlinePage;
        }

        return new Response(
            "شما آفلاین هستید.",
            {
                status: 503,
                headers: {
                    "Content-Type":
                        "text/plain; charset=utf-8"
                }
            }
        );
    }
}


async function refreshNavigation(request) {
    const networkResponse = await fetch(request, {
        cache: "no-store"
    });

    console.log(
        "[SW] Network:",
        request.url,
        networkResponse.status
    );

    if (networkResponse.ok) {
        const cache = await caches.open(CACHE_NAME);

        // نسخه جدید را در Cache Storage ذخیره کن
        await cache.put(
            request,
            networkResponse.clone()
        );

        // زمان آخرین دسترسی
        await updateLastAccess(request.url);

        await cleanupOldPages();

        console.log(
            "[SW] ✅ Updated cache:",
            request.url
        );
    }

    return networkResponse;
}


// =========================================================
// STATIC ASSETS
// =========================================================

async function respondWithStaticAsset(request, assetPromise) {

    const cache =
        await caches.open(CACHE_NAME);


    /*
     * اول cache
     */

    const cached =
        await cache.match(request);


    if (cached) {

        return cached;

    }


    /*
     * اگر نبود، از اینترنت بگیر
     */

    try {

        return await assetPromise;

    } catch (error) {

        console.log(
            "[SW] ❌ Asset unavailable:",
            request.url
        );


        return new Response(
            "",
            {
                status: 504
            }
        );

    }

}


async function refreshStaticAsset(request) {

    const networkResponse =
        await fetch(request, {
            cache: "no-cache"
        });


    if (networkResponse.ok) {

        const cache =
            await caches.open(CACHE_NAME);

        await cache.put(
            request,
            networkResponse.clone()
        );

        console.log(
            "[SW] ✅ Updated asset:",
            request.url
        );

    }


    return networkResponse;

}


// =========================================================
// GET METADATA
// =========================================================

async function getAccessMetadata() {

    const cache =
        await caches.open(CACHE_NAME);


    const response =
        await cache.match(METADATA_URL);


    if (!response) {

        return {};

    }


    try {

        return await response.json();

    } catch (error) {

        console.error(
            "[SW] Metadata corrupted"
        );

        return {};

    }

}


// =========================================================
// SAVE METADATA
// =========================================================

async function saveAccessMetadata(metadata) {

    const cache =
        await caches.open(CACHE_NAME);


    const response = new Response(

        JSON.stringify(metadata),

        {
            headers: {
                "Content-Type":
                    "application/json"
            }
        }

    );


    await cache.put(
        METADATA_URL,
        response
    );

}


// =========================================================
// UPDATE LAST ACCESS
// =========================================================

async function updateLastAccess(url) {

    const metadata =
        await getAccessMetadata();


    metadata[url] =
        Date.now();


    await saveAccessMetadata(
        metadata
    );


    console.log(
        "[SW] 🕐 Last access updated:",
        url
    );

}


// =========================================================
// CLEANUP OLD PAGES
// =========================================================

async function cleanupOldPages() {

    const cache =
        await caches.open(CACHE_NAME);


    const metadata =
        await getAccessMetadata();


    const now =
        Date.now();


    let changed = false;


    /*
     * هر URL موجود در metadata
     * را بررسی می‌کنیم.
     */

    for (const url of Object.keys(metadata)) {

        const lastAccess =
            Number(metadata[url]);


        /*
         * چند میلی‌ثانیه از آخرین بازدید گذشته؟
         */

        const age =
            now - lastAccess;


        /*
         * اگر بیشتر از TTL بود:
         */

        if (age >= CACHE_MAX_AGE) {

            console.log(
                "[SW] 🗑️ Expired:",
                url,
                "age:",
                age
            );


            /*
             * صفحه را از cache حذف کن
             */

            await cache.delete(
                url
            );


            /*
             * timestamp را هم حذف کن
             */

            delete metadata[url];

            changed = true;

        }

    }


    /*
     * metadata را فقط اگر تغییر کرده ذخیره کن
     */

    if (changed) {

        await saveAccessMetadata(
            metadata
        );

    }

}


// =========================================================
// MESSAGE
// =========================================================

self.addEventListener("message", (event) => {

    if (
        event.data ===
        "REVALIDATE_CACHE"
    ) {

        event.waitUntil(

            revalidateCachedPages()

        );

    }

});


// =========================================================
// REVALIDATE
// =========================================================

async function revalidateCachedPages() {

    console.log(
        "[SW] Revalidating..."
    );


    /*
     * اول صفحات منقضی را حذف کن
     */

    await cleanupOldPages();


    const cache =
        await caches.open(CACHE_NAME);


    const requests =
        await cache.keys();


    /*
     * فقط HTML pages
     */

    const pageRequests =
        requests.filter((request) => {

            const url =
                new URL(request.url);


            return (

                request.method === "GET"

                &&

                url.origin ===
                    self.location.origin

                &&

                !STATIC_ASSET_REGEX.test(
                    url.pathname +
                    url.search
                )

                &&

                url.pathname !==
                    OFFLINE_URL

                &&

                request.url !==
                    new URL(
                        METADATA_URL,
                        self.location.origin
                    ).href

            );

        });


    let changedCount = 0;


    await Promise.all(

        pageRequests.map(
            async (request) => {

                try {

                    const freshResponse =
                        await fetch(
                            request,
                            {
                                cache: "no-cache"
                            }
                        );


                    if (!freshResponse.ok) {
                        return;
                    }


                    const cachedResponse =
                        await cache.match(
                            request
                        );


                    if (!cachedResponse) {

                        await cache.put(
                            request,
                            freshResponse.clone()
                        );

                        return;

                    }


                    const freshText =
                        await freshResponse
                            .clone()
                            .text();


                    const cachedText =
                        await cachedResponse
                            .clone()
                            .text();


                    if (
                        freshText !==
                        cachedText
                    ) {

                        await cache.put(
                            request,
                            freshResponse.clone()
                        );


                        changedCount++;


                        console.log(
                            "[SW] 🔄 Updated:",
                            request.url
                        );

                    }

                } catch (error) {

                    console.log(
                        "[SW] Revalidation failed:",
                        request.url
                    );

                }

            }

        )

    );


    /*
     * دوباره cleanup
     */

    await cleanupOldPages();


    /*
     * اطلاع به تب‌ها
     */

    const clients =
        await self.clients.matchAll();


    clients.forEach((client) => {

        client.postMessage({

            type:
                "REVALIDATE_DONE",

            changedCount

        });

    });


    console.log(
        "[SW] Revalidation complete"
    );

}
