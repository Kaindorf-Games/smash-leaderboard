<script setup lang="ts">
// Scales its content (up or down) so it fits the available box without scrolling.
const props = withDefaults(defineProps<{ maxScale?: number }>(), { maxScale: 1.75 })

const outer = ref<HTMLElement>()
const inner = ref<HTMLElement>()
const scale = ref(1)
const offsetX = ref(0)

function measure() {
  if (!outer.value || !inner.value) return
  // offsetWidth/Height ignore transforms, so this is the natural size.
  const w = inner.value.offsetWidth
  const h = inner.value.offsetHeight
  if (!w || !h) return
  const s = Math.min(outer.value.clientWidth / w, outer.value.clientHeight / h, props.maxScale)
  scale.value = s
  offsetX.value = Math.max(0, (outer.value.clientWidth - w * s) / 2)
}

let ro: ResizeObserver | undefined
onMounted(() => {
  ro = new ResizeObserver(measure)
  if (outer.value) ro.observe(outer.value)
  if (inner.value) ro.observe(inner.value)
  measure()
})
onBeforeUnmount(() => ro?.disconnect())
</script>

<template>
  <div ref="outer" class="outer">
    <div ref="inner" class="inner" :style="{ transform: `translateX(${offsetX}px) scale(${scale})` }">
      <slot />
    </div>
  </div>
</template>

<style scoped>
.outer { flex: 1; min-height: 0; overflow: hidden; position: relative; width: 100%; }
.inner { left: 0; position: absolute; top: 0; transform-origin: top left; width: max-content; }
</style>
