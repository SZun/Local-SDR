import { describe, it, expect, vi } from 'vitest'
import { position, resolve, offline } from '../src/lib/fallback'
describe('local location', () => {
  it('uses the center of a grid or a supplied pair', () => {
    expect(position('JJ00aa')?.lat).toBeCloseTo(1 / 48)
    expect(position('JJ00aa')?.lon).toBeCloseTo(1 / 24)
    expect(position('FN31')).toEqual({ lat: 41.5, lon: -73 })
    expect(position('JJ00aa00')?.lon).toBeCloseTo(1 / 240)
    expect(position('42, -78')).toEqual({ lat: 42, lon: -78 })
    for (const bad of ['JJ', 'ZZ99', '90.1, 1', '1,189', '0,', 'JJ00zz', 'JJ00ab9'])
      expect(position(bad)).toBeNull()
  })
})
const signal = new AbortController().signal
it('uses only matching registrations, over HTTPS, with a fallback', async () => {
  const get = vi
    .fn()
    .mockResolvedValueOnce(
      Response.json({
        status: 'VALID',
        current: { callsign: 'OTHER' },
        location: { gridsquare: 'FN20' },
      }),
    )
    .mockResolvedValueOnce(
      Response.json({
        hamdb: { messages: { status: 'OK' }, callsign: { call: 'W1AW', grid: 'FN31pr' } },
      }),
    )
  expect(await resolve('W1AW', signal, get)).toBe('FN31pr')
  expect(get.mock.calls[1][0]).toBe('https://api.hamdb.org/v1/w1aw/json/local-sdr')
  expect(
    await resolve('W1AW', signal, async () =>
      Response.json({
        status: 'VALID',
        current: { callsign: 'W1AW' },
        location: { gridsquare: 'FN31' },
      }),
    ),
  ).toBe('FN31')
  expect(
    await resolve('W1AW', signal, async () => {
      throw Error()
    }),
  ).toBe('')
  expect(await resolve('BAD', signal, async () => new Response('', { status: 503 }))).toBe('')
})
const search = {
  hz: 14250125,
  mode: 'USB',
  call: 'W1AW',
  grid: 'FN31',
  favorites: ['b'],
  exclusions: ['d'],
}
const station = {
  id: 'a',
  lat: 41,
  lon: -73,
  name: 'West',
  network: 'KiwiSDR',
  baseUrl: 'https://example.org/',
  minHz: 1000000,
  maxHz: 30000000,
  modes: ['USB'],
  antenna: 'wire',
  automatic: true,
}
it('keeps local tuning links precise and honors compatibility, exclusions and favorites', async () => {
  const receivers = [
    station,
    { ...station, id: 'b', network: 'WebSDR' },
    { ...station, id: 'c', network: 'OpenWebRX', lat: 42.5 },
    { ...station, id: 'd' },
    { ...station, id: 'x', modes: [] },
    { ...station, id: 'z', maxHz: 10 },
    { ...station, id: 'f', minHz: 20e6 },
    { ...station, id: 'm', automatic: false, lat: 50 },
  ]
  const output = await offline(search, signal, { updatedAt: '2026-12-01', receivers })
  expect(output.options.map((x) => x.id)).toEqual(['b', 'a', 'c', 'm'])
  expect(output.options.map((x) => x.url)).toEqual([
    'https://example.org/?tune=14250.125usb',
    'https://example.org/?f=14250.125usb',
    'https://example.org/#freq=14250125,mod=usb',
    'https://example.org/',
  ])
  expect(output.options[0].miles).toBeCloseTo(34.55, 1)
  expect(
    (await offline({ ...search, grid: 'invalid!' }, signal, { updatedAt: '', receivers }))
      .needsLocation,
  ).toBe(true)
})
it('accepts unambiguous offline city matches and uses the correct OpenWebRX FM suffix', async () => {
  const get = vi.fn(async () =>
    Response.json([
      ['Oslo', 'NO', 59.91, 10.75],
      ['Oslo', 'US', 48.2, -97.1],
    ]),
  )
  vi.stubGlobal('fetch', get)
  try {
    const receivers = [{ ...station, network: 'OpenWebRX', modes: ['FM'] }]
    const catalog = { receivers, updatedAt: '' }
    const result = await offline({ ...search, grid: 'Oslo, NO', mode: 'FM' }, signal, catalog)
    expect(result.target).toEqual({ lat: 59.91, lon: 10.75 })
    expect(result.options[0].url).toContain('mod=nfm')
    expect((await offline({ ...search, grid: 'Oslo' }, signal, catalog)).needsLocation).toBe(true)
  } finally {
    vi.unstubAllGlobals()
  }
})
it('avoids disclosing a call to providers outside its coverage', async () => {
  const get = vi.fn(async (url: RequestInfo | URL) => new Response(String(url), { status: 503 }))
  expect(await resolve('G4ABC', signal, get)).toBe('')
  expect(get).not.toHaveBeenCalled()
  await resolve('VE3OSC', signal, get)
  expect(get).toHaveBeenCalledTimes(1)
  expect(get.mock.calls[0][0]).toContain('api.hamdb.org')
})
it('never offers restricted entries even in stale snapshots', async () => {
  const receivers = [{ ...station, restricted: true }]
  expect((await offline(search, signal, { updatedAt: '', receivers })).options).toEqual([])
})

