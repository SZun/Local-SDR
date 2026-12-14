import type { StationInfo } from './contracts'

function text(value: unknown) {
  if (typeof value !== 'string') return ''
  const clean = value.trim().replace(/\s+/g, ' ')
  return clean.length <= 120 && !/^(?:unknown|not_found|n\/a|null)$/i.test(clean) ? clean : ''
}

function city(value: unknown) {
  const name = text(value)
  if (!name || /\d|@/.test(name)) return ''
  return name === name.toUpperCase()
    ? name.toLowerCase().replace(/(^|[\s'-])\p{L}/gu, (part) => part.toUpperCase())
    : name
}

const classes: Record<string, string> = {
  E: 'Extra',
  EXTRA: 'Extra',
  A: 'Advanced',
  ADVANCED: 'Advanced',
  G: 'General',
  GENERAL: 'General',
  T: 'Technician',
  TECHNICIAN: 'Technician',
  N: 'Novice',
  NOVICE: 'Novice',
}

export function callookStation(name: unknown, line: unknown, license: unknown): StationInfo {
  const parts = /^([^,]+),\s*([A-Z]{2})(?:\s+\d{5}(?:-\d{4})?)?$/i.exec(text(line))
  const town = city(parts?.[1])
  return {
    name: text(name),
    locality: town && parts ? town + ', ' + parts[2].toUpperCase() : '',
    licenseClass: classes[text(license).toUpperCase()] ?? '',
    source: 'Callook',
  }
}

export function hamdbStation(entry: Record<string, unknown>): StationInfo {
  const first = text(entry.fname)
  const town = city(entry.addr2)
  const country = text(entry.country)
  const us = /^(US|USA|United States(?: of America)?)$/i.test(country)
  const region = text(entry.state)
  const code = text(entry.class).toUpperCase()
  return {
    name:
      first || town || text(entry.name).includes(' ')
        ? [first, text(entry.name)].filter(Boolean).join(' ')
        : '',
    locality: [town, /^[\p{L} .'-]+$/u.test(region) ? region : '', us && town ? '' : country]
      .filter(Boolean)
      .join(', '),
    licenseClass: us ? (classes[code] ?? '') : code,
    source: 'HamDB',
  }
}
