import { useCallback, useEffect, useRef, useState } from 'react'
import TimerForm from './components/TimerForm.jsx'
import TimerList from './components/TimerList.jsx'
import TimerFilter from './components/TimerFilter.jsx'
import {
  createTimer,
  createCategory,
  deleteCategory,
  deleteTimer,
  getCategories,
  getTimers,
  pauseTimer,
  resetTimer,
  resumeTimer,
  startTimer,
  updateTimer,
} from './services/timerApi.js'
import { playFinishSound, unlockSound } from './sound.js'
import { CATEGORIES } from './categories.js'
import './App.css'

const STATUS_MAP = {
  Running: 'Running',
  Paused: 'Paused',
  Completed: 'Completed',
}

const TIMER_ACTIONS = {
  start: startTimer,
  pause: pauseTimer,
  resume: resumeTimer,
  reset: resetTimer,
}

function App() {
  const [timers, setTimers] = useState([])
  const [categories, setCategories] = useState(CATEGORIES)
  const [listError, setListError] = useState('')
  const [actionError, setActionError] = useState('')
  const [notice, setNotice] = useState('')
  const [filter, setFilter] = useState('All')
  const [isFormOpen, setIsFormOpen] = useState(false)
  const previousStatuses = useRef(null)

  const refreshTimers = useCallback(async () => {
    const updatedTimers = await getTimers()
    const previous = previousStatuses.current
    if (previous) {
      const completed = updatedTimers.filter(
        (timer) =>
          timer.status === 'Completed' &&
          previous.get(timer.id) === 'Running',
      )
      if (completed.length > 0) {
        setNotice(
          completed.length === 1
            ? `${completed[0].name} has finished.`
            : `${completed.length} timers have finished.`,
        )
        playFinishSound()
      }
    }
    previousStatuses.current = new Map(
      updatedTimers.map((timer) => [timer.id, timer.status]),
    )
    setTimers(updatedTimers)
    setListError('')
    return updatedTimers
  }, [])

  useEffect(() => {
    let isCancelled = false
    let timeoutId

    async function pollTimers() {
      try {
        await refreshTimers()
      } catch (error) {
        if (!isCancelled) setListError(error.message)
      }
      if (!isCancelled) timeoutId = window.setTimeout(pollTimers, 1000)
    }

    pollTimers()
    return () => {
      isCancelled = true
      window.clearTimeout(timeoutId)
    }
  }, [refreshTimers])

  useEffect(() => {
    getCategories()
      .then(setCategories)
      .catch((error) => setListError(error.message))
  }, [])

  useEffect(() => {
    // Browsers block sound until the user has interacted with the page once.
    window.addEventListener('pointerdown', unlockSound)
    window.addEventListener('keydown', unlockSound)
    return () => {
      window.removeEventListener('pointerdown', unlockSound)
      window.removeEventListener('keydown', unlockSound)
    }
  }, [])

  useEffect(() => {
    if (!isFormOpen) return undefined
    function handleKeyDown(event) {
      if (event.key === 'Escape') setIsFormOpen(false)
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isFormOpen])

  async function handleCreate({ name, duration_seconds, category }) {
    await createTimer(name, duration_seconds, category)
    setIsFormOpen(false)
    try {
      await refreshTimers()
    } catch (error) {
      setListError(`Timer created, but the list could not be refreshed: ${error.message}`)
    }
  }

  async function handleTimerAction(action, timerId) {
    setActionError('')
    try {
      await TIMER_ACTIONS[action](timerId)
      await refreshTimers()
    } catch (error) {
      setActionError(error.message)
    }
  }

  async function handleEdit(timerId, changes) {
    setActionError('')
    try {
      await updateTimer(timerId, changes)
      await refreshTimers()
    } catch (error) {
      setActionError(error.message)
    }
  }

  async function handleDelete(timerId) {
    setActionError('')
    try {
      await deleteTimer(timerId)
      setTimers((currentTimers) =>
        currentTimers.filter((timer) => timer.id !== timerId),
      )
      try {
        await refreshTimers()
      } catch (error) {
        setListError(
          `Timer deleted, but the list could not be refreshed: ${error.message}`,
        )
      }
    } catch (error) {
      setActionError(error.message)
    }
  }

  async function handleAddCategory(name) {
    const category = await createCategory(name)
    setCategories((current) => [...current, category])
    return category
  }

  async function handleDeleteCategory(name) {
    if (
      !window.confirm(
        `Delete "${name}" and all timers in this category? This cannot be undone.`,
      )
    ) {
      return false
    }
    try {
      await deleteCategory(name)
      setCategories((current) => current.filter((category) => category.name !== name))
      await refreshTimers()
      return true
    } catch (error) {
      setActionError(error.message)
      return false
    }
  }

  const visibleTimers =
    filter === 'All'
      ? timers
      : timers.filter((timer) => timer.status === STATUS_MAP[filter])
  return (
    <main className="app">
      <header className="page-title">
        <h1>TickDown Timer</h1>
        <p className="brand-tagline">
          <span className="brand-tagline-dot" aria-hidden="true" />
          YOUR TIME, IN GOOD HANDS
        </p>
      </header>

      <section className="app-header" aria-label="Timer actions">
        <p className="timer-intro">
          Set a duration and manage several countdowns at once.
        </p>
        <button
          className="add-timer-button"
          type="button"
          onClick={() => setIsFormOpen(true)}
        >
          Add timer
        </button>
      </section>

      {notice && (
        <div className="completion-notice" role="status">
          <span>{notice}</span>
          <button type="button" aria-label="Dismiss notification" onClick={() => setNotice('')}>
            ×
          </button>
        </div>
      )}
      {actionError && <p className="list-error" role="alert">{actionError}</p>}
      {listError && <p className="list-error" role="alert">{listError}</p>}

      <TimerFilter value={filter} onChange={setFilter} />
      <TimerList
        timers={visibleTimers}
        categories={categories}
        onAddCategory={handleAddCategory}
        onDeleteCategory={handleDeleteCategory}
        onAction={handleTimerAction}
        onEdit={handleEdit}
        onDelete={handleDelete}
      />

      {isFormOpen && (
        <div
          className="modal-backdrop"
          onClick={(event) => {
            if (event.target === event.currentTarget) setIsFormOpen(false)
          }}
        >
          <section
            className="timer-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="timer-modal-title"
          >
            <div className="modal-header">
              <h2 id="timer-modal-title">Create a timer</h2>
              <button
                className="close-modal-button"
                type="button"
                aria-label="Close"
                onClick={() => setIsFormOpen(false)}
              >
                ×
              </button>
            </div>
            <TimerForm
              categories={categories}
              onAddCategory={handleAddCategory}
              onDeleteCategory={handleDeleteCategory}
              onCreate={handleCreate}
            />
          </section>
        </div>
      )}
    </main>
  )
}

export default App
