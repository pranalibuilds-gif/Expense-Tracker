import { apiClient } from './client'
import type { Category, CategoryCreatePayload } from '../types/api'

export const categoriesApi = {
  async list(includeArchived = false): Promise<Category[]> {
    const { data } = await apiClient.get<Category[]>('/categories', {
      params: { include_archived: includeArchived },
    })
    return data
  },
  async create(payload: CategoryCreatePayload): Promise<Category> {
    const { data } = await apiClient.post<Category>('/categories', payload)
    return data
  },
  async update(id: string, payload: Partial<CategoryCreatePayload>): Promise<Category> {
    const { data } = await apiClient.patch<Category>(`/categories/${id}`, payload)
    return data
  },
  async archive(id: string, isArchived: boolean): Promise<Category> {
    const { data } = await apiClient.patch<Category>(`/categories/${id}/archive`, {
      is_archived: isArchived,
    })
    return data
  },
  async remove(id: string): Promise<void> {
    await apiClient.delete(`/categories/${id}`)
  },
}
