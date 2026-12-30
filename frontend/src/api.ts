// The only file that talks to the web service.

export type Source = { number: number; title: string }

export type Reply = {
  text: string
  understood_as: string
  sources: Source[]
}

const NO_ANSWER = 'The service does not respond. Please try again in a moment.'
const WAIT_AT_MOST = 60_000 // milliseconds

export class ApiError extends Error {
  readonly status: number // 0 means: no answer at all

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function post(path: string, body?: object): Promise<Response> {
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(WAIT_AT_MOST),
    })
  } catch {
    throw new ApiError(0, NO_ANSWER)
  }
  if (!response.ok) {
    // Our service explains errors in "detail". Anything else gets a general text.
    const answer = await response.json().catch(() => null)
    const detail = answer?.detail
    throw new ApiError(
      response.status,
      typeof detail === 'string' ? detail : NO_ANSWER,
    )
  }
  return response
}

export async function login(email: string, password: string): Promise<void> {
  await post('/login', { email, password })
}

export async function signUp(
  name: string,
  email: string,
  password: string,
): Promise<void> {
  await post('/sign-up', { name, email, password })
}

export async function logout(): Promise<void> {
  await post('/logout')
}

export async function ask(text: string): Promise<Reply> {
  const response = await post('/chat', { text })
  return response.json()
}
