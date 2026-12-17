<script setup lang="ts">
const open = defineModel<boolean>({ required: true })
defineProps<{ title: string; icon?: string }>()

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') open.value = false
}
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <Teleport to="body">
    <Transition name="fade">
      <div v-if="open" class="wrapper" @click.self="open = false">
        <KgCard padding="lg" class="dialog" role="dialog" aria-modal="true">
          <div class="stack gap-24">
            <div class="row gap-12 between">
              <div class="row gap-12">
                <span v-if="icon" class="icon title-icon">{{ icon }}</span>
                <h5>{{ title }}</h5>
              </div>
              <button class="close" aria-label="Schließen" @click="open = false"><span class="icon">close</span></button>
            </div>
            <slot />
          </div>
        </KgCard>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.wrapper {
  align-items: center;
  background-color: var(--overlay);
  display: flex;
  inset: 0;
  justify-content: center;
  padding: 16px;
  position: fixed;
  z-index: 200;
}
.dialog {
  max-height: calc(100vh - 32px);
  max-width: 560px;
  overflow: auto;
  width: 100%;
}
.title-icon { color: var(--primary); }
.close {
  background: none;
  border: none;
  border-radius: 50%;
  color: var(--text);
  cursor: pointer;
  display: flex;
  padding: 6px;
}
.close:hover { background: var(--surface-hover); }
.fade-enter-from, .fade-leave-to { opacity: 0; }
.fade-enter-active, .fade-leave-active { transition: opacity 0.2s ease; }
</style>
