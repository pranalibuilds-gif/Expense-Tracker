import {
  ChartNoAxesCombined,
  LogOut,
  ReceiptText,
  Tags,
  WalletCards,
} from 'lucide-react'
import { NavLink, Outlet } from 'react-router-dom'

import { useAuth } from '../context/authContextValue'

const navigation = [
  { to: '/dashboard', label: 'Dashboard', icon: ChartNoAxesCombined },
  { to: '/transactions', label: 'Transactions', icon: ReceiptText },
  { to: '/categories', label: 'Categories', icon: Tags },
]

export default function AppLayout() {
  const { user, logout } = useAuth()

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <NavLink className="brand-mark" to="/dashboard" aria-label="Pocket Ledger home">
          <span className="brand-icon"><WalletCards size={21} /></span>
          <span>Pocket Ledger</span>
        </NavLink>

        <div className="nav-section-label">WORKSPACE</div>
        <nav className="side-nav" aria-label="Main navigation">
          {navigation.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) => `nav-link${isActive ? ' nav-link-active' : ''}`}
            >
              <Icon size={18} strokeWidth={1.8} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="privacy-card">
            <span className="privacy-indicator" />
            <div>
              <strong>Private by default</strong>
              <span>Your data stays yours</span>
            </div>
          </div>
          <div className="profile-row">
            <span className="avatar">{user?.full_name.slice(0, 1).toUpperCase() ?? 'U'}</span>
            <span className="profile-copy">
              <strong>{user?.full_name ?? 'Your account'}</strong>
              <span>{user?.email}</span>
            </span>
            <button
              className="icon-button"
              type="button"
              onClick={() => void logout()}
              aria-label="Sign out"
              title="Sign out"
            >
              <LogOut size={17} />
            </button>
          </div>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div className="mobile-brand">
            <span className="brand-icon"><WalletCards size={19} /></span>
            <strong>Pocket Ledger</strong>
          </div>
          <span className="topbar-caption">PERSONAL FINANCE</span>
          <div className="topbar-user">
            <span className="status-dot" />
            <span>{user?.full_name}</span>
          </div>
        </header>

        <nav className="mobile-nav" aria-label="Main navigation">
          {navigation.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) => `mobile-nav-link${isActive ? ' active' : ''}`}
            >
              <Icon size={17} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <main className="main-content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
