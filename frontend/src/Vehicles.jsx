import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from './api'
import { Field, money, vehicleName } from './Fields'

const emptyVehicle = { vin: '', year: '', make: '', model: '', trim: '', color: '', mileage: '', stock_number: '', engine: '', asking_price: '' }

export function VehiclesPage({ user }) {
  const [vehicles, setVehicles] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    api('/vehicles').then(setVehicles).catch(err => setError(err.message)).finally(() => setLoading(false))
  }, [])

  async function remove(vehicle) {
    if (!window.confirm(`Delete ${vehicleName(vehicle)}?`)) return
    try {
      await api('/vehicles/' + vehicle.id, { method: 'DELETE' })
      setVehicles(previous => previous.filter(item => item.id !== vehicle.id))
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }

  return <>
    <div className="page-heading"><div><h1>Vehicles</h1><p className="description">Shared vehicle records for buyer’s orders.</p></div><Link className="button primary" to="/vehicles/new">Add vehicle</Link></div>
    {error && <p className="error" role="alert">{error}</p>}
    {loading ? <p>Loading vehicles…</p> : vehicles.length === 0 ? <div className="panel"><p>No vehicles yet. Add one to start a buyer’s order.</p><Link to="/vehicles/new">Add a vehicle</Link></div> :
      <div className="records">{vehicles.map(vehicle => <article className="record" key={vehicle.id}>
        <div><h2>{vehicleName(vehicle)}</h2><span className="small">{vehicle.vin}</span></div>
        <div><span className="small">Mileage</span><strong>{vehicle.mileage == null ? 'Not entered' : vehicle.mileage.toLocaleString()}</strong></div>
        <div><span className="small">Asking price</span><strong>{vehicle.asking_price == null ? 'Not entered' : money(vehicle.asking_price)}</strong></div>
        <div className="actions"><Link className="button" to={'/orders/new?vehicleId=' + vehicle.id}>New order</Link>{user.role === 'owner' && <><Link className="button" to={'/vehicles/' + vehicle.id + '/edit'}>Edit</Link><button className="danger" onClick={() => remove(vehicle)}>Delete</button></>}</div>
      </article>)}</div>}
  </>
}

export function VehicleForm({ user }) {
  const { id } = useParams()
  const navigate = useNavigate()
  const [form, setForm] = useState({ ...emptyVehicle })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(!!id)
  const [saving, setSaving] = useState(false)
  const [lookingUp, setLookingUp] = useState(false)
  const [lookupNote, setLookupNote] = useState('')
  const [existing, setExisting] = useState(null)

  useEffect(() => {
    if (id) api('/vehicles/' + id).then(setForm).catch(err => setError(err.message)).finally(() => setLoading(false))
  }, [id])

  function change(event) {
    const { name, value } = event.target
    if (name === 'vin') {
      setExisting(null)
      setLookupNote('')
    }
    setForm(previous => ({ ...previous, [name]: name === 'vin' ? value.toUpperCase() : value }))
  }

  async function lookup() {
    const vin = form.vin.trim().toUpperCase()
    setLookingUp(true)
    setError('')
    setLookupNote('')
    setExisting(null)
    try {
      const result = await api('/vehicles/lookup/' + encodeURIComponent(vin))
      if (result.source === 'inventory') {
        setExisting(result.vehicle)
        setLookupNote('This VIN is already in the vehicle list.')
      } else {
        setForm(previous => ({ ...previous, ...result.vehicle }))
        setLookupNote((result.warning ? 'NHTSA returned a VIN warning. ' : 'VIN decoded. ') + 'Confirm the year, make, model, trim, color and mileage before saving.')
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLookingUp(false)
    }
  }

  async function submit(event) {
    event.preventDefault()
    setSaving(true)
    setError('')
    try {
      await api(id ? '/vehicles/' + id : '/vehicles', {
        method: id ? 'PUT' : 'POST', body: JSON.stringify(form),
      })
      navigate('/vehicles')
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  if (id && user.role !== 'owner') return <p role="alert">Only the owner can edit vehicle records.</p>
  if (loading) return <p>Loading vehicle…</p>
  return <><Link className="back" to="/vehicles">← Vehicles</Link><h1>{id ? 'Edit vehicle' : 'Add vehicle'}</h1>
    <form className="panel" onSubmit={submit}>
      <div className="vin-row">
        <Field label="VIN" name="vin" form={form} change={change} required minLength={17} maxLength={17} autoCapitalize="characters" disabled={lookingUp} />
        {!id && <button type="button" onClick={lookup} disabled={lookingUp || form.vin.trim().length !== 17}>{lookingUp ? 'Looking up…' : 'Look up VIN'}</button>}
      </div>
      {lookupNote && <p className="small" role="status">{lookupNote} {existing && <Link to={'/orders/new?vehicleId=' + existing.id}>Create an order for it</Link>}</p>}
      <div className="form-grid">
        <Field label="Year" name="year" form={form} change={change} type="number" min={1900} max={2100} required />
        <Field label="Make" name="make" form={form} change={change} required maxLength={60} />
        <Field label="Model" name="model" form={form} change={change} required maxLength={100} />
        <Field label="Trim" name="trim" form={form} change={change} maxLength={100} />
        <Field label="Color" name="color" form={form} change={change} maxLength={60} />
        <Field label="Mileage" name="mileage" form={form} change={change} type="number" min={0} max={10000000} />
        <Field label="Stock number" name="stock_number" form={form} change={change} maxLength={40} />
        <Field label="Engine" name="engine" form={form} change={change} maxLength={100} />
        <Field label="Asking price ($)" name="asking_price" form={form} change={change} type="number" min={0} step="0.01" />
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="actions"><Link to="/vehicles" className="button">Cancel</Link><button className="primary" disabled={saving || lookingUp || !!existing}>{saving ? 'Saving…' : 'Save vehicle'}</button></div>
    </form></>
}
