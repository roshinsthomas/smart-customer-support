import { useState } from 'react'
import { api } from '../api'
import { STATUS_LABELS, TicketTable, usePolling } from '../components'

const TABS = [
  ['mine', 'Assigned to me'],
  ['unresolved', 'All unresolved'],
  ['all', 'All tickets'],
]

const SORTS = [
  ['priority', 'Priority'],
  ['created_at', 'Time created'],
  ['tier', 'Customer tier'],
]

export default function MyTickets() {
  const [tab, setTab] = useState('mine')
  const [sort, setSort] = useState('priority')
  const [desc, setDesc] = useState(true)
  const [status, setStatus] = useState('')
  const [tickets, setTickets] = useState(null)
  const [error, setError] = useState('')

  usePolling(() => {
    const params = new URLSearchParams({ ordering: `${desc ? '-' : ''}${sort}` })
    if (tab === 'mine') params.set('assignee', 'me')
    if (tab === 'unresolved') params.set('unresolved', 'true')
    if (status) params.set('status', status)
    api(`/tickets/?${params}`)
      .then(setTickets)
      .catch((e) => setError(e.message))
  }, [tab, sort, desc, status])

  return (
    <div className="card">
      <div className="toolbar">
        <div className="tabs">
          {TABS.map(([k, label]) => (
            <button key={k} className={tab === k ? 'tab active' : 'tab'} onClick={() => setTab(k)}>
              {label}
            </button>
          ))}
        </div>
        <div className="controls">
          <label>
            Sort by{' '}
            <select value={sort} onChange={(e) => setSort(e.target.value)}>
              {SORTS.map(([k, label]) => (
                <option key={k} value={k}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <button className="secondary" onClick={() => setDesc(!desc)} title="Toggle direction">
            {desc ? '↓ Desc' : '↑ Asc'}
          </button>
          <label>
            Status{' '}
            <select value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="">Any</option>
              {Object.entries(STATUS_LABELS).map(([k, label]) => (
                <option key={k} value={k}>
                  {label}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>
      {error && <div className="error">{error}</div>}
      {tickets === null ? <p className="muted">Loading…</p> : <TicketTable tickets={tickets} />}
    </div>
  )
}
