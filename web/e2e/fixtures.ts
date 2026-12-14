import type { Page } from '@playwright/test'
import type { SearchResult, SearchInput } from '../src/lib/contracts'
export const demo: SearchResult = {
  needsLocation: false,
  warnings: [],
  grid: 'FN31',
  station: null,
  target: { lat: 41.5, lon: -73 },
  options: [1, 2, 3, 4].map((n) => ({
    id: 'demo-' + n,
    name: 'Receiver ' + n,
    lat: 41 + n * 0.3,
    lon: -73 + n * 0.4,
    network: 'KiwiSDR',
    automatic: n !== 4,
    url: 'https://test.invalid/demo-' + n + '/?f=14250',
    miles: n * 20,
    antenna: n === 1 ? 'Dipole' : 'Loop',
    minHz: 1800000,
    maxHz: 30000000,
    quality: 0.7,
    reason: 'Best signal quality',
    availability: 'available',
    freeSlots: 2,
    checkedAt: null,
  })),
}
export async function searchDemo(
  page: Page,
  result: (input: SearchInput) => Promise<SearchResult> = async () => demo,
) {
  await page.context().route('https://tile.openstreetmap.org/**', (r) => r.abort())
  await page.context().routeWebSocket('**/graphql', (ws) =>
    ws.onMessage((msg) => {
      if (JSON.parse(String(msg)).type === 'connection_init')
        ws.send(JSON.stringify({ type: 'connection_ack' }))
    }),
  )
  await page.route('**/refresh', (r) => r.fulfill({ status: 204 }))
  await page.route('**/graphql', async (route) => {
    const input = route.request().postDataJSON().variables.input
    await route.fulfill({ json: { data: { findReceivers: await result(input) } } })
  })
  await page.context().route('https://test.invalid/**', (r) => r.fulfill({ body: 'Radio' }))
  await page.goto('/')
  await page.getByLabel(/Frequency/).fill('14250')
  await page.getByLabel('Call sign').fill('W1AW')
  await page.getByLabel('Call sign').press('Enter')
}
