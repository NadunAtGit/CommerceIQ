import type { Source } from '../api'

export type ChatMessage = {
  from: 'customer' | 'bot' | 'problem'
  text: string
  understoodAs?: string
  sources?: Source[]
}

const LOOKS = {
  customer: 'ml-auto bg-brand-dark text-white',
  bot: 'bg-white shadow-sm',
  problem: 'border border-red-300 bg-red-50 text-red-800',
}

/** Show **bold** parts. All the rest stays text, so an answer can never be code. */
function withBold(text: string) {
  return text
    .split(/\*\*(.+?)\*\*/)
    .map((part, index) =>
      index % 2 ? <strong key={index}>{part}</strong> : part,
    )
}

export default function Message({ message }: { message: ChatMessage }) {
  const { from, text, understoodAs, sources = [] } = message
  return (
    <li
      className={`w-fit max-w-[88%] rounded-lg px-4 py-3 sm:max-w-[80%] ${LOOKS[from]}`}
    >
      <span className="sr-only">{from === 'customer' ? 'You: ' : 'CommerceIQ: '}</span>
      {understoodAs && (
        <p className="mb-1 text-sm text-neutral-600">Understood as: {understoodAs}</p>
      )}
      <p className="wrap-anywhere whitespace-pre-wrap">
        {from === 'bot' ? withBold(text) : text}
      </p>
      {sources.length > 0 && (
        <details className="mt-2 text-sm">
          <summary className="cursor-pointer font-medium text-brand-dark">
            Sources ({sources.length})
          </summary>
          <ul className="mt-1 space-y-1 text-neutral-600">
            {sources.map((source) => (
              <li key={source.number}>
                [{source.number}] {source.title}
              </li>
            ))}
          </ul>
        </details>
      )}
    </li>
  )
}
