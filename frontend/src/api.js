// Axios client. Only the auth token is kept in localStorage; user details stay in memory.
import axios from 'axios'

const BASE = import.meta.env.VITE_API_URL || ''
const TOKEN_KEY = 'token'

export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const setToken = (token) => localStorage.setItem(TOKEN_KEY, token)
export const clearToken = () => localStorage.removeItem(TOKEN_KEY)

const client = axios.create({ baseURL: `${BASE}/api` })

client.interceptors.request.use((config) => {
  const token = getToken()
  if (token) config.headers.Authorization = `Token ${token}`
  return config
})

function errorMessage(err) {
  const data = err.response?.data
  if (!data || typeof data !== 'object') return err.message || 'Request failed'
  if (data.detail) return data.detail
  return (
    Object.entries(data)
      .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(' ') : v}`)
      .join('; ') || `Request failed (${err.response.status})`
  )
}

export async function api(path, { method = 'GET', body } = {}) {
  try {
    const res = await client.request({ url: path, method, data: body })
    return res.status === 204 ? null : res.data
  } catch (err) {
    if (err.response?.status === 401) {
      clearToken()
      if (window.location.pathname !== '/login') window.location.href = '/login'
    }
    throw new Error(errorMessage(err), { cause: err })
  }
}
