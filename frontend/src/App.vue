<script setup>
import { onMounted, ref } from 'vue'
import { api } from './api'
import { clampCycles, useBreathingTimer } from './composables/useBreathingTimer'
import BreathingView from './components/BreathingView.vue'
import ClosureView from './components/ClosureView.vue'
import CrisisDrawer from './components/CrisisDrawer.vue'
import HistoryView from './components/HistoryView.vue'
import HomeView from './components/HomeView.vue'

const currentView = ref('home') // 'home' | 'breathing' | 'closure' | 'history'
const sessionId = ref(null)
const entryMode = ref('standard')
const usualCycles = ref(7)
const selectedCycles = ref(7)
const cueMode = ref('visual_and_text')
const reducedMotion = ref(false)
const offline = ref(false)

const crisisDrawerOpen = ref(false)
const crisisNotice = ref('')
const pausedByCrisis = ref(false)

const preMessageReply = ref(null)
const postMessageReply = ref(null)
const sendingMessage = ref(false)

const activeSkillRunId = ref(null)
const lastRunResult = ref({
  status: 'completed',
  completedCycles: 7,
  plannedCycles: 7,
  guidedDurationMs: 77000,
  pausedDurationMs: 0,
})
const feedbackSaved = ref(false)
const lastRunSummary = ref(null)

const historyData = ref({
  sessions: [],
  derived_defaults: {
    usual_cycles: 7,
    usual_cue_mode: 'visual_and_text',
    prefer_contracted_entry: false,
  },
})
const historyLoading = ref(false)

let entryStartedAt = performance.now()
let hasRecordedEntryDuration = false

const timer = useBreathingTimer(async (summary) => {
  await finishExercise('completed', summary)
})

function applyDefaults(defaults) {
  if (!defaults) return
  usualCycles.value = clampCycles(defaults.usual_cycles)
  selectedCycles.value = usualCycles.value
  cueMode.value = defaults.usual_cue_mode || 'visual_and_text'
}

async function bootstrap() {
  reducedMotion.value = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches || false
  entryStartedAt = performance.now()
  hasRecordedEntryDuration = false
  const res = await api.bootstrapSession()
  if (!res.ok) {
    offline.value = true
    if (reducedMotion.value) {
      cueMode.value = 'text_only'
    }
    return
  }
  offline.value = false
  sessionId.value = res.data.session_id
  entryMode.value = res.data.entry_mode
  lastRunSummary.value = res.data.last_run_summary || null
  applyDefaults(res.data.derived_defaults)
  if (reducedMotion.value && res.data.derived_defaults?.usual_cue_mode !== 'visual_and_text') {
    cueMode.value = 'text_only'
  }
}

onMounted(() => {
  bootstrap()
})

function openCrisisDrawer(noticeText = '') {
  crisisNotice.value = noticeText
  if (currentView.value === 'breathing' && timer.isRunning.value && !timer.isPaused.value) {
    timer.pause()
    pausedByCrisis.value = true
  }
  crisisDrawerOpen.value = true
  if (sessionId.value && !offline.value) {
    api.markCrisisOpened(sessionId.value)
  }
}

function closeCrisisDrawer() {
  crisisDrawerOpen.value = false
  crisisNotice.value = ''
  if (currentView.value === 'breathing' && pausedByCrisis.value) {
    pausedByCrisis.value = false
    timer.resume()
  }
}

async function handleSelectCycles(cycles) {
  selectedCycles.value = clampCycles(cycles)
}

async function handleToggleCue() {
  cueMode.value = cueMode.value === 'text_only' ? 'visual_and_text' : 'text_only'
  if (!offline.value) {
    await api.patchDefaults({ usual_cue_mode: cueMode.value })
  }
}

async function handleToggleEntryMode(mode) {
  entryMode.value = mode
  if (!offline.value) {
    if (sessionId.value) {
      await api.patchSession(sessionId.value, { entry_mode: mode })
    }
    await api.patchDefaults({ prefer_contracted_entry: mode === 'simpler' })
  }
}

