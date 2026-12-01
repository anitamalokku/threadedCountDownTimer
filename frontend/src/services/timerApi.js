const API_URL = 'http://localhost:5000/api/timers'

async function readResponse(response) {
  try {
    return await response.json()
  } catch {
    return null
  }
}

function getErrorMessage(data, response) {
  return (
    data?.message ||
    data?.error ||
    `Request failed with status ${response.status}.`
  )
}

async function requestTimer(url, options) {
  const response = await fetch(url, options)
  const data = await readResponse(response)
  if (!response.ok) throw new Error(getErrorMessage(data, response))
  if (!data?.timer) {
    throw new Error('The server response did not include a timer.')
  }
  return data.timer
}

export async function createTimer(name, duration_seconds, category) {
  return requestTimer(API_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, duration_seconds, category }),
  })
}

export async function getTimers() {
  const response = await fetch(API_URL)
  const data = await readResponse(response)
  if (!response.ok) throw new Error(getErrorMessage(data, response))
  if (!Array.isArray(data)) {
    throw new Error('The server response did not include a timer list.')
  }
  return data
}

export async function deleteTimer(timerId) {
  const response = await fetch(`${API_URL}/${timerId}`, { method: 'DELETE' })
  const data = await readResponse(response)
  if (!response.ok) throw new Error(getErrorMessage(data, response))
  return data
}

function postTimerAction(timerId, action) {
  return requestTimer(`${API_URL}/${timerId}/${action}`, { method: 'POST' })
}

export function startTimer(timerId) {
  return postTimerAction(timerId, 'start')
}

export function pauseTimer(timerId) {
  return postTimerAction(timerId, 'pause')
}

export function resumeTimer(timerId) {
  return postTimerAction(timerId, 'resume')
}

export function resetTimer(timerId) {
  return postTimerAction(timerId, 'reset')
}

export function updateTimer(timerId, changes) {
  return requestTimer(`${API_URL}/${timerId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(changes),
  })
}
