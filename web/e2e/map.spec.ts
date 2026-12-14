import { test, expect } from '@playwright/test'
import { searchDemo } from './fixtures'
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
