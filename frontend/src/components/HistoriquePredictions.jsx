const SECTEUR_LABELS = {
  adtech_martech: 'Adtech & Martech',
  cleantech_greentech: 'Cleantech & Greentech',
  entertainment_mediatech: 'Entertainment & Mediatech',
  fintech_assurtech: 'Fintech & Assurtech',
  foodtech_agritech: 'Foodtech & Agritech',
  healthtech_biotech_medtech: 'Healthtech, Biotech & Medtech',
  hr_worktech_edtech: 'RH, Worktech & Edtech',
  legaltech: 'Legaltech',
  mobility_logistics_proptech: 'Mobilité, Logistique & Proptech',
  retailtech_e_commerce: 'Retailtech & E-commerce',
  sportech: 'Sportech',
  telecom_iot_cloud: 'Télécom, IoT & Cloud',
  traveltech_spacetech: 'Traveltech & Spacetech',
}

function PctBadge({ pct }) {
  const color =
    pct >= 60 ? 'bg-green-500/20 text-green-400' :
    pct >= 35 ? 'bg-amber-500/20 text-amber-400' :
    'bg-red-500/20 text-red-400'
  return (
    <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${color}`}>
      {pct}%
    </span>
  )
}

export default function HistoriquePredictions({ historique, onReload, onClear }) {
  if (!historique || historique.length === 0) {
    return (
      <div className="bg-white/5 rounded-2xl p-8 border border-white/10 text-white/30 text-sm text-center">
        Aucune prédiction effectuée dans cette session.
      </div>
    )
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <p className="text-white/50 text-sm">
          {historique.length} prédiction{historique.length > 1 ? 's' : ''} dans cette session
        </p>
        <button
          onClick={onClear}
          className="text-xs text-white/20 hover:text-red-400 transition-colors"
        >
          Effacer l'historique
        </button>
      </div>

      {[...historique].reverse().map((entry, i) => {
        const pct = Math.round(entry.result.probabilite_succes * 100)
        const hasWarnings = entry.result.avertissements_distribution?.length > 0
        return (
          <div
            key={entry.id}
            className="bg-white/5 rounded-2xl p-4 border border-white/10 flex items-center gap-4 hover:bg-white/10 transition-colors"
          >
            <span className="text-xs text-white/20 font-mono w-5 shrink-0 text-right">
              #{historique.length - i}
            </span>

            <div className="flex-1 min-w-0 space-y-1">
              <div className="flex items-center gap-2 flex-wrap">
                <PctBadge pct={pct} />
                {hasWarnings && (
                  <span className="text-xs text-amber-400" title="Saisie hors distribution">⚠</span>
                )}
                <span className="text-xs font-medium text-white/70 truncate">
                  {SECTEUR_LABELS[entry.payload.secteur] || entry.payload.secteur}
                </span>
              </div>
              <div className="flex gap-3 text-xs text-white/40 flex-wrap">
                <span>{entry.payload.budget.toLocaleString('fr-MA')} MAD</span>
                <span>·</span>
                <span>{entry.payload.taille_equipe} pers.</span>
                <span>·</span>
                <span className="capitalize">{entry.payload.ville}</span>
                {entry.payload.pitch && (
                  <>
                    <span>·</span>
                    <span className="truncate max-w-[140px]" title={entry.payload.pitch}>
                      📝 pitch
                    </span>
                  </>
                )}
              </div>
            </div>

            <div className="flex items-center gap-3 shrink-0">
              <span className="text-xs text-white/20">{entry.timestamp}</span>
              <button
                onClick={() => onReload(entry.payload)}
                className="text-xs text-white/30 hover:text-blue-400 transition-colors border border-white/10 rounded-lg px-2 py-1 hover:border-blue-400/30"
              >
                ↺ Recharger
              </button>
            </div>
          </div>
        )
      })}
    </div>
  )
}