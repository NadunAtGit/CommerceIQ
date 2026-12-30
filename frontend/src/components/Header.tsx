import Logo from './Logo'

type Props = { onSignOut?: () => void }

export default function Header({ onSignOut }: Props) {
  return (
    <header className="bg-brand text-white shadow">
      <div className="mx-auto flex max-w-3xl items-center gap-3 px-4 py-3">
        <Logo className="size-10 shrink-0" />
        <h1 className="text-2xl font-bold">CommerceIQ</h1>
        {onSignOut && (
          <button
            type="button"
            onClick={onSignOut}
            className="ml-auto rounded-md bg-white px-3 py-2 text-sm font-semibold text-brand-dark hover:bg-brand-light"
          >
            Sign out
          </button>
        )}
      </div>
    </header>
  )
}
