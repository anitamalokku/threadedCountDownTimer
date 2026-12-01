import TimerCard from './TimerCard.jsx'

function TimerList({ timers, onAction, onEdit, onDelete }) {
  if (timers.length === 0) {
    return <p className="timer-list-empty">No timers match this filter.</p>
  }

  return (
    <section className="timer-list" aria-label="Timers">
      {timers.map((timer) => (
        <TimerCard
          key={timer.id}
          timer={timer}
          onAction={onAction}
          onEdit={onEdit}
          onDelete={onDelete}
        />
      ))}
    </section>
  )
}

export default TimerList
