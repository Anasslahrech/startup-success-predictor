import { useMemo } from 'react'

const LABEL_COLORS = {
  ORG: { fill: '#fde68a', stroke: '#b45309', text: '#78350f' },
  SECTEUR_MENTION: { fill: '#bfdbfe', stroke: '#1d4ed8', text: '#1e3a8a' },
  TECH: { fill: '#bbf7d0', stroke: '#15803d', text: '#14532d' },
  LIEU: { fill: '#fbcfe8', stroke: '#be185d', text: '#831843' },
}

/**
 * Affiche un graphe simple en étoile : le(s) nœud(s) ORG au centre,
 * les autres entités détectées disposées en cercle autour, reliées par
 * une ligne. Si plusieurs ORG sont détectés, ils sont alignés
 * horizontalement au centre et chaque entité satellite se relie au
 * dernier ORG qui la précède dans le texte (rattachement le plus probable).
 */
export default function NerEntityGraph({ entities, width = 640, height = 420 }) {
  const layout = useMemo(() => {
    if (!entities || entities.length === 0) return null

    const orgs = entities.filter((e) => e.label === 'ORG').sort((a, b) => a.start - b.start)
    const others = entities.filter((e) => e.label !== 'ORG').sort((a, b) => a.start - b.start)

    if (orgs.length === 0) return { orgNodes: [], otherNodes: [], links: [] }

    const cx = width / 2
    const cy = height / 2
    const orgSpacing = 160
    const orgStartX = cx - ((orgs.length - 1) * orgSpacing) / 2

    const orgNodes = orgs.map((org, i) => ({
      ...org,
      x: orgStartX + i * orgSpacing,
      y: cy,
    }))

    const radius = Math.min(width, height) / 2 - 70
    const angleStep = (2 * Math.PI) / Math.max(others.length, 1)

    const otherNodes = others.map((ent, i) => {
      const angle = i * angleStep - Math.PI / 2
      return {
        ...ent,
        x: cx + radius * Math.cos(angle),
        y: cy + radius * Math.sin(angle),
      }
    })

    // Rattache chaque entité satellite au ORG le plus proche dans le texte
    // (le dernier ORG dont la position de départ précède celle de l'entité,
    // sinon le premier ORG du texte).
    const links = otherNodes.map((node) => {
      let target = orgNodes[0]
      for (const org of orgNodes) {
        if (org.start <= node.start) target = org
      }
      return { from: target, to: node }
    })

    return { orgNodes, otherNodes, links }
  }, [entities, width, height])

  if (!layout || layout.orgNodes.length === 0) {
    return (
      <div className="text-ink/40 text-sm text-center py-12">
        Aucune organisation détectée — analyse un texte mentionnant une startup pour voir le graphe.
      </div>
    )
  }

  const { orgNodes, otherNodes, links } = layout

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-auto">
      {links.map((link, i) => (
        <line
          key={i}
          x1={link.from.x} y1={link.from.y}
          x2={link.to.x} y2={link.to.y}
          stroke="#d1d5db"
          strokeWidth="1.5"
        />
      ))}

      {otherNodes.map((node, i) => {
        const colors = LABEL_COLORS[node.label] || { fill: '#e5e7eb', stroke: '#9ca3af', text: '#374151' }
        const textWidth = Math.min(node.text.length * 6.2 + 16, 150)
        return (
          <g key={i}>
            <rect
              x={node.x - textWidth / 2} y={node.y - 14}
              width={textWidth} height={28}
              rx="6"
              fill={colors.fill}
              stroke={colors.stroke}
              strokeWidth="1"
            />
            <text
              x={node.x} y={node.y + 4}
              textAnchor="middle"
              fontSize="11"
              fontWeight="500"
              fill={colors.text}
            >
              {node.text.length > 22 ? node.text.slice(0, 20) + '…' : node.text}
            </text>
          </g>
        )
      })}

      {orgNodes.map((node, i) => {
        const colors = LABEL_COLORS.ORG
        const textWidth = Math.min(node.text.length * 7.5 + 28, 180)
        return (
          <g key={i}>
            <rect
              x={node.x - textWidth / 2} y={node.y - 18}
              width={textWidth} height={36}
              rx="8"
              fill={colors.fill}
              stroke={colors.stroke}
              strokeWidth="2"
            />
            <text
              x={node.x} y={node.y + 5}
              textAnchor="middle"
              fontSize="13"
              fontWeight="700"
              fill={colors.text}
            >
              {node.text}
            </text>
          </g>
        )
      })}
    </svg>
  )
}