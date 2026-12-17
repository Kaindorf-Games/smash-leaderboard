<script setup lang="ts">
withDefaults(
  defineProps<{
    variant?: 'solid' | 'opaque' | 'outlined'
    color?: 'primary' | 'secondary' | 'warning' | 'error'
    icon?: string
    big?: boolean
    disabled?: boolean
    loading?: boolean
    type?: 'button' | 'submit'
  }>(),
  { variant: 'solid', color: 'primary', type: 'button' },
)
</script>

<template>
  <button
    :type="type"
    :class="[variant, color, { big, disabled: disabled || loading }]"
    :disabled="disabled || loading"
  >
    <span v-if="loading" class="icon spin">progress_activity</span>
    <span v-else-if="icon" class="icon">{{ icon }}</span>
    <div v-if="$slots.default"><slot /></div>
  </button>
</template>

<style scoped>
button {
  align-items: center;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  display: inline-flex;
  font-family: inherit;
  gap: 4px;
  justify-content: center;
  outline: 3px solid transparent;
  padding: 8px 12px;
  text-align: center;
  transition: 0.25s;
}
button div {
  font-size: 0.875rem;
  font-weight: 500;
  letter-spacing: 0.1em;
  line-height: 24px;
  padding: 0 4px;
}
button.big { padding-bottom: 12px; padding-top: 12px; }
button:active { transform: scale(0.95); }

.solid { color: #fff; }
.solid.primary { background: var(--primary); }
.solid.secondary { background: var(--secondary); }
.solid.warning { background: var(--warning); }
.solid.error { background: var(--error); }
.solid.primary:hover, .solid.primary:focus-visible { outline-color: var(--primary-ring); }
.solid.secondary:hover, .solid.secondary:focus-visible { outline-color: var(--secondary-ring); }
.solid.warning:hover, .solid.error:hover { outline-color: var(--error-soft); }

.opaque.primary { background: var(--primary-soft); color: var(--primary); }
.opaque.secondary { background: var(--secondary-soft); color: var(--secondary); }
.opaque.warning { background: var(--warning-soft); color: var(--warning); }
.opaque.error { background: var(--error-soft); color: var(--error); }
.opaque:hover, .opaque:focus-visible { outline-color: currentColor; }

.outlined {
  background: transparent;
  color: var(--text);
  outline: 2px solid var(--line);
}
.outlined:hover, .outlined:focus-visible { background: var(--primary-ring); outline-color: var(--primary-ring); }

button.disabled {
  cursor: default;
  filter: saturate(0.5) opacity(0.33);
}
button.disabled:hover { outline-color: transparent; }
button.disabled:active { transform: none; }

.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
</style>
