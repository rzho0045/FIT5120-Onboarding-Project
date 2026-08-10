import { chromium } from 'playwright-core'

// This smoke test reproduces the first-page submission in a real browser.
const browser = await chromium.launch({
  executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: true,
})

try {
  const page = await browser.newPage()
  const browserErrors = []

  page.on('pageerror', (error) => browserErrors.push(error.message))
  page.on('response', (response) => {
    if (response.url().startsWith('http://127.0.0.1:8000/api/') && !response.ok()) {
      browserErrors.push(`${response.status()} ${response.url()}`)
    }
  })

  await page.goto('http://127.0.0.1:5173/plan', { waitUntil: 'networkidle' })
  await page.getByPlaceholder('Enter a starting point').fill('Flinders')
  await page.locator('.location-search').nth(0).locator('.suggestions button').first().click()
  await page.getByPlaceholder('Enter a destination').fill('City Library')
  await page.locator('.location-search').nth(1).locator('.suggestions button').first().click()
  await page.getByRole('button', { name: 'Plan Sensory-Friendly Route' }).click()
  await page.waitForURL('**/routes')
  await page.getByRole('button', { name: 'Select Route' }).first().click()
  await page.getByRole('button', { name: 'Start Navigation' }).click()
  await page.waitForURL('**/navigation')

  const sessionId = await page.evaluate(async () => {
    const state = JSON.parse(sessionStorage.getItem('sensory-routes:navigation'))
    const id = state.session.id
    const response = await fetch(`http://127.0.0.1:8000/api/navigation/${id}/location`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        latitude: -37.8175,
        longitude: 144.965,
        accuracyMetres: 10,
        recordedAt: new Date().toISOString(),
      }),
    })
    if (!response.ok) throw new Error(`Location update failed with ${response.status}`)
    return id
  })

  await page.getByRole('button', { name: 'Simulate Crowd Increase' }).click()
  await page.getByRole('button', { name: 'View Alternative Route' }).click()
  await page.waitForURL('**/alternative-route')
  await page.getByRole('button', { name: 'Accept Alternative' }).click()
  await page.getByRole('button', { name: 'Confirm Choice' }).click()
  await page.waitForURL('**/navigation')

  await page.getByRole('button', { name: 'Simulate Crowd Increase' }).click()
  await page.getByRole('button', { name: 'View Alternative Route' }).click()
  await page.waitForURL('**/alternative-route')
  await page.getByRole('button', { name: 'Keep Current Route' }).click()
  await page.getByRole('button', { name: 'Confirm Choice' }).click()
  await page.waitForURL('**/navigation')

  await page.locator('.end-header-button').click()
  await page.locator('.end-dialog').getByRole('button', { name: 'End Navigation' }).click()
  await page.waitForURL('**/routes')

  const endedSession = await page.request.get(`http://127.0.0.1:8000/api/navigation/${sessionId}`)
  if (endedSession.status() !== 404) {
    throw new Error(`Ended session remained accessible with ${endedSession.status()}`)
  }

  if (browserErrors.length) {
    throw new Error(`Browser errors: ${browserErrors.join(' | ')}`)
  }
  console.log(JSON.stringify({
    finalUrl: page.url(),
    completedFourPageFlow: true,
    locationUpdate: true,
    acceptedAlternative: true,
    keptCurrentRoute: true,
    endedSessionExpired: true,
  }, null, 2))
} finally {
  await browser.close()
}
