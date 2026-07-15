import { useState } from 'react'

const API_BASE = import.meta.env?.VITE_API_URL || 'http://localhost:8000'

const ENTITY_COLORS = {
  SECTEUR:      { bg: 'bg-blue-500/20',   text: 'text-blue-300',   border: 'border-blue-500/30' },
  VILLE:        { bg: 'bg-purple-500/20',  text: 'text-purple-300', border: 'border-purple-500/30' },
  MONTANT:      { bg: 'bg-green-500/20',   text: 'text-green-300',  border: 'border-green-500/30' },
  TECHNOLOGIE:  { bg: 'bg-cyan-500/20',    text: 'text-cyan-300',   border: 'border-cyan-500/30' },
  MARCHE:       { bg: 'bg-amber-500/20',   text: 'text-amber-300',  border: 'border-amber-500/30' },
  ORGANISATION: { bg: 'bg-rose-500/20',    text: 'text-rose-300',   border: 'border-rose-500/30' },
}

// Mock NER côté client — pas besoin de spacy
function mockNer(text) {
  const entities = []
  const villes = ['casablanca', 'rabat', 'tanger', 'marrakech', 'fès', 'agadir', 'maroc']
  const secteurs = ['fintech', 'cleantech', 'edtech', 'healthtech', 'agritech', 'e-commerce', 'logistique', 'iot', 'saas', 'marketplace']
  const montants = text.match(/\d[\d\s]*(?:dh|mad|millions?|mrd|k€?|mdh)/gi) || []
  const techs = ['ia', 'ml', 'blockchain', 'api', 'mobile', 'cloud', 'big data', 'nlp', 'computer vision']

  const lower = text.toLowerCase()
  villes.forEach(v => { if (lower.includes(v)) entities.push({ text: v, label: 'VILLE' }) })
  secteurs.forEach(s => { if (lower.includes(s)) entities.push({ text: s, label: 'SECTEUR' }) })
  montants.forEach(m => entities.push({ text: m, label: 'MONTANT' }))
  techs.forEach(t => { if (lower.includes(t)) entities.push({ text: t, label: 'TECHNOLOGIE' }) })

  return [...new Map(entities.map(e => [e.text, e])).values()]
}

const EXEMPLES = [
  "TADWEIR est une startup marocaine basée à Rabat spécialisée dans le recyclage et la cleantech. Elle a levé 2 millions MAD en seed.",
  "Notre fintech basée à Casablanca propose une solution de paiement mobile B2B pour les PME marocaines grâce à l'IA et l'API bancaire.",
  "Startup edtech à Tanger développant une plateforme SaaS de formation en ligne avec ML pour personnaliser les parcours.",
]

export default function NerExplorer() {
  const [text, setText] = useState('')
  const [entities, setEntities] = useState([])
  const [loading, setLoading] = useState(false)
  const [analyzed, setAnalyzed] = useState(false)

  async function handleAnalyze() {
    if (!text.trim()) return
    setLoading(true)
    setAnalyzed(false)

    // Essai API réelle
    try {
      const res = await fetch(`${API_BASE}/api/ner`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      })
      if (res.ok) {
        const data = await res.json()
        setEntities(data.entities || [])
        setAnalyzed(true)
        setLoading(false)
        return
      }
    } catch {}

    // Fallback mock
    await new Promise(r => setTimeout(r, 400))
    setEntities(mockNer(text))
    setAnalyzed(true)
    setLoading(false)
  }

  const grouped = entities.reduce((acc, e) => {
    acc[e.label] = acc[e.label] || []
    acc[e.label].push(e.text)
    return acc
  }, {})

  return (
    <div className="space-y-6">
      <div className="bg-white/5 rounded-2xl p-5 border border-white/10 space-y-4">
        <div>
          <p className="text-white font-medium mb-1">Analyseur NER — Pitch de startup</p>
          <p className="text-white/40 text-xs">Extraction d'entités nommées : villes, secteurs, montants, technologies</p>
        </div>

        <div className="flex flex-wrap gap-2">
          {EXEMPLES.map((ex, i) => (
            <button key={i} onClick={() => setText(ex)}
              className="text-xs px-3 py-1.5 rounded-full border border-white/20 text-white/50 hover:border-blue-400 hover:text-blue-300 transition-colors">
              Exemple {i + 1}
            </button>
          ))}
        </div>

        <textarea
          rows={4} value={text} onChange={(e) => setText(e.target.value)}
          placeholder="Décrivez votre startup : secteur, ville, technologie, montants levés..."
          className="w-full rounded-xl border border-white/20 bg-white/10 text-white px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-blue-400 placeholder-white/30 resize-none"
        />

        <button onClick={handleAnalyze} disabled={loading || !text.trim()}
          className="bg-blue-500 hover:bg-blue-400 disabled:opacity-40 text-white font-medium rounded-xl px-6 py-2.5 text-sm transition-colors">
          {loading ? 'Analyse en cours…' : '🔍 Analyser le texte'}
        </button>
      </div>

      {analyzed && (
        <div className="space-y-4">
          {entities.length === 0 ? (
            <div className="bg-white/5 rounded-2xl p-6 border border-white/10 text-white/30 text-sm text-center">
              Aucune entité détectée.
            </div>
          ) : (
            <>
              {/* Entités groupées par type */}
              <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                {Object.entries(grouped).map(([label, items]) => {
                  const style = ENTITY_COLORS[label] || { bg: 'bg-white/10', text: 'text-white/60', border: 'border-white/20' }
                  return (
                    <div key={label} className={`rounded-2xl p-4 border ${style.bg} ${style.border}`}>
                      <p className={`text-xs font-semibold uppercase tracking-wide mb-2 ${style.text}`}>{label}</p>
                      <div className="flex flex-wrap gap-1">
                        {items.map((item, i) => (
                          <span key={i} className={`text-xs px-2 py-0.5 rounded-full border ${style.bg} ${style.text} ${style.border} capitalize`}>
                            {item}
                          </span>
                        ))}
                      </div>
                    </div>
                  )
                })}
              </div>

              {/* Texte annoté */}
              <div className="bg-white/5 rounded-2xl p-5 border border-white/10">
                <p className="text-white/50 text-xs mb-3">Texte annoté</p>
                <p className="text-white/80 text-sm leading-relaxed">
                  {(() => {
                    let result = text
                    entities.forEach(({ text: ent, label }) => {
                      const style = ENTITY_COLORS[label] || { text: 'text-white' }
                      result = result.replace(
                        new RegExp(`(${ent})`, 'gi'),
                        `<mark class="rounded px-1 ${(ENTITY_COLORS[label]?.bg || 'bg-white/10')} ${(ENTITY_COLORS[label]?.text || 'text-white')} not-italic font-medium">$1 <sup class="text-[9px] opacity-60">${label}</sup></mark>`
                      )
                    })
                    return <span dangerouslySetInnerHTML={{ __html: result }} />
                  })()}
                </p>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  )
}