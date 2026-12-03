import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'

const DEMO = [
  ['admin', 'admin123', 'Admin'],
  ['priya', 'agent123', 'Employee'],
  ['acme_user', 'cust123', 'Customer (Acme, enterprise)'],
  ['hooli_user', 'cust123', 'Customer (Hooli, free)'],
]

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const user = await login(username, password)
      navigate(user.role === 'customer' ? '/requests' : '/dashboard')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login-page">
      <form className="card login" onSubmit={submit}>
        <h1>Smart Support</h1>
        <p className="muted">Sign in to continue</p>
        <label>
          Username
          <input value={username} onChange={(e) => setUsername(e.target.value)} autoFocus />
        </label>
        <label>
          Password
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        {error && <div className="error">{error}</div>}
        <button className="primary" disabled={busy}>
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
        {import.meta.env.DEV && <div className="demo">
          <div className="muted">Demo accounts:</div>
          {DEMO.map(([u, p, label]) => (
            <button
              type="button"
              key={u}
              className="link"
              onClick={() => {
                setUsername(u)
                setPassword(p)
              }}
            >
              {u} — {label}
            </button>
          ))}
        </div>}
      </form>
    </div>
  )
}
