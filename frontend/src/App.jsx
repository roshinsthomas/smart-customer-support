import { BrowserRouter, Navigate, NavLink, Outlet, Route, Routes, useNavigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './auth'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import MyTickets from './pages/MyTickets'
import TicketDetail from './pages/TicketDetail'
import CustomerTickets from './pages/CustomerTickets'
import NewTicket from './pages/NewTicket'

function Layout() {
  const { user, isStaff, logout } = useAuth()
  const navigate = useNavigate()
  if (!user) return <Navigate to="/login" replace />

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">Smart Support</div>
        <nav>
          {isStaff ? (
            <>
              <NavLink to="/dashboard">Dashboard</NavLink>
              <NavLink to="/my-tickets">Tickets</NavLink>
            </>
          ) : (
            <>
              <NavLink to="/requests">My requests</NavLink>
              <NavLink to="/new">New request</NavLink>
            </>
          )}
        </nav>
        <div className="user">
          <span>{user.username}</span>
          <span className="role">{user.role}</span>
          {user.company && <span className="org">{user.company.name}</span>}
          <button
            className="link"
            onClick={async () => {
              await logout()
              navigate('/login')
            }}
          >
            Log out
          </button>
        </div>
      </header>
      <main>
        <Outlet />
      </main>
    </div>
  )
}

function Home() {
  const { user, isStaff } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  return <Navigate to={isStaff ? '/dashboard' : '/requests'} replace />
}

function StaffOnly({ children }) {
  const { isStaff } = useAuth()
  return isStaff ? children : <Navigate to="/requests" replace />
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route element={<Layout />}>
            <Route path="/" element={<Home />} />
            <Route path="/dashboard" element={<StaffOnly><Dashboard /></StaffOnly>} />
            <Route path="/my-tickets" element={<StaffOnly><MyTickets /></StaffOnly>} />
            <Route path="/requests" element={<CustomerTickets />} />
            <Route path="/new" element={<NewTicket />} />
            <Route path="/tickets/:id" element={<TicketDetail />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
