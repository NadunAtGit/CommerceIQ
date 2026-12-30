/** A shopping bag that is also a speech bubble. Its handle is a smile. */
export default function Logo({ className }: { className: string }) {
  return (
    <svg viewBox="5 5 22 24" fill="none" aria-hidden="true" className={className}>
      <path
        d="M8.5 6h15l2.5 16a2 2 0 0 1-2 2h-7l-4 4v-4H8a2 2 0 0 1-2-2z"
        className="fill-white"
      />
      <path
        d="M11.5 11v1a4.5 4.5 0 0 0 9 0v-1"
        strokeWidth="2"
        strokeLinecap="round"
        className="stroke-brand"
      />
    </svg>
  )
}
