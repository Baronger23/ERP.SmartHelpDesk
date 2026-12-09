let csrfToken = ''
let authEpoch = 0
const requests = new Set<AbortController>()

export class ApiError extends Error {
  constructor(public code: string, public status: number) { super(code) }
}
export function setCsrf(token: string) { csrfToken = token }
export function clearSession() {
  authEpoch += 1
  for (const request of requests) request.abort()
  requests.clear()
  csrfToken = ''
}

export async function rpc<T>(method: string, payload: Record<string, unknown> = {}, post = false): Promise<T> {
  const epoch = authEpoch
  const controller = new AbortController()
  requests.add(controller)
  const url = new URL('/api/method/shd_platform.api.v1.' + method, window.location.origin)
  if (!post) for (const [key, value] of Object.entries(payload)) if (value != null) url.searchParams.set(key, String(value))
  try {
    const response = await fetch(url, {
      method: post ? 'POST' : 'GET', credentials: 'same-origin', cache: 'no-store', signal: controller.signal,
      headers: post ? { 'Content-Type': 'application/json', 'X-Frappe-CSRF-Token': csrfToken } : {},
      body: post ? JSON.stringify(payload) : undefined,
    })
    if (method !== 'bootstrap' && (response.status === 401 || response.status === 403)) {
      window.dispatchEvent(new Event('shd-session-check'))
    }
    const result: unknown = await response.json()
    if (epoch !== authEpoch) throw new ApiError('SESSION_CHANGED', 401)
    if (!result || typeof result !== 'object' || !('message' in result)) throw new ApiError('INVALID_RESPONSE', response.status)
    const message = result.message as { api_version?: number; data?: T; error?: { code: string } }
    if (message.api_version !== 1) throw new ApiError('INVALID_RESPONSE', response.status)
    if (!response.ok || message.error) throw new ApiError(message.error?.code || 'REQUEST_FAILED', response.status)
    if (!('data' in message)) throw new ApiError('INVALID_RESPONSE', response.status)
    return message.data as T
  } finally { requests.delete(controller) }
}

export async function signIn(email: string, password: string) {
  const response = await fetch('/api/method/login', {method: 'POST', credentials: 'same-origin', cache: 'no-store',
    headers: {'Content-Type': 'application/x-www-form-urlencoded'}, body: new URLSearchParams({usr: email, pwd: password})})
  if (!response.ok) throw new ApiError('AUTH_FAILED', response.status)
}
export async function signOut() {
  const response = await fetch('/api/method/logout', {method: 'POST', credentials: 'same-origin',
    headers: {'X-Frappe-CSRF-Token': csrfToken}})
  if (!response.ok) throw new ApiError('LOGOUT_FAILED', response.status)
  clearSession()
}
