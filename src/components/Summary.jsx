import React from 'react'
import styles from './Summary.module.css'

function fmt(num) {
  return new Intl.NumberFormat('ja-JP', { style: 'currency', currency: 'JPY', maximumFractionDigits: 0 }).format(num)
}

export function Summary({ totalValue, totalCost, totalGainLoss, totalGainLossPct, assetCount }) {
  const isPositive = totalGainLoss >= 0

  return (
    <div className={styles.grid}>
      <div className={styles.card}>
        <div className={styles.label}>総資産評価額</div>
        <div className={styles.value}>{fmt(totalValue)}</div>
      </div>
      <div className={styles.card}>
        <div className={styles.label}>総取得金額</div>
        <div className={styles.value}>{fmt(totalCost)}</div>
      </div>
      <div className={`${styles.card} ${isPositive ? styles.positive : styles.negative}`}>
        <div className={styles.label}>損益</div>
        <div className={styles.value}>
          {isPositive ? '+' : ''}{fmt(totalGainLoss)}
        </div>
        <div className={styles.pct}>
          {isPositive ? '▲' : '▼'} {Math.abs(totalGainLossPct).toFixed(2)}%
        </div>
      </div>
      <div className={styles.card}>
        <div className={styles.label}>保有銘柄数</div>
        <div className={styles.value}>{assetCount}<span className={styles.unit}>銘柄</span></div>
      </div>
    </div>
  )
}