it('uses only recently checked websites before taking the nearest four', async () => {
  const receivers = ['a', 'b', 'c', 'e', 'f', 'g'].map((id, i) => ({ ...station, id, lat: 41 + i }))
  const catalog = { updatedAt: 'v1', receivers }
  const health = {
    directory: 'v1',
    checkedAt: new Date().toISOString(),
    reachable: ['b', 'c', 'e', 'f', 'g'],
  }
  const result = await offline(search, signal, catalog, undefined, health)
  expect(result.options.map((x) => x.id)).toEqual(['b', 'c', 'e', 'f'])
  expect(result.warnings.join(' ')).toMatch(/website/i)
  expect(
    (await offline(search, signal, catalog, undefined, { ...health, reachable: [] })).options,
  ).toEqual([])
})

it('warns when only an old website report remains and explains an empty report', async () => {
  const catalog = { updatedAt: 'v1', receivers: [station] }
  const health = { directory: 'v1', checkedAt: '2020-01-01T00:00:00Z', reachable: [] }
  const result = await offline(search, signal, catalog, undefined, health)
  expect(result.warnings.join(' ')).toMatch(/out of date/i)
  expect(result.warnings.join(' ')).toMatch(/no receiver websites responded/i)
})

it('shows the matching registration and city without a street, ZIP or trustee', async () => {
  const record = {
    status: 'VALID',
    current: { callsign: 'W1AW', operClass: 'EXTRA' },
    location: { gridsquare: 'FN31pr' },
    name: 'ARRL HQ OPERATORS CLUB',
    address: { line1: 'private street', line2: 'NEWINGTON, CT 06111-1234' },
    trustee: { name: 'private trustee' },
  }
  vi.stubGlobal('fetch', async () => Response.json(record))
  try {
    const result = await offline({ ...search, grid: undefined }, signal, {
      updatedAt: 'v1',
      receivers: [],
    })
    expect(result.station).toEqual({
      name: 'ARRL HQ OPERATORS CLUB',
      locality: 'Newington, CT',
      licenseClass: 'Extra',
      source: 'Callook',
    })
    expect(JSON.stringify(result)).not.toMatch(/06111|private/)
    expect((await offline(search, signal, { updatedAt: 'v1', receivers: [] })).station).toBeNull()
  } finally {
    vi.unstubAllGlobals()
  }
})

it('discards mismatched registrations and uses HamDB city and name', async () => {
  const get = vi
    .fn()
    .mockResolvedValueOnce(
      Response.json({
        status: 'VALID',
        current: { callsign: 'W2ZZ' },
        name: 'Wrong Name',
        location: { gridsquare: 'FN11' },
      }),
    )
    .mockResolvedValueOnce(
      Response.json({
        hamdb: {
          messages: { status: 'OK' },
          callsign: {
            call: 'W1AW',
            fname: 'ALICE',
            name: 'EXAMPLE',
            grid: 'FN31',
            addr1: 'private',
            addr2: 'WEST HARTFORD',
            state: 'CT',
            country: 'United States',
            class: 'G',
          },
        },
      }),
    )
  vi.stubGlobal('fetch', get)
  try {
    const result = await offline({ ...search, grid: undefined }, signal, {
      updatedAt: 'v1',
      receivers: [],
    })
    expect(result.station).toEqual({
      name: 'ALICE EXAMPLE',
      locality: 'West Hartford, CT',
      licenseClass: 'General',
      source: 'HamDB',
    })
    expect(JSON.stringify(result)).not.toMatch(/Wrong Name|private/)
  } finally {
    vi.unstubAllGlobals()
  }
})

it('keeps a club name when HamDB has a grid but no city', async () => {
  vi.stubGlobal('fetch', async () =>
    Response.json({
      hamdb: {
        messages: { status: 'OK' },
        callsign: { call: 'VE3ABC', name: 'NORTH RADIO CLUB', grid: 'FN03' },
      },
    }),
  )
  try {
    const result = await offline({ ...search, call: 'VE3ABC', grid: undefined }, signal, {
      updatedAt: 'v1',
      receivers: [],
    })
    expect(result.station?.name).toBe('NORTH RADIO CLUB')
    expect(result.station?.locality).toBe('')
  } finally {
    vi.unstubAllGlobals()
  }
})
