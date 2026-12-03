import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import {
  LevelBadge, SlaTag, STATUS_LABELS, StatusBadge, TierBadge, timeAgo, usePolling,
} from '../components'

export default function TicketDetail() {
  const { id } = useParams()
  const { user, isStaff } = useAuth()
  const [ticket, setTicket] = useState(null)
  const [messages, setMessages] = useState([])
  const [events, setEvents] = useState([])
  const [employees, setEmployees] = useState([])
  const [draft, setDraft] = useState('')
  const [error, setError] = useState('')
  const [aiBusy, setAiBusy] = useState('')
  const [draftSource, setDraftSource] = useState('')
  const chatEnd = useRef(null)

  function load() {
    api(`/tickets/${id}/`).then(setTicket).catch((e) => setError(e.message))
    api(`/tickets/${id}/messages/`).then(setMessages).catch(() => {})
    if (isStaff) api(`/tickets/${id}/events/`).then(setEvents).catch(() => {})
  }

  usePolling(load, [id])

  useEffect(() => {
    if (isStaff) api('/users/employees/').then(setEmployees).catch(() => {})
  }, [isStaff])

  useEffect(() => {
    chatEnd.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages.length])

  async function update(body) {
    setError('')
    try {
      const t = await api(`/tickets/${id}/`, { method: 'PATCH', body })
      setTicket(t)
      if (isStaff) api(`/tickets/${id}/events/`).then(setEvents)
    } catch (e) {
      setError(e.message)
    }
  }

  async function send(e) {
    e.preventDefault()
    if (!draft.trim()) return
    try {
      await api(`/tickets/${id}/messages/`, { method: 'POST', body: { body: draft } })
      setDraft('')
      setDraftSource('')
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  async function runTriage() {
    setAiBusy('triage')
    try {
      const s = await api(`/tickets/${id}/ai/triage/`, { method: 'POST' })
      setTicket((t) => ({ ...t, ai_suggestion: s }))
    } catch (e) {
      setError(e.message)
    } finally {
      setAiBusy('')
    }
  }

  async function runDraft() {
    setAiBusy('draft')
    try {
      const r = await api(`/tickets/${id}/ai/draft-reply/`, { method: 'POST' })
      setDraft(r.draft)
      setDraftSource(r.source)
    } catch (e) {
      setError(e.message)
    } finally {
      setAiBusy('')
    }
  }

  if (error && !ticket) return <div className="error">{error}</div>
  if (!ticket) return <p className="muted">Loading…</p>

  const s = ticket.ai_suggestion

  return (
    <div>
      <Link to={isStaff ? '/my-tickets' : '/requests'} className="muted">
        ← Back
      </Link>
      <div className="detail">
        <section className="card info">
          <div className="title-row">
            <h2>
              #{ticket.id} {ticket.title}
            </h2>
            {isStaff && <LevelBadge level={ticket.priority.level} score={ticket.priority.score} />}
          </div>
          <p className="meta">
            {ticket.company_name} <TierBadge tier={ticket.tier} /> Opened by{' '}
            {ticket.created_by?.username}, {timeAgo(ticket.created_at)}
          </p>
          <p className="description">{ticket.description}</p>

          <div className="fields">
            <div>
              <span className="label">Status</span>
              <StatusBadge status={ticket.status} />
            </div>
            {isStaff && (
              <div>
                <span className="label">SLA</span>
                <SlaTag sla={ticket.sla} status={ticket.status} />
                {ticket.stale && <span className="tag stale">Stale</span>}
              </div>
            )}
            <div>
              <span className="label">Category</span>
              {ticket.category}
            </div>
            <div>
              <span className="label">Severity</span>
              {isStaff ? (
                <select value={ticket.severity} onChange={(e) => update({ severity: e.target.value })}>
                  {['critical', 'high', 'medium', 'low'].map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              ) : (
                ticket.severity
              )}
            </div>
            {isStaff && (
              <div>
                <span className="label">Assignee</span>
                {user.role === 'admin' ? (
                  <select
                    value={ticket.assignee?.id || ''}
                    onChange={(e) =>
                      update({ assignee_id: e.target.value ? Number(e.target.value) : null })
                    }
                  >
                    <option value="">Unassigned</option>
                    {employees.map((u) => (
                      <option key={u.id} value={u.id}>
                        {u.username}
                      </option>
                    ))}
                  </select>
                ) : (
                  <>
                    {ticket.assignee?.username || 'Unassigned'}{' '}
                    {ticket.assignee?.id !== user.id && (
                      <button className="secondary small" onClick={() => update({ assignee_id: user.id })}>
                        Take it
                      </button>
                    )}
                  </>
                )}
              </div>
            )}
          </div>

          {ticket.allowed_next_statuses.length > 0 && (
            <div className="actions">
              <span className="label">Move to:</span>
              {ticket.allowed_next_statuses.map((st) => (
                <button key={st} className="secondary small" onClick={() => update({ status: st })}>
                  {st === 'open' && ['resolved', 'closed'].includes(ticket.status)
                    ? 'Reopen'
                    : STATUS_LABELS[st]}
                </button>
              ))}
            </div>
          )}
          {error && <div className="error">{error}</div>}

          {isStaff && (
            <>
              <h3>Why this priority?</h3>
              <ul className="reasons">
                {ticket.priority.reasons.map((r) => (
                  <li key={r}>{r}</li>
                ))}
              </ul>

              <h3>
                AI triage{' '}
                <button className="secondary small" onClick={runTriage} disabled={!!aiBusy}>
                  {aiBusy === 'triage' ? 'Thinking…' : 'Suggest'}
                </button>
              </h3>
              {s && (
                <div className="ai-box">
                  <div>
                    Suggested: <b>{s.severity}</b> severity, <b>{s.category}</b>
                    {s.urgent && <span className="tag urgent">Urgent</span>}
                    <span className="tag">{s.source}</span>
                  </div>
                  <div className="muted">{s.reason}</div>
                  {s.severity !== ticket.severity && (
                    <button className="primary small" onClick={() => update({ severity: s.severity })}>
                      Apply severity
                    </button>
                  )}
                </div>
              )}

              <h3>History</h3>
              <ul className="timeline">
                {events.map((ev) => (
                  <li key={ev.id}>
                    <span className="muted">{timeAgo(ev.created_at)}:</span> {ev.actor || 'system'}{' '}
                    {ev.type.replace('_', ' ')}
                    {ev.from_value && <> from <b>{ev.from_value}</b></>}
                    {ev.to_value && <> to <b>{ev.to_value}</b></>}
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>

        <section className="card chat">
          <h3>Conversation</h3>
          <div className="messages">
            {messages.length === 0 && <p className="muted">No messages yet.</p>}
            {messages.map((m) => (
              <div
                key={m.id}
                className={`msg msg-${m.author_type} ${m.author?.id === user.id ? 'mine' : ''}`}
              >
                <div className="msg-head">
                  <b>{m.author?.username || 'AI'}</b>
                  <span>{m.author_type}</span>
                  <span>{timeAgo(m.created_at)}</span>
                </div>
                <div className="msg-body">{m.body}</div>
              </div>
            ))}
            <div ref={chatEnd} />
          </div>
          <form onSubmit={send} className="composer">
            {draftSource && (
              <div className="muted small">
                Draft from {draftSource === 'ai' ? 'AI' : 'template'} — edit before sending.
              </div>
            )}
            <textarea
              rows={3}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              placeholder="Write a message…"
            />
            <div className="composer-actions">
              {isStaff && (
                <button type="button" className="secondary" onClick={runDraft} disabled={!!aiBusy}>
                  {aiBusy === 'draft' ? 'Drafting…' : 'AI draft reply'}
                </button>
              )}
              <button className="primary">Send</button>
            </div>
          </form>
        </section>
      </div>
    </div>
  )
}
