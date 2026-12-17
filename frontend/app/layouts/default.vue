<script setup lang="ts">
import type { TournamentSummary } from '~/types'

const route = useRoute()
const { theme, toggle } = useTheme()
const { isAdmin, logout } = useAdmin()

const { data: tournaments, refresh } = await useFetch<TournamentSummary[]>('/api/tournaments', {
  key: 'tournaments',
  default: () => [],
})
// Any change can affect names/status in the sidebar list.
useLive(() => refresh())
const liveStatus = useLiveStatus()
const presentation = usePresentation()

const active = computed(() => (tournaments.value ?? []).filter((t) => t.status !== 'finished').slice(0, 6))

function signOut() {
  logout()
  useToast().show('Abgemeldet')
}
</script>

<template>
  <div>
    <aside v-if="!presentation">
      <div class="sidebar">
        <div class="nav-items stack gap-32">
          <NuxtLink to="/" class="logo row gap-12">
            <div class="logo-mark"><span class="icon">sports_esports</span></div>
            <div class="stack">
              <h5>Kaindorf Games</h5>
              <p class="small">Smash-Turniere</p>
            </div>
          </NuxtLink>

          <nav class="stack gap-4">
            <NuxtLink to="/" class="element row gap-12" :class="{ active: route.path === '/' }">
              <span class="icon">home</span>
              <p>Übersicht</p>
            </NuxtLink>
            <NuxtLink
              v-for="t in active"
              :key="t.id"
              :to="`/tournament/${t.id}`"
              class="element row gap-12 tournament"
              :class="{ active: route.path === `/tournament/${t.id}` }"
            >
              <span class="icon">trophy</span>
              <p class="ellipsis">{{ t.name }}</p>
              <span v-if="t.status === 'running'" class="live" title="Läuft" />
            </NuxtLink>
          </nav>
        </div>

        <div class="profile-actions stack gap-8">
          <div class="live-status row gap-8 desktop-only" :class="`is-${liveStatus}`">
            <span class="dot" />
            <p class="small">
              {{ liveStatus === 'live' ? 'Live – aktualisiert automatisch' : liveStatus === 'connecting' ? 'Verbinde …' : 'Offline – verbinde neu …' }}
            </p>
          </div>
          <hr class="desktop-only">
          <NuxtLink v-if="!isAdmin" to="/login" class="element row gap-12" :class="{ active: route.path === '/login' }">
            <span class="icon">login</span>
            <p>Admin-Login</p>
          </NuxtLink>
          <button v-else class="element row gap-12" @click="signOut">
            <span class="icon">logout</span>
            <p>Abmelden</p>
          </button>
          <button class="element row gap-12" :aria-label="theme === 'dark' ? 'Helles Design' : 'Dunkles Design'" @click="toggle">
            <span class="icon">{{ theme === 'dark' ? 'light_mode' : 'dark_mode' }}</span>
            <p>{{ theme === 'dark' ? 'Helles Design' : 'Dunkles Design' }}</p>
          </button>
        </div>
      </div>
    </aside>

    <div class="page-wrapper" :class="{ full: presentation }">
      <slot />
    </div>
  </div>
</template>

<style scoped>
aside {
  bottom: 0;
  left: 0;
  position: fixed;
  top: 0;
  width: 330px;
  z-index: 90;
}
.sidebar {
  background-color: var(--surface);
  border-right: 1px solid var(--line);
  display: flex;
  flex-direction: column;
  height: 100%;
}
.nav-items {
  flex-grow: 1;
  overflow-y: auto;
  padding: 48px 32px 32px;
}
.logo { color: inherit; }
.logo-mark {
  align-items: center;
  background: var(--primary);
  border-radius: 12px;
  color: #fff;
  display: flex;
  flex-shrink: 0;
  height: 48px;
  justify-content: center;
  width: 48px;
}
.profile-actions { padding: 4px 32px 32px; }

.element {
  background: none;
  border: none;
  border-radius: 8px;
  color: var(--text);
  cursor: pointer;
  font: inherit;
  padding: 12px;
  text-align: left;
  transition: 0.25s;
  width: 100%;
}
.element p { color: var(--text); font-weight: 500; }
.element:hover { background-color: var(--surface-hover); }
.element.active { background-color: var(--secondary-soft); color: var(--secondary); }
.element.active p { color: var(--secondary); }
.element.tournament p { flex: 1; }
.live {
  animation: pulse 1.2s ease-in-out infinite alternate;
  background: var(--secondary);
  border-radius: 50%;
  flex-shrink: 0;
  height: 8px;
  width: 8px;
}
@keyframes pulse { from { opacity: 0.3; } to { opacity: 1; } }

.page-wrapper { margin-left: 330px; }
.page-wrapper.full { margin-left: 0; }

.live-status { padding: 0 12px 8px; }
.live-status .dot { border-radius: 50%; flex-shrink: 0; height: 8px; width: 8px; background: var(--warning); }
.live-status.is-live .dot { background: var(--secondary); animation: pulse 1.2s ease-in-out infinite alternate; }
.live-status.is-connecting .dot { background: var(--text); }

@media screen and (max-width: 768px) {
  aside { top: auto; width: auto; right: 0; }
  .sidebar {
    border-right: none;
    border-top-left-radius: 16px;
    border-top-right-radius: 16px;
    box-shadow: var(--shadow);
    flex-direction: row;
    padding: 8px 12px 16px;
  }
  .nav-items { flex-direction: row; overflow-x: auto; padding: 0; gap: 4px; }
  .nav-items nav { flex-direction: row; }
  .logo, .element p, .desktop-only { display: none; }
  .element { width: auto; }
  .profile-actions { flex-direction: row; padding: 0; }
  .page-wrapper { margin-left: 0; }
}
</style>
