export function Field({ label, name, form, change, ...props }) {
  return <label>{label}<input name={name} value={form[name] ?? ''} onChange={change} {...props} /></label>
}

export function money(value) {
  return Number(value || 0).toLocaleString('en-US', { style: 'currency', currency: 'USD' })
}

export const vehicleName = vehicle => vehicle ? [vehicle.year, vehicle.make, vehicle.model, vehicle.trim].filter(Boolean).join(' ') : ''
