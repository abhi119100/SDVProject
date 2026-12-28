import { useState } from 'react'
import useWidth from '../hooks/useWidth'
import { money, signed } from '../lib'
import players from '../data/value-map.json'

const MAX_SALARY = 60
const MAX_PER = 35
const M = { top: 14, right: 14, bottom: 46, left: 38 }
const CURVE = [...players].sort((a, b) => a.salary - b.salary)
const LABELS = {
  'Shai Gilgeous-Alexander': [-10, 4, 'end'], 'Nikola Jokic': [-10, 4, 'end'], 'Fred VanVleet': [-10, 4, 'end'],
  'Victor Wembanyama': [0, -16, 'middle'], 'Cody Williams': [10, 4, 'start'],
}

export default function ValueChart({ shown = players, selected = '', onSelect, maxHeight = 520 }) {
  const [ref, width] = useWidth()
  const [hover, setHover] = useState(null)
  const height = Math.min(maxHeight, Math.max(330, width * 0.72))
  const x = v => M.left + (v / MAX_SALARY) * (width - M.left - M.right)
  const y = v => height - M.bottom - (v / MAX_PER) * (height - M.top - M.bottom)

  const nearest = event => {
    const box = event.currentTarget.getBoundingClientRect()
    const px = event.clientX - box.left
    const py = event.clientY - box.top
    let best = null
    let distance = 32
    for (const p of shown) {
      const d = Math.hypot(x(p.salary) - px, y(p.per) - py)
      if (d < distance) { best = p; distance = d }
    }
    return best
  }

  const active = hover ?? shown.find(p => p.name === selected)
  const labelled = shown.filter(p => LABELS[p.name])
  const tipLeft = active && x(active.salary) > width / 2

  return (
    <figure className="value-chart">
      <div className="legend">
        <span><i className="dot above" />Above expected</span>
        <span><i className="dot below" />Below expected</span>
        <span><i className="dash" />Expected at that salary</span>
      </div>
      <div className="plot" ref={ref}>
        <svg width={width} height={height} role="img"
          aria-label={`Salary against player efficiency rating for ${shown.length} players. The value map page lists every value in a table.`}
          onPointerMove={e => setHover(nearest(e))} onPointerLeave={() => setHover(null)}
          onClick={e => { const hit = nearest(e); if (hit) onSelect?.(hit.name) }}>
          {[0, 10, 20, 30].map(v => (
            <g key={v}>
              <line className="grid" x1={M.left} x2={width - M.right} y1={y(v)} y2={y(v)} />
              <text className="tick" x={M.left - 8} y={y(v) + 4} textAnchor="end">{v}</text>
            </g>
          ))}
          {[0, 20, 40, 60].map(v => (
            <text key={v} className="tick" x={x(v)} y={height - M.bottom + 20} textAnchor={v === 60 ? 'end' : 'middle'}>${v}M</text>
          ))}
          <text className="tick" x={x(MAX_SALARY / 2)} y={height - 6} textAnchor="middle">2024–25 salary</text>
          <polyline className="expected" points={CURVE.map(p => `${x(p.salary)},${y(p.expected)}`).join(' ')} />
          {shown.map(p => (
            <circle key={p.name} cx={x(p.salary)} cy={y(p.per)} r={p === active ? 8 : 5}
              className={p.surplus >= 0 ? 'above' : 'below'} opacity={active && p !== active ? 0.45 : 1} />
          ))}
          {!active && labelled.map(p => {
            const [dx, dy, anchor] = LABELS[p.name]
            return <text key={p.name} className="point-label" x={x(p.salary) + dx} y={y(p.per) + dy} textAnchor={anchor}>{p.name.split(' ').at(-1)}</text>
          })}
        </svg>
        {active && (
          <div className="tip" style={{
            [tipLeft ? 'right' : 'left']: tipLeft ? width - x(active.salary) + 14 : x(active.salary) + 14,
            top: Math.min(y(active.per), height - 130),
          }}>
            <strong>{active.name}</strong>
            <span>{active.team}, {money(active.salary)}</span>
            <span>PER {active.per.toFixed(1)}, expected {active.expected.toFixed(1)}</span>
            <b>{signed(active.surplus)}</b>
          </div>
        )}
      </div>
      <figcaption>Vertical axis: player efficiency rating (PER), where league average is 15.</figcaption>
    </figure>
  )
}