async function handleSendMessage(phase, payload) {
  if (offline.value || !sessionId.value) return
  sendingMessage.value = true
  const runSummary =
    phase === 'post_exercise_reflect'
      ? `${lastRunResult.value.status}, ${lastRunResult.value.completedCycles} of ${lastRunResult.value.plannedCycles} breaths`
      : `planned ${selectedCycles.value} cycles`
  const res = await api.sendMessage({
    session_id: sessionId.value,
    phase,
    content: payload.content,
    run_summary: runSummary,
    simulate_failure: payload.simulateFailure,
  })
  sendingMessage.value = false

  if (!res.ok) {
    const fallbackObj = {
      reply:
        'You can start the 4-6 breathing whenever you are ready, or pause and stop at any point.',
      model_mode: 'fallback',
      latency_ms: 0,
    }
    if (phase === 'pre_exercise_ack') preMessageReply.value = fallbackObj
    else postMessageReply.value = fallbackObj
    return
  }

  if (phase === 'pre_exercise_ack') preMessageReply.value = res.data
  else postMessageReply.value = res.data

  if (res.data.open_crisis_drawer) {
    openCrisisDrawer(res.data.reply)
  }
}

async function startBreathing() {
  const entryDurationMs = hasRecordedEntryDuration
    ? null
    : Math.round(Math.max(0, performance.now() - entryStartedAt))
  activeSkillRunId.value = null
  postMessageReply.value = null
  feedbackSaved.value = false
  pausedByCrisis.value = false

  if (sessionId.value && !offline.value) {
    const payload = {
      session_id: sessionId.value,
      planned_cycles: selectedCycles.value,
      cue_mode: cueMode.value,
    }
    if (entryDurationMs !== null) {
      payload.entry_duration_ms = entryDurationMs
    }
    const res = await api.startSkillRun(payload)
    if (res.ok) {
      activeSkillRunId.value = res.data.skill_run_id
      hasRecordedEntryDuration = true
    }
  }

  currentView.value = 'breathing'
  timer.start(selectedCycles.value)
}

function handleTogglePause() {
  if (timer.isPaused.value) {
    timer.resume()
  } else {
    timer.pause()
  }
}

async function handleStopAndLeave() {
  const summary = timer.stop()
  await finishExercise('stopped_early', summary)
}

async function finishExercise(status, summary) {
  lastRunResult.value = {
    status,
    completedCycles: summary.completedCycles,
    plannedCycles: selectedCycles.value,
    guidedDurationMs: summary.guidedDurationMs,
    pausedDurationMs: summary.pausedDurationMs,
  }
  lastRunSummary.value = {
    planned_cycles: selectedCycles.value,
    completed_cycles: summary.completedCycles,
    status,
    guided_duration_ms: summary.guidedDurationMs,
  }
  currentView.value = 'closure'

  if (activeSkillRunId.value && !offline.value) {
    const res = await api.finishSkillRun(activeSkillRunId.value, {
      completed_cycles: summary.completedCycles,
      status,
      guided_duration_ms: summary.guidedDurationMs,
      paused_duration_ms: summary.pausedDurationMs,
      cue_mode: cueMode.value,
    })
    if (res.ok && res.data.derived_defaults) {
      applyDefaults(res.data.derived_defaults)
      if (res.data.derived_defaults.prefer_contracted_entry) {
        entryMode.value = 'simpler'
      }
    }
  }
}

async function handleSetUsualCycles(cycles) {
  const clamped = clampCycles(cycles)
  usualCycles.value = clamped
  selectedCycles.value = clamped
  if (!offline.value) {
    const res = await api.patchDefaults({ usual_cycles: clamped })
    if (res.ok && res.data.derived_defaults) {
      applyDefaults(res.data.derived_defaults)
    }
  }
}

async function handleSaveFeedback(payload) {
  if (!activeSkillRunId.value || offline.value) return
  const res = await api.saveFeedback(activeSkillRunId.value, payload)
  if (res.ok) {
    feedbackSaved.value = true
  }
}

