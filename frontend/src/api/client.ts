import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios'

import type { LoginPayload, RegisterPayload, User } from '../types/api'
import { getCookie } from '../utils/cookies'

export const apiClient = axios.create({
  baseURL: '/api/v1',
  withCredentials: true,
  headers: { Accept: 'application/json' },
})

const mutatingMethods = new Set(['POST', 'PUT', 'PATCH', 'DELETE'])
const noRefreshPaths = ['/auth/login', '/auth/register', '/auth/refresh']
let refreshRequest: Promise<void> | null = null

apiClient.interceptors.request.use((config) => {
  if (mutatingMethods.has(config.method?.toUpperCase() ?? '')) {
    const csrfToken = getCookie('csrf_token')
    if (csrfToken) config.headers.set('X-CSRF-Token', csrfToken)
  }
  return config
})

function isAuthEndpoint(config: InternalAxiosRequestConfig): boolean {
  const url = `${config.baseURL ?? ''}${config.url ?? ''}`.split('?')[0]
  return noRefreshPaths.some((path) => url.endsWith(path))
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const config = error.config
    if (
      error.response?.status !== 401 ||
      !config ||
      config._retry ||
      isAuthEndpoint(config)
    ) {
      return Promise.reject(error)
    }

    config._retry = true
    if (!refreshRequest) {
      refreshRequest = apiClient
        .post('/auth/refresh')
        .then(() => undefined)
        .catch((refreshError: unknown) => {
          window.dispatchEvent(new Event('expense-tracker:session-expired'))
          throw refreshError
        })
        .finally(() => {
          refreshRequest = null
        })
    }

    try {
      await refreshRequest
      return await apiClient.request(config)
    } catch (refreshError) {
      return Promise.reject(refreshError)
    }
  },
)

export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError<{ detail?: string }>(error)) {
    return error.response?.data?.detail ?? error.message
  }
  return error instanceof Error ? error.message : 'Something went wrong'
}

export const api = {
  auth: {
    async login(payload: LoginPayload): Promise<User> {
      const { data } = await apiClient.post<User>('/auth/login', payload)
      return data
    },
    async register(payload: RegisterPayload): Promise<User> {
      const { data } = await apiClient.post<User>('/auth/register', payload)
      return data
    },
    async me(): Promise<User> {
      const { data } = await apiClient.get<User>('/auth/me')
      return data
    },
    async logout(): Promise<void> {
      await apiClient.post('/auth/logout')
    },
  },
}
