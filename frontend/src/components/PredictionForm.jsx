import { useState } from 'react'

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
const PITCH_MAX_LENGTH = 1000

const EXEMPLES = [
  {
    label: 'TADWEIR (succès)',
    values: {
      budget: '500000',
      secteur: 'cleantech_greentech',
      taille_equipe: '6',
      ville: 'rabat',
      pitch: 'TADWEIR Maroc est une startup de la CleanTech spécialisée dans le tri sélectif, la collecte et le recyclage des déchets solides.',
    },
  },
  {
    label: 'Hoojan (non-succès)',
    values: {
      budget: '3000000',
      secteur: 'retailtech_e_commerce',
      taille_equipe: '30',
      ville: 'rabat',
      pitch: 'Découvrez Hoojan, la marketplace leader en RetailTech au Maroc. Achetez des vêtements de sport, sneakers et cosmétiques 100% authentiques.',
    },
  },
  {
    label: 'Cas hors distribution',
    values: {
      budget: '500000000',
      secteur: 'sportech',
      taille_equipe: '8',
      ville: 'fes',
      pitch: '',
    },
  },
]

function payloadToForm(payload) {
  if (!payload) return null
  return {
    budget: String(payload.budget ?? ''),
    secteur: payload.secteur ?? SECTEURS[0].value,
    taille_equipe: String(payload.taille_equipe ?? ''),
    ville: payload.ville ?? VILLES[0],
    pitch: payload.pitch ?? '',
  }
}

const inputClass = "w-full rounded-lg border border-white/20 bg-white/10 text-white px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-400 placeholder-white/30"
const labelClass = "block text-sm font-medium text-white/70 mb-1"

export default function PredictionForm({ onSubmit, loading, initialValues }) {
  const preloaded = payloadToForm(initialValues)

  const [form, setForm] = useState(
    preloaded ?? {
      budget: '',
      secteur: SECTEURS[0].value,
      taille_equipe: '',
      ville: VILLES[0],
      pitch: '',
    }
  )

  function handleChange(e) {
    const { name, value } = e.target
    setForm((prev) => ({ ...prev, [name]: value }))
  }

  function handleSubmit(e) {
    e.preventDefault()
    onSubmit({
      budget: Number(form.budget),
      secteur: form.secteur,
      taille_equipe: Number(form.taille_equipe),
      ville: form.ville,
      pitch: form.pitch.trim() === '' ? null : form.pitch.trim(),
    })
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-5 p-6">
      {preloaded && (
        <div className="bg-blue-500/20 rounded-lg px-3 py-2 text-xs text-blue-300 font-medium">
          ↺ Formulaire rechargé depuis l'historique
        </div>
      )}

      <div>
        <p className="text-sm font-medium text-white/70 mb-2">Exemples pré-remplis</p>
        <div className="flex flex-wrap gap-2">
          {EXEMPLES.map((ex) => (
            <button
              key={ex.label}
              type="button"
              onClick={() => setForm(ex.values)}
              className="text-xs px-3 py-1.5 rounded-full border border-white/20 text-white/60 hover:border-blue-400 hover:text-blue-300 transition-colors"
            >
              {ex.label}
            </button>
          ))}
        </div>
      </div>

      <div>
        <label className={labelClass}>Budget initial (MAD)</label>
        <input
          type="number" name="budget" required min="0"
          value={form.budget} onChange={handleChange}
          className={inputClass}
          placeholder="ex: 500000"
        />
      </div>

      <div>
        <label className={labelClass}>Secteur</label>
        <select
          name="secteur" value={form.secteur} onChange={handleChange}
          className={inputClass + " [&>option]:bg-slate-800"}
        >
          {SECTEURS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
        </select>
      </div>

      <div>
        <label className={labelClass}>Taille de l'équipe</label>
        <input
          type="number" name="taille_equipe" required min="1"
          value={form.taille_equipe} onChange={handleChange}
          className={inputClass}
          placeholder="ex: 8"
        />
      </div>

      <div>
        <label className={labelClass}>Ville</label>
        <select
          name="ville" value={form.ville} onChange={handleChange}
          className={inputClass + " [&>option]:bg-slate-800"}
        >
          {VILLES.map((v) => <option key={v} value={v}>{v.charAt(0).toUpperCase() + v.slice(1)}</option>)}
        </select>
      </div>

      <div>
        <label className={labelClass}>
          Pitch / description <span className="text-white/40 font-normal">(optionnel)</span>
        </label>
        <textarea
          name="pitch" rows="3" maxLength={PITCH_MAX_LENGTH}
          value={form.pitch} onChange={handleChange}
          className={inputClass + " resize-none"}
          placeholder="ex: Notre startup digitalise la gestion des achats pour les PME marocaines..."
        />
        <p className="text-xs text-white/30 mt-1">
          {form.pitch.length}/{PITCH_MAX_LENGTH} caractères — utilisé pour des features NLP (longueur, mots-clés, sentiment)
        </p>
      </div>

      <button
        type="submit" disabled={loading}
        className="w-full bg-blue-500 hover:bg-blue-400 disabled:opacity-50 text-white font-medium rounded-lg py-2.5 transition-colors"
      >
        {loading ? 'Calcul en cours…' : 'Prédire la probabilité de succès'}
      </button>
    </form>
  )
}
