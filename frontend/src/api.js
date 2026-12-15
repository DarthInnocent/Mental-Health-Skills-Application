const API_BASE = '/api'

async function request(path, options = {}) {
  try {
    const res = await fetch(`${API_BASE}${path}`, {
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
      ...options,
    })
    const data = await res.json().catch(() => null)
    if (!res.ok) {
      return { ok: false, offline: false, status: res.status, data }
    }
    return { ok: true, offline: false, status: res.status, data }
  } catch (_err) {
    return { ok: false, offline: true, status: 0, data: null }
  }
}

export const api = {
  health() {
    return request('/health')
  },
  bootstrapSession() {
    return request('/session/bootstrap', { method: 'POST', body: '{}' })
  },
  patchSession(sessionId, payload) {
    return request(`/sessions/${sessionId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  markCrisisOpened(sessionId) {
    return request(`/sessions/${sessionId}/crisis-opened`, {
      method: 'POST',
      body: '{}',
    })
  },
  sendMessage(payload) {
    return request('/messages', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  startSkillRun(payload) {
    return request('/skill-runs/start', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  finishSkillRun(skillRunId, payload) {
    return request(`/skill-runs/${skillRunId}/finish`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  saveFeedback(skillRunId, payload) {
    return request(`/skill-runs/${skillRunId}/feedback`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  patchDefaults(payload) {
    return request('/defaults', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  getHistory() {
    return request('/history')
  },
  resetDefaults() {
    return request('/defaults/reset', { method: 'POST', body: '{}' })
  },
  clearHistory() {
    return request('/history', { method: 'DELETE' })
  },
}
