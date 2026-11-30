import { useEffect, useState } from 'react'
import EditTimerModal from './EditTimerModal.jsx'
import { categoryClass, DEFAULT_CATEGORY } from '../categories.js'

function formatTime(totalSeconds) {
  const safeSeconds = Math.max(0, totalSeconds)
  const hours = Math.floor(safeSeconds / 3600)
  const minutes = Math.floor((safeSeconds % 3600) / 60)
  const seconds = safeSeconds % 60
  return [hours, minutes, seconds]
    .map((value) => String(value).padStart(2, '0'))
    .join(':')
}

function TimerCard({ timer, onAction, onEdit }) {
  const [runningRemaining, setRunningRemaining] = useState(
    timer.remaining_seconds,
  )
  const [isBusy, setIsBusy] = useState(false)
  const [isEditOpen, setIsEditOpen] = useState(false)

  useEffect(() => {
    if (timer.status !== 'Running') return undefined

    const deadline = performance.now() + timer.remaining_seconds * 1000
    const updateDisplay = () => {
      setRunningRemaining(
        Math.max(0, Math.ceil((deadline - performance.now()) / 1000)),
      )
    }
    const intervalId = window.setInterval(updateDisplay, 250)
    return () => window.clearInterval(intervalId)
  }, [timer.id, timer.status, timer.remaining_seconds])

  const remainingSeconds =
    timer.status === 'Running' ? runningRemaining : timer.remaining_seconds

  async function runAction(action) {
    setIsBusy(true)
    try {
      await onAction(action, timer.id)
    } finally {
      setIsBusy(false)
    }
  }

  return (
    <>
      <article className={`timer-card ${categoryClass(timer.category)}`}>
        <div className="timer-card-heading">
          <h2>{timer.name}</h2>
          <span className={`timer-status status-${timer.status.toLowerCase()}`}>
            {timer.status}
          </span>
        </div>
        <p className="timer-category">{timer.category || DEFAULT_CATEGORY}</p>
        <p className="timer-clock" aria-label={`${remainingSeconds} seconds remaining`}>
          {formatTime(remainingSeconds)}
        </p>
        <div className="timer-card-actions" aria-label={`${timer.name} controls`}>
          {timer.status === 'Ready' && (
            <button type="button" disabled={isBusy} onClick={() => runAction('start')}>
              Start
            </button>
          )}
          {timer.status === 'Running' && (
            <button type="button" disabled={isBusy} onClick={() => runAction('pause')}>
              Pause
            </button>
          )}
          {timer.status === 'Paused' && (
            <button type="button" disabled={isBusy} onClick={() => runAction('resume')}>
              Resume
            </button>
          )}
          <button
            className="secondary-button"
            type="button"
            disabled={isBusy}
            onClick={() => runAction('reset')}
          >
            Reset
          </button>
          <button
            className="secondary-button"
            type="button"
            disabled={isBusy}
            onClick={() => setIsEditOpen(true)}
          >
            Edit
          </button>
        </div>
      </article>
      {isEditOpen && (
        <EditTimerModal
          timer={timer}
          onClose={() => setIsEditOpen(false)}
          onSave={onEdit}
        />
      )}
    </>
  )
}

export default TimerCard
