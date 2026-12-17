import type { TournamentStatus } from '~/types'

export const statusLabel: Record<TournamentStatus, string> = {
  setup: 'Vorbereitung',
  running: 'Läuft',
  finished: 'Beendet',
}

export const statusChip: Record<TournamentStatus, string> = {
  setup: 'warning',
  running: 'secondary',
  finished: 'primary',
}

export function placeLabel(place: number | null | undefined): string {
  return place ? `${place}.` : '–'
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString('de-AT', { day: '2-digit', month: '2-digit', year: 'numeric' })
}

/** Event time zone. Fixed so server-rendered and browser output match. */
export const TIME_ZONE = 'Europe/Vienna'

export function formatTime(iso: string | null | undefined): string {
  if (!iso) return ''
  return new Date(iso).toLocaleTimeString('de-AT', { hour: '2-digit', minute: '2-digit', timeZone: TIME_ZONE })
}

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString('de-AT', {
    weekday: 'short', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit', timeZone: TIME_ZONE,
  })
}

function zoneParts(d: Date) {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: TIME_ZONE, hourCycle: 'h23',
    year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit',
  }).formatToParts(d)
  const get = (t: string) => Number(parts.find((p) => p.type === t)?.value)
  return { y: get('year'), mo: get('month'), d: get('day'), h: get('hour'), mi: get('minute'), s: get('second') }
}

/** ISO string -> value for <input type="datetime-local">, as Vienna wall-clock time. */
export function toLocalInput(iso: string | null): string {
  if (!iso) return ''
  const p = zoneParts(new Date(iso))
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${p.y}-${pad(p.mo)}-${pad(p.d)}T${pad(p.h)}:${pad(p.mi)}`
}

/** "2026-12-18T09:00" (Vienna wall-clock time) -> UTC ISO string. */
export function fromLocalInput(value: string): string {
  const [date, time] = value.split('T')
  const [y, mo, d] = date!.split('-').map(Number)
  const [h, mi] = time!.split(':').map(Number)
  const asUtc = Date.UTC(y!, mo! - 1, d!, h!, mi!)
  // Offset of the zone at that moment (handles summer time).
  const p = zoneParts(new Date(asUtc))
  const offset = Date.UTC(p.y, p.mo - 1, p.d, p.h, p.mi, p.s) - asUtc
  return new Date(asUtc - offset).toISOString()
}
