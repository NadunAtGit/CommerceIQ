import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from './App'

const service = vi.fn<typeof fetch>()

function answer(status: number, body?: object) {
  service.mockResolvedValueOnce(
    new Response(body ? JSON.stringify(body) : null, { status }),
  )
}

function type(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
}

function askQuestion(text: string) {
  type('Your question', text)
  fireEvent.click(screen.getByText('Send'))
}

beforeEach(() => {
  Element.prototype.scrollIntoView = vi.fn() // jsdom does not have it
  vi.stubGlobal('fetch', service)
})

afterEach(() => {
  cleanup()
  sessionStorage.clear()
  service.mockReset()
})

test('a customer signs in and sees the chat', async () => {
  answer(204)
  render(<App />)
  type('Email', 'a@b.lk')
  type('Password', 'secret')
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))

  await screen.findByText('How can we help you?')
  expect(service.mock.calls[0][0]).toBe('/api/login')
  expect(JSON.stringify({ ...sessionStorage })).not.toContain('secret')
})

test('a wrong password shows the reason', async () => {
  answer(401, { detail: 'The email or the password is wrong.' })
  render(<App />)
  fireEvent.submit(screen.getByRole('button', { name: 'Sign in' }))

  await screen.findByText('The email or the password is wrong.')
  expect(screen.queryByLabelText('Your question')).toBeNull()
})

test('a new customer creates an account and sees the chat', async () => {
  answer(204)
  render(<App />)
  fireEvent.click(screen.getByText('Create an account'))
  type('Name', 'Nila')
  type('Email', 'nila@b.lk')
  type('Password', 'a long password')
  type('Repeat password', 'another password')
  fireEvent.click(screen.getByText('Create account'))
  await screen.findByText('The two passwords are different.')
  expect(service).not.toHaveBeenCalled()

  type('Repeat password', 'a long password')
  fireEvent.click(screen.getByText('Create account'))
  await screen.findByText('How can we help you?')
  expect(service.mock.calls[0][0]).toBe('/api/sign-up')
})

test('an answer shows its sources and how the question was understood', async () => {
  sessionStorage.setItem('signed-in', 'yes')
  answer(200, {
    text: 'You have **14 days** [1].',
    understood_as: 'How long can I return a phone?',
    sources: [{ number: 1, title: 'Return Policy' }],
  })
  render(<App />)
  askQuestion('And a phone?')

  expect((await screen.findByText('14 days')).tagName).toBe('STRONG')
  screen.getByText('[1] Return Policy')
  screen.getByText('Understood as: How long can I return a phone?')
})

test('an answer can never become code', async () => {
  sessionStorage.setItem('signed-in', 'yes')
  const attack = '<img src=x onerror="alert(1)">'
  answer(200, { text: attack, understood_as: 'Hi', sources: [] })
  render(<App />)
  askQuestion('Hi')

  await screen.findByText(attack)
  expect(document.querySelector('img')).toBeNull()
})

test('after a problem, the question is still there', async () => {
  sessionStorage.setItem('signed-in', 'yes')
  service.mockRejectedValueOnce(new TypeError('no network'))
  render(<App />)
  askQuestion('Where is my order?')

  await screen.findByText(/The service does not respond/)
  expect(screen.getByLabelText<HTMLTextAreaElement>('Your question').value).toBe(
    'Where is my order?',
  )
})

test('when the login is over, the customer signs in again', async () => {
  sessionStorage.setItem('signed-in', 'yes')
  answer(401, { detail: 'Please sign in.' })
  render(<App />)
  askQuestion('Where is my order?')

  await screen.findByText('Please sign in again.')
  screen.getByLabelText('Password')
})

test('signing out closes the chat, but only if it worked', async () => {
  sessionStorage.setItem('signed-in', 'yes')
  answer(502)
  answer(204)
  render(<App />)

  fireEvent.click(screen.getByText('Sign out'))
  await screen.findByText(/Signing out did not work/)
  screen.getByLabelText('Your question')

  fireEvent.click(screen.getByText('Sign out'))
  await screen.findByText('You are signed out.')
  expect(screen.queryByLabelText('Your question')).toBeNull()
})
