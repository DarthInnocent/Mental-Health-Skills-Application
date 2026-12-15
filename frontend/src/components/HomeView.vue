<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  entryMode: { type: String, required: true },
  selectedCycles: { type: Number, required: true },
  usualCycles: { type: Number, required: true },
  cueMode: { type: String, required: true },
  offline: { type: Boolean, default: false },
  preMessageReply: { type: Object, default: null },
  sendingMessage: { type: Boolean, default: false },
  lastRunSummary: { type: Object, default: null },
})

const emit = defineEmits([
  'start',
  'select-cycles',
  'toggle-cue',
  'toggle-entry-mode',
  'open-history',
  'send-pre-note',
])

const noteText = ref('')
const simulateFailure = ref(false)

const cycleSecondsLabel = computed(() => props.selectedCycles * 10)
const isUsual = computed(() => props.selectedCycles === props.usualCycles)

function submitNote() {
  const trimmed = noteText.value.trim()
  if (!trimmed || props.sendingMessage) return
  emit('send-pre-note', {
    content: trimmed,
    simulateFailure: simulateFailure.value,
  })
  noteText.value = ''
}
</script>

<template>
  <!-- Contracted Simpler View (D1) with 1-tap Show options override (R4) -->
  <section v-if="entryMode === 'simpler'" class="simpler-wrapper card">
    <div class="row-wrap" style="justify-content: space-between; margin-bottom: 1.25rem;">
      <span class="small-text">Simpler view</span>
      <button type="button" class="btn btn-quiet" @click="emit('toggle-entry-mode', 'standard')">
        Show options
      </button>
    </div>

    <h1 class="h1-calm">Paced breathing (4-6)</h1>
    <p class="muted-text" style="margin-top: 0.25rem; margin-bottom: 1.5rem;">
      Inhale 4 · Exhale 6 · about {{ cycleSecondsLabel }} seconds
    </p>

    <button type="button" class="btn btn-primary btn-block" @click="emit('start')">
      Start 4-6 breathing
    </button>
  </section>

  <!-- Standard Calm Entry Mode -->
  <section v-else class="card">
    <h1 class="h1-calm">Paced breathing (4-6)</h1>
    <p class="muted-text" style="margin-top: 0.2rem; margin-bottom: 1.25rem;">
      Inhale for 4 seconds, exhale for 6 seconds. Guided sequence stays under 90 seconds.
    </p>

    <p v-if="lastRunSummary" class="small-text" style="margin-top: 0; margin-bottom: 1rem;">
      Last round: 4-6 breathing ·
      <template v-if="lastRunSummary.status === 'completed'">
        {{ lastRunSummary.completed_cycles }} breaths · completed
      </template>
      <template v-else>
        stopped early ({{ lastRunSummary.completed_cycles }} of {{ lastRunSummary.planned_cycles }} breaths)
      </template>
    </p>

    <button type="button" class="btn btn-primary btn-block" @click="emit('start')">
      Start 4-6 breathing ({{ isUsual ? 'usual · ' : '' }}{{ cycleSecondsLabel }}s)
    </button>

    <div class="row-wrap" style="margin-top: 1rem;">
      <span class="small-text" style="margin-right: 0.25rem;">Length:</span>
      <button
        type="button"
        class="btn btn-quiet"
        :class="{ 'btn-selected': selectedCycles === 6 }"
        @click="emit('select-cycles', 6)"
      >
        Shorter · 60s
      </button>
      <button
        type="button"
        class="btn btn-quiet"
        :class="{ 'btn-selected': selectedCycles === 7 }"
        @click="emit('select-cycles', 7)"
      >
        Standard · 70s
      </button>
      <button
        type="button"
        class="btn btn-quiet"
        :class="{ 'btn-selected': selectedCycles === 8 }"
        @click="emit('select-cycles', 8)"
      >
        Longer · 80s
      </button>
    </div>

    <div class="row-wrap" style="margin-top: 0.75rem;">
      <button type="button" class="btn btn-quiet" @click="emit('toggle-cue')">
        {{ cueMode === 'text_only' ? 'Use visual + text cue' : 'Text only cue' }}
      </button>
      <button type="button" class="btn btn-quiet" @click="emit('toggle-entry-mode', 'simpler')">
        Simpler view
      </button>
      <button type="button" class="btn btn-quiet" @click="emit('open-history')">
        History
      </button>
    </div>

    <hr class="divider" />

    <div>
      <label for="pre-note-input" class="small-text" style="display: block;">
        Optional: a few words on how things feel right now (you can skip)
      </label>
      <form class="input-row" @submit.prevent="submitNote">
        <input
          id="pre-note-input"
          v-model="noteText"
          type="text"
          maxlength="300"
          class="text-input"
          placeholder="Type a short note, or leave blank..."
          :disabled="offline || sendingMessage"
        />
        <button
          type="submit"
          class="btn"
          :disabled="offline || sendingMessage || !noteText.trim()"
        >
          {{ sendingMessage ? 'Sending...' : 'Send' }}
        </button>
      </form>

      <label class="row-wrap small-text" style="margin-top: 0.6rem; cursor: pointer;">
        <input v-model="simulateFailure" type="checkbox" />
        Prototype test helper: simulate model request failure
      </label>

      <div v-if="preMessageReply" class="reply-box">
        <div>{{ preMessageReply.reply }}</div>
        <div class="row-wrap" style="margin-top: 0.45rem;">
          <span class="tag">{{ preMessageReply.model_mode }}</span>
          <span v-if="preMessageReply.latency_ms !== undefined" class="small-text">
            {{ preMessageReply.latency_ms }} ms
          </span>
        </div>
      </div>
    </div>
  </section>
</template>
