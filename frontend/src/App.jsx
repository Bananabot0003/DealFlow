import { useEffect, useState } from 'react'
import AuthForm from './AuthForm'
import { api } from './api'

export default function App() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function loadSession() {
    setLoading(true)
    setError('')
    try {
      const data = await api('/auth/session')
      setUser(data.user)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadSession() }, [])

  async function logout() {
    try {
      await api('/auth/logout', { method: 'POST' })
      setUser(null)
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="app">
      <header className="header">
        <div className="brand"><span className="brand-mark" aria-hidden="true">D</span>DealFlow</div>
        {user ? <div className="account"><span>{user.name} · {user.role}</span><button onClick={logout}>Log out</button></div> : <span className="header-label">Buyer’s order manager</span>}
      </header>
      <main className="main">
        {error && <p role="alert" className="error">{error} <button onClick={loadSession}>Try again</button></p>}
        {loading ? <p>Loading…</p> : user ? <section className="connection"><h1>Welcome, {user.name}</h1><p className="description">You are logged in as {user.role}.</p></section> : !error && <AuthForm onLogin={setUser} />}
      </main>
    </div>
  )
}
