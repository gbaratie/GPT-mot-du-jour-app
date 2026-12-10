/* global SHELL_VERSION, SHELL_PATHS */
const scope = new URL(self.registration.scope);
const prefix = `smart-feed-shell:${scope.pathname}:`;
const version = `${prefix}${SHELL_VERSION}`;
const files = new Map(
  SHELL_PATHS.map((path) => {
    const url = new URL(path, scope);
    return [decodeURIComponent(url.pathname), url.href];
  }),
);

self.addEventListener("install", (event) => {
  event.waitUntil(
    (async () => {
      const cache = await caches.open(version);
      // The new worker only activates after its complete, matching export is stored.
      await cache.addAll([...files.values()].map((url) => new Request(url, { cache: "reload" })));
    })(),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const names = await caches.keys();
      await Promise.all(
        names
          .filter((name) => name.startsWith(prefix) && name !== version)
          .map((name) => caches.delete(name)),
      );
      await self.clients.claim();
    })(),
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== scope.origin || !url.pathname.startsWith(scope.pathname)) return;
  const path = decodeURIComponent(url.pathname);
  const known =
    files.get(path) ??
    (request.mode === "navigate"
      ? (files.get(path.replace(/\/index\.html$/, "/")) ?? files.get(`${path}/`))
      : undefined);
  // Only serve exported build files, never API, reader feedback, or other same-origin apps.
  if (!known) return;
  event.respondWith(
    caches.open(version).then(async (cache) => (await cache.match(known)) ?? fetch(request)),
  );
});
