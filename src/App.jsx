import React, { useState } from 'react'
import { usePortfolio } from './hooks/usePortfolio'
import { Summary } from './components/Summary'
import { AssetForm } from './components/AssetForm'
import { AssetList } from './components/AssetList'
import { PortfolioChart } from './components/PortfolioChart'
import styles from './App.module.css'

export default function App() {
  const {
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
  } = usePortfolio()

  const [activeTab, setActiveTab] = useState('dashboard')

  return (
    <div className={styles.app}>
      <header className={styles.header}>
        <div className={styles.headerInner}>
          <div className={styles.logo}>
            <span className={styles.logoIcon}>📈</span>
            <span>資産ポートフォリオ管理</span>
          </div>
          <nav className={styles.nav}>
            <button
              className={`${styles.navBtn} ${activeTab === 'dashboard' ? styles.navActive : ''}`}
              onClick={() => setActiveTab('dashboard')}
            >
              ダッシュボード
            </button>
            <button
              className={`${styles.navBtn} ${activeTab === 'assets' ? styles.navActive : ''}`}
              onClick={() => setActiveTab('assets')}
            >
              銘柄一覧
            </button>
          </nav>
        </div>
      </header>

      <main className={styles.main}>
        <Summary
          totalValue={totalValue}
          totalCost={totalCost}
          totalGainLoss={totalGainLoss}
          totalGainLossPct={totalGainLossPct}
          assetCount={assets.length}
        />

        {activeTab === 'dashboard' && (
          <>
            <PortfolioChart
              byCategory={byCategory}
              assets={assets}
              CATEGORY_OPTIONS={CATEGORY_OPTIONS}
              CATEGORY_COLORS={CATEGORY_COLORS}
            />
            <div className={styles.sectionHeader}>
              <h2 className={styles.sectionTitle}>保有銘柄</h2>
            </div>
            <AssetForm onAdd={addAsset} CATEGORY_OPTIONS={CATEGORY_OPTIONS} />
            <AssetList
              assets={assets}
              onDelete={deleteAsset}
              onUpdate={updateAsset}
              CATEGORY_OPTIONS={CATEGORY_OPTIONS}
              CATEGORY_COLORS={CATEGORY_COLORS}
            />
          </>
        )}

        {activeTab === 'assets' && (
          <>
            <div className={styles.sectionHeader}>
              <h2 className={styles.sectionTitle}>銘柄一覧</h2>
            </div>
            <AssetForm onAdd={addAsset} CATEGORY_OPTIONS={CATEGORY_OPTIONS} />
            <AssetList
              assets={assets}
              onDelete={deleteAsset}
              onUpdate={updateAsset}
              CATEGORY_OPTIONS={CATEGORY_OPTIONS}
              CATEGORY_COLORS={CATEGORY_COLORS}
            />
          </>
        )}
      </main>

      <footer className={styles.footer}>
        <p>データはブラウザのローカルストレージに保存されます。</p>
      </footer>
    </div>
  )
}
