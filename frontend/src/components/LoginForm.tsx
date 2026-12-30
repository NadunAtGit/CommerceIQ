import { useState, type SubmitEvent } from 'react'
import { ApiError, login } from '../api'

const FIELD =
  'mt-1 w-full rounded-md border border-neutral-400 px-3 py-2 text-base ' +
  'focus:border-brand-dark focus:outline-2 focus:outline-brand-dark'

type Props = { onSignedIn: () => void }

export default function LoginForm({ onSignedIn }: Props) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: SubmitEvent) {
    event.preventDefault() // without this, the browser loads the page again
    setBusy(true)
    setProblem('')
    try {
      await login(email, password)
      onSignedIn()
    } catch (error) {
      setProblem(error instanceof ApiError ? error.message : 'Something went wrong.')
      setPassword('')
      setBusy(false)
    }
  }

  return (
    <main className="flex-1 overflow-y-auto px-4 py-8 sm:py-16">
      <form
        onSubmit={submit}
        className="mx-auto max-w-sm space-y-4 rounded-lg bg-white p-6 shadow-sm"
      >
        <div>
          <h2 className="text-xl font-bold">Sign in</h2>
          <p className="mt-1 text-sm text-neutral-600">
            Get help with your ShopSphere orders, delivery and returns.
          </p>
        </div>
        <label className="block text-sm font-medium">
          Email
          <input
            type="email"
            autoComplete="username"
            required
            maxLength={200}
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className={FIELD}
          />
        </label>
        <label className="block text-sm font-medium">
          Password
          <input
            type="password"
            autoComplete="current-password"
            required
            maxLength={200}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className={FIELD}
          />
        </label>
        {problem && (
          <p role="alert" className="text-sm text-red-700">
            {problem}
          </p>
        )}
        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-md bg-brand-dark px-4 py-2.5 font-semibold text-white hover:bg-brand-dark/90 disabled:opacity-60"
        >
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
    </main>
  )
}
