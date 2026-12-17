<script setup lang="ts">
const { toasts } = useToast()
</script>

<template>
  <div class="toasts">
    <TransitionGroup name="toast">
      <div v-for="t in toasts" :key="t.id" class="toast" :class="t.kind">
        <span class="icon">{{ t.kind === 'success' ? 'check_circle' : 'error' }}</span>
        <p>{{ t.text }}</p>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toasts {
  align-items: center;
  display: flex;
  flex-direction: column;
  gap: 8px;
  left: calc(50% + 165px);
  position: fixed;
  top: 32px;
  transform: translateX(-50%);
  z-index: 500;
}
.toast {
  align-items: center;
  border-radius: 12px;
  color: #fff;
  display: flex;
  gap: 8px;
  max-width: 80vw;
  padding: 12px 16px;
}
.toast p { color: #fff; font-weight: 500; }
.success { background: var(--secondary); }
.error { background: var(--error); }
.warning { background: var(--warning); }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateY(-100%); }
.toast-enter-active, .toast-leave-active { transition: all 0.25s ease; }
@media screen and (max-width: 768px) {
  .toasts { left: 50%; }
}
</style>
