import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

export const STATUS_LABELS = {
  open: 'Open',
  in_progress: 'In progress',
  waiting_customer: 'Waiting on customer',
  resolved: 'Resolved',
  closed: 'Closed',
}

export function LevelBadge({ level, score }) {
  return (
    <span className={`badge level-${level?.toLowerCase()}`}>
      {level ? level.charAt(0) + level.slice(1).toLowerCase() : ''}
      {score !== undefined && <span className="score">{score}</span>}
    </span>
  )
}

export function StatusBadge({ status }) {
  return <span className={`status status-${status}`}>{STATUS_LABELS[status] || status}</span>
}

export function TierBadge({ tier }) {
  return <span className={`tier tier-${tier}`}>{tier}</span>
}

function formatDuration(seconds) {
  const s = Math.abs(seconds)
  const d = Math.floor(s / 86400)
  const h = Math.floor((s % 86400) / 3600)
  const m = Math.floor((s % 3600) / 60)
  if (d) return `${d}d ${h}h`
  if (h) return `${h}h ${m}m`
  return `${m}m`
}

export function SlaTag({ sla, status }) {
  if (status === 'resolved' || status === 'closed') return <span className="muted">—</span>
  const remaining = sla.seconds_remaining
  if (remaining < 0) return <span className="sla sla-breached">Breached by {formatDuration(remaining)}</span>
  if (remaining < 3600) return <span className="sla sla-near">{formatDuration(remaining)} left</span>
  return <span className="sla">{formatDuration(remaining)} left</span>
}

export function timeAgo(iso) {
  const secs = (Date.now() - new Date(iso).getTime()) / 1000
  return `${formatDuration(secs)} ago`
}

export function TicketTable({ tickets, showAssignee = true, empty = 'No tickets.' }) {
  if (!tickets.length) return <p className="muted">{empty}</p>
  return (
    <table className="tickets">
      <thead>
        <tr>
          <th>Priority</th>
          <th>#</th>
          <th>Title</th>
          <th>Company</th>
          <th>Status</th>
          <th>SLA</th>
          <th>Created</th>
          {showAssignee && <th>Assignee</th>}
        </tr>
      </thead>
      <tbody>
        {tickets.map((t) => (
          <tr key={t.id} className={`row-${t.priority.level.toLowerCase()}`}>
            <td>
              <LevelBadge level={t.priority.level} score={t.priority.score} />
            </td>
            <td>{t.id}</td>
            <td>
              <Link to={`/tickets/${t.id}`}>{t.title}</Link>
              {t.stale && <span className="tag stale">Stale</span>}
            </td>
            <td>
              {t.company_name} <TierBadge tier={t.tier} />
            </td>
            <td>
              <StatusBadge status={t.status} />
            </td>
            <td>
              <SlaTag sla={t.sla} status={t.status} />
            </td>
            <td className="muted">{timeAgo(t.created_at)}</td>
            {showAssignee && <td>{t.assignee?.username || <span className="muted">Unassigned</span>}</td>}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

// Re-run `fn` every `ms` milliseconds (simple polling for live updates).
export function usePolling(fn, deps, ms = 10000) {
  const [tick, setTick] = useState(0)
  useEffect(() => {
    fn()
    const id = setInterval(() => setTick((x) => x + 1), ms)
    return () => clearInterval(id)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
  useEffect(() => {
    if (tick) fn()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tick])
}
