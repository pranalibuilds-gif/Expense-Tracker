import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from 'chart.js'
import { Bar, Doughnut } from 'react-chartjs-2'

import type { DashboardAnalytics } from '../types/api'
import { formatPaiseToINR } from '../utils/currency'

ChartJS.register(ArcElement, BarElement, CategoryScale, LinearScale, Tooltip, Legend)

function monthLabel(value: string): string {
  const [year, month] = value.split('-').map(Number)
  return new Date(year, month - 1, 1).toLocaleDateString('en-IN', { month: 'short' })
}

export default function DashboardCharts({
  dashboard,
  spent,
}: {
  dashboard: DashboardAnalytics
  spent: number
}) {
  const doughnutData = {
    labels: dashboard.category_breakdown.map((item) => item.name),
    datasets: [{
      data: dashboard.category_breakdown.map((item) => item.total_spent_paise),
      backgroundColor: dashboard.category_breakdown.map((item) => item.color),
      borderColor: '#0e141c',
      borderWidth: 4,
      hoverOffset: 5,
    }],
  }
  const trendData = {
    labels: dashboard.six_month_trend.map((item) => monthLabel(item.month)),
    datasets: [
      {
        label: 'Income',
        data: dashboard.six_month_trend.map((item) => item.income_paise),
        backgroundColor: '#4bc184',
        borderRadius: 4,
      },
      {
        label: 'Expenses',
        data: dashboard.six_month_trend.map((item) => item.expense_paise),
        backgroundColor: '#e18a72',
        borderRadius: 4,
      },
    ],
  }

  return (
    <div className="dashboard-chart-grid">
      <article className="panel chart-panel">
        <div className="panel-heading">
          <div><p className="eyebrow">WHERE IT GOES</p><h2>Spending by category</h2></div>
          <span className="panel-caption">{dashboard.month}</span>
        </div>
        {dashboard.category_breakdown.length === 0 ? (
          <div className="chart-empty">No expenses recorded for this month yet.</div>
        ) : (
          <div className="doughnut-layout">
            <div className="doughnut-wrap">
              <Doughnut
                data={doughnutData}
                options={{
                  maintainAspectRatio: false,
                  cutout: '70%',
                  plugins: { legend: { display: false } },
                }}
              />
              <div className="doughnut-center">
                <span>Total spent</span>
                <strong>{formatPaiseToINR(spent)}</strong>
              </div>
            </div>
            <ul className="category-legend">
              {dashboard.category_breakdown.map((item) => (
                <li key={item.category_id}>
                  <span className="legend-dot" style={{ backgroundColor: item.color }} />
                  <span className="legend-name">{item.name}</span>
                  <strong>{formatPaiseToINR(item.total_spent_paise)}</strong>
                </li>
              ))}
            </ul>
          </div>
        )}
      </article>
      <article className="panel chart-panel">
        <div className="panel-heading">
          <div><p className="eyebrow">CASH FLOW</p><h2>Six-month trend</h2></div>
          <span className="panel-caption">Income vs. expenses</span>
        </div>
        {!dashboard.six_month_trend.some((item) => item.income_paise || item.expense_paise) ? (
          <div className="chart-empty">Your six-month trend will appear when you add transactions.</div>
        ) : (
          <div className="bar-chart-wrap">
            <Bar
              data={trendData}
              options={{
                maintainAspectRatio: false,
                responsive: true,
                plugins: {
                  legend: { position: 'bottom', labels: { color: '#9aa8b8', usePointStyle: true, boxWidth: 7 } },
                  tooltip: {
                    callbacks: { label: (context) => `${context.dataset.label}: ${formatPaiseToINR(Number(context.raw))}` },
                  },
                },
                scales: {
                  x: { grid: { display: false }, ticks: { color: '#8290a1' } },
                  y: {
                    beginAtZero: true,
                    grid: { color: '#202b36' },
                    ticks: {
                      color: '#8290a1',
                      callback: (value) => {
                        const rupees = Number(value) / 100
                        return `₹${rupees >= 100000 ? `${(rupees / 100000).toFixed(0)}L` : rupees >= 1000 ? `${(rupees / 1000).toFixed(0)}k` : rupees}`
                      },
                    },
                  },
                },
              }}
            />
          </div>
        )}
      </article>
    </div>
  )
}
