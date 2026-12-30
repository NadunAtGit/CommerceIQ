import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import { ApiError, ask } from '../api'
import Message, { type ChatMessage } from './Message'

const MAX_LENGTH = 1000 // the same limit as in security/gate.py
const EXAMPLES = [
  'Where is my latest order?',
  'How long do I have to return an item?',
  'How much does delivery cost?',
  'How do I cancel an order?',
]

type Props = { onExpired: () => void }

export default function Chat({ onExpired }: Props) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [draft, setDraft] = useState('')
  const [waiting, setWaiting] = useState(false)
  const end = useRef<HTMLDivElement>(null)
  const field = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    end.current?.scrollIntoView({ block: 'end' })
  }, [messages, waiting])

  function add(message: ChatMessage) {
    setMessages((earlier) => [...earlier, message])
  }

  async function send(text: string) {
    const question = text.trim()
    if (!question || waiting) return
    setDraft('')
    add({ from: 'customer', text: question })
    setWaiting(true)
    try {
      const reply = await ask(question)
      add({
        from: 'bot',
        text: reply.text,
        understoodAs:
          reply.understood_as === question ? undefined : reply.understood_as,
        sources: reply.sources,
      })
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        onExpired()
        return
      }
      setDraft(question) // so the customer does not have to type it again
      add({
        from: 'problem',
        text: error instanceof ApiError ? error.message : 'Something went wrong.',
      })
    }
    setWaiting(false)
    field.current?.focus()
  }

  function sendOnEnter(event: KeyboardEvent) {
    // While someone picks a letter, for example in Sinhala, Enter only confirms it.
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      void send(draft)
    }
  }

  return (
    <main className="flex min-h-0 flex-1 flex-col">
      <div className="flex-1 overflow-y-auto">
        <div className="mx-auto max-w-3xl px-4 py-6">
          {messages.length === 0 && (
            <section>
              <h2 className="text-xl font-bold">How can we help you?</h2>
              <p className="mt-1 text-neutral-600">
                Ask about your orders, delivery, returns or payments.
              </p>
              <div className="mt-4 grid gap-2 sm:grid-cols-2">
                {EXAMPLES.map((example) => (
                  <button
                    key={example}
                    type="button"
                    onClick={() => void send(example)}
                    className="rounded-lg bg-white px-4 py-3 text-left shadow-sm hover:bg-brand-light"
                  >
                    {example}
                  </button>
                ))}
              </div>
            </section>
          )}
          <ul aria-live="polite" className="space-y-3">
            {messages.map((message, index) => (
              <Message key={index} message={message} />
            ))}
            {waiting && (
              <li className="flex w-fit gap-1 rounded-lg bg-white px-4 py-4 shadow-sm">
                <span className="sr-only">CommerceIQ is writing</span>
                {['0ms', '150ms', '300ms'].map((delay) => (
                  <span
                    key={delay}
                    style={{ animationDelay: delay }}
                    className="size-2 rounded-full bg-brand motion-safe:animate-bounce"
                  />
                ))}
              </li>
            )}
          </ul>
          <div ref={end} />
        </div>
      </div>

      <form
        onSubmit={(event) => {
          event.preventDefault()
          void send(draft)
        }}
        className="border-t border-neutral-200 bg-white"
      >
        <div className="mx-auto flex max-w-3xl items-end gap-2 px-4 py-3">
          <textarea
            ref={field}
            aria-label="Your question"
            placeholder="Type your question"
            rows={1}
            maxLength={MAX_LENGTH}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={sendOnEnter}
            className="field-sizing-content max-h-32 min-w-0 flex-1 resize-none rounded-md border border-neutral-400 px-3 py-2 text-base focus:border-brand-dark focus:outline-2 focus:outline-brand-dark"
          />
          <button
            type="submit"
            disabled={waiting || !draft.trim()}
            className="rounded-md bg-brand-dark px-4 py-2.5 font-semibold text-white hover:bg-brand-dark/90 disabled:opacity-50"
          >
            Send
          </button>
        </div>
      </form>
    </main>
  )
}
