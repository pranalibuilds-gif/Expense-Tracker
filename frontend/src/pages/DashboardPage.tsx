import { ArrowDownLeft, ArrowUpRight, Plus, WalletCards } from 'lucide-react'
import { lazy, Suspense, useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'

import { analyticsApi } from '../api/analytics'
import { budgetsApi } from '../api/budgets'
import { getApiErrorMessage } from '../api/client'
import type { DashboardAnalytics } from '../types/api'
import { formatPaiseToINR } from '../utils/currency'

const DashboardCharts = lazy(() => import('../components/DashboardCharts'))

function currentMonth(): string {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`
}

function monthLabel(value: string): string {
  const [year, month] = value.split('-').map(Number)
  return new Date(year, month - 1, 1).toLocaleDateString('en-IN', {
    month: 'long',
    year: 'numeric',
  })
}

function dateLabel(value: string): string {
  return new Date(`${value}T00:00:00`).toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

export default function DashboardPage() {
  const [month, setMonth] = useState(currentMonth)
  const [dashboard, setDashboard] = useState<DashboardAnalytics | null>(null)
  const [refreshKey, setRefreshKey] = useState(0)
  const [loadedKey, setLoadedKey] = useState(-1)
  const [error, setError] = useState<string | null>(null)
  const [budgetOpen, setBudgetOpen] = useState(false)
  const [budgetInput, setBudgetInput] = useState('')
  const [budgetSaving, setBudgetSaving] = useState(false)
  const [budgetError, setBudgetError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    analyticsApi.dashboard(month)
      .then((result) => {
        if (!active) return
        setDashboard(result)
        setLoadedKey(refreshKey)
      })
      .catch((cause: unknown) => {
        if (active) setError(getApiErrorMessage(cause))
      })
    return () => {
      active = false
    }
  }, [month, refreshKey])

  const loading = (dashboard?.month !== month || loadedKey !== refreshKey) && !error

  async function saveBudget(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBudgetSaving(true)
    setBudgetError(null)
    try {
      await budgetsApi.set(month, budgetInput)
      setBudgetOpen(false)
      setRefreshKey((value) => value + 1)
    } catch (cause) {
      setBudgetError(getApiErrorMessage(cause))
    } finally {
      setBudgetSaving(false)
    }
  }

  const spent = dashboard?.total_expense_paise ?? 0
  const limit = dashboard?.budget_limit_paise ?? 0
  const progress = limit > 0
    ? Math.min((spent / limit) * 100, 100)
    : 0
  const progressTone =
    dashboard?.is_over_budget ? 'over' : (dashboard?.budget_percentage_used ?? 0) >= 80 ? 'warning' : ''

  return (
    <section className="page-stack">
      <div className="page-heading dashboard-heading">
        <div>
          <p className="eyebrow">YOUR FINANCES, AT A GLANCE</p>
          <h1>Dashboard</h1>
          <p className="page-description">A clear view of your cash flow and spending habits.</p>
        </div>
        <div className="dashboard-controls">
          <label className="month-picker">
            <span className="sr-only">Dashboard month</span>
            <input
              type="month"
              value={month}
              onChange={(event) => {
                setError(null)
                setMonth(event.target.value || currentMonth())
              }}
            />
          </label>
          <Link className="button button-primary" to="/transactions?new=1">
            <Plus size={16} /> Add transaction
          </Link>
        </div>
      </div>

      {error && (
        <div className="notice notice-error" role="alert">
          <span>{error}</span>
          <button type="button" className="notice-dismiss" onClick={() => { setError(null); setRefreshKey((value) => value + 1) }}>Retry</button>
        </div>
      )}
      {loading && (
        <div className="kpi-grid" aria-label="Loading dashboard">
          {Array.from({ length: 4 }, (_, index) => (
            <div className="kpi-card skeleton-card" key={index}><span /></div>
          ))}
        </div>
      )}
      {!loading && dashboard?.month === month && dashboard && (
        <>
          <div className="kpi-grid">
            <article className="kpi-card">
              <div className="kpi-label"><span className="kpi-icon income"><ArrowDownLeft size={17} /></span>Monthly income</div>
              <strong className="kpi-value">{formatPaiseToINR(dashboard.total_income_paise)}</strong>
              <span className="kpi-footnote">In {monthLabel(month)}</span>
            </article>
            <article className="kpi-card">
              <div className="kpi-label"><span className="kpi-icon expense"><ArrowUpRight size={17} /></span>Monthly expenses</div>
              <strong className="kpi-value">{formatPaiseToINR(dashboard.total_expense_paise)}</strong>
              <span className="kpi-footnote">In {monthLabel(month)}</span>
            </article>
            <article className="kpi-card">
              <div className="kpi-label"><span className="kpi-icon savings"><WalletCards size={16} /></span>Net savings</div>
              <strong className={`kpi-value ${dashboard.net_savings_paise < 0 ? 'negative' : ''}`}>
                {formatPaiseToINR(dashboard.net_savings_paise)}
              </strong>
              <span className="kpi-footnote">Income minus expenses</span>
            </article>
            <article className={`kpi-card budget-kpi ${progressTone}`}>
              <div className="kpi-label">
                <span className="kpi-icon budget"><WalletCards size={16} /></span>Monthly budget
                <button
                  type="button"
                  className="text-button kpi-edit"
                  onClick={() => {
                    setBudgetInput((limit / 100).toFixed(2))
                    setBudgetError(null)
                    setBudgetOpen(true)
                  }}
                >
                  {limit > 0 ? 'Edit' : 'Set'}
                </button>
              </div>
              <strong className="kpi-value">{limit > 0 ? formatPaiseToINR(limit) : 'Not set'}</strong>
              {dashboard.is_budget_inherited && limit > 0 && (
                <span className="kpi-footnote">Carried forward from an earlier month</span>
              )}
              {limit > 0 ? (
                <>
                  <div
                    className={`budget-progress ${progressTone}`}
                    role="progressbar"
                    aria-label="Budget used"
                    aria-valuenow={Math.min(dashboard.budget_percentage_used, 100)}
                    aria-valuemin={0}
                    aria-valuemax={100}
                  >
                    <span style={{ width: `${progress}%` }} />
                  </div>
                  <span className="kpi-footnote">
                    {dashboard.is_over_budget
                      ? `${formatPaiseToINR(Math.abs(dashboard.budget_remaining_paise))} over budget`
                      : `${formatPaiseToINR(dashboard.budget_remaining_paise)} remaining`}
                  </span>
                </>
              ) : (
                <span className="kpi-footnote">Set a monthly spending target</span>
              )}
            </article>
          </div>

          <Suspense fallback={<div className="panel chart-loading" aria-label="Loading charts" />}>
            <DashboardCharts dashboard={dashboard} spent={spent} />
          </Suspense>

          <article className="panel recent-panel">
            <div className="panel-heading">
              <div><p className="eyebrow">LATEST ACTIVITY</p><h2>Recent transactions</h2></div>
              <Link className="text-button" to="/transactions">View ledger <ArrowUpRight size={14} /></Link>
            </div>
            {dashboard.recent_transactions.length === 0 ? (
              <div className="chart-empty recent-empty">
                No transactions yet. <Link to="/transactions?new=1">Add your first transaction</Link>.
              </div>
            ) : (
              <div className="table-scroll">
                <table className="data-table">
                  <thead><tr><th>Description</th><th>Category</th><th>Date</th><th className="amount-cell">Amount</th></tr></thead>
                  <tbody>
                    {dashboard.recent_transactions.map((transaction) => (
                      <tr key={transaction.id}>
                        <td><strong>{transaction.title}</strong></td>
                        <td><span className="category-pill"><span style={{ backgroundColor: transaction.category.color }} />{transaction.category.name}</span></td>
                        <td>{dateLabel(transaction.transaction_date)}</td>
                        <td className={`amount-cell ${transaction.type === 'INCOME' ? 'positive' : ''}`}>
                          {transaction.type === 'INCOME' ? '+' : '−'}{formatPaiseToINR(transaction.amount_paise)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </article>
        </>
      )}

      {budgetOpen && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => {
          if (event.target === event.currentTarget && !budgetSaving) setBudgetOpen(false)
        }}>
          <BudgetDialogEscape onClose={() => setBudgetOpen(false)} disabled={budgetSaving} />
          <section className="modal-card modal-card-narrow" role="dialog" aria-modal="true" aria-labelledby="budget-title">
            <div className="modal-heading">
              <div><p className="eyebrow">MONTHLY SPENDING PLAN</p><h2 id="budget-title">Budget for {monthLabel(month)}</h2></div>
              <button className="icon-button" type="button" onClick={() => setBudgetOpen(false)} aria-label="Close dialog">×</button>
            </div>
            {budgetError && <div className="notice notice-error" role="alert">{budgetError}</div>}
            <form className="data-form single-column" onSubmit={(event) => void saveBudget(event)}>
              <label>
                Monthly limit (₹)
                <input
                  autoFocus
                  type="text"
                  inputMode="decimal"
                  pattern="[0-9]+([.][0-9]{1,2})?"
                  value={budgetInput}
                  onChange={(event) => setBudgetInput(event.target.value)}
                  placeholder="e.g. 25000.00"
                  required
                />
              </label>
              <div className="modal-actions">
                <button className="button button-secondary" type="button" onClick={() => setBudgetOpen(false)}>Cancel</button>
                <button className="button button-primary" type="submit" disabled={budgetSaving}>
                  {budgetSaving ? 'Saving…' : 'Save budget'}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </section>
  )
}

function BudgetDialogEscape({ onClose, disabled }: { onClose: () => void; disabled: boolean }) {
  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape' && !disabled) onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [disabled, onClose])
  return null
}
