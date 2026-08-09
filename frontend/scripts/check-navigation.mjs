import { chromium } from 'playwright-core'

// This smoke test reproduces the first-page submission in a real browser.
const browser = await chromium.launch({
  executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: true,
})

const page = await browser.newPage()
const browserErrors = []

page.on('console', (message) => {
  if (message.type() === 'error') browserErrors.push(message.text())
})
page.on('pageerror', (error) => browserErrors.push(error.message))

await page.goto('http://127.0.0.1:5173/plan', { waitUntil: 'networkidle' })
await page.getByPlaceholder('Enter a starting point').fill('Flinders')
await page.locator('.location-search').nth(0).locator('.suggestions button').click()
await page.getByPlaceholder('Enter a destination').fill('State Library')
await page.locator('.location-search').nth(1).locator('.suggestions button').click()
await page.getByRole('button', { name: 'Plan Sensory-Friendly Route' }).click()
await page.waitForURL('**/routes')
await page.getByRole('button', { name: 'Select Route' }).first().click()
await page.getByRole('button', { name: 'Start Navigation' }).click()
await page.waitForURL('**/navigation')
await page.getByRole('button', { name: 'Simulate Crowd Increase' }).click()
await page.getByRole('button', { name: 'View Alternative Route' }).click()
await page.waitForURL('**/alternative-route')
await page.getByRole('button', { name: 'Accept Alternative' }).click()
await page.getByRole('button', { name: 'Confirm Choice' }).click()
await page.waitForURL('**/navigation')

console.log(JSON.stringify({ finalUrl: page.url(), completedFourPageFlow: true, browserErrors }, null, 2))
await browser.close()
