export function parseHz(text: string): number | null {
  const parsed = /^(\d+)(?:\.(\d+))?\s*(mhz|khz)?$/i.exec(text.trim())
  if (!parsed) return null
  const [, whole, decimal = '', unit] = parsed
  const fraction = decimal.replace(/0+$/, '')
  const scales = unit ? [unit.toLowerCase() === 'mhz' ? 6 : 3] : [3, 6]
  const valid = scales
    .filter((scale) => fraction.length <= scale)
    .map((scale) => Number(whole + fraction.padEnd(scale, '0')))
    .filter((hz) => hz >= 1800000 && hz <= 30000000)
  return valid.length === 1 ? valid[0] : null
}

export function formatMHz(hz: number): string {
  return (hz / 1e6).toFixed(6).replace(/0{1,3}$/, '')
}
