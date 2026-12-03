import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { StatusBadge, timeAgo, usePolling } from '../components'

export default function CustomerTickets() {
  const [tickets, setTickets] = useState(null)
  const [error, setError] = useState('')

  usePolling(() => {
    api('/tickets/?ordering=-created_at')
      .then(setTickets)
      .catch((e) => setError(e.message))
  }, [])

  return (
    <div className="card">
      <div className="toolbar">
        <h2>Your company's support requests</h2>
        <Link className="button primary" to="/new">
          + New request
        </Link>
      </div>
      {error && <div className="error">{error}</div>}
      {tickets === null ? (
        <p className="muted">Loading…</p>
      ) : tickets.length === 0 ? (
        <p className="muted">No requests yet.</p>
      ) : (
        <table className="tickets">
          <thead>
            <tr>
              <th>#</th>
              <th>Title</th>
              <th>Status</th>
              <th>Created</th>
              <th>Last update</th>
            </tr>
          </thead>
          <tbody>
            {tickets.map((t) => (
              <tr key={t.id}>
                <td>{t.id}</td>
                <td>
                  <Link to={`/tickets/${t.id}`}>{t.title}</Link>
                </td>
                <td>
                  <StatusBadge status={t.status} />
                </td>
                <td className="muted">{timeAgo(t.created_at)}</td>
                <td className="muted">{timeAgo(t.updated_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
