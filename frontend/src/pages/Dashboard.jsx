import { useState } from 'react'
import { api } from '../api'
import { TicketTable, usePolling } from '../components'

function Stat({ label, value, tone }) {
  return (
    <div className={`stat ${tone || ''}`}>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  )
}

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  usePolling(() => {
    api('/dashboard/').then(setData).catch((e) => setError(e.message))
  }, [])

  if (error) return <div className="error">{error}</div>
  if (!data) return <p className="muted">Loading…</p>
  const c = data.counts

  return (
    <div>
      <section className="card urgent-panel">
        <h2>🔥 Top 10 most urgent requests</h2>
        <p className="muted">Unresolved requests ranked by priority score. Handle these first.</p>
        <TicketTable tickets={data.top_urgent} empty="Nothing unresolved. 🎉" />
      </section>

      <section className="stats">
        <Stat label="Unresolved" value={c.unresolved} />
        <Stat label="Urgent" value={c.urgent} tone="danger" />
        <Stat label="SLA breached" value={c.sla_breached} tone="danger" />
        <Stat label="High" value={c.high} tone="warn" />
        <Stat label="Stale (24h no update)" value={c.stale} tone="warn" />
        <Stat label="Unassigned" value={c.unassigned} />
        <Stat label="Oldest unresolved" value={`${c.oldest_unresolved_hours}h`} />
        <Stat label="Assigned to me" value={c.my_open} />
      </section>

      <section className="grid-2">
        <div className="card">
          <h3>Employee workload (open tickets)</h3>
          <table className="simple">
            <tbody>
              {data.employee_load.map((e) => (
                <tr key={e.id}>
                  <td>{e.username}</td>
                  <td>
                    <div className="bar" style={{ width: `${Math.max(e.open_count * 24, 4)}px` }} />
                  </td>
                  <td>{e.open_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="card">
          <h3>Tickets by status</h3>
          <table className="simple">
            <tbody>
              {Object.entries(data.by_status).map(([s, n]) => (
                <tr key={s}>
                  <td>{s.replace('_', ' ')}</td>
                  <td>{n}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
