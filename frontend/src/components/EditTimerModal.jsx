import { useEffect, useState } from 'react'
import { CATEGORIES, DEFAULT_CATEGORY } from '../categories.js'

function toTimeFields(durationSeconds) {
  return {
    hours: String(Math.floor(durationSeconds / 3600)),
    minutes: String(Math.floor((durationSeconds % 3600) / 60)),
    seconds: String(durationSeconds % 60),
  }
}

function EditTimerModal({ timer, onClose, onSave }) {
  const [name, setName] = useState(timer.name)
  const [category, setCategory] = useState(timer.category || DEFAULT_CATEGORY)
  const [time, setTime] = useState(toTimeFields(timer.duration_seconds))
  const [error, setError] = useState('')
  const [isSaving, setIsSaving] = useState(false)
  const canEditDuration = timer.status !== 'Running'

  useEffect(() => {
    function handleKeyDown(event) {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [onClose])

  function handleTimeChange(event) {
    const { name: field, value } = event.target
    setTime((current) => ({ ...current, [field]: value }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')

    const cleanName = name.trim()
    if (!cleanName) {
      setError('Please enter a timer name.')
      return
    }

    const changes = { name: cleanName, category }
    if (canEditDuration) {
      const values = [time.hours, time.minutes, time.seconds].map(Number)
      if (!values.every((value) => Number.isInteger(value) && value >= 0)) {
        setError('Hours, minutes, and seconds must be whole non-negative numbers.')
        return
      }
      const durationSeconds =
        values[0] * 3600 + values[1] * 60 + values[2]
      if (durationSeconds <= 0) {
        setError('Enter a total time greater than zero.')
        return
      }
      changes.duration_seconds = durationSeconds
    }

    setIsSaving(true)
    try {
      await onSave(timer.id, changes)
      onClose()
    } catch (saveError) {
      setError(saveError.message || 'The timer could not be updated.')
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <div
      className="modal-backdrop"
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      <section
        className="timer-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby={`edit-timer-title-${timer.id}`}
      >
        <div className="modal-header">
          <h2 id={`edit-timer-title-${timer.id}`}>Edit timer</h2>
          <button
            className="close-modal-button"
            type="button"
            aria-label="Close edit timer"
            onClick={onClose}
          >
            ×
          </button>
        </div>

        <form className="timer-form" onSubmit={handleSubmit} noValidate>
          <label>
            Name
            <input
              name="name"
              type="text"
              value={name}
              onChange={(event) => setName(event.target.value)}
              autoFocus
            />
          </label>

          <label>
            Category
            <select
              name="category"
              value={category}
              onChange={(event) => setCategory(event.target.value)}
            >
              {CATEGORIES.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          </label>

          <fieldset className="edit-time-fields" disabled={!canEditDuration}>
            <legend>Duration</legend>
            <div className="time-fields">
              {['hours', 'minutes', 'seconds'].map((field) => (
                <label key={field}>
                  {field[0].toUpperCase() + field.slice(1)}
                  <input
                    name={field}
                    type="number"
                    min="0"
                    step="1"
                    value={time[field]}
                    onChange={handleTimeChange}
                  />
                </label>
              ))}
            </div>
          </fieldset>

          {!canEditDuration && (
            <p className="edit-hint">Pause this timer before changing its duration.</p>
          )}
          {error && <p className="form-error" role="alert">{error}</p>}
          <button type="submit" disabled={isSaving}>
            {isSaving ? 'Saving...' : 'Save changes'}
          </button>
        </form>
      </section>
    </div>
  )
}

export default EditTimerModal
