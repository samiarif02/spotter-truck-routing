import { useEffect, useId, useState } from 'react'
import { searchPlaces } from '../api'
import type { Place } from '../types'

interface Props {
  label: string
  placeholder: string
  value: Place | null
  onChange: (place: Place | null) => void
}

const MIN_QUERY_LENGTH = 3

export function PlaceInput({ label, placeholder, value, onChange }: Props) {
  const id = useId()
  const [text, setText] = useState(value?.label ?? '')
  const [shownValue, setShownValue] = useState(value)
  const [editing, setEditing] = useState(false)
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const [results, setResults] = useState<Record<string, Place[]>>({})
  const [error, setError] = useState('')

  if (value !== shownValue) {
    setShownValue(value)
    if (value) {
      setText(value.label)
      setEditing(false)
    }
  }

  const query = text.trim().toLowerCase()
  const searchable = editing && query.length >= MIN_QUERY_LENGTH
  const options = searchable ? (results[query] ?? []) : []
  const searching = searchable && !(query in results) && !error

  useEffect(() => {
    if (!searchable || query in results) return
    const controller = new AbortController()
    const timer = setTimeout(async () => {
      try {
        const places = await searchPlaces(query, controller.signal)
        setResults((previous) => ({ ...previous, [query]: places }))
      } catch (err) {
        if (!controller.signal.aborted) setError((err as Error).message)
      }
    }, 300)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [query, searchable, results])

  function choose(place: Place) {
    setEditing(false)
    setText(place.label)
    setOpen(false)
    onChange(place)
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLInputElement>) {
    if (!open || options.length === 0) return
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setActive((index) => (index + 1) % options.length)
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActive((index) => (index - 1 + options.length) % options.length)
    } else if (event.key === 'Enter') {
      event.preventDefault()
      choose(options[Math.min(active, options.length - 1)])
    } else if (event.key === 'Escape') {
      setOpen(false)
    }
  }

  const showList = open && options.length > 0

  return (
    <div className="field place-input">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        type="text"
        role="combobox"
        aria-expanded={showList}
        aria-controls={`${id}-list`}
        aria-autocomplete="list"
        autoComplete="off"
        placeholder={placeholder}
        value={text}
        onChange={(event) => {
          setText(event.target.value)
          setEditing(true)
          setOpen(true)
          setActive(0)
          setError('')
          if (value) onChange(null)
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={handleKeyDown}
      />
      {searching && <span className="field-hint">Searching...</span>}
      {error && <span className="field-error">{error}</span>}
      {showList && (
        <ul id={`${id}-list`} role="listbox" className="place-options">
          {options.map((place, index) => (
            <li
              key={`${place.label}-${place.lat}`}
              role="option"
              aria-selected={index === active}
              className={index === active ? 'active' : undefined}
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => choose(place)}
              onMouseEnter={() => setActive(index)}
            >
              {place.label}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
