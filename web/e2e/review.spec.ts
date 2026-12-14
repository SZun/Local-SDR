import { test, expect } from '@playwright/test'
import { demo, searchDemo } from './fixtures'
test('review never launches', async ({ page }) => {
  const gate = Promise.withResolvers<void>()
  await searchDemo(page, async (input) => {
    expect(input).toMatchObject({ call: 'W1AW', hz: 14250000, mode: 'USB' })
    await gate.promise
    return demo
  })
  await expect(page.getByRole('progressbar')).toBeVisible()
  await expect(page.getByRole('status')).toHaveText(
    'Checking station location and live availability…',
  )
  gate.resolve()
  await expect(page.getByRole('radio')).toHaveCount(4)
  await expect(page.getByRole('progressbar')).toHaveCount(0)
  await expect(page.getByRole('heading', { name: 'Choose a receiver' })).toBeFocused()
  await page.getByRole('radio').nth(1).check()
  await expect(page.getByRole('radio').nth(1)).toBeChecked()
  expect(page.context().pages()).toHaveLength(1)
})
test('retains tuning across location correction and empty results', async ({ page }) => {
  await searchDemo(page, async (input) =>
    input.grid === 'FN31'
      ? { ...demo, options: [] }
      : { ...demo, options: [], needsLocation: true, warnings: ['Location unavailable'] },
  )
  const location = page.getByLabel(/Grid, city/)
  await expect(location).toBeFocused()
  await location.fill('FN31')
  await location.press('Enter')
  await expect(page.getByText(/No compatible/)).toBeVisible()
  await expect(page.getByLabel(/Frequency/)).toHaveValue('14.250')
  await expect(page.getByLabel('Call sign')).toHaveValue('W1AW')
  await expect(page.getByRole('progressbar')).toHaveCount(0)
})
test('editing the call cancels pending work and ignores late results', async ({ page }) => {
  const gate = Promise.withResolvers<void>()
  await searchDemo(page, async (input) => {
    if (input.call === 'W1AW') {
      await gate.promise
      return demo
    }
    return { ...demo, options: [demo.options[3]] }
  })
  await expect(page.getByRole('progressbar')).toBeVisible()
  const call = page.getByLabel('Call sign')
  await call.fill('K1ABC')
  await expect(page.getByRole('progressbar')).toHaveCount(0)
  await call.press('Enter')
  await expect(page.getByRole('radio')).toHaveCount(1)
  gate.resolve()
  await expect(page.getByRole('radio', { name: /Receiver 4/ })).toBeChecked()
})
test('tuning and Open SDR fit in a short desktop window', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 })
  await searchDemo(page)
  await expect(page.getByRole('button', { name: 'Open SDR' })).toBeInViewport({ ratio: 1 })
  await expect(page.getByLabel(/Frequency/)).toBeInViewport({ ratio: 1 })
})
test('network outage stops progress, retains input and offers retry', async ({ page }) => {
  await page.route('**/directory.json', (r) => r.abort())
  await page.route('**/refresh', (r) => r.abort())
  await page.route('**/graphql', (r) => r.abort())
  await page.goto('/')
  const dial = page.getByLabel(/Frequency/)
  await dial.fill('7.120')
  await page.getByLabel('Call sign').fill('K1ABC')
  await dial.press('Enter')
  await expect(page.getByRole('status')).toContainText('try again')
  await expect(page.getByRole('progressbar')).toHaveCount(0)
  await expect(dial).toHaveValue('7.120')
  await expect(page.getByLabel('Call sign')).toHaveValue('K1ABC')
})

test('shows the registered station separately from the selected receiver and clears on edit', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 720 })
  await searchDemo(page, async () => ({
    ...demo,
    station: {
      name: 'ARRL HQ OPERATORS CLUB',
      locality: 'Newington, CT',
      licenseClass: 'Extra',
      source: 'Callook',
    },
  }))
  const station = page.getByRole('region', { name: 'Station registration' })
  for (const label of [
    'W1AW',
    'Newington, CT',
    'ARRL HQ OPERATORS CLUB',
    'FN31',
    'Extra',
    'Callook',
  ])
    await expect(station).toContainText(label)
  await page.getByRole('radio').nth(1).check()
  await expect(station).toContainText('Newington, CT')
  await expect(page.getByRole('button', { name: 'Open SDR' })).toBeInViewport({ ratio: 1 })
  await page.getByLabel('Call sign').fill('W2ZZ')
  await expect(station).toHaveCount(0)
})

test('a resolved station stays on the map when no SDR covers the frequency', async ({ page }) => {
  await searchDemo(page, async () => ({ ...demo, options: [] }))
  await expect(page.getByText(/No compatible/)).toBeVisible()
  await expect(
    page.getByRole('region', { name: 'Station and receivers' }).getByText('W1AW'),
  ).toBeVisible()
  await expect(page.getByRole('button', { name: 'Open SDR' })).toHaveCount(0)
})
