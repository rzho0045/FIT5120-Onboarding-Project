// Centralise HTTP behaviour so authentication, retries and logging can be added
// without changing individual feature services.
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8080/api'

export class ApiError extends Error {
  constructor(message, { status = 0, code = 'UNKNOWN_ERROR', details = null } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

export async function apiRequest(path, options = {}) {
  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), options.timeout ?? 10000)

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
      headers: { 'Content-Type': 'application/json', Accept: 'application/json', ...options.headers },
    })
    const body = response.status === 204 ? null : await response.json()
    if (!response.ok) {
      throw new ApiError(body?.error?.message || 'The request failed.', {
        status: response.status, code: body?.error?.code, details: body?.error?.details,
      })
    }
    return body?.data ?? body
  } catch (error) {
    if (error.name === 'AbortError') throw new ApiError('The request timed out.', { code: 'REQUEST_TIMEOUT' })
    if (error instanceof ApiError) throw error
    throw new ApiError('The service is currently unavailable.', { code: 'NETWORK_ERROR' })
  } finally {
    window.clearTimeout(timeout)
  }
}

// Services use this flag to preserve the same public API in mock and real modes.
export const useMockApi = import.meta.env.VITE_USE_MOCK_API !== 'false'
