import { callookStation, hamdbStation } from './station'
import type { Position, Receiver, SearchInput, SearchResult } from './contracts'
export function position(value: string): Position | null {
  const text = value.trim().toUpperCase()
  if (/^[+-]?\d+(\.\d+)?\s*,\s*[+-]?\d+(\.\d+)?$/.test(text)) {
    const [lat, lon] = text.split(',').map(Number)
    return Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? { lat, lon } : null
  }
  if (!/^[A-R]{2}\d{2}(?:[A-X]{2}(?:\d{2}(?:[A-X]{2})?)?)?$/.test(text)) return null
  let lat = -90,
    lon = -180,
    step = 10
  for (let i = 0; i < text.length; i += 2) {
    const alpha = i % 4 === 0
    if (i) step /= alpha ? 24 : 10
    lon += 2 * step * (text.charCodeAt(i) - (alpha ? 65 : 48))
    lat += step * (text.charCodeAt(i + 1) - (alpha ? 65 : 48))
  }
  return { lat: lat + step / 2, lon: lon + step }
}

async function lookup(call: string, signal: AbortSignal, get = fetch) {
  const key = encodeURIComponent(call)
  const endpoints: string[] = []
  if (/^(?:[KNW]|A[A-L])/.test(call)) endpoints.push(`https://callook.info/${key}/json`)
  if (endpoints.length || /^(?:V[A-GIKOY]|AX|C[F-KYZ]|D[A-R]|O[KL])/.test(call))
    endpoints.push(`https://api.hamdb.org/v1/${key.toLowerCase()}/json/local-sdr`)
  for (const url of endpoints) {
    try {
      const res = await get(url, {
        signal: AbortSignal.any([signal, AbortSignal.timeout(1850)]),
        credentials: 'omit',
        referrerPolicy: 'no-referrer',
        redirect: 'error',
        cache: 'no-store',
      })
      if (!res.ok) continue
      const data = await res.json()
      const entry = data.hamdb?.callsign
      if (url.startsWith('https://callook.info/')) {
        const grid = data.location?.gridsquare
        if (
          data.status === 'VALID' &&
          data.current?.callsign?.toUpperCase() === call &&
          typeof grid === 'string' &&
          position(grid)
        )
          return {
            grid,
            station: callookStation(data.name, data.address?.line2, data.current.operClass),
          }
      } else if (
        data.hamdb?.messages?.status === 'OK' &&
        entry?.call?.toUpperCase() === call &&
        typeof entry.grid === 'string' &&
        position(entry.grid)
      )
        return { grid: entry.grid as string, station: hamdbStation(entry) }
    } catch {
      signal.throwIfAborted()
    }
  }
  return { grid: '', station: null }
}

export async function resolve(call: string, signal: AbortSignal, get = fetch): Promise<string> {
  return (await lookup(call, signal, get)).grid
}

type Station = Position & {
  id: string
  name: string
  network: string
  baseUrl: string
  minHz: number
  maxHz: number
  modes: string[]
  antenna: string
  restricted?: boolean
  automatic: boolean
}
export type Health = { directory: string; checkedAt: string; reachable: string[] }
export type Directory = { updatedAt: string; receivers: Station[] }

function distance(a: Position, b: Position) {
  const r = Math.PI / 180
  const h =
    Math.sin(((a.lat - b.lat) * r) / 2) ** 2 +
    Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(((a.lon - b.lon) * r) / 2) ** 2
  return 7917.52 * Math.asin(Math.sqrt(Math.min(1, h)))
}

function tune(s: Station, input: SearchInput) {
  const url = new URL(s.baseUrl)
  if (!['https:', 'http:'].includes(url.protocol) || url.username || url.password)
    throw Error('Invalid receiver')
  if (s.automatic) {
    const mode = input.mode.toLowerCase()
    if (s.network === 'OpenWebRX') url.hash = `freq=${input.hz},mod=${mode === 'fm' ? 'nfm' : mode}`
    else
      url.searchParams.set(
        s.network === 'KiwiSDR' ? 'f' : 'tune',
        String(input.hz / 1000) + (s.network === 'KiwiSDR' && mode === 'fm' ? 'nbfm' : mode),
      )
  }
  return url.href
}

async function city(text: string, signal: AbortSignal): Promise<Position | null> {
  if (!/^[\p{L}][\p{L} .’'()-]*(,\s*[a-z]{2})?$/iu.test(text)) return null
  const [query, country] = text.toLowerCase().split(/,\s*/)
  try {
    const data: [string, string, number, number][] = await (
      await fetch('./cities.json', { signal })
    ).json()
    const matches = data.filter(
      ([name, code]) =>
        name.toLowerCase() === query && (!country || code.toLowerCase() === country),
    )
    if (matches.length === 1) return { lat: matches[0][2], lon: matches[0][3] }
  } catch {
    signal.throwIfAborted()
  }
  return null
}

export async function offline(
  input: SearchInput,
  signal: AbortSignal,
  catalog: Directory,
  stage?: (text: string) => void,
  health?: Health,
): Promise<SearchResult> {
  stage?.('Checking station location…')
  const manual = input.grid?.trim()
  const { grid, station } = manual
    ? { grid: manual, station: null }
    : await lookup(input.call, signal)
  signal.throwIfAborted()
  const target = position(grid) ?? (await city(grid, signal))
  if (!target)
    return {
      grid: null,
      target: null,
      warnings: [
        'Enter a unique city with country code, Maidenhead grid or latitude, longitude to search this directory.',
      ],
      options: [],
      needsLocation: true,
    }
  stage?.('Ranking compatible receivers…')
  const favorite = (s: Receiver) => Number(input.favorites.includes(s.id))
  const options = catalog.receivers
    .filter(
      (s) =>
        (!health || health.reachable.includes(s.id)) &&
        !s.restricted &&
        !input.exclusions.includes(s.id) &&
        s.minHz <= input.hz &&
        s.maxHz >= input.hz &&
        s.modes.includes(input.mode),
    )
    .map((s): Receiver => ({
      id: s.id,
      name: s.name,
      network: s.network,
      minHz: s.minHz,
      maxHz: s.maxHz,
      antenna: s.antenna,
      lat: s.lat,
      lon: s.lon,
      automatic: s.automatic,
      url: tune(s, input),
      miles: distance(target, s),
      quality: null,
      availability: 'unknown',
      checkedAt: null,
      freeSlots: null,
      reason: s.automatic
        ? 'Ranked by distance among compatible receivers.'
        : 'Tune this receiver manually.',
    }))
    .sort(
      (a, b) =>
        Number(b.automatic) - Number(a.automatic) || a.miles - b.miles || favorite(b) - favorite(a),
    )
    .slice(0, 4)
  return {
    grid,
    station,
    target,
    options,
    needsLocation: false,
    warnings: [
      health
        ? 'Receiver websites checked ' +
          new Date(health.checkedAt).toLocaleString() +
          '. Ranked by distance. Free slots unknown.'
        : 'Directory mode · Website checks unavailable. Ranked by distance.',
      ...(health && Date.now() - Date.parse(health.checkedAt) > 45 * 60_000
        ? ['Website checks are out of date. Some receivers may have gone offline.']
        : []),
      ...(health && !health.reachable.length
        ? ['No receiver websites responded. Please try again later.']
        : []),
    ],
  }
}
