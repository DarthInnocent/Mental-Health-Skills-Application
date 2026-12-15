<script setup>
import { onMounted, onUnmounted } from 'vue'

const props = defineProps({
  open: { type: Boolean, required: true },
  notice: { type: String, default: '' },
})

const emit = defineEmits(['close'])

function handleKeydown(e) {
  if (props.open && e.key === 'Escape') {
    emit('close')
  }
}

onMounted(() => {
  window.addEventListener('keydown', handleKeydown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeydown)
})
</script>

<template>
  <div
    v-if="open"
    class="drawer-backdrop"
    role="dialog"
    aria-modal="true"
    aria-labelledby="crisis-drawer-title"
    @click.self="emit('close')"
  >
    <aside class="drawer-panel">
      <div class="row-wrap" style="justify-content: space-between;">
        <h2 id="crisis-drawer-title" class="h1-calm" style="margin: 0;">Crisis support</h2>
        <button type="button" class="btn btn-quiet" @click="emit('close')">
          Return to app
        </button>
      </div>

      <p class="muted-text" style="margin: 0;">
        Steady is an unmonitored coursework prototype and cannot provide crisis intervention.
        If you need immediate support, please use one of the direct options below.
      </p>

      <div v-if="notice" class="reply-box" style="margin-top: 0;">
        {{ notice }}
      </div>

      <div class="resource-card">
        <div style="font-weight: 600;">988 Suicide &amp; Crisis Lifeline (US &amp; Canada)</div>
        <div class="muted-text">Call or text 988 · Available 24/7, free and confidential</div>
      </div>

      <div class="resource-card">
        <div style="font-weight: 600;">Crisis Text Line</div>
        <div class="muted-text">Text HOME to 741741 · Free 24/7 support by text</div>
      </div>

      <div class="resource-card">
        <div style="font-weight: 600;">Emergency Services</div>
        <div class="muted-text">
          Call 911 (or your local emergency number) or go to the nearest emergency room.
        </div>
      </div>

      <div style="margin-top: auto; padding-top: 0.5rem;">
        <button type="button" class="btn btn-block" @click="emit('close')">
          Return to app
        </button>
      </div>
    </aside>
  </div>
</template>
