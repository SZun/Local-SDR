import { test, expect } from '@playwright/test'
test('dial comes first', async ({ page }) => {
  await page.route('**/refresh', (r) => r.fulfill({ status: 204 }))
  await page.goto('/')
  const dial = page.getByRole('textbox', { name: /Frequency/ })
  await dial.fill('14250')
  await dial.press('Tab')
  await expect(page.getByLabel('Call sign')).toBeFocused()
  await expect(page.getByRole('button', { name: 'Open SDR' })).toHaveCount(0)
})
test('dial suggests a mode until explicitly changed and validates keyboard submission', async ({
  page,
}) => {
  let searches = 0
  await page.route('**/graphql', (route) => {
    if (route.request().postData()?.includes('findReceivers')) searches++
    return route.abort()
  })
  await page.route('**/refresh', (r) => r.fulfill({ status: 204 }))
  await page.goto('/')
  const dial = page.getByLabel(/Frequency/)
  const mode = page.getByRole('combobox')
  await dial.fill('7100')
  await expect(mode).toHaveValue('LSB')
  await mode.selectOption('CW')
  await dial.fill('14250.125 kHz')
  await dial.press('Tab')
  await expect(dial).toHaveValue('14.250125')
  await expect(mode).toHaveValue('CW')
  await page.getByLabel('Call sign').fill('??')
  await dial.fill('142.5')
  await dial.press('Enter')
  await expect(page.getByRole('alert')).toContainText('MHz')
  await expect(page.getByRole('alert')).toContainText('call sign')
  expect(searches).toBe(0)
})
test('system color preference, switch and keyboard help', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  await page.route('**/refresh', (r) => r.fulfill({ status: 204 }))
  await page.goto('/')
  await expect(page.locator('body')).toHaveCSS('background-color', 'rgb(17, 17, 17)')
  await page.getByRole('button', { name: 'Switch theme' }).click()
  await expect(page.locator('body')).toHaveCSS('background-color', 'rgb(250, 250, 250)')
  await page.getByRole('button', { name: 'Help' }).press('Enter')
  await expect(page.getByRole('dialog')).toContainText('Open SDR')
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
})
test('first Tab reaches the frequency before header controls', async ({ page }) => {
  await page.route('**/refresh', (r) => r.fulfill({ status: 204 }))
  await page.goto('/')
  const dial = page.getByRole('textbox', { name: /Frequency/ })
  await expect(dial).toBeEnabled()
  await page.keyboard.press('Tab')
  await expect(dial).toBeFocused()
})

test('Local SDR identifies the app in both the tab and the header', async ({ page }) => {
  await page.route('**/refresh', (r) => r.fulfill({ status: 204 }))
  await page.goto('/')
  await expect(page).toHaveTitle('Local SDR')
  await expect(page.locator('header').getByText('Local SDR', { exact: true })).toBeVisible()
})
