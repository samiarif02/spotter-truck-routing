import { describe, expect, it } from 'vitest'
import { errorMessage } from './api'

describe('errorMessage', () => {
  it('uses the detail field', () => {
    expect(errorMessage({ detail: 'Routing service error' }, 502)).toBe('Routing service error')
  })

  it('lists field errors with readable names', () => {
    const body = {
      load_weight_lb: ['Ensure this value is less than or equal to 80000.'],
      origin: { lat: ['Ensure this value is less than or equal to 90.'] },
    }
    expect(errorMessage(body, 400)).toBe(
      'Load weight: Ensure this value is less than or equal to 80000.\n' +
        'Origin: Ensure this value is less than or equal to 90.',
    )
  })

  it('falls back to the status code', () => {
    expect(errorMessage(null, 500)).toBe('Request failed (HTTP 500).')
  })
})
