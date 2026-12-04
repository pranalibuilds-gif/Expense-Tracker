export type TransactionType = 'INCOME' | 'EXPENSE'
export type CategoryType = TransactionType

export interface User {
  id: string
  email: string
  full_name: string
}

export interface Category {
  id: string
  name: string
  type: CategoryType
  color: string
  icon: string
  is_archived: boolean
  is_system: boolean
}

export interface CategorySummary {
  id: string
  name: string
  type: CategoryType
  color: string
  is_archived: boolean
}

export interface Transaction {
  id: string
  type: TransactionType
  amount_paise: number
  amount_rupees: string
  category_id: string
  category: CategorySummary
  transaction_date: string
  title: string
  notes: string | null
}

export interface PaginatedTransactions {
  items: Transaction[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface Budget {
  year_month: string
  limit_paise: number
  limit_rupees: string
  is_inherited: boolean
}

export interface CategorySpending {
  category_id: string
  name: string
  color: string
  total_spent_paise: number
  total_spent_rupees: string
}

export interface MonthlyTrend {
  month: string
  income_paise: number
  expense_paise: number
}

export interface DashboardAnalytics {
  month: string
  total_income_paise: number
  total_expense_paise: number
  net_savings_paise: number
  budget_limit_paise: number
  budget_remaining_paise: number
  budget_percentage_used: number
  is_over_budget: boolean
  is_budget_inherited: boolean
  category_breakdown: CategorySpending[]
  six_month_trend: MonthlyTrend[]
  recent_transactions: Transaction[]
}

export interface RegisterPayload {
  email: string
  full_name: string
  password: string
}

export interface LoginPayload {
  email: string
  password: string
}

export interface CategoryCreatePayload {
  name: string
  type: CategoryType
  color?: string
  icon?: string
}

export interface TransactionCreatePayload {
  type: TransactionType
  amount_rupees: string
  category_id: string
  transaction_date: string
  title: string
  notes?: string | null
}

export interface TransactionFilters {
  start_date?: string
  end_date?: string
  category_id?: string
  type?: TransactionType
  q?: string
  sort_by?: 'transaction_date' | 'amount_paise'
  sort_order?: 'asc' | 'desc'
  page?: number
  page_size?: number
}
