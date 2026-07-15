export default function ResultCard({ probabilite, tailleEchantillon, avertissements = [] }) {
  const pct = Math.round(probabilite * 100)
  const tone = pct >= 60 ? 'text-green-400' : pct >= 35 ? 'text-amber-400' : 'text-red-400'
  const ring = pct >= 60 ? 'border-green-400/40' : pct >= 35 ? 'border-amber-400/40' : 'border-red-400/40'

  return (
    <div className="bg-white/5 backdrop-blur rounded-2xl p-6 border border-white/10 text-center space-y-3">
      <p className="text-white/50 text-sm">Probabilité de succès estimée</p>
      <div className={`inline-flex items-center justify-center w-32 h-32 rounded-full border-4 ${ring} mx-auto`}>
        <p className={`font-display text-5xl font-bold ${tone}`}>{pct}%</p>
      </div>

      {tailleEchantillon != null && (
        <p className="text-white/30 text-xs">
          Estimation basée sur {tailleEchantillon} startups marocaines réelles —
          à interpréter avec prudence sur un échantillon de cette taille.
        </p>
      )}

      {avertissements.length > 0 && (
        <div className="text-left bg-amber-500/10 border border-amber-500/20 rounded-xl p-3 space-y-1.5">
          <p className="text-xs font-medium text-amber-400 flex items-center gap-1.5">
            ⚠️ Confiance limitée pour cette saisie
          </p>
          <ul className="text-xs text-amber-300/70 space-y-1 list-disc list-inside">
            {avertissements.map((msg, i) => (
              <li key={i}>{msg}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}