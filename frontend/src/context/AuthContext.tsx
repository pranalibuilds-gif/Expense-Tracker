import axios from 'axios'
import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from 'react'

import { api, getApiErrorMessage } from '../api/client'
import type { LoginPayload, RegisterPayload, User } from '../types/api'
import { AuthContext } from './authContextValue'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [notice, setNotice] = useState<string | null>(null)
  const hasSession = useRef(false)

  const updateSession = useCallback((nextUser: User | null) => {
    hasSession.current = nextUser !== null
    setUser(nextUser)
  }, [])

  useEffect(() => {
    let active = true
    const handleExpiredSession = () => {
      if (hasSession.current) {
        setNotice('Your session expired. Please sign in again.')
      }
      updateSession(null)
    }

    window.addEventListener('expense-tracker:session-expired', handleExpiredSession)
    void api.auth
      .me()
      .then((currentUser) => {
        if (active) updateSession(currentUser)
      })
      .catch((error: unknown) => {
        if (!active) return
        updateSession(null)
        const status = axios.isAxiosError(error) ? error.response?.status : undefined
        if (status !== 401 && status !== 403) {
          setNotice(`Unable to restore your session: ${getApiErrorMessage(error)}`)
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
      window.removeEventListener('expense-tracker:session-expired', handleExpiredSession)
    }
  }, [updateSession])

  const login = useCallback(
    async (payload: LoginPayload) => {
      await api.auth.login(payload)
      updateSession(await api.auth.me())
      setNotice(null)
    },
    [updateSession],
  )

  const register = useCallback(
    async (payload: RegisterPayload) => {
      await api.auth.register(payload)
      updateSession(await api.auth.me())
      setNotice(null)
    },
    [updateSession],
  )

  const logout = useCallback(async () => {
    try {
      await api.auth.logout()
      updateSession(null)
      setNotice(null)
    } catch (error) {
      if (hasSession.current) {
        setNotice(`Unable to sign out: ${getApiErrorMessage(error)}`)
      }
    }
  }, [updateSession])

  const dismissNotice = useCallback(() => setNotice(null), [])

  return (
    <AuthContext.Provider
      value={{ user, loading, notice, login, register, logout, dismissNotice }}
    >
      {children}
    </AuthContext.Provider>
  )
}
