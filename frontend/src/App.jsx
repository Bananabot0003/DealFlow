import { useEffect, useState } from 'react'

export default function App() {
  const [status, setStatus] = useState('checking')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/health', {
      signal: controller.signal,
      headers: { Accept: 'application/json' },
    })
      .then(async (response) => {
        if (!response.ok) throw new Error('Backend unavailable')
        const result = await response.json()
        if (result.status !== 'ok' || result.app !== 'DealFlow') {
          throw new Error('Unexpected response')
        }
        setStatus('connected')
      })
      .catch((error) => {
        if (error.name !== 'AbortError') setStatus('unavailable')
      })
    return () => controller.abort()
  }, [attempt])

  function retry() {
    setStatus('checking')
    setAttempt((value) => value + 1)
  }

  const labels = {
    checking: 'Checking connection…',
    connected: 'Backend connected',
    unavailable: 'Backend unavailable',
  }

  return (
    <div className="app">
      <header className="header">
        <div className="brand"><span className="brand-mark" aria-hidden="true">D</span>DealFlow</div>
        <span className="header-label">Buyer’s order manager</span>
      </header>
      <main className="main">
        <h1>Welcome to DealFlow</h1>
        <p className="description">A simpler way to prepare and manage buyer’s orders.</p>
        <section className="connection" aria-labelledby="connection-heading">
          <h2 id="connection-heading">Connection status</h2>
          <div className="connection-row">
            <span className={`status-dot ${status}`} aria-hidden="true" />
            <span role="status">{labels[status]}</span>
            <button onClick={retry} disabled={status === 'checking'}>Check again</button>
          </div>
          {status === 'unavailable' && <p className="error">Make sure the Flask server is running on port 5555.</p>}
        </section>
      </main>
    </div>
  )
}
