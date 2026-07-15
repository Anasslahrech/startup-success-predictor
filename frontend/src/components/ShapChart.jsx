import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell,
} from 'recharts'

export default function ShapChart({ shapValues }) {
  if (!shapValues?.length) return (
    <div className="text-white/30 text-xs text-center py-4">
      SHAP non disponible (package optionnel)
    </div>
  )

  const data = [...shapValues]
    .sort((a, b) => Math.abs(b.impact) - Math.abs(a.impact))
    .map((s) => ({ ...s, name: s.feature }))

  return (
    <div>
      <p className="text-white/50 text-xs mb-3">Contribution de chaque facteur (SHAP)</p>
      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={data} layout="vertical" margin={{ left: 10, right: 10 }}>
          <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#ffffff10" />
          <XAxis type="number" fontSize={9} stroke="#ffffff30" tick={{ fill: '#ffffff50' }} />
          <YAxis type="category" dataKey="name" width={120} fontSize={9} stroke="#ffffff30" tick={{ fill: '#ffffff60' }} />
          <Tooltip
            contentStyle={{ background: '#0f172a', border: '1px solid #334155', borderRadius: 8, fontSize: 11 }}
            labelStyle={{ color: '#fff' }}
          />
          <Bar dataKey="impact" radius={[0, 4, 4, 0]}>
            {data.map((entry, i) => (
              <Cell key={i} fill={entry.impact >= 0 ? '#34d399' : '#f87171'} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}