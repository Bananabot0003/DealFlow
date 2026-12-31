import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api } from './api'
import { Field, money, vehicleName } from './Fields'

const moneyFields = [
  ['sale_price', 'Unit sale price'], ['discount', 'Discount'], ['trade_allowance', 'Trade-in allowance'],
  ['trade_payoff', 'Trade-in payoff'], ['tax_amount', 'Sales tax amount'], ['title_fees', 'License/title/transfer fees'],
  ['document_fee', 'Documentary fee'], ['ad_valorem', 'Ad valorem amount'], ['warranty', 'Warranty'],
  ['cash_down', 'Cash down payment'],
]
const emptyOrder = {
  vehicle_id: '', mileage_at_sale: '', buyer_name: '', co_buyer_name: '', buyer_phone: '', buyer_email: '',
  buyer_address: '', buyer_city: '', buyer_state: '', buyer_zip: '', trade_vin: '', trade_year: '',
  trade_make: '', trade_model: '', trade_mileage: '', trade_lienholder: '',
  ...Object.fromEntries(moneyFields.map(([key]) => [key, '0.00'])),
}

function previewTotals(form) {
  const amount = key => Math.round((Number(form[key]) || 0) * 100)
  const subtotal = amount('sale_price') - amount('discount')
  const afterTrade = subtotal - amount('trade_allowance')
  const fees = ['tax_amount', 'title_fees', 'document_fee', 'ad_valorem', 'warranty'].reduce((sum, key) => sum + amount(key), 0)
  const balance = afterTrade + fees + amount('trade_payoff') - amount('cash_down')
  return { subtotal: subtotal / 100, after_trade: afterTrade / 100, tax_and_fees: fees / 100,
    balance_due: Math.max(balance, 0) / 100, credit: Math.max(-balance, 0) / 100 }
}

function Totals({ totals }) {
  return <dl className="totals">
    <div><dt>Price after discount</dt><dd>{money(totals.subtotal)}</dd></div>
    <div><dt>Price after trade</dt><dd>{money(totals.after_trade)}</dd></div>
    <div><dt>Taxes, fees and warranty</dt><dd>{money(totals.tax_and_fees)}</dd></div>
    <div className="total"><dt>Estimated balance due</dt><dd>{money(totals.balance_due)}</dd></div>
    {Number(totals.credit) > 0 && <div><dt>Estimated credit</dt><dd>{money(totals.credit)}</dd></div>}
  </dl>
}

