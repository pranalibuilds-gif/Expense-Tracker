import { apiClient } from './client'
import type {
  PaginatedTransactions,
  Transaction,
  TransactionCreatePayload,
  TransactionFilters,
} from '../types/api'

export const transactionsApi = {
  async list(filters: TransactionFilters = {}): Promise<PaginatedTransactions> {
    const { data } = await apiClient.get<PaginatedTransactions>('/transactions', {
      params: filters,
    })
    return data
  },
  async create(payload: TransactionCreatePayload): Promise<Transaction> {
    const { data } = await apiClient.post<Transaction>('/transactions', payload)
    return data
  },
  async update(id: string, payload: Partial<TransactionCreatePayload>): Promise<Transaction> {
    const { data } = await apiClient.patch<Transaction>(`/transactions/${id}`, payload)
    return data
  },
  async remove(id: string): Promise<void> {
    await apiClient.delete(`/transactions/${id}`)
  },
  async export(filters: Omit<TransactionFilters, 'page' | 'page_size'> = {}): Promise<void> {
    const response = await apiClient.get<Blob>('/transactions/export', {
      params: filters,
      responseType: 'blob',
    })
    const disposition = response.headers['content-disposition'] as string | undefined
    const filename =
      disposition?.match(/filename="?([^";]+)"?/i)?.[1] ??
      `transactions_${new Date().toISOString().slice(0, 10)}.csv`
    const url = URL.createObjectURL(response.data)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.append(link)
    link.click()
    link.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  },
}
