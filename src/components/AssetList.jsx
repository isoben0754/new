import React, { useState } from 'react'
import styles from './AssetList.module.css'

function fmt(num, currency = 'JPY') {
  if (currency === 'JPY') {
    return new Intl.NumberFormat('ja-JP', { style: 'currency', currency: 'JPY', maximumFractionDigits: 0 }).format(num)
  }
  return new Intl.NumberFormat('ja-JP', { maximumFractionDigits: 4 }).format(num) + ' ' + currency
}

function fmtNum(num) {
  return new Intl.NumberFormat('ja-JP', { maximumFractionDigits: 4 }).format(num)
}

export function AssetList({ assets, onDelete, onUpdate, CATEGORY_OPTIONS, CATEGORY_COLORS }) {
  const [editId, setEditId] = useState(null)
  const [editValues, setEditValues] = useState({})
  const [sortKey, setSortKey] = useState('name')
  const [sortDir, setSortDir] = useState('asc')
  const [filterCat, setFilterCat] = useState('all')

  function startEdit(asset) {
    setEditId(asset.id)
    setEditValues({
      currentPrice: asset.currentPrice,
      quantity: asset.quantity,
      memo: asset.memo || '',
    })
  }

  function saveEdit(id) {
    onUpdate(id, {
      currentPrice: parseFloat(editValues.currentPrice),
      quantity: parseFloat(editValues.quantity),
      memo: editValues.memo,
    })
    setEditId(null)
  }

  function handleSort(key) {
    if (sortKey === key) {
      setSortDir(d => d === 'asc' ? 'desc' : 'asc')
    } else {
      setSortKey(key)
      setSortDir('asc')
    }
  }

  const filtered = assets.filter(a => filterCat === 'all' || a.category === filterCat)

  const sorted = [...filtered].sort((a, b) => {
    let av, bv
    switch (sortKey) {
      case 'name': av = a.name; bv = b.name; break
      case 'value': av = a.currentPrice * a.quantity; bv = b.currentPrice * b.quantity; break
      case 'gainLoss': av = (a.currentPrice - a.purchasePrice) * a.quantity; bv = (b.currentPrice - b.purchasePrice) * b.quantity; break
      case 'gainLossPct':
        av = a.purchasePrice > 0 ? (a.currentPrice - a.purchasePrice) / a.purchasePrice : 0
        bv = b.purchasePrice > 0 ? (b.currentPrice - b.purchasePrice) / b.purchasePrice : 0
        break
      default: av = a.name; bv = b.name
    }
    if (typeof av === 'string') return sortDir === 'asc' ? av.localeCompare(bv) : bv.localeCompare(av)
    return sortDir === 'asc' ? av - bv : bv - av
  })

  const SortIcon = ({ k }) => {
    if (sortKey !== k) return <span className={styles.sortIcon}>↕</span>
    return <span className={styles.sortIcon}>{sortDir === 'asc' ? '↑' : '↓'}</span>
  }

  if (assets.length === 0) {
    return (
      <div className={styles.empty}>
        <div className={styles.emptyIcon}>📊</div>
        <p>まだ銘柄が登録されていません。</p>
        <p>上の「銘柄を追加」ボタンから追加してください。</p>
      </div>
    )
  }

  return (
    <div>
      <div className={styles.toolbar}>
        <div className={styles.filters}>
          <button
            className={`${styles.filterBtn} ${filterCat === 'all' ? styles.active : ''}`}
            onClick={() => setFilterCat('all')}
          >
            すべて
          </button>
          {CATEGORY_OPTIONS.map(c => {
            const hasAny = assets.some(a => a.category === c.value)
            if (!hasAny) return null
            return (
              <button
                key={c.value}
                className={`${styles.filterBtn} ${filterCat === c.value ? styles.active : ''}`}
                onClick={() => setFilterCat(c.value)}
                style={filterCat === c.value ? { borderColor: CATEGORY_COLORS[c.value], color: CATEGORY_COLORS[c.value] } : {}}
              >
                {c.label}
              </button>
            )
          })}
        </div>
      </div>

      <div className={styles.tableWrap}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th onClick={() => handleSort('name')} className={styles.sortable}>
                銘柄名 <SortIcon k="name" />
              </th>
              <th>カテゴリ</th>
              <th>数量</th>
              <th>取得単価</th>
              <th>現在単価</th>
              <th onClick={() => handleSort('value')} className={styles.sortable}>
                評価額 <SortIcon k="value" />
              </th>
              <th onClick={() => handleSort('gainLoss')} className={styles.sortable}>
                損益 <SortIcon k="gainLoss" />
              </th>
              <th onClick={() => handleSort('gainLossPct')} className={styles.sortable}>
                損益率 <SortIcon k="gainLossPct" />
              </th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map(asset => {
              const value = asset.currentPrice * asset.quantity
              const cost = asset.purchasePrice * asset.quantity
              const gl = value - cost
              const glPct = cost > 0 ? (gl / cost) * 100 : 0
              const isPos = gl >= 0
              const catLabel = CATEGORY_OPTIONS.find(c => c.value === asset.category)?.label || asset.category
              const catColor = CATEGORY_COLORS[asset.category] || '#6b7280'
              const isEditing = editId === asset.id

              return (
                <tr key={asset.id} className={styles.row}>
                  <td>
                    <div className={styles.assetName}>{asset.name}</div>
                    {asset.ticker && <div className={styles.ticker}>{asset.ticker}</div>}
                    {asset.memo && !isEditing && <div className={styles.memo}>{asset.memo}</div>}
                  </td>
                  <td>
                    <span className={styles.catBadge} style={{ background: catColor + '22', color: catColor, borderColor: catColor + '44' }}>
                      {catLabel}
                    </span>
                  </td>
                  <td>
                    {isEditing ? (
                      <input
                        className={styles.editInput}
                        type="number"
                        value={editValues.quantity}
                        min="0"
                        step="any"
                        onChange={e => setEditValues(v => ({ ...v, quantity: e.target.value }))}
                      />
                    ) : fmtNum(asset.quantity)}
                  </td>
                  <td className={styles.num}>{fmt(asset.purchasePrice, asset.currency)}</td>
                  <td>
                    {isEditing ? (
                      <input
                        className={styles.editInput}
                        type="number"
                        value={editValues.currentPrice}
                        min="0"
                        step="any"
                        onChange={e => setEditValues(v => ({ ...v, currentPrice: e.target.value }))}
                      />
                    ) : <span className={styles.num}>{fmt(asset.currentPrice, asset.currency)}</span>}
                  </td>
                  <td className={styles.num}>{fmt(value)}</td>
                  <td className={isPos ? styles.pos : styles.neg}>
                    {isPos ? '+' : ''}{fmt(gl)}
                  </td>
                  <td className={isPos ? styles.pos : styles.neg}>
                    {isPos ? '+' : ''}{glPct.toFixed(2)}%
                  </td>
                  <td>
                    {isEditing ? (
                      <div className={styles.editActions}>
                        <input
                          className={styles.editInput}
                          placeholder="メモ"
                          value={editValues.memo}
                          onChange={e => setEditValues(v => ({ ...v, memo: e.target.value }))}
                        />
                        <button className={styles.saveBtn} onClick={() => saveEdit(asset.id)}>保存</button>
                        <button className={styles.cancelBtn} onClick={() => setEditId(null)}>✕</button>
                      </div>
                    ) : (
                      <div className={styles.actions}>
                        <button className={styles.editBtn} onClick={() => startEdit(asset)} title="編集">✏️</button>
                        <button className={styles.deleteBtn} onClick={() => onDelete(asset.id)} title="削除">🗑️</button>
                      </div>
                    )}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
