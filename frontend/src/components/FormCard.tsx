import { useState, type ReactNode, type SubmitEvent } from 'react'
import { ApiError } from '../api'

type Props = {
  title: string
  intro: string
  button: string
  children: ReactNode // the text boxes
  onSend: () => Promise<void>
  otherQuestion: string
  otherButton: string
  onOther: () => void
}

/** The white card around the sign-in form and the sign-up form. */
export default function FormCard(props: Props) {
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: SubmitEvent) {
    event.preventDefault() // without this, the browser loads the page again
    setBusy(true)
    setProblem('')
    try {
      await props.onSend()
    } catch (error) {
      setProblem(error instanceof ApiError ? error.message : 'Something went wrong.')
      setBusy(false)
    }
  }

  return (
    <main className="flex-1 overflow-y-auto px-4 py-8 sm:py-16">
      <div className="mx-auto max-w-sm rounded-lg bg-white p-6 shadow-sm">
        <form onSubmit={submit} className="space-y-4">
          <div>
            <h2 className="text-xl font-bold">{props.title}</h2>
            <p className="mt-1 text-sm text-neutral-600">{props.intro}</p>
          </div>
          {props.children}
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
            {busy ? 'Please wait…' : props.button}
          </button>
        </form>
        <p className="mt-4 text-center text-sm text-neutral-600">
          {props.otherQuestion}{' '}
          <button
            type="button"
            onClick={props.onOther}
            className="font-semibold text-brand-dark underline"
          >
            {props.otherButton}
          </button>
        </p>
      </div>
    </main>
  )
}
