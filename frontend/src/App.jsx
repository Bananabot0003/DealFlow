import { useEffect, useState } from 'react'
import { BrowserRouter, Routes, Route, Navigate, NavLink } from 'react-router-dom'
import AuthForm from './AuthForm'
import { api } from './api'
import { VehiclesPage, VehicleForm } from './Vehicles'
import { OrdersPage, OrderForm, OrderDetail } from './Orders'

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

  return <BrowserRouter>
    <div className="app">
      <header className="header no-print">
        <div className="brand"><span className="brand-mark" aria-hidden="true">D</span>DealFlow</div>
        {user ? <><nav aria-label="Main navigation"><NavLink to="/orders">Buyer’s orders</NavLink><NavLink to="/vehicles">Vehicles</NavLink></nav><div className="account"><span>{user.name} · {user.role}</span><button onClick={logout}>Log out</button></div></> : <span className="header-label">Buyer’s order manager</span>}
      </header>
      <main className="main">
        {error && <p role="alert" className="error">{error} <button onClick={loadSession}>Try again</button></p>}
        {loading ? <p>Loading…</p> : user ?
          <Routes>
            <Route path="/orders" element={<OrdersPage user={user} />} />
            <Route path="/orders/new" element={<OrderForm />} />
            <Route path="/orders/:id" element={<OrderDetail />} />
            <Route path="/orders/:id/edit" element={<OrderForm />} />
            <Route path="/vehicles" element={<VehiclesPage user={user} />} />
            <Route path="/vehicles/new" element={<VehicleForm user={user} />} />
            <Route path="/vehicles/:id/edit" element={<VehicleForm user={user} />} />
            <Route path="*" element={<Navigate to="/orders" replace />} />
          </Routes> : !error && <Routes><Route path="/login" element={<AuthForm onLogin={setUser} />} /><Route path="*" element={<Navigate to="/login" replace />} /></Routes>}
      </main>
    </div>
  </BrowserRouter>
}
