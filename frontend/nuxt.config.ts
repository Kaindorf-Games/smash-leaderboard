export default defineNuxtConfig({
  compatibilityDate: '2026-12-01',
  devtools: { enabled: false },
  // Single-page app: `nuxi generate` emits static files that FastAPI serves
  // from the same image and port as the API (see /Dockerfile).
  ssr: false,
  css: [
    '@fontsource/poppins/400.css',
    '@fontsource/poppins/500.css',
    '@fontsource/poppins/600.css',
    '@fontsource/outfit/400.css',
    '@fontsource/outfit/600.css',
    'material-symbols/rounded.css',
    '~/assets/css/main.css',
  ],
  runtimeConfig: {
    // `nuxt dev` forwards /api/** here (server/routes/api). Override with NUXT_API_URL.
    apiUrl: 'http://localhost:8000',
    public: {
      // WebSocket for live updates. Empty = same host and port as the page.
      wsUrl: '',
    },
  },
  $development: {
    // `nuxt dev` can't proxy WebSockets, so talk to the backend directly.
    runtimeConfig: { public: { wsUrl: 'ws://localhost:8000/api/ws' } },
  },
  app: {
    head: {
      htmlAttrs: { lang: 'de' },
      title: 'Kaindorf Games – Smash Turnier',
      meta: [{ name: 'viewport', content: 'width=device-width, initial-scale=1' }],
      link: [{ rel: 'icon', type: 'image/svg+xml', href: '/favicon.svg' }],
    },
  },
})
