import { apiClient } from './client'
import type { Budget } from '../types/api'

export const budgetsApi = {
  async get(month: string): Promise<Budget> {
    const { data } = await apiClient.get<Budget>(`/budgets/${month}`)
    return data
  },
  async set(month: string, limitRupees: string): Promise<Budget> {
    const { data } = await apiClient.put<Budget>(`/budgets/${month}`, {
      limit_rupees: limitRupees,
    })
    return data
  },
}
