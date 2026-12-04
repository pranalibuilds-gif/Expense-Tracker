import { X } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'

import { categoriesApi } from '../api/categories'
import { getApiErrorMessage } from '../api/client'
import { transactionsApi } from '../api/transactions'
import type {
  Category,
  CategoryType,
  Transaction,
  TransactionCreatePayload,
} from '../types/api'

interface TransactionModalProps {
  transaction?: Transaction | null
  onClose: () => void
  onSaved: () => void
}

function localDate(): string {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
}

export default function TransactionModal({
  transaction,
  onClose,
  onSaved,
}: TransactionModalProps) {
  const editing = Boolean(transaction)
  const [type, setType] = useState<CategoryType>(transaction?.type ?? 'EXPENSE')
  const [amount, setAmount] = useState(transaction?.amount_rupees ?? '')
  const [categoryId, setCategoryId] = useState(transaction?.category_id ?? '')
  const [date, setDate] = useState(transaction?.transaction_date ?? localDate())
  const [title, setTitle] = useState(transaction?.title ?? '')
  const [notes, setNotes] = useState(transaction?.notes ?? '')
  const [categories, setCategories] = useState<Category[]>([])
  const [loadingCategories, setLoadingCategories] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    categoriesApi
      .list(editing)
      .then((items) => {
        if (active) setCategories(items)
      })
      .catch((cause: unknown) => {
        if (active) setError(getApiErrorMessage(cause))
      })
      .finally(() => {
        if (active) setLoadingCategories(false)
      })
    return () => {
      active = false
    }
  }, [editing])

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape' && !submitting) onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [onClose, submitting])

  const availableCategories = categories.filter(
    (category) =>
      category.type === type &&
      (!category.is_archived ||
        (editing && category.id === transaction?.category_id && category.id === categoryId)),
  )

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    const payload: TransactionCreatePayload = {
      type,
      amount_rupees: amount,
      category_id: categoryId,
      transaction_date: date,
      title: title.trim(),
      notes: notes.trim() || null,
    }
    try {
      if (transaction) await transactionsApi.update(transaction.id, payload)
      else await transactionsApi.create(payload)
      onSaved()
    } catch (cause) {
      setError(getApiErrorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div
      className="modal-backdrop"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !submitting) onClose()
      }}
    >
      <section
        className="modal-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="transaction-modal-title"
      >
        <div className="modal-heading">
          <div>
            <p className="eyebrow">{editing ? 'UPDATE YOUR LEDGER' : 'RECORD A MOVEMENT'}</p>
            <h2 id="transaction-modal-title">
              {editing ? 'Edit transaction' : 'Add transaction'}
            </h2>
          </div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Close dialog">
            <X size={18} />
          </button>
        </div>

        {error && <div className="notice notice-error" role="alert">{error}</div>}

        <form className="data-form" onSubmit={(event) => void submit(event)}>
          <label>
            Transaction type
            <select
              value={type}
              onChange={(event) => {
                const nextType = event.target.value as CategoryType
                setType(nextType)
                setCategoryId('')
              }}
            >
              <option value="EXPENSE">Expense</option>
              <option value="INCOME">Income</option>
            </select>
          </label>
          <label>
            Amount (₹)
            <input
              type="text"
              inputMode="decimal"
              value={amount}
              onChange={(event) => setAmount(event.target.value)}
              placeholder="0.00"
              pattern="[0-9]+([.][0-9]{1,2})?"
              title="Enter an amount with at most two decimal places"
              required
            />
          </label>
          <label>
            Category
            <select
              value={categoryId}
              onChange={(event) => setCategoryId(event.target.value)}
              disabled={loadingCategories}
              required
            >
              <option value="">
                {loadingCategories ? 'Loading categories…' : 'Choose a category'}
              </option>
              {availableCategories.map((category) => (
                <option key={category.id} value={category.id}>
                  {category.name}{category.is_archived ? ' (Archived)' : ''}
                </option>
              ))}
            </select>
            {!loadingCategories && availableCategories.length === 0 && (
              <span className="field-hint">Create an active {type.toLowerCase()} category first.</span>
            )}
          </label>
          <label>
            Date
            <input
              type="date"
              value={date}
              onChange={(event) => setDate(event.target.value)}
              required
            />
          </label>
          <label className="form-span">
            Description
            <input
              type="text"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              maxLength={200}
              placeholder={type === 'EXPENSE' ? 'e.g. Weekly groceries' : 'e.g. Monthly salary'}
              required
            />
          </label>
          <label className="form-span">
            Notes <span className="optional-label">Optional</span>
            <textarea
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
              maxLength={5000}
              rows={3}
              placeholder="Add any useful details"
            />
          </label>
          <div className="modal-actions form-span">
            <button className="button button-secondary" type="button" onClick={onClose}>
              Cancel
            </button>
            <button
              className="button button-primary"
              type="submit"
              disabled={submitting || loadingCategories || availableCategories.length === 0}
            >
              {submitting ? 'Saving…' : editing ? 'Save changes' : 'Add transaction'}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}
