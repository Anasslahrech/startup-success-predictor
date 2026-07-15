import { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'

const API_BASE = import.meta.env?.VITE_API_URL || 'http://localhost:8000'

const SECTEUR_SHORT = {
  adtech_martech: 'Adtech',
  cleantech_greentech: 'Cleantech',
  entertainment_mediatech: 'Entertainment',
  fintech_assurtech: 'Fintech',
  foodtech_agritech: 'Foodtech',
  healthtech_biotech_medtech: 'Healthtech',
  hr_worktech_edtech: 'RH/Edtech',
  legaltech: 'Legaltech',
  mobility_logistics_proptech: 'Mobilité',
  retailtech_e_commerce: 'Retailtech',
  sportech: 'Sportech',
  telecom_iot_cloud: 'Télécom',
  traveltech_spacetech: 'Traveltech',
}

function StatCard({ label, value, sub, color }) {
  return (
    <div className="bg-white/10 backdrop-blur rounded-2xl p-5 border border-white/10">
      <p className="text-white/60 text-xs uppercase tracking-wide mb-2">{label}</p>
      <p className={`text-3xl font-bold font-display ${color || 'text-white'}`}>{value ?? '—'}</p>
      {sub && <p className="text-white/40 text-xs mt-1">{sub}</p>}
    </div>
  )
}

export default function AdminDashboard({ token }) {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [clearing, setClearing] = useState(false)
  const [lastRefresh, setLastRefresh] = useState(null)

  async function fetchStats() {
    try {
      const res = await fetch(`${API_BASE}/api/admin/dashboard`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      if (!res.ok) throw new Error('Erreur API')
      const data = await res.json()
      setStats(data)
      setLastRefresh(new Date().toLocaleTimeString('fr-MA'))
    } catch {
      // silencieux — les stats restent affichées
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchStats()
    const interval = setInterval(fetchStats, 10_000) // refresh toutes les 10s
    return () => clearInterval(interval)
  }, [])

  async function handleClear() {
    if (!confirm('Supprimer tous les logs de prédictions ? Cette action est irréversible.')) return
    setClearing(true)
    try {
      await fetch(`${API_BASE}/api/admin/logs`, {
        method: 'DELETE',
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      await fetchStats()
    } finally {
      setClearing(false)
    }
  }

  function handleExport() {
    window.open(`${API_BASE}/api/admin/export-csv`, '_blank')
  }

  if (loading) {
    return (
      <div className="text-white/50 text-sm text-center py-12">
        Chargement du tableau de bord…
      </div>
    )
  }

  const secteurData = (stats?.par_secteur || []).map((s) => ({
    ...s,
    label: SECTEUR_SHORT[s.secteur] || s.secteur,
  }))

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h2 className="text-white font-display text-xl font-bold">Tableau de bord admin</h2>
          {lastRefresh && (
            <p className="text-white/40 text-xs mt-0.5">Dernière mise à jour : {lastRefresh} (auto-refresh 10s)</p>
          )}
        </div>
        <div className="flex gap-2">
          <button
            onClick={handleExport}
            className="text-xs px-3 py-2 rounded-lg bg-white/10 text-white/70 hover:bg-white/20 transition-colors border border-white/10"
          >
            ↓ Export CSV
          </button>
          <button
            onClick={fetchStats}
            className="text-xs px-3 py-2 rounded-lg bg-white/10 text-white/70 hover:bg-white/20 transition-colors border border-white/10"
          >
            ↻ Rafraîchir
          </button>
          <button
            onClick={handleClear}
            disabled={clearing || !stats?.total}
            className="text-xs px-3 py-2 rounded-lg bg-red-500/20 text-red-300 hover:bg-red-500/30 transition-colors border border-red-500/20 disabled:opacity-40"
          >
            🗑 Vider les logs
          </button>
        </div>
      </div>

      {!stats?.total ? (
        <div className="bg-white/5 rounded-2xl p-8 text-center text-white/40 text-sm border border-white/10">
          Aucune prédiction enregistrée pour l'instant.<br />
          Les prédictions effectuées via l'application apparaîtront ici automatiquement.
        </div>
      ) : (
        <>
          {/* KPIs */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <StatCard
              label="Prédictions totales"
              value={stats.total}
              color="text-white"
            />
            <StatCard
              label="Probabilité moyenne"
              value={stats.moyenne_proba != null ? `${Math.round(stats.moyenne_proba * 100)}%` : '—'}
              color={stats.moyenne_proba >= 0.6 ? 'text-green-400' : 'text-amber-400'}
            />
            <StatCard
              label="Hors distribution"
              value={stats.hors_distribution_pct != null ? `${stats.hors_distribution_pct}%` : '—'}
              sub="des saisies hors des bornes d'entraînement"
              color={stats.hors_distribution_pct > 30 ? 'text-amber-400' : 'text-white'}
            />
            <StatCard
              label="Avec pitch"
              value={stats.avec_pitch_pct != null ? `${stats.avec_pitch_pct}%` : '—'}
              sub="des saisies incluent un texte pitch"
              color="text-white"
            />
          </div>

          {/* Graphique par secteur */}
          {secteurData.length > 0 && (
            <div className="bg-white/5 rounded-2xl p-5 border border-white/10">
              <p className="text-white/70 text-sm font-medium mb-4">Prédictions par secteur</p>
              <ResponsiveContainer width="100%" height={Math.max(180, secteurData.length * 28)}>
                <BarChart data={secteurData} layout="vertical" margin={{ left: 10, right: 30, top: 0, bottom: 0 }}>
                  <XAxis type="number" fontSize={10} stroke="#ffffff40" />
                  <YAxis type="category" dataKey="label" width={90} fontSize={10} stroke="#ffffff40" />
                  <Tooltip
                    contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: 8, fontSize: 11 }}
                    labelStyle={{ color: '#fff' }}
                    formatter={(v, _, props) => [
                      `${v} prédiction${v > 1 ? 's' : ''} (proba moy. ${Math.round(props.payload.proba_moyenne * 100)}%)`,
                      ''
                    ]}
                  />
                  <Bar dataKey="total" radius={[0, 4, 4, 0]}>
                    {secteurData.map((_, i) => (
                      <Cell key={i} fill={`hsl(${220 + i * 15}, 70%, 60%)`} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Dernières prédictions */}
          <div className="bg-white/5 rounded-2xl p-5 border border-white/10">
            <p className="text-white/70 text-sm font-medium mb-4">
              Dernières prédictions ({Math.min(20, stats.total)} / {stats.total})
            </p>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-white/70">
                <thead>
                  <tr className="border-b border-white/10 text-white/40">
                    <th className="text-left pb-2 pr-4">Horodatage</th>
                    <th className="text-left pb-2 pr-4">Secteur</th>
                    <th className="text-left pb-2 pr-4">Ville</th>
                    <th className="text-right pb-2 pr-4">Budget</th>
                    <th className="text-right pb-2 pr-4">Proba</th>
                    <th className="text-center pb-2">Flags</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.dernieres_predictions.map((p, i) => (
                    <tr key={i} className="border-b border-white/5 hover:bg-white/5">
                      <td className="py-2 pr-4 text-white/40">{p.timestamp.slice(11, 19)}</td>
                      <td className="py-2 pr-4">{SECTEUR_SHORT[p.secteur] || p.secteur}</td>
                      <td className="py-2 pr-4 capitalize">{p.ville}</td>
                      <td className="py-2 pr-4 text-right">
                        {p.budget >= 1_000_000
                          ? `${(p.budget / 1_000_000).toFixed(1)}M`
                          : `${(p.budget / 1_000).toFixed(0)}K`}
                      </td>
                      <td className={`py-2 pr-4 text-right font-medium ${
                        p.probabilite_succes >= 0.6 ? 'text-green-400' :
                        p.probabilite_succes >= 0.35 ? 'text-amber-400' : 'text-red-400'
                      }`}>
                        {Math.round(p.probabilite_succes * 100)}%
                      </td>
                      <td className="py-2 text-center space-x-1">
                        {p.hors_distribution ? <span title="Hors distribution">⚠️</span> : null}
                        {p.pitch_fourni ? <span title="Pitch fourni">📝</span> : null}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  )
}