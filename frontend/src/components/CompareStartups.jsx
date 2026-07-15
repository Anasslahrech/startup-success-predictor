import { useState } from 'react'
import { predictSuccess } from '../api/predict'

const SECTEURS = [
  { value: 'adtech_martech', label: 'Adtech & Martech' },
  { value: 'cleantech_greentech', label: 'Cleantech & Greentech' },
  { value: 'entertainment_mediatech', label: 'Entertainment & Mediatech' },
  { value: 'fintech_assurtech', label: 'Fintech & Assurtech' },
  { value: 'foodtech_agritech', label: 'Foodtech & Agritech' },
  { value: 'healthtech_biotech_medtech', label: 'Healthtech, Biotech & Medtech' },
  { value: 'hr_worktech_edtech', label: 'RH, Worktech & Edtech' },
  { value: 'legaltech', label: 'Legaltech' },
  { value: 'mobility_logistics_proptech', label: 'Mobilité, Logistique & Proptech' },
  { value: 'retailtech_e_commerce', label: 'Retailtech & E-commerce' },
  { value: 'sportech', label: 'Sportech' },
  { value: 'telecom_iot_cloud', label: 'Télécom, IoT & Cloud' },
  { value: 'traveltech_spacetech', label: 'Traveltech & Spacetech' },
]
const VILLES = ['casablanca', 'rabat', 'tanger', 'marrakech', 'fes', 'agadir', 'autre']

const inputClass = "w-full rounded-lg border border-white/20 bg-white/10 text-white px-2.5 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400 placeholder-white/30"
const labelClass = "block text-xs text-white/50 mb-1"

function profilVide(label) {
  return { label, budget: '', secteur: SECTEURS[0].value, taille_equipe: '', ville: VILLES[0], pitch: '', result: null, loading: false, error: null }
}

function ProfilCard({ profil, index, onChange, onRemove, canRemove }) {
  function handleField(e) {
    const { name, value } = e.target
    onChange(index, { ...profil, [name]: value })
  }

  const pct = profil.result ? Math.round(profil.result.probabilite_succes * 100) : null
  const tone = pct >= 60 ? 'text-green-400' : pct >= 35 ? 'text-amber-400' : 'text-red-400'

  return (
    <div className="bg-white/5 rounded-2xl p-5 border border-white/10 space-y-3">
      <div className="flex items-center justify-between">
        <input
          value={profil.label}
          onChange={(e) => onChange(index, { ...profil, label: e.target.value })}
          className="font-semibold text-sm bg-transparent text-white border-b border-transparent hover:border-white/20 focus:border-blue-400 focus:outline-none px-0.5"
        />
        {canRemove && (
          <button onClick={() => onRemove(index)} className="text-white/20 hover:text-red-400 text-xs transition-colors">
            ✕ retirer
          </button>
        )}
      </div>

      <div>
        <label className={labelClass}>Budget (MAD)</label>
        <input type="number" name="budget" min="0" value={profil.budget} onChange={handleField} className={inputClass} placeholder="500000" />
      </div>
      <div>
        <label className={labelClass}>Secteur</label>
        <select name="secteur" value={profil.secteur} onChange={handleField} className={inputClass + " [&>option]:bg-slate-800"}>
          {SECTEURS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
        </select>
      </div>
      <div>
        <label className={labelClass}>Taille équipe</label>
        <input type="number" name="taille_equipe" min="1" value={profil.taille_equipe} onChange={handleField} className={inputClass} placeholder="8" />
      </div>
      <div>
        <label className={labelClass}>Ville</label>
        <select name="ville" value={profil.ville} onChange={handleField} className={inputClass + " [&>option]:bg-slate-800"}>
          {VILLES.map((v) => <option key={v} value={v}>{v.charAt(0).toUpperCase() + v.slice(1)}</option>)}
        </select>
      </div>

      {pct !== null && (
        <div className="pt-2 border-t border-white/10 text-center">
          <p className={`text-3xl font-bold ${tone}`}>{pct}%</p>
          {profil.result.avertissements_distribution?.length > 0 && (
            <p className="text-amber-400 text-xs mt-1">⚠ hors distribution</p>
          )}
        </div>
      )}
      {profil.error && <p className="text-red-400 text-xs">{profil.error}</p>}
    </div>
  )
}

export default function CompareStartups() {
  const [profils, setProfils] = useState([profilVide('Profil A'), profilVide('Profil B')])
  const [loadingAll, setLoadingAll] = useState(false)

  function updateProfil(index, updated) {
    setProfils((prev) => prev.map((p, i) => (i === index ? updated : p)))
  }

  async function handleCompare() {
    setLoadingAll(true)
    const updated = await Promise.all(
      profils.map(async (p) => {
        if (!p.budget || !p.taille_equipe) return { ...p, error: 'Budget et taille équipe requis', result: null }
        try {
          const result = await predictSuccess({
            budget: Number(p.budget), secteur: p.secteur,
            taille_equipe: Number(p.taille_equipe), ville: p.ville,
            pitch: p.pitch.trim() === '' ? null : p.pitch.trim(),
          })
          return { ...p, result, error: null }
        } catch {
          return { ...p, error: 'Erreur API', result: null }
        }
      })
    )
    setProfils(updated)
    setLoadingAll(false)
  }

  return (
    <div className="space-y-6">
      <div className="bg-white/5 rounded-2xl p-5 border border-white/10 flex items-center justify-between flex-wrap gap-3">
        <p className="text-white/50 text-sm">
          Compare 2 à 3 profils de startups côte à côte pour voir l'effet des paramètres sur la prédiction.
        </p>
        <div className="flex gap-2">
          {profils.length < 3 && (
            <button onClick={() => setProfils((p) => [...p, profilVide(`Profil ${String.fromCharCode(65 + p.length)}`)])}
              className="text-sm px-3 py-1.5 rounded-lg border border-white/20 text-white/60 hover:border-blue-400 hover:text-blue-300 transition-colors">
              + Ajouter un profil
            </button>
          )}
          <button onClick={handleCompare} disabled={loadingAll}
            className="bg-blue-500 hover:bg-blue-400 disabled:opacity-50 text-white font-medium rounded-lg py-1.5 px-4 text-sm transition-colors">
            {loadingAll ? 'Calcul…' : 'Comparer'}
          </button>
        </div>
      </div>

      <div className={`grid gap-4 ${profils.length === 2 ? 'md:grid-cols-2' : 'md:grid-cols-3'}`}>
        {profils.map((profil, i) => (
          <ProfilCard key={i} profil={profil} index={i} onChange={updateProfil}
            onRemove={(idx) => setProfils((p) => p.filter((_, j) => j !== idx))}
            canRemove={profils.length > 2} />
        ))}
      </div>
    </div>
  )
}