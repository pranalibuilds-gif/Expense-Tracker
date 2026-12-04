import { apiClient } from './client'
import type { DashboardAnalytics } from '../types/api'

export const analyticsApi = {
  async dashboard(month?: string): Promise<DashboardAnalytics> {
    const { data } = await apiClient.get<DashboardAnalytics>('/analytics/dashboard', {
      params: month ? { month } : undefined,
    })
    return data
  },
}
