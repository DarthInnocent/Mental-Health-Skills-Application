<script setup>
import { ref } from 'vue'

const props = defineProps({
  runResult: { type: Object, required: true },
  usualCycles: { type: Number, default: 7 },
  offline: { type: Boolean, default: false },
  postMessageReply: { type: Object, default: null },
  sendingMessage: { type: Boolean, default: false },
  feedbackSaved: { type: Boolean, default: false },
})

const emit = defineEmits([
  'save-feedback',
  'set-usual-cycles',
  'send-post-note',
  'do-another',
  'back-home',
  'open-history',
])

const selectedHelpfulness = ref(null)
const selectedPace = ref(null)
const noteText = ref('')
const simulateFailure = ref(false)
const skippedFeedback = ref(false)
const usualUpdated = ref(false)

function chooseUsual60s() {
  usualUpdated.value = true
  emit('set-usual-cycles', 6)
}

function selectFeedback(helpfulness, paceFeel) {
  if (helpfulness !== undefined) selectedHelpfulness.value = helpfulness
  if (paceFeel !== undefined) selectedPace.value = paceFeel
  emit('save-feedback', {
    helpfulness: selectedHelpfulness.value,
    pace_feel: selectedPace.value,
  })
}

function submitPostNote() {
  const trimmed = noteText.value.trim()
  if (!trimmed || props.sendingMessage) return
  emit('send-post-note', {
    content: trimmed,
    simulateFailure: simulateFailure.value,
  })
  noteText.value = ''
}
</script>

<template>
  <section class="card">
    <h1 class="h1-calm">
      <template v-if="runResult.status === 'completed'">
        You finished {{ runResult.completedCycles }} breaths.
      </template>
      <template v-else>
        Stopped after {{ runResult.completedCycles }} breaths. That is completely fine.
      </template>
    </h1>

    <p class="small-text" style="margin-top: 0.25rem;">
      Guided time: {{ (runResult.guidedDurationMs / 1000).toFixed(1) }}s
      <template v-if="runResult.pausedDurationMs > 0">
        · Paused time excluded: {{ (runResult.pausedDurationMs / 1000).toFixed(1) }}s
      </template>
    </p>

    <div v-if="!skippedFeedback" style="margin-top: 1.25rem;">
      <div class="small-text" style="margin-bottom: 0.5rem;">
        Optional: how did this feel?
      </div>
      <div class="row-wrap">
        <button
          type="button"
          class="btn btn-quiet"
          :class="{ 'btn-selected': selectedHelpfulness === 'helpful' }"
          :disabled="offline"
          @click="selectFeedback('helpful', undefined)"
        >
          Helpful
        </button>
        <button
          type="button"
          class="btn btn-quiet"
          :class="{ 'btn-selected': selectedHelpfulness === 'neutral' }"
          :disabled="offline"
          @click="selectFeedback('neutral', undefined)"
        >
          Neutral
        </button>
        <button
          type="button"
          class="btn btn-quiet"
          :class="{ 'btn-selected': selectedHelpfulness === 'not_right_now' }"
          :disabled="offline"
          @click="selectFeedback('not_right_now', undefined)"
        >
          Not right now
        </button>
        <button
          type="button"
          class="btn btn-quiet"
          :class="{ 'btn-selected': selectedPace === 'too_fast' }"
          :disabled="offline"
          @click="selectFeedback(undefined, 'too_fast')"
        >
          Too fast
        </button>
        <button
          type="button"
          class="btn btn-quiet"
          :class="{ 'btn-selected': selectedPace === 'too_slow' }"
          :disabled="offline"
          @click="selectFeedback(undefined, 'too_slow')"
        >
          Too slow
        </button>
        <button type="button" class="btn btn-quiet" @click="skippedFeedback = true">
          Skip
        </button>
      </div>
      <p v-if="feedbackSaved" class="small-text" style="margin-top: 0.4rem;">
        Saved.
      </p>
      <div
        v-if="selectedPace === 'too_fast' || selectedPace === 'too_slow'"
        class="reply-box"
        style="margin-top: 0.65rem;"
      >
        <div class="small-text" style="color: var(--text);">
          You do not have to match every second strictly. A shorter 6-breath round (60s) or
          text-only cue is always available.
        </div>
        <div v-if="usualCycles !== 6 && !usualUpdated" style="margin-top: 0.5rem;">
          <button type="button" class="btn btn-quiet" :disabled="offline" @click="chooseUsual60s">
            Set usual length to 60s
          </button>
        </div>
        <div v-else-if="usualUpdated" class="small-text" style="margin-top: 0.4rem;">
          Usual length updated to 60s.
        </div>
      </div>
    </div>

    <hr class="divider" />

    <div>
      <label for="post-note-input" class="small-text" style="display: block;">
        Optional: anything you want to note about the exercise?
      </label>
      <form class="input-row" @submit.prevent="submitPostNote">
        <input
          id="post-note-input"
          v-model="noteText"
          type="text"
          maxlength="300"
          class="text-input"
          placeholder="Optional short note..."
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

      <div v-if="postMessageReply" class="reply-box">
        <div>{{ postMessageReply.reply }}</div>
        <div class="row-wrap" style="margin-top: 0.45rem;">
          <span class="tag">{{ postMessageReply.model_mode }}</span>
          <span v-if="postMessageReply.latency_ms !== undefined" class="small-text">
            {{ postMessageReply.latency_ms }} ms
          </span>
        </div>
      </div>
    </div>

    <div class="row-wrap" style="margin-top: 1.5rem;">
      <button type="button" class="btn btn-primary" @click="emit('do-another')">
        Do another round
      </button>
      <button type="button" class="btn" @click="emit('back-home')">
        Done / Home
      </button>
      <button type="button" class="btn btn-quiet" @click="emit('open-history')">
        View history
      </button>
    </div>
  </section>
</template>
