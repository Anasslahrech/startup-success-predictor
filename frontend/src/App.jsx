import { useState } from 'react'
import PredictionForm from './components/PredictionForm'
import ResultCard from './components/ResultCard'
import ShapChart from './components/ShapChart'
import NerExplorer from './components/NerExplorer'
import DatasetAnalysis from './components/DatasetAnalysis'
import CompareStartups from './components/CompareStartups'
import AdminFaceAuth from './components/AdminFaceAuth'
import HistoriquePredictions from './components/HistoriquePredictions'
import AdminDashboard from './components/AdminDashboard'
import { predictSuccess } from './api/predict'

const PROTECTED_TABS = [
  { id: 'prediction', label: 'Volet 2 — Prédiction ML' },
  { id: 'historique', label: 'Historique' },
  { id: 'comparer', label: 'Comparer' },
  { id: 'analyse', label: 'Analyse du dataset' },
  { id: 'nlp', label: 'Volet 1 — NLP / NER' },
  { id: 'admin', label: '⚙️ Admin' },
]

const API_BASE = import.meta.env?.VITE_API_URL || 'http://localhost:8000'

function formatTimestamp() {
  return new Date().toLocaleTimeString('fr-MA', {
    hour: '2-digit', minute: '2-digit', second: '2-digit',
  })
}

