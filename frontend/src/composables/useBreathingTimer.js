import { computed, onUnmounted, ref } from 'vue'

const SETTLE_MS = 4000
const INHALE_MS = 4000
const EXHALE_MS = 6000
const CYCLE_MS = INHALE_MS + EXHALE_MS
const CLOSING_MS = 3000

export function clampCycles(n) {
  return Math.max(6, Math.min(8, Number(n) || 7))
}

export function useBreathingTimer(onComplete) {
  const plannedCycles = ref(7)
  const guidedElapsedMs = ref(0)
  const pausedDurationMs = ref(0)
  const isRunning = ref(false)
  const isPaused = ref(false)
  const isFinished = ref(false)

  let rafId = null
  let lastTickAt = 0
  let pauseStartedAt = 0

  const totalGuidedMs = computed(
    () => SETTLE_MS + plannedCycles.value * CYCLE_MS + CLOSING_MS
  )

  const state = computed(() => {
    const elapsed = Math.min(guidedElapsedMs.value, totalGuidedMs.value)
    if (elapsed < SETTLE_MS) {
      const remSec = Math.max(1, Math.ceil((SETTLE_MS - elapsed) / 1000))
      return {
        phase: 'settle',
        phaseLabel: 'Settle in',
        phaseHelper: 'Find a comfortable position. You can pause or leave anytime.',
        phaseSecond: remSec,
        currentCycle: 1,
        completedCycles: 0,
        ringScale: 0.78,
      }
    }

    const breathingElapsed = elapsed - SETTLE_MS
    const breathingTotal = plannedCycles.value * CYCLE_MS

    if (breathingElapsed < breathingTotal) {
      const cycleIndex = Math.floor(breathingElapsed / CYCLE_MS)
      const inCycle = breathingElapsed % CYCLE_MS
      if (inCycle < INHALE_MS) {
        const progress = inCycle / INHALE_MS
        // Ease in-out for calm visual motion (D6)
        const eased = 0.5 - 0.5 * Math.cos(Math.PI * progress)
        const sec = Math.min(4, Math.floor(inCycle / 1000) + 1)
        return {
          phase: 'inhale',
          phaseLabel: `Inhale · ${sec}`,
          phaseHelper: 'Slow breath in for 4 seconds',
          phaseSecond: sec,
          currentCycle: cycleIndex + 1,
          completedCycles: cycleIndex,
          ringScale: 0.74 + 0.34 * eased,
        }
      }
      const exhaleElapsed = inCycle - INHALE_MS
      const progress = exhaleElapsed / EXHALE_MS
      const eased = 0.5 - 0.5 * Math.cos(Math.PI * progress)
      const sec = Math.min(6, Math.floor(exhaleElapsed / 1000) + 1)
      return {
        phase: 'exhale',
        phaseLabel: `Exhale · ${sec}`,
        phaseHelper: 'Long breath out for 6 seconds',
        phaseSecond: sec,
        currentCycle: cycleIndex + 1,
        completedCycles: cycleIndex,
        ringScale: 1.08 - 0.34 * eased,
      }
    }

    const closingRemaining = Math.max(0, totalGuidedMs.value - elapsed)
    return {
      phase: 'closing',
      phaseLabel: 'Last exhale',
      phaseHelper: 'Take a quiet moment before moving on.',
      phaseSecond: Math.max(1, Math.ceil(closingRemaining / 1000)),
      currentCycle: plannedCycles.value,
      completedCycles: plannedCycles.value,
      ringScale: 0.74,
    }
  })

  const remainingSeconds = computed(() =>
    Math.max(0, Math.ceil((totalGuidedMs.value - guidedElapsedMs.value) / 1000))
  )

  function cancelLoop() {
    if (rafId !== null) {
      cancelAnimationFrame(rafId)
      rafId = null
    }
  }

  function tick(now) {
    if (!isRunning.value || isPaused.value || isFinished.value) {
      return
    }
    const delta = Math.max(0, now - lastTickAt)
    lastTickAt = now
    guidedElapsedMs.value = Math.min(
      totalGuidedMs.value,
      guidedElapsedMs.value + delta
    )

    if (guidedElapsedMs.value >= totalGuidedMs.value) {
      isRunning.value = false
      isFinished.value = true
      cancelLoop()
      if (typeof onComplete === 'function') {
        onComplete({
          completedCycles: plannedCycles.value,
          guidedDurationMs: Math.round(guidedElapsedMs.value),
          pausedDurationMs: Math.round(pausedDurationMs.value),
        })
      }
      return
    }
    rafId = requestAnimationFrame(tick)
  }

  function start(cycles) {
    cancelLoop()
    plannedCycles.value = clampCycles(cycles)
    guidedElapsedMs.value = 0
    pausedDurationMs.value = 0
    isPaused.value = false
    isFinished.value = false
    isRunning.value = true
    lastTickAt = performance.now()
    rafId = requestAnimationFrame(tick)
  }

  function pause() {
    if (!isRunning.value || isPaused.value || isFinished.value) return
    const now = performance.now()
    guidedElapsedMs.value = Math.min(
      totalGuidedMs.value,
      guidedElapsedMs.value + Math.max(0, now - lastTickAt)
    )
    isPaused.value = true
    pauseStartedAt = now
    cancelLoop()
  }

  function resume() {
    if (!isRunning.value || !isPaused.value || isFinished.value) return
    const now = performance.now()
    pausedDurationMs.value += Math.max(0, now - pauseStartedAt)
    isPaused.value = false
    lastTickAt = now
    rafId = requestAnimationFrame(tick)
  }

  function stop() {
    const now = performance.now()
    if (isPaused.value && pauseStartedAt > 0) {
      pausedDurationMs.value += Math.max(0, now - pauseStartedAt)
    } else if (isRunning.value && !isFinished.value) {
      guidedElapsedMs.value = Math.min(
        totalGuidedMs.value,
        guidedElapsedMs.value + Math.max(0, now - lastTickAt)
      )
    }
    isRunning.value = false
    isPaused.value = false
    cancelLoop()
    return {
      completedCycles: state.value.completedCycles,
      guidedDurationMs: Math.round(guidedElapsedMs.value),
      pausedDurationMs: Math.round(pausedDurationMs.value),
    }
  }

  onUnmounted(() => {
    cancelLoop()
  })

  return {
    plannedCycles,
    guidedElapsedMs,
    pausedDurationMs,
    isRunning,
    isPaused,
    isFinished,
    state,
    remainingSeconds,
    totalGuidedMs,
    start,
    pause,
    resume,
    stop,
  }
}
