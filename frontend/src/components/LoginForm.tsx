import { useState } from 'react'
import { login } from '../api'
import Field from './Field'
import FormCard from './FormCard'

type Props = { onSignedIn: () => void; onSignUp: () => void }

export default function LoginForm({ onSignedIn, onSignUp }: Props) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

  async function send() {
    await login(email, password)
    onSignedIn()
  }

  return (
    <FormCard
      title="Sign in"
      intro="Get help with your ShopSphere orders, delivery and returns."
      button="Sign in"
      onSend={send}
      otherQuestion="New here?"
      otherButton="Create an account"
      onOther={onSignUp}
    >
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
        autoComplete="current-password"
        value={password}
        onText={setPassword}
      />
    </FormCard>
  )
}
