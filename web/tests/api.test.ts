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
