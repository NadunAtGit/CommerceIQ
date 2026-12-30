import { useState } from 'react'
import { logout } from './api'
import Chat from './components/Chat'
import Header from './components/Header'
import LoginForm from './components/LoginForm'

// JavaScript cannot read the login cookie, and that is good. So we only note that
// somebody signed in. This note opens nothing: the web service checks the cookie.
const NOTE = 'signed-in'

export default function App() {
  const [signedIn, setSignedIn] = useState(
    () => sessionStorage.getItem(NOTE) === 'yes',
  )
  const [notice, setNotice] = useState('')

  function enter() {
    sessionStorage.setItem(NOTE, 'yes')
    setNotice('')
    setSignedIn(true)
  }

  function leave(reason: string) {
    sessionStorage.removeItem(NOTE)
    setNotice(reason)
    setSignedIn(false)
  }

  async function signOut() {
    try {
      await logout()
      leave('You are signed out.')
    } catch {
      setNotice('Signing out did not work. Please try again.')
    }
  }

  return (
    <div className="flex h-dvh flex-col bg-neutral-100 text-neutral-900">
      <Header onSignOut={signedIn ? signOut : undefined} />
      {notice && (
        <p role="status" className="bg-brand-light px-4 py-2 text-center text-sm">
          {notice}
        </p>
      )}
      {signedIn ? (
        <Chat onExpired={() => leave('Please sign in again.')} />
      ) : (
        <LoginForm onSignedIn={enter} />
      )}
    </div>
  )
}
