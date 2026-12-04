import { useEffect, useRef, useState } from 'react'
import { ADD_CATEGORY_VALUE } from '../categories.js'

function CategorySelect({ value, categories, onChange, onDelete, onAfterDelete }) {
  const [isOpen, setIsOpen] = useState(false)
  const containerRef = useRef(null)
  const selected = categories.find((category) => category.name === value)

  useEffect(() => {
    function closeOnOutsideClick(event) {
      if (!containerRef.current?.contains(event.target)) setIsOpen(false)
    }
    window.addEventListener('pointerdown', closeOnOutsideClick)
    return () => window.removeEventListener('pointerdown', closeOnOutsideClick)
  }, [])

  function chooseCategory(category) {
    onChange(category)
    setIsOpen(false)
  }

  return (
    <div className="category-select" ref={containerRef}>
      <button
        className="category-select-trigger"
        type="button"
        aria-haspopup="true"
        aria-expanded={isOpen}
        aria-controls="category-select-options"
        onClick={() => setIsOpen((open) => !open)}
      >
        <span className="category-color-dot" style={{ backgroundColor: selected?.color }} />
        {selected?.name || 'Choose a category'}
        <span aria-hidden="true">▾</span>
      </button>
      {isOpen && (
        <div className="category-select-menu" id="category-select-options" aria-label="Categories">
          {categories.map((category) => (
            <div className="category-select-row" key={category.name}>
              <button
                className="category-select-option"
                type="button"
                onClick={() => chooseCategory(category.name)}
              >
                <span className="category-color-dot" style={{ backgroundColor: category.color }} />
                {category.name}
              </button>
              <button
                className="category-delete-button"
                type="button"
                disabled={category.name === 'General'}
                aria-label={
                  category.name === 'General'
                    ? 'The default category cannot be deleted'
                    : `Delete ${category.name} category and its timers`
                }
                title={
                  category.name === 'General'
                    ? 'The default category cannot be deleted'
                    : `Delete ${category.name} category and its timers`
                }
                onClick={async () => {
                  const deleted = await onDelete(category.name)
                  if (deleted) {
                    if (value === category.name) {
                      onChange('General')
                      onAfterDelete?.()
                    }
                    setIsOpen(false)
                  }
                }}
              >
                <svg aria-hidden="true" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M3 6h18M8 6V4h8v2m3 0-1 14H6L5 6m5 4v6m4-6v6" />
                </svg>
              </button>
            </div>
          ))}
          <button
            className="category-add-option"
            type="button"
            onClick={() => chooseCategory(ADD_CATEGORY_VALUE)}
          >
            + Add new category...
          </button>
        </div>
      )}
    </div>
  )
}

export default CategorySelect
