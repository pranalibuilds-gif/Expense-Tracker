import { LockKeyhole, Plus, Tag, Tags, X } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'

import { categoriesApi } from '../api/categories'
import { getApiErrorMessage } from '../api/client'
import type { Category, CategoryCreatePayload, CategoryType } from '../types/api'

interface CategoryEditorProps {
  category?: Category | null
  onClose: () => void
  onSaved: () => void
}

function CategoryEditor({ category, onClose, onSaved }: CategoryEditorProps) {
  const [name, setName] = useState(category?.name ?? '')
  const [type, setType] = useState<CategoryType>(category?.type ?? 'EXPENSE')
  const [color, setColor] = useState(category?.color ?? '#46bd7c')
  const [icon, setIcon] = useState(category?.icon ?? 'tag')
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape' && !saving) onClose()
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [onClose, saving])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)
    setError(null)
    const payload: CategoryCreatePayload = { name: name.trim(), type, color, icon: icon.trim() || 'tag' }
    try {
      if (category) await categoriesApi.update(category.id, { name: payload.name, color, icon: payload.icon })
      else await categoriesApi.create(payload)
      onSaved()
    } catch (cause) {
      setError(getApiErrorMessage(cause))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={(event) => {
      if (event.target === event.currentTarget && !saving) onClose()
    }}>
      <section className="modal-card modal-card-narrow" role="dialog" aria-modal="true" aria-labelledby="category-editor-title">
        <div className="modal-heading">
          <div><p className="eyebrow">{category ? 'REFINE YOUR LABEL' : 'MAKE IT YOURS'}</p><h2 id="category-editor-title">{category ? 'Edit category' : 'Create category'}</h2></div>
          <button type="button" className="icon-button" onClick={onClose} aria-label="Close dialog"><X size={18} /></button>
        </div>
        {error && <div className="notice notice-error" role="alert">{error}</div>}
        <form className="data-form single-column" onSubmit={(event) => void submit(event)}>
          <label>
            Category name
            <input autoFocus value={name} onChange={(event) => setName(event.target.value)} maxLength={100} required />
          </label>
          {!category && (
            <label>
              Category type
              <select value={type} onChange={(event) => setType(event.target.value as CategoryType)}>
                <option value="EXPENSE">Expense</option>
                <option value="INCOME">Income</option>
              </select>
            </label>
          )}
          <label>
            Icon name
            <input value={icon} onChange={(event) => setIcon(event.target.value)} maxLength={50} placeholder="tag" />
          </label>
          <label>
            Category color
            <span className="color-control">
              <input aria-label="Category color" type="color" value={color} onChange={(event) => setColor(event.target.value)} />
              <span>{color.toUpperCase()}</span>
            </span>
          </label>
          <div className="modal-actions">
            <button type="button" className="button button-secondary" onClick={onClose}>Cancel</button>
            <button className="button button-primary" type="submit" disabled={saving}>{saving ? 'Saving…' : category ? 'Save changes' : 'Create category'}</button>
          </div>
        </form>
      </section>
    </div>
  )
}

