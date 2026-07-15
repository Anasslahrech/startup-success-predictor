import { useEffect, useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell,
} from 'recharts'

const API_URL = (import.meta.env?.VITE_API_URL || 'http://localhost:8000') + '/api/dataset-stats'

/**
 * Formate automatiquement un nom de secteur/ville depuis le format snake_case
 * du dataset vers un label lisible -- fonctionne pour n'importe quelle valeur,
 * même inconnue au moment du développement.
 * ex: "foodtech_agritech" → "Foodtech & Agritech"
 *     "hr_worktech_edtech" → "Hr Worktech Edtech"
 */
function formatLabel(raw) {
  if (!raw) return '—'
  return raw
    .split('_')
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(' ')
    .replace(/ E commerce/i, ' E-commerce')
    .replace(/ Iot /i, ' IoT ')
    .replace(/ Ia$/i, ' IA')
}

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null
  const d = payload[0].payload
  return (
    <div className="bg-white border border-ink/10 rounded-lg shadow-sm p-3 text-xs">
      <p className="font-medium mb-1">{label}</p>
      <p>Total : <b>{d.total}</b> startups</p>
      <p>Succès : <b>{d.succes}</b></p>
      <p>Taux : <b>{Math.round(d.taux_succes * 100)}%</b></p>
    </div>
  )
}

function BarTauxSucces({ data, dataKeyLabel, height = 260 }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} layout="vertical" margin={{ left: 10, right: 30, top: 5, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" horizontal={false} />
        <XAxis
          type="number"
          domain={[0, 1]}
          tickFormatter={(v) => `${Math.round(v * 100)}%`}
          fontSize={11}
        />
        <YAxis
          type="category"
          dataKey={dataKeyLabel}
          width={170}
          fontSize={10}
          tickFormatter={(v) => v.length > 22 ? v.slice(0, 20) + '…' : v}
        />
        <Tooltip content={<CustomTooltip />} />
        <Bar dataKey="taux_succes" radius={[0, 4, 4, 0]}>
          {data.map((entry, i) => (
            <Cell
              key={i}
              fill={entry.taux_succes >= 0.6 ? '#16a34a' : entry.taux_succes >= 0.4 ? '#f59e0b' : '#ef4444'}
            />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}

function StatCard({ label, value }) {
  return (
    <div className="text-center">
      <p className="font-display text-2xl font-bold">{value}</p>
      <p className="text-ink/50 text-xs mt-0.5">{label}</p>
    </div>
  )
}

export default function DatasetAnalysis() {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    fetch(API_URL)
      .then((res) => {
        if (!res.ok) return res.json().then((e) => { throw new Error(e.detail || 'Erreur API') })
        return res.json()
      })
      .then((data) => setStats(data))
      .catch((e) => setError(e.message || "Impossible de charger les statistiques."))
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div className="bg-white rounded-xl p-6 shadow-sm border border-ink/10 text-ink/50 text-sm text-center">
        Chargement des statistiques…
      </div>
    )
  }

  if (error || !stats) {
    return (
      <div className="bg-white rounded-xl p-6 shadow-sm border border-ink/10 text-red-600 text-sm">
        <p className="font-medium mb-1">Erreur de chargement</p>
        <p className="text-xs">{error}</p>
      </div>
    )
  }

  // Labels générés dynamiquement depuis les données réelles (pas de liste hardcodée)
  const secteurData = stats.par_secteur.map((s) => ({
    ...s,
    label: formatLabel(s.secteur),
  }))
  const villeData = stats.par_ville.map((v) => ({
    ...v,
    label: formatLabel(v.ville),
  }))
  const budgetData = stats.par_budget.map((b) => ({
    ...b,
    label: b.tranche,
  }))

  const nbSecteurs = secteurData.length
  const nbVilles = villeData.length

  return (
    <div className="space-y-6">
      {/* Stats globales */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-ink/10">
        <p className="text-sm uppercase tracking-wide text-accent font-medium mb-4">
          Vue d'ensemble du dataset
        </p>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard label="startups réelles" value={stats.taille_dataset} />
          <StatCard
            label="taux de succès global"
            value={
              <span style={{ color: stats.taux_succes_global >= 0.6 ? '#16a34a' : '#f59e0b' }}>
                {Math.round(stats.taux_succes_global * 100)}%
              </span>
            }
          />
          <StatCard label="secteurs couverts" value={nbSecteurs} />
          <StatCard label="villes couvertes" value={nbVilles} />
        </div>
        <div className="mt-4 pt-4 border-t border-ink/10 grid grid-cols-2 md:grid-cols-3 gap-3 text-xs text-ink/50">
          <span>Budget médian : <b className="text-ink">{(stats.stats_budget.mediane / 1_000_000).toFixed(1)}M MAD</b></span>
          <span>Budget max : <b className="text-ink">{(stats.stats_budget.max / 1_000_000).toFixed(0)}M MAD</b></span>
          <span>Équipe médiane : <b className="text-ink">{stats.stats_equipe.mediane} pers.</b></span>
        </div>
      </div>

      {/* Taux par secteur */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-ink/10">
        <p className="text-sm font-medium text-ink/70 mb-1">Taux de succès par secteur</p>
        <p className="text-xs text-ink/40 mb-4">
          {nbSecteurs} secteur{nbSecteurs > 1 ? 's' : ''} détecté{nbSecteurs > 1 ? 's' : ''} dans le dataset
        </p>
        <BarTauxSucces
          data={secteurData}
          dataKeyLabel="label"
          height={Math.max(260, secteurData.length * 30)}
        />
      </div>

      {/* Taux par ville */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-ink/10">
        <p className="text-sm font-medium text-ink/70 mb-1">Taux de succès par ville</p>
        <p className="text-xs text-ink/40 mb-4">
          {nbVilles} ville{nbVilles > 1 ? 's' : ''} détectée{nbVilles > 1 ? 's' : ''} dans le dataset
        </p>
        <BarTauxSucces
          data={villeData}
          dataKeyLabel="label"
          height={Math.max(220, villeData.length * 34)}
        />
      </div>

      {/* Taux par budget */}
      <div className="bg-white rounded-xl p-6 shadow-sm border border-ink/10">
        <p className="text-sm font-medium text-ink/70 mb-1">Taux de succès par tranche de budget</p>
        <p className="text-xs text-ink/40 mb-4">
          Tranches calculées dynamiquement selon la distribution réelle (quartiles)
        </p>
        <BarTauxSucces data={budgetData} dataKeyLabel="label" height={200} />
      </div>

      <p className="text-xs text-ink/40 text-center">
        Basé sur {stats.taille_dataset} startups — les taux sur moins de 5 exemples par catégorie
        sont statistiquement instables. Graphiques mis à jour automatiquement si le dataset change.
      </p>
    </div>
  )
}