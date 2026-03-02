import { useState, useEffect } from 'react'

const STORAGE_KEY = 'portfolio_assets'

const CATEGORY_OPTIONS = [
  { value: 'stock', label: '株式' },
  { value: 'crypto', label: '仮想通貨' },
  { value: 'bond', label: '債券' },
  { value: 'realestate', label: '不動産' },
  { value: 'cash', label: '現金・預金' },
  { value: 'commodity', label: 'コモディティ' },
  { value: 'fund', label: '投資信託' },
  { value: 'other', label: 'その他' },
]

const CATEGORY_COLORS = {
  stock: '#6366f1',
  crypto: '#f59e0b',
  bond: '#10b981',
  realestate: '#ef4444',
  cash: '#3b82f6',
  commodity: '#8b5cf6',
  fund: '#ec4899',
  other: '#6b7280',
}

function loadAssets() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? JSON.parse(raw) : []
  } catch {
    return []
  }
}

function saveAssets(assets) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(assets))
}

export function usePortfolio() {
  const [assets, setAssets] = useState(loadAssets)

  useEffect(() => {
    saveAssets(assets)
  }, [assets])

  function addAsset(asset) {
    const newAsset = {
      ...asset,
      id: crypto.randomUUID(),
      createdAt: new Date().toISOString(),
    }
    setAssets(prev => [...prev, newAsset])
  }

  function updateAsset(id, updated) {
    setAssets(prev => prev.map(a => a.id === id ? { ...a, ...updated } : a))
  }

  function deleteAsset(id) {
    setAssets(prev => prev.filter(a => a.id !== id))
  }

  const totalValue = assets.reduce((sum, a) => sum + a.currentPrice * a.quantity, 0)
  const totalCost = assets.reduce((sum, a) => sum + a.purchasePrice * a.quantity, 0)
  const totalGainLoss = totalValue - totalCost
  const totalGainLossPct = totalCost > 0 ? (totalGainLoss / totalCost) * 100 : 0

  const byCategory = CATEGORY_OPTIONS
    .map(cat => {
      const catAssets = assets.filter(a => a.category === cat.value)
      const value = catAssets.reduce((s, a) => s + a.currentPrice * a.quantity, 0)
      return { ...cat, value, color: CATEGORY_COLORS[cat.value] }
    })
    .filter(c => c.value > 0)

  return {
    assets,
    addAsset,
    updateAsset,
    deleteAsset,
    totalValue,
    totalCost,
    totalGainLoss,
    totalGainLossPct,
    byCategory,
    CATEGORY_OPTIONS,
    CATEGORY_COLORS,
  }
}