export default function CategoriesPage() {
  const [categories, setCategories] = useState<Category[] | null>(null)
  const [revision, setRevision] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const [editorOpen, setEditorOpen] = useState(false)
  const [editing, setEditing] = useState<Category | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    categoriesApi.list(true)
      .then((result) => {
        if (active) setCategories(result)
      })
      .catch((cause: unknown) => {
        if (active) {
          setCategories([])
          setError(getApiErrorMessage(cause))
        }
      })
    return () => {
      active = false
    }
  }, [revision])

  const loading = categories === null
  const systemCategories = (categories ?? []).filter((category) => category.is_system)
  const customCategories = (categories ?? []).filter((category) => !category.is_system)

  async function toggleArchive(category: Category) {
    setBusyId(category.id)
    setError(null)
    try {
      await categoriesApi.archive(category.id, !category.is_archived)
      setRevision((value) => value + 1)
    } catch (cause) {
      setError(getApiErrorMessage(cause))
    } finally {
      setBusyId(null)
    }
  }

  async function deleteCategory(category: Category) {
    if (!window.confirm(`Delete “${category.name}”? Categories with transactions must be archived instead.`)) return
    setBusyId(category.id)
    setError(null)
    try {
      await categoriesApi.remove(category.id)
      setRevision((value) => value + 1)
    } catch (cause) {
      const message = getApiErrorMessage(cause)
      setError(message.toLowerCase().includes('archive')
        ? `${message}. Use Archive to preserve existing transactions.`
        : message)
    } finally {
      setBusyId(null)
    }
  }

  function openEditor(category?: Category) {
    setEditing(category ?? null)
    setEditorOpen(true)
  }

  function CategoryCard({ category, system = false }: { category: Category; system?: boolean }) {
    return (
      <article className={`category-card${category.is_archived ? ' archived' : ''}`}>
        <span className="category-color-mark" style={{ backgroundColor: category.color }}><Tag size={17} /></span>
        <div className="category-card-copy">
          <div className="category-name-line">
            <strong>{category.name}</strong>
            {system ? <span className="system-badge"><LockKeyhole size={11} /> System</span>
              : category.is_archived ? <span className="archived-badge">Archived</span> : null}
          </div>
          <span>{category.type === 'INCOME' ? 'Income' : 'Expense'} · {category.icon}</span>
        </div>
        {!system && (
          <div className="category-card-actions">
            <button className="text-button" type="button" onClick={() => openEditor(category)}>Edit</button>
            <button
              className="text-button"
              type="button"
              disabled={busyId === category.id}
              onClick={() => void toggleArchive(category)}
            >
              {busyId === category.id ? 'Saving…' : category.is_archived ? 'Unarchive' : 'Archive'}
            </button>
            <button
              className="text-button danger-text"
              type="button"
              disabled={busyId === category.id}
              onClick={() => void deleteCategory(category)}
            >
              Delete
            </button>
          </div>
        )}
      </article>
    )
  }

  return (
    <section className="page-stack">
      <div className="page-heading">
        <div>
          <p className="eyebrow">MAKE IT YOURS</p>
          <h1>Categories</h1>
          <p className="page-description">Organize income and expenses with shared and custom labels.</p>
        </div>
        <button className="button button-primary" type="button" onClick={() => openEditor()}>
          <Plus size={16} /> Create category
        </button>
      </div>

      {error && <div className="notice notice-error" role="alert">{error}</div>}
      {loading ? (
        <div className="category-grid" aria-label="Loading categories">
          {Array.from({ length: 4 }, (_, index) => <div className="category-card skeleton-card" key={index}><span /></div>)}
        </div>
      ) : (
        <>
          <section className="category-section">
            <div className="section-title">
              <div><span className="section-icon system"><LockKeyhole size={16} /></span><div><h2>System defaults</h2><p>Shared categories available to everyone</p></div></div>
              <span className="count-badge">{systemCategories.length}</span>
            </div>
            {systemCategories.length ? (
              <div className="category-grid">{systemCategories.map((category) => <CategoryCard key={category.id} category={category} system />)}</div>
            ) : <div className="panel subtle-empty">System categories are currently unavailable.</div>}
          </section>

          <section className="category-section">
            <div className="section-title">
              <div><span className="section-icon custom"><Tags size={16} /></span><div><h2>Your categories</h2><p>Create custom labels for your personal ledger</p></div></div>
              <button className="text-button" type="button" onClick={() => openEditor()}><Plus size={14} /> Add custom</button>
            </div>
            {customCategories.length ? (
              <div className="category-grid">{customCategories.map((category) => <CategoryCard key={category.id} category={category} />)}</div>
            ) : (
              <div className="panel category-empty">
                <span className="empty-icon"><Tags size={20} /></span>
                <div><strong>No custom categories yet</strong><p>Create a category that fits the way you organize your finances.</p></div>
                <button className="button button-secondary" type="button" onClick={() => openEditor()}>Create category</button>
              </div>
            )}
          </section>
        </>
      )}

      {editorOpen && (
        <CategoryEditor
          category={editing}
          onClose={() => setEditorOpen(false)}
          onSaved={() => {
            setEditorOpen(false)
            setRevision((value) => value + 1)
          }}
        />
      )}
    </section>
  )
}
