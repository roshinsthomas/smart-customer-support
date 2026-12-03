import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'

export default function NewTicket() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const isAdmin = user.role === 'admin'
  const [form, setForm] = useState({
    title: '',
    description: '',
    category: 'question',
    severity: 'medium',
    company_id: '',
  })
  const [companies, setCompanies] = useState([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (isAdmin) api('/companies/').then(setCompanies)
  }, [isAdmin])

  if (user.role === 'employee') {
    return <div className="card">Employees work on requests; customers and admins create them.</div>
  }

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      const body = { ...form }
      if (!isAdmin) delete body.company_id
      const t = await api('/tickets/', { method: 'POST', body })
      navigate(`/tickets/${t.id}`)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="card form" onSubmit={submit}>
      <h2>New support request</h2>
      {isAdmin && (
        <label>
          Company
          <select value={form.company_id} onChange={set('company_id')} required>
            <option value="">Select…</option>
            {companies.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.tier})
              </option>
            ))}
          </select>
        </label>
      )}
      <label>
        Title
        <input value={form.title} onChange={set('title')} required maxLength={200} />
      </label>
      <label>
        Describe the problem
        <textarea value={form.description} onChange={set('description')} rows={6} required />
      </label>
      <div className="row">
        <label>
          Category
          <select value={form.category} onChange={set('category')}>
            <option value="outage">Outage / service down</option>
            <option value="bug">Bug / error</option>
            <option value="billing">Billing / payment</option>
            <option value="account">Account / login</option>
            <option value="question">Question</option>
          </select>
        </label>
        <label>
          How severe is it?
          <select value={form.severity} onChange={set('severity')}>
            <option value="critical">Critical – we cannot work</option>
            <option value="high">High – major problem, no workaround</option>
            <option value="medium">Medium – problem with a workaround</option>
            <option value="low">Low – question / minor</option>
          </select>
        </label>
      </div>
      {error && <div className="error">{error}</div>}
      <button className="primary" disabled={busy}>
        {busy ? 'Submitting…' : 'Submit request'}
      </button>
    </form>
  )
}
