import { test, expect } from '@playwright/test'
import { demo, searchDemo } from './fixtures'
test('review has a fitted map and accessible details', async ({ page }) => {
  await searchDemo(page)
  const map = page.getByRole('region', { name: 'Station and receivers' })
  await expect(map.getByRole('button', { name: 'Zoom in' })).toBeVisible()
  await map.getByRole('button', { name: 'Zoom in' }).click()
  await page.getByText('Details', { exact: true }).first().click()
  await expect(page.getByText(/Dipole/)).toBeVisible()
})
test('map geometry failure leaves the position overlay and receiver controls usable', async ({
  page,
}) => {
  await page.route('**/countries-50m*.json*', (route) =>
    route.request().resourceType() === 'fetch' ? route.abort() : route.continue(),
  )
  await searchDemo(page)
  await expect(page.getByText(/Borders unavailable/)).toBeVisible()
  await expect(page.getByRole('button', { name: 'Zoom in' })).toBeVisible()
  await page.getByRole('radio').nth(1).check()
  await expect(page.getByRole('button', { name: 'Open SDR' })).toBeEnabled()
})

test('uses color map tiles with origin-only requests and a switchable ham grid', async ({
  page,
}) => {
  let referrer = ''
  await page.route('https://tile.openstreetmap.org/**', (r) => {
    referrer = r.request().headers().referer
    return r.fulfill({
      contentType: 'image/svg+xml',
      body: '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><rect width="256" height="256" fill="#b3daed"/></svg>',
    })
  })
  await searchDemo(page)
  const map = page.getByRole('region', { name: 'Station and receivers' })
  await expect(map.getByRole('link', { name: 'OpenStreetMap' })).toBeVisible()
  await expect(map.locator('.leaflet-tile-loaded').first()).toBeVisible()
  expect(referrer).toBe(new URL(page.url()).origin + '/')
  await expect(map.getByText('W1AW')).toBeVisible()
  const grid = map.getByRole('button', { name: 'Maidenhead grid' })
  await expect(grid).toHaveAttribute('aria-pressed', 'true')
  await expect(map.getByText('FN31', { exact: true })).toBeVisible()
  await grid.click()
  await expect(map.getByText('FN31', { exact: true })).toHaveCount(0)
  await expect(grid).toHaveAttribute('aria-pressed', 'false')
  await grid.click()
  await expect(map.getByText('FN31', { exact: true })).toBeVisible()
})

test('keeps colored geography and station markers if tiles fail', async ({ page }) => {
  await page.route('https://tile.openstreetmap.org/**', (r) => r.abort())
  await searchDemo(page)
  const map = page.getByRole('region', { name: 'Station and receivers' })
  await expect(map.getByText('Basic map')).toBeVisible()
  await expect(map.locator('.leaflet-geography-pane path').first()).toBeAttached()
  await expect(map.getByText('W1AW')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Open SDR' })).toBeEnabled()
})

test('a large fit button restores the station and receivers after zooming', async ({ page }) => {
  await searchDemo(page)
  const map = page.getByRole('region', { name: 'Station and receivers' })
  const zoom = map.getByRole('button', { name: 'Zoom in' })
  await zoom.click()
  await expect(map.getByRole('button', { name: 'Fit all' })).toBeVisible()
  await map.getByRole('button', { name: 'Fit all' }).click()
  await expect(map.getByText('W1AW')).toBeInViewport()
  await expect(map.getByText('Receiver 1', { exact: true })).toBeInViewport()
})

test('can jump directly to the call sign locality and return to all receivers', async ({
  page,
}) => {
  await searchDemo(page)
  const map = page.getByRole('region', { name: 'Station and receivers' })
  await map.getByRole('button', { name: 'Station', exact: true }).click()
  await expect(map.getByText('W1AW')).toBeInViewport()
  await expect(map.getByText('Receiver 1', { exact: true })).not.toBeInViewport()
  await map.getByRole('button', { name: 'Fit all' }).click()
  await expect(map.getByText('Receiver 1', { exact: true })).toBeInViewport()
})

for (const [locality, withReceivers] of [
  ['Newington, CT', true],
  ['Saint-Jean-sur-Richelieu, QC, Canada', false],
] as const) {
  test('station marker includes ' + locality, async ({ page }) => {
    await searchDemo(page, async () => ({
      ...demo,
      options: withReceivers ? demo.options : [],
      station: { name: 'Example Club', locality, source: 'HamDB', licenseClass: '' },
    }))
    const marker = page.locator('.station-label')
    await expect(marker).toContainText('W1AW')
    expect(await marker.innerText()).toContain(locality)
    if (withReceivers) await page.getByRole('radio').nth(1).check()
    await expect(marker).toContainText(locality)
    await expect(marker).not.toContainText('Receiver')
    expect(await marker.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(true)
  })
}
test('grid-only station label avoids guessing a city', async ({ page }) => {
  await searchDemo(page)
  await expect(page.locator('.station-label')).toHaveText('W1AW')
})

test('opens on the station area with a larger map than the receiver list', async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 768 })
  await searchDemo(page, async () => ({
    ...demo,
    options: demo.options.map((r) => ({ ...r, lon: r.lon - 5 })),
  }))
  const map = page.getByRole('region', { name: 'Station and receivers' })
  await expect(map.getByText('W1AW')).toBeInViewport()
  const size = await map.boundingBox()
  const list = await page.getByRole('group', { name: 'Receivers' }).boundingBox()
  expect(size!.width).toBeGreaterThan(list!.width * 1.4)
  expect(size!.height).toBeGreaterThanOrEqual(360)
  await expect(map.getByText('Receiver 1', { exact: true })).not.toBeInViewport()
  await map.getByRole('button', { name: 'Fit all' }).click()
  await expect(map.getByText('Receiver 1', { exact: true })).toBeInViewport()
})