export default function App() {
  const [activeTab, setActiveTab] = useState('prediction')
  const [result, setResult] = useState(null)
  const [lastPayload, setLastPayload] = useState(null)
  const [loading, setLoading] = useState(false)
  const [pdfLoading, setPdfLoading] = useState(false)
  const [error, setError] = useState(null)
  const [historique, setHistorique] = useState([])
  const [formKey, setFormKey] = useState(0)
  const [reloadPayload, setReloadPayload] = useState(null)
  const [adminToken, setAdminToken] = useState(
    () => localStorage.getItem('admin_token') || null
  )

  const isAuthenticated = !!adminToken

  async function handleSubmit(payload) {
    setLoading(true)
    setError(null)
    try {
      const data = await predictSuccess(payload)
      setResult(data)
      setLastPayload(payload)
      setHistorique((prev) => [
        ...prev,
        { id: Date.now(), payload, result: data, timestamp: formatTimestamp() },
      ])
    } catch {
      setError("Erreur lors de l'appel à l'API. Vérifie que le backend tourne sur le port 8000.")
    } finally {
      setLoading(false)
    }
  }

  async function handleDownloadPdf() {
    if (!lastPayload) return
    setPdfLoading(true)
    try {
      const res = await fetch(`${API_BASE}/api/predict/pdf`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(lastPayload),
      })
      if (!res.ok) throw new Error()
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `rapport_prediction_${Date.now()}.pdf`
      a.click()
      URL.revokeObjectURL(url)
    } catch {
      setError("Impossible de générer le PDF.")
    } finally {
      setPdfLoading(false)
    }
  }

  function handleReload(payload) {
    setReloadPayload(payload)
    setFormKey((k) => k + 1)
    setResult(null)
    setError(null)
    setActiveTab('prediction')
  }

  function handleLoginSuccess(token) {
    setAdminToken(token)
    localStorage.setItem('admin_token', token)
    setActiveTab('prediction')
  }

  function handleLogout() {
    setAdminToken(null)
    localStorage.removeItem('admin_token')
  }

  if (!isAuthenticated) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-950 to-slate-900 flex flex-col items-center justify-center px-6">
        <div className="w-full max-w-md space-y-8">
          <div className="text-center">
            <div className="inline-flex items-center gap-2 bg-white/10 rounded-full px-4 py-1.5 mb-6">
              <span className="w-2 h-2 rounded-full bg-blue-400 animate-pulse" />
              <span className="text-blue-300 text-xs font-medium tracking-wide uppercase">PFE — Recherche IA · ISMAGI</span>
            </div>
            <h1 className="text-white font-display text-4xl font-bold mb-3 leading-tight">
              Prédiction du succès<br />des startups marocaines
            </h1>
            <p className="text-white/50 text-sm">
              Accès réservé — authentification par reconnaissance faciale
            </p>
          </div>
          <AdminFaceAuth onLoginSuccess={handleLoginSuccess} />
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-950 to-slate-900 text-white">

      <header className="max-w-5xl mx-auto px-6 pt-10 pb-6">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 bg-white/10 rounded-full px-3 py-1 mb-3">
              <span className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-pulse" />
              <span className="text-blue-300 text-xs font-medium tracking-wide uppercase">PFE — Recherche IA · ISMAGI</span>
            </div>
            <h1 className="font-display text-3xl font-bold text-white leading-tight">
              Prédiction du succès des startups marocaines
            </h1>
            <p className="text-white/50 mt-2 text-sm">
              RandomForest · spaCy NER · 176 startups réelles · Reconnaissance faciale
            </p>
          </div>
          <button
            onClick={handleLogout}
            className="shrink-0 mt-1 text-xs text-white/30 hover:text-red-400 transition-colors border border-white/10 rounded-lg px-3 py-1.5 whitespace-nowrap hover:border-red-400/30"
          >
            🔒 Déconnexion
          </button>
        </div>
      </header>

      <nav className="max-w-5xl mx-auto px-6 pb-6">
        <div className="flex gap-1 border-b border-white/10 flex-wrap">
          {PROTECTED_TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`text-sm font-medium px-4 py-2.5 border-b-2 transition-all relative ${
                activeTab === tab.id
                  ? 'border-blue-400 text-blue-300'
                  : 'border-transparent text-white/40 hover:text-white/70'
              }`}
            >
              {tab.label}
              {tab.id === 'historique' && historique.length > 0 && (
                <span className="ml-1.5 text-xs bg-blue-500 text-white rounded-full px-1.5 py-0.5 font-medium">
                  {historique.length}
                </span>
              )}
            </button>
          ))}
        </div>
      </nav>

      <main className="max-w-5xl mx-auto px-6 pb-16">

        {activeTab === 'prediction' && (
          <div className="grid gap-6 md:grid-cols-2">
            <div className="bg-white/5 backdrop-blur rounded-2xl border border-white/10 overflow-hidden">
              <PredictionForm
                key={formKey}
                onSubmit={handleSubmit}
                loading={loading}
                initialValues={reloadPayload}
                dark
              />
            </div>
            <div className="space-y-4">
              {error && (
                <div className="bg-red-500/10 border border-red-500/20 rounded-2xl p-4 text-red-300 text-sm">
                  {error}
                </div>
              )}
              {result && (
                <>
                  <ResultCard
                    probabilite={result.probabilite_succes}
                    tailleEchantillon={result.taille_echantillon}
                    avertissements={result.avertissements_distribution}
                    dark
                  />
                  <button
                    onClick={handleDownloadPdf}
                    disabled={pdfLoading}
                    className="w-full bg-white/5 border border-white/10 text-white/70 font-medium rounded-2xl py-3 text-sm hover:bg-white/10 hover:text-white transition-all disabled:opacity-40 flex items-center justify-center gap-2"
                  >
                    {pdfLoading ? 'Génération…' : '↓ Télécharger le rapport PDF'}
                  </button>
                  <div className="bg-white/5 backdrop-blur rounded-2xl border border-white/10 p-4">
                    <ShapChart shapValues={result.shap_values} dark />
                  </div>
                </>
              )}
              {!result && !error && (
                <div className="bg-white/5 rounded-2xl border border-white/10 p-8 text-white/30 text-sm text-center h-full flex items-center justify-center">
                  Remplis le formulaire pour voir la prédiction.
                </div>
              )}
            </div>
          </div>
        )}

        {activeTab === 'historique' && (
          <HistoriquePredictions
            historique={historique}
            onReload={handleReload}
            onClear={() => setHistorique([])}
            dark
          />
        )}
        {activeTab === 'comparer' && <CompareStartups dark />}
        {activeTab === 'analyse' && <DatasetAnalysis dark />}
        {activeTab === 'nlp' && <NerExplorer dark />}
        {activeTab === 'admin' && <AdminDashboard token={adminToken} />}
      </main>
    </div>
  )
}
