import { ArrowDownToLine, ChevronLeft, ChevronRight, Plus, Search, SlidersHorizontal } from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'

import { categoriesApi } from '../api/categories'
import { getApiErrorMessage } from '../api/client'
import { transactionsApi } from '../api/transactions'
import TransactionModal from '../components/TransactionModal'
import type { Category, Transaction, TransactionFilters } from '../types/api'
import { formatPaiseToINR } from '../utils/currency'

function DebouncedSearch({
  value,
  onChange,
  onTyping,
}: {
  value: string
  onChange: (value: string) => void
  onTyping: () => void
}) {
  const [input, setInput] = useState(value)

  useEffect(() => {
    const timer = window.setTimeout(() => {
      if (input !== value) onChange(input)
    }, 300)
    return () => window.clearTimeout(timer)
  }, [input, onChange, value])

  return (
    <input
      type="search"
      placeholder="Search title or notes"
      value={input}
      onChange={(event) => {
        setInput(event.target.value)
        onTyping()
      }}
    />
  )
}

function dateLabel(value: string): string {
  return new Date(`${value}T00:00:00`).toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

function parsePage(value: string | null): number {
  const parsed = Number(value)
  return Number.isInteger(parsed) && parsed > 0 ? parsed : 1
}

export default function TransactionsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [categories, setCategories] = useState<Category[]>([])
  const [items, setItems] = useState<Transaction[]>([])
  const [total, setTotal] = useState(0)
  const [totalPages, setTotalPages] = useState(0)
  const [loading, setLoading] = useState(true)
  const [exporting, setExporting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [categoryError, setCategoryError] = useState<string | null>(null)
  const [modalOpen, setModalOpen] = useState(() => searchParams.get('new') === '1')
  const [editing, setEditing] = useState<Transaction | null>(null)
  const [deleting, setDeleting] = useState<Transaction | null>(null)
  const [deletePending, setDeletePending] = useState(false)
  const [reloadKey, setReloadKey] = useState(0)

  const query = searchParams.toString()
  const page = parsePage(searchParams.get('page'))
  const activeFilters = useMemo<TransactionFilters>(() => ({
    q: searchParams.get('q') || undefined,
    type: (searchParams.get('type') || undefined) as TransactionFilters['type'],
    category_id: searchParams.get('category_id') || undefined,
    start_date: searchParams.get('start_date') || undefined,
    end_date: searchParams.get('end_date') || undefined,
    sort_by: (searchParams.get('sort_by') as TransactionFilters['sort_by']) || 'transaction_date',
    sort_order: (searchParams.get('sort_order') as TransactionFilters['sort_order']) || 'desc',
    page,
    page_size: 10,
  }), [page, searchParams])

  const sortValue = activeFilters.sort_by === 'amount_paise'
    ? activeFilters.sort_order === 'asc' ? 'amount-asc' : 'amount-desc'
    : activeFilters.sort_order === 'asc' ? 'oldest' : 'newest'

  const updateParams = useCallback((updates: Record<string, string | null>, resetPage = true) => {
    setSearchParams((previous) => {
      const next = new URLSearchParams(previous)
      next.delete('new')
      for (const [key, value] of Object.entries(updates)) {
        if (value) next.set(key, value)
        else next.delete(key)
      }
      if (resetPage && !('page' in updates)) next.delete('page')
      return next
    })
  }, [setSearchParams])

  useEffect(() => {
    if (searchParams.get('new') === '1') {
      setSearchParams((previous) => {
        const next = new URLSearchParams(previous)
        next.delete('new')
        return next
      }, { replace: true })
    }
  }, [query, searchParams, setSearchParams])

  useEffect(() => {
    let active = true
    categoriesApi.list(true)
      .then((response) => {
        if (active) setCategories(response)
      })
      .catch((cause: unknown) => {
        if (active) setCategoryError(getApiErrorMessage(cause))
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    let active = true
    transactionsApi.list(activeFilters)
      .then((response) => {
        if (!active) return
        setItems(response.items)
        setTotal(response.total)
        setTotalPages(response.total_pages)
        setError(null)
      })
      .catch((cause: unknown) => {
        if (active) setError(getApiErrorMessage(cause))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [activeFilters, reloadKey])

  useEffect(() => {
    if (!deleting) return
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape' && !deletePending) setDeleting(null)
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [deleting, deletePending])

  function openCreate() {
    setEditing(null)
    setModalOpen(true)
  }

  async function exportCsv() {
    setExporting(true)
    setError(null)
    try {
      const { page: _page, page_size: _pageSize, ...filters } = activeFilters
      await transactionsApi.export(filters)
    } catch (cause) {
      setError(getApiErrorMessage(cause))
    } finally {
      setExporting(false)
    }
  }

  async function confirmDelete() {
    if (!deleting) return
    setDeletePending(true)
    setError(null)
    try {
      await transactionsApi.remove(deleting.id)
      const shouldGoBack = items.length === 1 && page > 1
      setDeleting(null)
      setLoading(true)
      if (shouldGoBack) updateParams({ page: String(page - 1) }, false)
      else setReloadKey((value) => value + 1)
    } catch (cause) {
      setError(getApiErrorMessage(cause))
    } finally {
      setDeletePending(false)
    }
  }

  function selectSort(value: string) {
    const [sortBy, sortOrder] = {
      newest: ['transaction_date', 'desc'],
      oldest: ['transaction_date', 'asc'],
      'amount-desc': ['amount_paise', 'desc'],
      'amount-asc': ['amount_paise', 'asc'],
    }[value] ?? ['transaction_date', 'desc']
    setLoading(true)
    updateParams({ sort_by: sortBy, sort_order: sortOrder })
  }

  const hasFilters = Boolean(
    searchParams.get('q') ||
    searchParams.get('type') ||
    searchParams.get('category_id') ||
    searchParams.get('start_date') ||
    searchParams.get('end_date'),
  )

  return (
    <section className="page-stack">
      <div className="page-heading">
        <div>
          <p className="eyebrow">YOUR PERSONAL LEDGER</p>
          <h1>Transactions</h1>
          <p className="page-description">Search, filter, and manage every income and expense.</p>
        </div>
        <div className="page-actions">
          <button className="button button-secondary" type="button" onClick={() => void exportCsv()} disabled={exporting}>
            <ArrowDownToLine size={16} /> {exporting ? 'Preparing…' : 'Export CSV'}
          </button>
          <button className="button button-primary" type="button" onClick={openCreate}>
            <Plus size={16} /> Add transaction
          </button>
        </div>
      </div>

      {(error || categoryError) && <div className="notice notice-error" role="alert">{error ?? categoryError}</div>}

      <section className="panel filter-panel" aria-label="Transaction filters">
        <div className="filter-heading"><SlidersHorizontal size={15} /><span>Filter ledger</span></div>
        <div className="filter-grid">
          <label className="search-field filter-search">
            <span className="sr-only">Search transactions</span>
            <Search size={16} />
            <DebouncedSearch
              key={searchParams.get('q') ?? ''}
              value={searchParams.get('q') ?? ''}
              onChange={(value) => {
                setLoading(true)
                updateParams({ q: value.trim() || null })
              }}
              onTyping={() => setLoading(true)}
            />
          </label>
          <label>
            <span className="sr-only">Transaction type</span>
            <select value={searchParams.get('type') ?? ''} onChange={(event) => { setLoading(true); updateParams({ type: event.target.value || null }) }}>
              <option value="">All types</option>
              <option value="INCOME">Income</option>
              <option value="EXPENSE">Expense</option>
            </select>
          </label>
          <label>
            <span className="sr-only">Category</span>
            <select value={searchParams.get('category_id') ?? ''} onChange={(event) => { setLoading(true); updateParams({ category_id: event.target.value || null }) }}>
              <option value="">All categories</option>
              {categories.map((category) => (
                <option key={category.id} value={category.id}>
                  {category.name}{category.is_archived ? ' (Archived)' : ''}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span className="filter-label">From</span>
            <input type="date" value={searchParams.get('start_date') ?? ''} onChange={(event) => { setLoading(true); updateParams({ start_date: event.target.value || null }) }} />
          </label>
          <label>
            <span className="filter-label">To</span>
            <input type="date" value={searchParams.get('end_date') ?? ''} onChange={(event) => { setLoading(true); updateParams({ end_date: event.target.value || null }) }} />
          </label>
          <label>
            <span className="sr-only">Sort transactions</span>
            <select value={sortValue} onChange={(event) => selectSort(event.target.value)}>
              <option value="newest">Newest first</option>
              <option value="oldest">Oldest first</option>
              <option value="amount-desc">Highest amount</option>
              <option value="amount-asc">Lowest amount</option>
            </select>
          </label>
        </div>
        <div className="filter-summary">
          <span>{total} {total === 1 ? 'transaction' : 'transactions'} found</span>
          {hasFilters && <button className="text-button" type="button" onClick={() => { setError(null); setSearchParams({}); setLoading(true) }}>Reset filters</button>}
        </div>
      </section>

      <section className="panel ledger-panel">
        {loading ? (
          <div className="table-loading" aria-label="Loading transactions">
            {Array.from({ length: 5 }, (_, index) => <span key={index} />)}
          </div>
        ) : items.length === 0 ? (
          <div className="empty-panel ledger-empty">
            <span className="empty-icon"><Search size={22} /></span>
            <h2>{hasFilters ? 'No matching transactions' : 'Your ledger is empty'}</h2>
            <p>{hasFilters ? 'Try adjusting your filters or reset them to see all activity.' : 'Add your first income or expense to start tracking your finances.'}</p>
            {!hasFilters && <button className="button button-primary" type="button" onClick={openCreate}><Plus size={16} /> Add transaction</button>}
          </div>
        ) : (
          <>
            <div className="table-scroll">
              <table className="data-table ledger-table">
                <thead><tr><th>Description</th><th>Category</th><th>Date</th><th>Type</th><th className="amount-cell">Amount</th><th><span className="sr-only">Actions</span></th></tr></thead>
                <tbody>
                  {items.map((transaction) => (
                    <tr key={transaction.id}>
                      <td><strong>{transaction.title}</strong>{transaction.notes && <span className="table-subtitle">{transaction.notes}</span>}</td>
                      <td><span className="category-pill"><span style={{ backgroundColor: transaction.category.color }} />{transaction.category.name}{transaction.category.is_archived ? ' · archived' : ''}</span></td>
                      <td>{dateLabel(transaction.transaction_date)}</td>
                      <td><span className={`type-badge ${transaction.type.toLowerCase()}`}>{transaction.type === 'INCOME' ? 'Income' : 'Expense'}</span></td>
                      <td className={`amount-cell ${transaction.type === 'INCOME' ? 'positive' : ''}`}>
                        {transaction.type === 'INCOME' ? '+' : '−'}{formatPaiseToINR(transaction.amount_paise)}
                      </td>
                      <td>
                        <div className="row-actions">
                          <button type="button" className="text-button" onClick={() => { setEditing(transaction); setModalOpen(true) }}>Edit</button>
                          <button type="button" className="text-button danger-text" onClick={() => setDeleting(transaction)}>Delete</button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="pagination">
              <span>Page {page} of {Math.max(totalPages, 1)}</span>
              <div>
                <button className="icon-button" type="button" aria-label="Previous page" disabled={page <= 1} onClick={() => { setLoading(true); updateParams({ page: String(page - 1) }, false) }}><ChevronLeft size={17} /></button>
                <button className="icon-button" type="button" aria-label="Next page" disabled={page >= totalPages} onClick={() => { setLoading(true); updateParams({ page: String(page + 1) }, false) }}><ChevronRight size={17} /></button>
              </div>
            </div>
          </>
        )}
      </section>

      {modalOpen && (
        <TransactionModal
          transaction={editing}
          onClose={() => setModalOpen(false)}
          onSaved={() => {
            setModalOpen(false)
            setLoading(true)
            setReloadKey((value) => value + 1)
          }}
        />
      )}

      {deleting && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => {
          if (event.target === event.currentTarget && !deletePending) setDeleting(null)
        }}>
          <section className="modal-card modal-card-narrow" role="alertdialog" aria-modal="true" aria-labelledby="delete-title" aria-describedby="delete-description">
            <div className="modal-heading"><div><p className="eyebrow">REMOVE LEDGER ENTRY</p><h2 id="delete-title">Delete transaction?</h2></div></div>
            <p className="modal-description" id="delete-description">
              “{deleting.title}” will be permanently removed. Dashboard totals will update.
            </p>
            {error && <div className="notice notice-error" role="alert">{error}</div>}
            <div className="modal-actions">
              <button className="button button-secondary" type="button" onClick={() => setDeleting(null)} disabled={deletePending}>Cancel</button>
              <button className="button button-danger" type="button" onClick={() => void confirmDelete()} disabled={deletePending}>
                {deletePending ? 'Deleting…' : 'Delete transaction'}
              </button>
            </div>
          </section>
        </div>
      )}
    </section>
  )
}
