import { useState } from 'react'
import { ApiError, signUp } from '../api'
import Field from './Field'
import FormCard from './FormCard'

const MIN_PASSWORD = 12 // the same limit as in api/app.py

type Props = { onSignedIn: () => void; onLogin: () => void }

export default function SignUpForm({ onSignedIn, onLogin }: Props) {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [repeated, setRepeated] = useState('')

  async function send() {
    if (password !== repeated) {
      throw new ApiError(0, 'The two passwords are different.')
    }
    await signUp(name, email, password)
    onSignedIn()
  }

  return (
    <FormCard
      title="Create an account"
      intro={`Choose a password with at least ${MIN_PASSWORD} characters.`}
      button="Create account"
      onSend={send}
      otherQuestion="Already have an account?"
      otherButton="Sign in"
      onOther={onLogin}
    >
      <Field
        label="Name"
        autoComplete="name"
        maxLength={100}
        value={name}
        onText={setName}
      />
      <Field
        label="Email"
        type="email"
        autoComplete="username"
        value={email}
        onText={setEmail}
      />
      <Field
        label="Password"
        type="password"
        autoComplete="new-password"
        minLength={MIN_PASSWORD}
        value={password}
        onText={setPassword}
      />
      <Field
        label="Repeat password"
        type="password"
        autoComplete="new-password"
        value={repeated}
        onText={setRepeated}
      />
    </FormCard>
  )
}
