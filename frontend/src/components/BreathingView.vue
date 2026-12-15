<script setup>
defineProps({
  plannedCycles: { type: Number, required: true },
  cueMode: { type: String, required: true },
  reducedMotion: { type: Boolean, default: false },
  timerState: { type: Object, required: true },
  remainingSeconds: { type: Number, required: true },
  isPaused: { type: Boolean, required: true },
})

const emit = defineEmits(['toggle-cue', 'toggle-pause', 'stop-and-leave'])
</script>

<template>
  <section class="card">
    <div class="row-wrap" style="justify-content: space-between;">
      <span class="small-text">
        Breath {{ timerState.currentCycle }} of {{ plannedCycles }}
      </span>
      <button type="button" class="btn btn-quiet" @click="emit('toggle-cue')">
        {{ cueMode === 'text_only' ? 'Switch to visual cue' : 'Switch to text only' }}
      </button>
    </div>

    <div class="breathing-stage">
      <div
        v-if="cueMode === 'visual_and_text'"
        class="ring-wrap"
      >
        <div
          class="breathing-ring"
          :style="{
            transform: reducedMotion ? 'scale(1)' : `scale(${timerState.ringScale.toFixed(4)})`,
            opacity: isPaused ? 0.6 : 1,
          }"
        >
          <div class="cue-label">{{ isPaused ? 'Paused' : timerState.phaseLabel }}</div>
        </div>
      </div>

      <div v-else class="text-only-box">
        <div class="cue-label">{{ isPaused ? 'Paused' : timerState.phaseLabel }}</div>
      </div>

      <p class="muted-text" style="margin: 0.25rem 0;">
        {{
          isPaused
            ? 'Paused. Take your time, or stop whenever you want.'
            : timerState.phaseHelper
        }}
      </p>

      <p class="small-text" style="margin: 0.25rem 0 1.25rem;">
        4s in · 6s out · ~{{ remainingSeconds }}s left
      </p>

      <div class="row-wrap" style="justify-content: center; gap: 0.75rem;">
        <button type="button" class="btn" @click="emit('toggle-pause')">
          {{ isPaused ? 'Resume' : 'Pause' }}
        </button>
        <button type="button" class="btn" @click="emit('stop-and-leave')">
          Stop and leave
        </button>
      </div>
    </div>
  </section>
</template>
