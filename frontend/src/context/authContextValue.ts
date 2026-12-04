import { createContext, useContext } from 'react'

import type { LoginPayload, RegisterPayload, User } from '../types/api'

export interface AuthContextValue {
  user: User | null
  loading: boolean
  notice: string | null
  login: (payload: LoginPayload) => Promise<void>
  register: (payload: RegisterPayload) => Promise<void>
  logout: () => Promise<void>
  dismissNotice: () => void
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}
