// Dev only: forward /api/** to the FastAPI backend, so the browser only talks to one origin.
export default defineEventHandler((event) => {
  const { apiUrl } = useRuntimeConfig(event)
  return proxyRequest(event, apiUrl.replace(/\/$/, '') + event.path)
})
