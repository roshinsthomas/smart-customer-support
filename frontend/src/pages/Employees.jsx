import { useEffect, useState } from 'react'
import { api } from '../api'
import { useAuth } from '../auth'

const EMPTY = { username: '', first_name: '', last_name: '', email: '', role: 'employee', password: '' }

function StaffForm({ initial, isNew, isSelf, onSave, onCancel }) {
  const [form, setForm] = useState({ ...EMPTY, ...initial, password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    const body = { ...form }
    if (!isNew) delete body.username
    if (!body.password) delete body.password
    try {
      await onSave(body)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="staff-form" onSubmit={submit}>
      <div className="row">
        <label>
          Username
          <input value={form.username} onChange={set('username')} required disabled={!isNew} />
        </label>
        <label>
          Role
          <select value={form.role} onChange={set('role')} disabled={isSelf}>
            <option value="employee">Employee</option>
            <option value="admin">Admin</option>
          </select>
        </label>
      </div>
      <div className="row">
        <label>
          First name
          <input value={form.first_name} onChange={set('first_name')} />
        </label>
        <label>
          Last name
          <input value={form.last_name} onChange={set('last_name')} />
        </label>
      </div>
      <div className="row">
        <label>
          Email
          <input type="email" value={form.email} onChange={set('email')} />
        </label>
        <label>
          {isNew ? 'Password' : 'New password (leave blank to keep)'}
          <input
            type="password"
            value={form.password}
            onChange={set('password')}
            minLength={8}
            required={isNew}
            autoComplete="new-password"
          />
        </label>
      </div>
      {error && <div className="error">{error}</div>}
      <div className="form-actions">
        <button className="primary" disabled={busy}>
          {busy ? 'Saving…' : isNew ? 'Add employee' : 'Save changes'}
        </button>
        <button type="button" className="secondary" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  )
}

export default function Employees() {
  const { user } = useAuth()
  const [staff, setStaff] = useState(null)
  const [editing, setEditing] = useState(null) // null | 'new' | id
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  function load() {
    api('/staff/').then(setStaff).catch((e) => setError(e.message))
  }
  useEffect(load, [])

  async function create(body) {
    const u = await api('/staff/', { method: 'POST', body })
    setEditing(null)
    setNotice(`Added ${u.username}. They can sign in now.`)
    load()
  }

  async function save(id, body) {
    const u = await api(`/staff/${id}/`, { method: 'PATCH', body })
    setEditing(null)
    setNotice(`Saved changes to ${u.username}.`)
    load()
  }

  async function toggleActive(s) {
    setError('')
    try {
      const u = await api(`/staff/${s.id}/`, { method: 'PATCH', body: { is_active: !s.is_active } })
      setNotice(u.is_active ? `Reactivated ${u.username}.` : `Deactivated ${u.username}. They are signed out.`)
      load()
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <div className="card">
      <div className="toolbar">
        <h2>Employees</h2>
        {editing !== 'new' && (
          <button
            className="primary"
            onClick={() => {
              setEditing('new')
              setNotice('')
            }}
          >
            + Add employee
          </button>
        )}
      </div>
      <p className="muted">
        Support staff who can sign in and work on tickets. Deactivated staff can't sign in, but
        their ticket history is kept.
      </p>

      {notice && <div className="notice">{notice}</div>}
      {error && <div className="error">{error}</div>}

      {editing === 'new' && (
        <div className="edit-panel">
          <h3>New employee</h3>
          <StaffForm isNew onSave={create} onCancel={() => setEditing(null)} />
        </div>
      )}

      {staff === null ? (
        <p className="muted">Loading…</p>
      ) : (
        <table className="tickets staff">
          <thead>
            <tr>
              <th>Username</th>
              <th>Name</th>
              <th>Email</th>
              <th>Role</th>
              <th>Open tickets</th>
              <th>Status</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {staff.map((s) =>
              editing === s.id ? (
                <tr key={s.id} className="editing-row">
                  <td colSpan={7}>
                    <StaffForm
                      initial={s}
                      isSelf={s.id === user.id}
                      onSave={(body) => save(s.id, body)}
                      onCancel={() => setEditing(null)}
                    />
                  </td>
                </tr>
              ) : (
                <tr key={s.id} className={s.is_active ? '' : 'inactive'}>
                  <td>
                    <b>{s.username}</b>
                    {s.id === user.id && <span className="tag">You</span>}
                  </td>
                  <td>{[s.first_name, s.last_name].filter(Boolean).join(' ') || <span className="muted">Not set</span>}</td>
                  <td>{s.email || <span className="muted">Not set</span>}</td>
                  <td>
                    <span className={`tier ${s.role === 'admin' ? 'tier-enterprise' : ''}`}>{s.role}</span>
                  </td>
                  <td>{s.open_tickets}</td>
                  <td>{s.is_active ? 'Active' : <span className="muted">Deactivated</span>}</td>
                  <td className="row-actions">
                    <button
                      className="secondary small"
                      onClick={() => {
                        setEditing(s.id)
                        setNotice('')
                      }}
                    >
                      Edit
                    </button>
                    {s.id !== user.id && (
                      <button className="secondary small" onClick={() => toggleActive(s)}>
                        {s.is_active ? 'Deactivate' : 'Reactivate'}
                      </button>
                    )}
                  </td>
                </tr>
              ),
            )}
          </tbody>
        </table>
      )}
    </div>
  )
}
