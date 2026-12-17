export default defineNuxtConfig({
  compatibilityDate: '2026-12-01',
  devtools: { enabled: false },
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
    // Where the Nuxt server forwards /api/** to. Override with NUXT_API_URL.
    apiUrl: 'http://localhost:8000',
    public: {
      // WebSocket for live updates. Empty = same host (/api/ws via nginx).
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
