import type { ComponentProps } from 'react'

type Props = ComponentProps<'input'> & {
  label: string
  onText: (text: string) => void
}

/** A text box with its label. All other settings go to the text box itself. */
export default function Field({ label, onText, ...settings }: Props) {
  return (
    <label className="block text-sm font-medium">
      {label}
      <input
        required
        maxLength={200}
        onChange={(event) => onText(event.target.value)}
        className="mt-1 w-full rounded-md border border-neutral-400 px-3 py-2 text-base focus:border-brand-dark focus:outline-2 focus:outline-brand-dark"
        {...settings}
      />
    </label>
  )
}
