import { createContext, useContext, useEffect, useState } from 'react'
import { api, clearToken, getToken, setToken } from './api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  // User details live only in memory. On page load they are re-fetched with the token.
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(() => !!getToken())

  useEffect(() => {
    if (!getToken()) return
    api('/me/')
      .then(setUser)
      .catch(() => clearToken())
      .finally(() => setLoading(false))
  }, [])

  async function login(username, password) {
    const data = await api('/login/', { method: 'POST', body: { username, password } })
    setToken(data.token)
    setUser(data.user)
    return data.user
  }

  async function logout() {
    try {
      await api('/logout/', { method: 'POST' })
    } catch {
      /* ignore */
    }
    clearToken()
    setUser(null)
  }

  const isStaff = !!user && (user.role === 'admin' || user.role === 'employee')

  if (loading) return <p className="muted" style={{ padding: 24 }}>Loading…</p>

  return (
    <AuthContext.Provider value={{ user, isStaff, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  return useContext(AuthContext)
}
