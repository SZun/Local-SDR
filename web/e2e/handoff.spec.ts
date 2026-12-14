import { test, expect } from '@playwright/test'
import { demo, searchDemo } from './fixtures'
test('reuses a receiver tab when the browser allows navigation', async ({ page, baseURL }) => {
  await page.context().route('**/demo-*/**', (r) => r.fulfill({ body: 'Radio' }))
  await searchDemo(page, async () => ({
    ...demo,
    options: demo.options.map((r) => ({
      ...r,
      url: r.url.replace('https://test.invalid', baseURL!),
    })),
  }))
  await page.getByRole('radio').nth(1).check()
  const opened = page.waitForEvent('popup')
  await page.getByRole('button', { name: 'Open SDR' }).click()
  const popup = await opened
  await expect(popup).toHaveURL(/demo-2.*14250/)
  expect(await popup.evaluate(() => window.opener)).toBeNull()
  await page.getByRole('button', { name: 'Try Next Receiver' }).click()
  await expect(page.getByRole('radio').nth(2)).toBeChecked()
  await expect(popup).toHaveURL(/demo-2/)
  await page.getByRole('button', { name: 'Open SDR' }).click()
  await expect(popup).toHaveURL(/demo-3/)
})
test('manual tuning and blocked popups give a direct fallback', async ({ page }) => {
  await page.addInitScript(() => {
    window.open = () => null
  })
  await searchDemo(page)
  await page.getByRole('radio').nth(3).check()
  await expect(page.getByText(/tune manually/i)).toBeVisible()
  await page.getByRole('button', { name: 'Open SDR' }).click()
  await expect(page.getByRole('link', { name: 'Open SDR directly' })).toHaveAttribute(
    'rel',
    /noreferrer/,
  )
  await page.getByRole('radio').first().check()
  await expect(page.getByRole('link', { name: 'Open SDR directly' })).toHaveCount(0)
})
test('live busy status retains selection until explicit replacement', async ({ page }) => {
  const update = Promise.withResolvers<void>()
  await page.routeWebSocket('**/graphql', (ws) =>
    ws.onMessage(async (raw) => {
      const msg = JSON.parse(String(raw))
      if (msg.type === 'connection_init') ws.send(JSON.stringify({ type: 'connection_ack' }))
      if (msg.type === 'subscribe') {
        await update.promise
        ws.send(
          JSON.stringify({
            type: 'next',
            id: msg.id,
            payload: {
              data: {
                availability: {
                  id: 'demo-1',
                  availability: 'full',
                  freeSlots: 0,
                  checkedAt: new Date().toISOString(),
                },
              },
            },
          }),
        )
      }
    }),
  )
  await searchDemo(page)
  const open = page.getByRole('button', { name: 'Open SDR' })
  await expect(open).toBeEnabled()
  update.resolve()
  await expect(open).toBeDisabled()
  await expect(page.getByRole('radio').first()).toBeChecked()
  await page.getByRole('button', { name: 'Try Next Receiver' }).click()
  await expect(open).toBeEnabled()
  expect(page.context().pages()).toHaveLength(1)
})

test('isolates the external receiver and safely retries across origins', async ({
  page,
  context,
}) => {
  await searchDemo(page)
  await page.getByRole('radio').nth(1).check()
  const opened = page.waitForEvent('popup')
  await page.getByRole('button', { name: 'Open SDR' }).click()
  const popup = await opened
  await expect(popup).toHaveURL(/demo-2.*14250/)
  expect(await popup.evaluate(() => window.opener)).toBeNull()
  await page.getByRole('button', { name: 'Try Next Receiver' }).click()
  await expect(page.getByRole('radio').nth(2)).toBeChecked()
  await expect(popup).toHaveURL(/demo-2/)
  await page.getByRole('button', { name: 'Open SDR' }).click()
  await expect.poll(() => context.pages().at(-1)?.url()).toContain('/demo-3/')
})
test('skips unsupported and unsafe destinations, and explains HTTP-only handoff', async ({
  page,
}) => {
  await searchDemo(page, async () => ({
    ...demo,
    options: demo.options.map((r, i) => ({
      ...r,
      url: ['javascript:alert(1)', 'https://name@host.test', 'http://test.invalid', 'bad url'][i],
    })),
  }))
  await expect(page.getByRole('radio').nth(2)).toBeChecked()
  await expect(page.getByText(/HTTP only/)).toBeVisible()
  await expect(page.getByText(/skipped/i)).toBeVisible()
})

test('a refused connection can be dismissed for this search without losing tuning', async ({
  page,
  context,
}) => {
  await searchDemo(page)
  await context.route('**/demo-1/**', (r) => r.abort('connectionrefused'))
  const open = page.getByRole('button', { name: 'Open SDR' })
  await open.click()
  await page.getByRole('button', { name: 'Couldn’t connect' }).click()
  await expect(page.getByRole('radio')).toHaveCount(3)
  await expect(page.getByRole('radio').first()).toBeChecked()
  await expect(page.getByText(/Receiver 2 · 14.250.*USB/)).toBeVisible()
  await expect(page.getByText(/skipped.*this search/i)).toBeVisible()
  await open.click()
  await expect.poll(() => context.pages().at(-1)?.url()).toContain('/demo-2/?f=14250')
})

test('direct fallback after popup blocking can also skip a failed website', async ({ page }) => {
  await page.addInitScript(() => {
    window.open = () => null
  })
  await searchDemo(page)
  await page.getByRole('button', { name: 'Open SDR' }).click()
  await page.getByRole('link', { name: 'Open SDR directly' }).click()
  await page.getByRole('button', { name: 'Couldn’t connect' }).click()
  await expect(page.getByRole('radio', { name: /Receiver 2/ })).toBeChecked()
})
