// sw.js — кэширует оболочку приложения, чтобы его можно было установить
// и открыть без сети. Расчёты (/api/*) всегда идут на бэкенд.
// При изменении оболочки поднимите VERSION и такой же номер в ?v= у
// style.css и app.js в index.html — тогда браузер не возьмёт старую копию.
const VERSION = '10';
const CACHE_NAME = `nutri-pwa-v${VERSION}`;
const APP_SHELL = [
    '/',
    '/index.html',
    '/style.css',
    '/app.js',
    '/manifest.json',
    '/icons/icon-192.png',
    '/icons/icon-512.png',
    '/icons/apple-touch-icon.png'
];

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then((cache) => cache.addAll(APP_SHELL))
            .then(() => self.skipWaiting())
    );
});

self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys()
            .then((cacheNames) => Promise.all(
                cacheNames
                    .filter((cacheName) => cacheName !== CACHE_NAME)
                    .map((cacheName) => caches.delete(cacheName))
            ))
            .then(() => self.clients.claim())
    );
});

self.addEventListener('fetch', (event) => {
    const { request } = event;

    if (request.method !== 'GET') return;

    const url = new URL(request.url);
    if (url.origin !== self.location.origin) return;

    // API не кэшируем: ответ зависит от введённых продуктов и LLM.
    if (url.pathname.startsWith('/api/')) return;

    // Навигация: сначала сеть, офлайн — сохранённая оболочка.
    if (request.mode === 'navigate') {
        event.respondWith(
            fetch(request)
                .then((response) => {
                    if (response.ok) {
                        const copy = response.clone();
                        caches.open(CACHE_NAME)
                            .then((cache) => cache.put(request, copy));
                    }
                    return response;
                })
                .catch(async () => (
                    await caches.match(request)
                ) || caches.match('/index.html'))
        );
        return;
    }

    // Статика: сначала сеть, чтобы после деплоя сразу подхватывались
    // свежие стили и скрипты; офлайн — копия из кэша. Ссылки в index.html
    // идут с ?v=..., поэтому дополнительно ищем копию без версии.
    event.respondWith(
        fetch(request)
            .then((response) => {
                if (response.ok && response.type === 'basic') {
                    const copy = response.clone();
                    caches.open(CACHE_NAME)
                        .then((cache) => cache.put(request, copy));
                }
                return response;
            })
            .catch(async () => (
                await caches.match(request)
            ) || caches.match(stripVersion(url)) || Response.error())
    );
});

function stripVersion(url) {
    const copy = new URL(url.href);
    copy.search = '';
    return copy.href;
}
