import { it, expect } from 'vitest'
import { parseHz, formatMHz } from '../src/lib/tuning'
it('preserves fractional kHz', () => {
  expect(parseHz('14250.125 kHz')).toBe(14250125)
  expect(parseHz('14.250125')).toBe(14250125)
  expect(parseHz('142.5')).toBeNull()
})
it.each([
  '',
  '-14',
  '14e6',
  '14 khz',
  '14250 MHz',
  '14250 kHz MHz',
  '14.0000001',
  '1.799999',
  '30000.001',
])('rejects %s', (value) => expect(parseHz(value)).toBeNull())
it.each(['14250', '14.250 MHz', '1800', '30', '14.250001', '14250.1200 kHz'])(
  'round trips %s',
  (value) => {
    const hz = parseHz(value)!
    expect(hz).not.toBeNull()
    expect(parseHz(formatMHz(hz))).toBe(hz)
  },
)
it('shows at least three decimal places', () => expect(formatMHz(14250000)).toBe('14.250'))