export function OrdersPage({ user }) {
  const [orders, setOrders] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  useEffect(() => {
    api('/orders').then(setOrders).catch(err => setError(err.message)).finally(() => setLoading(false))
  }, [])
  async function remove(order) {
    if (!window.confirm(`Delete buyer’s order #${order.id}?`)) return
    try {
      await api('/orders/' + order.id, { method: 'DELETE' })
      setOrders(previous => previous.filter(item => item.id !== order.id))
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }
  const filtered = orders.filter(order => [order.buyer_name, vehicleName(order.vehicle), order.vehicle.vin, String(order.id)].join(' ').toLowerCase().includes(search.toLowerCase()))
  return <>
    <div className="page-heading"><div><h1>Buyer’s orders</h1><p className="description">{user.role === 'owner' ? 'View and manage all orders.' : 'View and manage your own orders.'}</p></div><Link className="button primary" to="/orders/new">New buyer’s order</Link></div>
    {error && <p role="alert" className="error">{error}</p>}
    {loading ? <p>Loading orders…</p> : orders.length === 0 ? <div className="panel"><p>No orders yet. Create a buyer’s order when you’re ready.</p><Link to="/orders/new">Create an order</Link></div> :
      <><label className="search">Search orders<input value={search} onChange={e => setSearch(e.target.value)} placeholder="Buyer, vehicle, VIN or order number" /></label>
        <div className="records">{filtered.length === 0 && <p>No matching orders.</p>}{filtered.map(order => <article key={order.id} className="record">
          <div><h2>{order.buyer_name}</h2><span className="small">Order #{order.id} · {order.status}{user.role === 'owner' ? ' · ' + order.created_by : ''}</span></div>
          <div><span className="small">Vehicle</span><strong>{vehicleName(order.vehicle)}</strong></div>
          <div><span className="small">Estimated balance</span><strong>{money(order.totals.balance_due)}</strong></div>
          <div className="actions"><Link className="button" to={'/orders/' + order.id}>View</Link>{order.status === 'draft' && <><Link className="button" to={'/orders/' + order.id + '/edit'}>Edit</Link><button className="danger" onClick={() => remove(order)}>Delete</button></>}</div>
        </article>)}</div></>}
  </>
}

export function OrderForm() {
  const { id } = useParams()
  const [params] = useSearchParams()
  const [vehicles, setVehicles] = useState([])
  const [form, setForm] = useState({ ...emptyOrder })
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  useEffect(() => {
    let active = true
    async function load() {
      try {
        const items = await api('/vehicles')
        const order = id ? await api('/orders/' + id) : null
        if (!active) return
        setVehicles(items)
        if (order) setForm({ ...emptyOrder, ...order })
        else {
          const selected = items.find(vehicle => String(vehicle.id) === params.get('vehicleId'))
          if (selected) setForm({ ...emptyOrder, vehicle_id: selected.id, mileage_at_sale: selected.mileage ?? '', sale_price: selected.asking_price ?? '0.00' })
        }
      } catch (err) {
        if (active) setError(err.message)
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => { active = false }
  }, [id, params])

  function change(event) {
    const { name, value } = event.target
    setForm(previous => ({ ...previous, [name]: name === 'trade_vin' ? value.toUpperCase() : value }))
  }

  function chooseVehicle(event) {
    const selected = vehicles.find(vehicle => String(vehicle.id) === event.target.value)
    setForm(previous => ({ ...previous, vehicle_id: event.target.value,
      mileage_at_sale: selected?.mileage ?? '', sale_price: selected?.asking_price ?? '0.00' }))
  }

  async function submit(event) {
    event.preventDefault()
    setSaving(true)
    setError('')
    try {
      const order = await api(id ? '/orders/' + id : '/orders', { method: id ? 'PUT' : 'POST', body: JSON.stringify(form) })
      navigate('/orders/' + order.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <p>Loading order form…</p>
  if (vehicles.length === 0) return <><Link className="back" to="/orders">← Buyer’s orders</Link><h1>New buyer’s order</h1>{error && <p role="alert" className="error">{error}</p>}<div className="panel"><p>Add a vehicle before creating a buyer’s order.</p><Link className="button primary" to="/vehicles/new">Add vehicle</Link></div></>
  return <>
    <Link className="back" to="/orders">← Buyer’s orders</Link><div className="page-heading"><div><h1>{id ? 'Edit buyer’s order' : 'New buyer’s order'}</h1><p className="description">Draft only. Verify information before saving.</p></div></div>
    <form onSubmit={submit} className="order-form">
      <section className="panel">
        <h2>Buyer information</h2>
        <p className="small">Enter fictional test information for this school MVP. ID scanning and document storage are not enabled yet.</p>
        <div className="form-grid">
          <Field label="Buyer name" name="buyer_name" form={form} change={change} required maxLength={150} />
          <Field label="Co-buyer name (optional)" name="co_buyer_name" form={form} change={change} maxLength={150} />
          <Field label="Phone" name="buyer_phone" form={form} change={change} type="tel" maxLength={30} />
          <Field label="Email" name="buyer_email" form={form} change={change} type="email" maxLength={254} />
          <Field label="Street address" name="buyer_address" form={form} change={change} maxLength={200} />
          <Field label="City" name="buyer_city" form={form} change={change} maxLength={100} />
          <Field label="State" name="buyer_state" form={form} change={change} maxLength={30} />
          <Field label="ZIP code" name="buyer_zip" form={form} change={change} maxLength={15} />
        </div>
      </section>
      <section className="panel">
        <h2>Vehicle</h2>
        <div className="form-grid">
          <label>Vehicle<select name="vehicle_id" value={form.vehicle_id ?? ''} onChange={chooseVehicle} required>
            <option value="">Select a vehicle</option>{vehicles.map(vehicle => <option key={vehicle.id} value={vehicle.id}>{vehicleName(vehicle)} — {vehicle.vin}</option>)}
          </select></label>
          <Field label="Confirm mileage at sale" name="mileage_at_sale" form={form} change={change} type="number" min={0} max={10000000} />
        </div>
      </section>
      <section className="panel">
        <h2>Trade-in (optional)</h2>
        <div className="form-grid">
          <Field label="Trade-in VIN" name="trade_vin" form={form} change={change} maxLength={17} />
          <Field label="Year" name="trade_year" form={form} change={change} type="number" min={1900} max={2100} />
          <Field label="Make" name="trade_make" form={form} change={change} maxLength={60} />
          <Field label="Model" name="trade_model" form={form} change={change} maxLength={100} />
          <Field label="Mileage" name="trade_mileage" form={form} change={change} type="number" min={0} max={10000000} />
          <Field label="Lienholder" name="trade_lienholder" form={form} change={change} maxLength={150} />
        </div>
      </section>
      <section className="panel">
        <h2>Pricing</h2><p className="small">Enter confirmed tax and fee amounts manually. The balance is an estimate, not financing approval.</p>
        <div className="form-grid">{moneyFields.map(([name, label]) => <Field key={name} label={label + ' ($)'} name={name} form={form} change={change} type="number" min={0} max="9999999999.99" step="0.01" />)}</div>
        <Totals totals={previewTotals(form)} />
      </section>
      {error && <p role="alert" className="error">{error}</p>}
      <div className="actions"><Link className="button" to="/orders">Cancel</Link><button type="submit" className="primary" disabled={saving}>{saving ? 'Saving…' : 'Save draft'}</button></div>
    </form>
  </>
}

function Detail({ label, value }) {
  return <div><dt>{label}</dt><dd>{value || '—'}</dd></div>
}

export function OrderDetail() {
  const { id } = useParams()
  const [order, setOrder] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    api('/orders/' + id).then(setOrder).catch(err => setError(err.message)).finally(() => setLoading(false))
  }, [id])
  if (loading) return <p>Loading order…</p>
  if (error || !order) return <><Link to="/orders">← Buyer’s orders</Link><p role="alert" className="error">{error || 'Order not found.'}</p></>

  return <>
    <div className="no-print"><Link className="back" to="/orders">← Buyer’s orders</Link>
      <div className="page-heading"><div><h1>Order #{order.id}</h1><p className="description">Preliminary buyer’s order</p></div><div className="actions"><Link className="button" to={'/orders/' + id + '/edit'}>Edit</Link><button className="primary" onClick={() => window.print()}>Print / Save PDF</button></div></div>
    </div>
    <article className="panel printable">
      <div className="paper-heading"><div><h2>Preliminary Buyer’s Order</h2><p>DealFlow — School project / sample document</p></div><div><strong>Order #{order.id}</strong><p>{new Date(order.created_at).toLocaleDateString()}</p></div></div>
      <p className="notice">Draft for review only. Not a binding sales contract or financing approval.</p>
      <h3>Buyer information</h3><dl className="detail-grid"><Detail label="Buyer" value={order.buyer_name}/><Detail label="Co-buyer" value={order.co_buyer_name}/><Detail label="Phone" value={order.buyer_phone}/><Detail label="Email" value={order.buyer_email}/><Detail label="Address" value={[order.buyer_address, order.buyer_city, order.buyer_state, order.buyer_zip].filter(Boolean).join(', ')}/></dl>
      <h3>Vehicle</h3><dl className="detail-grid"><Detail label="Vehicle" value={vehicleName(order.vehicle)}/><Detail label="VIN" value={order.vehicle.vin}/><Detail label="Color" value={order.vehicle.color}/><Detail label="Miles at sale" value={order.mileage_at_sale == null ? '' : String(order.mileage_at_sale)}/></dl>
      {order.trade_vin || order.trade_make || order.trade_model || order.trade_lienholder || Number(order.trade_allowance) > 0 || Number(order.trade_payoff) > 0 ? <><h3>Trade-in</h3><dl className="detail-grid"><Detail label="Vehicle" value={[order.trade_year, order.trade_make, order.trade_model].filter(Boolean).join(' ')}/><Detail label="VIN" value={order.trade_vin}/><Detail label="Mileage" value={order.trade_mileage == null ? '' : String(order.trade_mileage)}/><Detail label="Lienholder" value={order.trade_lienholder}/></dl></> : null}
      <h3>Pricing</h3><dl className="totals">{moneyFields.map(([key, label]) => <div key={key}><dt>{label}</dt><dd>{money(order[key])}</dd></div>)}</dl><Totals totals={order.totals}/>
      <p className="small">Prepared by {order.created_by}. Tax and fees entered manually; confirm amounts before using outside the demo.</p>
    </article>
  </>
}
