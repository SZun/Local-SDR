import { it, expect, vi } from 'vitest'
import { search, subscribe, startup } from '../src/lib/api'
it('loads a static snapshot once and supports an empty review without network lookup', async () => {
  const mock = vi.fn(async () =>
    Response.json({ updatedAt: '2026-12-13T00:00:00Z', receivers: [] }),
  )
  vi.stubGlobal('fetch', mock)
  try {
    expect(await startup()).toMatch(/2026/)
    const result = await search(
      { call: 'W1AW', grid: 'FN31', mode: 'USB', hz: 14250000, favorites: [], exclusions: [] },
      new AbortController().signal,
    )
    expect(result.options).toEqual([])
    subscribe([], () => {})()
    expect(mock).toHaveBeenCalledTimes(1)
  } finally {
    vi.unstubAllGlobals()
  }
})
it('announces the local search stages and honors cancellation', async () => {
  const messages: string[] = []
  const input = {
    call: 'W1AW',
    grid: 'FN31',
    mode: 'USB',
    hz: 14250000,
    favorites: [],
    exclusions: [],
  }
  const controller = new AbortController()
  await search(input, controller.signal, (text) => messages.push(text))
  expect(messages).toEqual([
    'Reading receiver directory…',
    'Checking station location…',
    'Ranking compatible receivers…',
  ])
  controller.abort()
  await expect(search(input, controller.signal)).rejects.toMatchObject({ name: 'AbortError' })
})

it('checks the latest website report on each directory search and falls back to the bundled check', async () => {
  vi.resetModules()
  const api = await import('../src/lib/api')
  const input = {
    call: 'W1AW',
    grid: 'FN31',
    mode: 'USB',
    hz: 14250000,
    favorites: [],
    exclusions: [],
  }
  const station = {
    lat: 41,
    lon: -73,
    name: 'Radio',
    network: 'WebSDR',
    baseUrl: 'https://example.org/',
    minHz: 1,
    maxHz: 30000000,
    modes: ['USB'],
    antenna: 'wire',
    automatic: true,
  }
  const catalog = { updatedAt: 'v1', receivers: ['one', 'two'].map((id) => ({ ...station, id })) }
  const health = { directory: 'v1', checkedAt: new Date().toISOString(), reachable: ['two'] }
  let bundled = true
  let online = true
  vi.stubGlobal('fetch', async (url: string) => {
    if (url === './directory.json') return Response.json(catalog)
    if (bundled && url === './health.json')
      return Response.json({
        ...health,
        checkedAt: new Date(Date.now() - 10000).toISOString(),
        reachable: ['one'],
      })
    if (!online) throw Error('offline')
    return Response.json(health)
  })
  try {
    const run = async () =>
      (await api.search(input, new AbortController().signal)).options.map((r) => r.id)
    expect(await run()).toEqual(['two'])
    online = false
    expect(await run()).toEqual(['two'])
    vi.resetModules()
    const fresh = await import('../src/lib/api')
    expect(
      (await fresh.search(input, new AbortController().signal)).options.map((r) => r.id),
    ).toEqual(['one'])
    bundled = false
    vi.resetModules()
    const manual = await import('../src/lib/api')
    const result = await manual.search(input, new AbortController().signal)
    expect(result.grid).toBe('FN31')
    expect(result.warnings.join(' ')).toContain('Website checks unavailable')
  } finally {
    vi.unstubAllGlobals()
  }
})
