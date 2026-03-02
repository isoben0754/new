import React from 'react'
import {
  PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
} from 'recharts'
import styles from './PortfolioChart.module.css'

function fmtJPY(val) {
  return new Intl.NumberFormat('ja-JP', { style: 'currency', currency: 'JPY', maximumFractionDigits: 0 }).format(val)
}

const CustomTooltipPie = ({ active, payload }) => {
  if (!active || !payload?.length) return null
  const { name, value, payload: p } = payload[0]
  const total = p.total
  const pct = total > 0 ? (value / total * 100).toFixed(1) : 0
  return (
    <div className={styles.tooltip}>
      <div className={styles.tooltipLabel}>{name}</div>
      <div className={styles.tooltipValue}>{fmtJPY(value)}</div>
      <div className={styles.tooltipPct}>{pct}%</div>
    </div>
  )
}

const CustomTooltipBar = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div className={styles.tooltip}>
      <div className={styles.tooltipLabel}>{label}</div>
      {payload.map(p => (
        <div key={p.dataKey} style={{ color: p.color }}>
          {p.name}: {fmtJPY(p.value)}
        </div>
      ))}
    </div>
  )
}

export function PortfolioChart({ byCategory, assets, CATEGORY_OPTIONS, CATEGORY_COLORS }) {
  const totalValue = byCategory.reduce((s, c) => s + c.value, 0)

  const pieData = byCategory.map(c => ({
    name: c.label,
    value: c.value,
    color: c.color,
    total: totalValue,
  }))

  const barData = assets
    .map(a => ({
      name: a.name.length > 8 ? a.name.slice(0, 8) + '…' : a.name,
      fullName: a.name,
      取得金額: a.purchasePrice * a.quantity,
      評価額: a.currentPrice * a.quantity,
      color: CATEGORY_COLORS[a.category] || '#6b7280',
    }))
    .sort((a, b) => b.評価額 - a.評価額)
    .slice(0, 10)

  if (assets.length === 0) return null

  return (
    <div className={styles.wrapper}>
      <div className={styles.charts}>
        <div className={styles.chartCard}>
          <h3 className={styles.chartTitle}>カテゴリ別配分</h3>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={pieData}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                outerRadius={110}
                innerRadius={55}
                paddingAngle={2}
              >
                {pieData.map((entry, i) => (
                  <Cell key={i} fill={entry.color} stroke="transparent" />
                ))}
              </Pie>
              <Tooltip content={<CustomTooltipPie />} />
              <Legend
                formatter={(value) => <span style={{ color: '#94a3b8', fontSize: 13 }}>{value}</span>}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className={styles.chartCard}>
          <h3 className={styles.chartTitle}>銘柄別 取得金額 vs 評価額（上位10）</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={barData} margin={{ top: 8, right: 8, bottom: 0, left: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2d3148" vertical={false} />
              <XAxis dataKey="name" tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: '#64748b', fontSize: 11 }} axisLine={false} tickLine={false}
                tickFormatter={v => v >= 1000000 ? (v / 1000000).toFixed(1) + 'M' : v >= 1000 ? (v / 1000).toFixed(0) + 'K' : v}
              />
              <Tooltip content={<CustomTooltipBar />} />
              <Legend formatter={(value) => <span style={{ color: '#94a3b8', fontSize: 13 }}>{value}</span>} />
              <Bar dataKey="取得金額" fill="#475569" radius={[4, 4, 0, 0]} />
              <Bar dataKey="評価額" fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className={styles.breakdown}>
        {byCategory.map(c => (
          <div key={c.value} className={styles.breakdownRow}>
            <div className={styles.breakdownDot} style={{ background: c.color }} />
            <div className={styles.breakdownLabel}>{c.label}</div>
            <div className={styles.breakdownBar}>
              <div
                className={styles.breakdownFill}
                style={{ width: `${totalValue > 0 ? (c.value / totalValue) * 100 : 0}%`, background: c.color }}
              />
            </div>
            <div className={styles.breakdownPct}>
              {totalValue > 0 ? (c.value / totalValue * 100).toFixed(1) : 0}%
            </div>
            <div className={styles.breakdownValue}>{fmtJPY(c.value)}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