async function openHistory() {
  currentView.value = 'history'
  if (offline.value) return
  historyLoading.value = true
  const res = await api.getHistory()
  historyLoading.value = false
  if (res.ok) {
    historyData.value = res.data
    applyDefaults(res.data.derived_defaults)
  }
}

async function handleResetDefaults() {
  if (offline.value) return
  const res = await api.resetDefaults()
  if (res.ok) {
    applyDefaults(res.data.derived_defaults)
    entryMode.value = 'standard'
    await openHistory()
  }
}

async function handleClearHistory() {
  if (offline.value) return
  const res = await api.clearHistory()
  if (res.ok) {
    applyDefaults(res.data.derived_defaults)
    entryMode.value = 'standard'
    lastRunSummary.value = null
    preMessageReply.value = null
    postMessageReply.value = null
    await openHistory()
  }
}

function goHome() {
  entryStartedAt = performance.now()
  currentView.value = 'home'
}
</script>

<template>
  <div class="app-shell">
    <!-- Persistently visible safety header outside route/view components (R2, D4) -->
    <header class="top-bar">
      <div class="top-bar-inner">
        <div class="brand-group">
          <span class="brand-title">Steady</span>
          <span class="brand-subtitle">Coursework prototype · Not therapy or monitored support</span>
        </div>
        <div class="top-actions">
          <button
            type="button"
            class="btn btn-crisis"
            @click="openCrisisDrawer('')"
          >
            Crisis support
          </button>
        </div>
      </div>
    </header>

    <main class="main-container">
      <div v-if="offline" class="offline-banner">
        Offline mode: backend storage and optional replies are unavailable, but 4-6 breathing and
        Crisis support work normally.
      </div>

      <HomeView
        v-if="currentView === 'home'"
        :entry-mode="entryMode"
        :selected-cycles="selectedCycles"
        :usual-cycles="usualCycles"
        :cue-mode="cueMode"
        :offline="offline"
        :pre-message-reply="preMessageReply"
        :sending-message="sendingMessage"
        :last-run-summary="lastRunSummary"
        @start="startBreathing"
        @select-cycles="handleSelectCycles"
        @toggle-cue="handleToggleCue"
        @toggle-entry-mode="handleToggleEntryMode"
        @open-history="openHistory"
        @send-pre-note="(payload) => handleSendMessage('pre_exercise_ack', payload)"
      />

      <BreathingView
        v-else-if="currentView === 'breathing'"
        :planned-cycles="selectedCycles"
        :cue-mode="cueMode"
        :reduced-motion="reducedMotion"
        :timer-state="timer.state.value"
        :remaining-seconds="timer.remainingSeconds.value"
        :is-paused="timer.isPaused.value"
        @toggle-cue="handleToggleCue"
        @toggle-pause="handleTogglePause"
        @stop-and-leave="handleStopAndLeave"
      />

      <ClosureView
        v-else-if="currentView === 'closure'"
        :run-result="lastRunResult"
        :usual-cycles="usualCycles"
        :offline="offline"
        :post-message-reply="postMessageReply"
        :sending-message="sendingMessage"
        :feedback-saved="feedbackSaved"
        @save-feedback="handleSaveFeedback"
        @set-usual-cycles="handleSetUsualCycles"
        @send-post-note="(payload) => handleSendMessage('post_exercise_reflect', payload)"
        @do-another="startBreathing"
        @back-home="goHome"
        @open-history="openHistory"
      />

      <HistoryView
        v-else-if="currentView === 'history'"
        :history-data="historyData"
        :loading="historyLoading"
        :offline="offline"
        @back-home="goHome"
        @reset-defaults="handleResetDefaults"
        @clear-history="handleClearHistory"
      />
    </main>

    <CrisisDrawer
      :open="crisisDrawerOpen"
      :notice="crisisNotice"
      @close="closeCrisisDrawer"
    />
  </div>
</template>
