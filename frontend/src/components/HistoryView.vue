<script setup>
defineProps({
  historyData: { type: Object, required: true },
  loading: { type: Boolean, default: false },
  offline: { type: Boolean, default: false },
})

const emit = defineEmits(['back-home', 'reset-defaults', 'clear-history'])

function formatDate(iso) {
  if (!iso) return ''
  try {
    return new Date(iso).toLocaleString()
  } catch {
    return iso
  }
}

function formatSec(ms) {
  return `${(Number(ms || 0) / 1000).toFixed(1)}s`
}
</script>

<template>
  <div>
    <section class="card">
      <div class="row-wrap" style="justify-content: space-between; margin-bottom: 1rem;">
        <h1 class="h1-calm" style="margin: 0;">Saved History</h1>
        <button type="button" class="btn btn-quiet" @click="emit('back-home')">
          Back to home
        </button>
      </div>

      <p v-if="offline" class="muted-text">
        Backend is currently offline, so saved SQLite history is unavailable.
      </p>
      <p v-else-if="loading" class="muted-text">Loading saved sessions...</p>
      <p v-else-if="historyData.sessions.length === 0" class="muted-text">
        No saved sessions yet.
      </p>

      <div v-else>
        <div
          v-for="session in historyData.sessions"
          :key="session.id"
          style="padding: 0.9rem 0; border-top: 1px solid var(--border);"
        >
          <div class="small-text">
            {{ formatDate(session.created_at) }} · entry view: {{ session.entry_mode }} · entry
            time: {{ formatSec(session.entry_duration_ms) }}
            <span v-if="session.crisis_opened"> · crisis drawer opened</span>
          </div>

          <div
            v-for="run in session.skill_runs"
            :key="run.id"
            style="margin-top: 0.4rem; font-size: 0.94rem;"
          >
            <strong>4-6 breathing</strong> · {{ formatSec(run.guided_duration_ms) }} guided
            <span v-if="run.paused_duration_ms > 0">
              (paused {{ formatSec(run.paused_duration_ms) }} excluded)
            </span>
            ·
            <span v-if="run.status === 'completed'">completed ({{ run.completed_cycles }} breaths)</span>
            <span v-else-if="run.status === 'stopped_early'">
              stopped early ({{ run.completed_cycles }} of {{ run.planned_cycles }} breaths)
            </span>
            <span v-else>in progress</span>
            <span v-if="run.feedback?.helpfulness"> · {{ run.feedback.helpfulness }}</span>
            <span v-if="run.feedback?.pace_feel"> · {{ run.feedback.pace_feel }}</span>
          </div>

          <div
            v-for="msg in session.messages"
            :key="msg.id"
            class="reply-box"
            style="margin-top: 0.45rem; padding: 0.55rem 0.75rem;"
          >
            <div class="small-text">
              {{ msg.role === 'user' ? 'Note' : msg.role === 'system_notice' ? 'Safety notice' : 'Steady' }}
              <span v-if="msg.model_mode !== 'none'" class="tag" style="margin-left: 0.35rem;">
                {{ msg.model_mode }}
              </span>
              <span v-if="msg.crisis_flagged === 1" class="tag" style="margin-left: 0.35rem;">
                crisis screen triggered
              </span>
            </div>
            <div style="margin-top: 0.2rem;">{{ msg.content }}</div>
          </div>
        </div>
      </div>
    </section>

    <section class="card" style="margin-top: 1rem;">
      <h2 class="h2-calm">What Steady remembers</h2>
      <ul class="muted-text" style="margin: 0.4rem 0 1rem; padding-left: 1.2rem;">
        <li>
          Usual length: {{ historyData.derived_defaults?.usual_cycles ?? 7 }} breaths
          (~{{ (historyData.derived_defaults?.usual_cycles ?? 7) * 10 }}s)
        </li>
        <li>
          Cue style:
          {{
            historyData.derived_defaults?.usual_cue_mode === 'text_only'
              ? 'Text only'
              : 'Visual circle + text'
          }}
        </li>
        <li>
          Entry view:
          {{ historyData.derived_defaults?.prefer_contracted_entry ? 'Simpler view' : 'Standard' }}
        </li>
      </ul>

      <div class="row-wrap">
        <button type="button" class="btn" :disabled="offline" @click="emit('reset-defaults')">
          Reset defaults
        </button>
        <button type="button" class="btn btn-quiet" :disabled="offline" @click="emit('clear-history')">
          Clear all saved history
        </button>
      </div>
    </section>
  </div>
</template>
