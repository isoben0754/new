import React, { useState } from 'react'
import styles from './AssetForm.module.css'

const EMPTY = {
  name: '',
  ticker: '',
  category: 'stock',
  quantity: '',
  purchasePrice: '',
  currentPrice: '',
  currency: 'JPY',
  memo: '',
}

export function AssetForm({ onAdd, CATEGORY_OPTIONS }) {
  const [form, setForm] = useState(EMPTY)
  const [open, setOpen] = useState(false)

  function handleChange(e) {
    const { name, value } = e.target
    setForm(prev => ({ ...prev, [name]: value }))
  }

  function handleSubmit(e) {
    e.preventDefault()
    if (!form.name || !form.quantity || !form.purchasePrice || !form.currentPrice) return
    onAdd({
      ...form,
      quantity: parseFloat(form.quantity),
      purchasePrice: parseFloat(form.purchasePrice),
      currentPrice: parseFloat(form.currentPrice),
    })
    setForm(EMPTY)
    setOpen(false)
  }

  if (!open) {
    return (
      <button className={styles.addBtn} onClick={() => setOpen(true)}>
        <span>＋</span> 銘柄を追加
      </button>
    )
  }

  return (
    <div className={styles.overlay}>
      <div className={styles.modal}>
        <div className={styles.header}>
          <h2>銘柄を追加</h2>
          <button className={styles.close} onClick={() => setOpen(false)}>✕</button>
        </div>
        <form onSubmit={handleSubmit} className={styles.form}>
          <div className={styles.row}>
            <label className={styles.field}>
              <span>銘柄名 <em>*</em></span>
              <input
                name="name"
                value={form.name}
                onChange={handleChange}
                placeholder="例: トヨタ自動車"
                required
              />
            </label>
            <label className={styles.field}>
              <span>ティッカー / コード</span>
              <input
                name="ticker"
                value={form.ticker}
                onChange={handleChange}
                placeholder="例: 7203"
              />
            </label>
          </div>
          <div className={styles.row}>
            <label className={styles.field}>
              <span>カテゴリ <em>*</em></span>
              <select name="category" value={form.category} onChange={handleChange}>
                {CATEGORY_OPTIONS.map(c => (
                  <option key={c.value} value={c.value}>{c.label}</option>
                ))}
              </select>
            </label>
            <label className={styles.field}>
              <span>通貨</span>
              <select name="currency" value={form.currency} onChange={handleChange}>
                <option value="JPY">JPY (円)</option>
                <option value="USD">USD (ドル)</option>
                <option value="EUR">EUR (ユーロ)</option>
                <option value="BTC">BTC</option>
              </select>
            </label>
          </div>
          <div className={styles.row}>
            <label className={styles.field}>
              <span>保有数量 <em>*</em></span>
              <input
                type="number"
                name="quantity"
                value={form.quantity}
                onChange={handleChange}
                placeholder="0"
                min="0"
                step="any"
                required
              />
            </label>
            <label className={styles.field}>
              <span>取得単価 <em>*</em></span>
              <input
                type="number"
                name="purchasePrice"
                value={form.purchasePrice}
                onChange={handleChange}
                placeholder="0"
                min="0"
                step="any"
                required
              />
            </label>
            <label className={styles.field}>
              <span>現在単価 <em>*</em></span>
              <input
                type="number"
                name="currentPrice"
                value={form.currentPrice}
                onChange={handleChange}
                placeholder="0"
                min="0"
                step="any"
                required
              />
            </label>
          </div>
          <label className={styles.field}>
            <span>メモ</span>
            <input
              name="memo"
              value={form.memo}
              onChange={handleChange}
              placeholder="任意のメモ"
            />
          </label>
          <div className={styles.actions}>
            <button type="button" className={styles.cancel} onClick={() => setOpen(false)}>
              キャンセル
            </button>
            <button type="submit" className={styles.submit}>
              追加する
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
