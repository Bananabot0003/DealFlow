import { useState } from 'react'
import { api } from './api'

export default function AuthForm({ onLogin }) {
  const [register, setRegister] = useState(false)
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      const data = await api(register ? '/auth/register' : '/auth/login', {
        method: 'POST', body: JSON.stringify({ name, email, password }),
      })
      onLogin(data.user)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  function switchMode() {
    setRegister(!register)
    setError('')
    setPassword('')
  }

  return (
    <section className="auth-card">
      <h1>{register ? 'Create an employee account' : 'Log in to DealFlow'}</h1>
      <p className="description">Manage buyer’s orders from your phone or computer.</p>
      <form onSubmit={submit}>
        {register && <label>Name<input value={name} onChange={e => setName(e.target.value)} autoComplete="name" maxLength={100} required /></label>}
        <label>Email<input type="email" value={email} onChange={e => setEmail(e.target.value)} autoComplete="email" maxLength={254} required /></label>
        <label>Password<input type="password" value={password} onChange={e => setPassword(e.target.value)} autoComplete={register ? 'new-password' : 'current-password'} minLength={register ? 8 : undefined} maxLength={128} required /></label>
        {error && <p role="alert" className="error">{error}</p>}
        <button type="submit" className="primary" disabled={busy}>{busy ? 'Please wait…' : register ? 'Create account' : 'Log in'}</button>
      </form>
      <button type="button" className="text-button" onClick={switchMode}>{register ? 'Already have an account? Log in' : 'Create an employee account'}</button>
    </section>
  )
}
