import { useMemo, useRef, useState } from 'react'
import PageHead from '../components/PageHead'
import PositionFilter from '../components/PositionFilter'
import SortTable from '../components/SortTable'
import { nameMatches } from '../lib'
import reference from '../data/reference-season.json'

const one = v => v.toFixed(1)
const STATS = [
  { key: 'PTS', label: 'Points', numeric: true, format: one }, { key: 'TRB', label: 'Rebounds', numeric: true, format: one },
  { key: 'AST', label: 'Assists', numeric: true, format: one }, { key: 'PER', label: 'PER', numeric: true, format: one },
  { key: 'G', label: 'Games', numeric: true }, { key: 'MP', label: 'Minutes', numeric: true, format: one },
]
const COLUMNS = [
  { key: 'Player', label: 'Player' }, ...STATS,
  { key: 'Stint_Teams', label: 'Team', format: v => v.split('|').join(', ') },
  { key: 'Pos', label: 'Pos' },
]
const { players, summary } = reference

function Compare({ chosen, onRemove }) {
  if (!chosen.length) return <p className="compare-empty">Pick up to three players in the table to compare them here.</p>
  return (
    <section className="compare" aria-label="Comparison">
      <div className="compare-names">
        {chosen.map((p, i) => (
          <p key={p.Player_Key}><i className={`key k${i}`} /><strong>{p.Player}</strong>
            <button type="button" onClick={() => onRemove(p.Player_Key)} aria-label={`Remove ${p.Player}`}>Remove</button></p>
        ))}
      </div>
      <dl>
        {STATS.map(({ key, label, format }) => {
          const max = Math.max(...chosen.map(p => p[key]), 0.1)
          return (
            <div key={key}>
              <dt>{label}</dt>
              {chosen.map((p, i) => (
                <dd key={p.Player_Key}>
                  <span className="sr-only">{p.Player}: </span>
                  <span className="bar"><i className={`k${i}`} style={{ width: `${Math.max(0, (p[key] / max) * 100)}%` }} /></span>
                  <b>{format ? format(p[key]) : p[key]}</b>
                </dd>
              ))}
            </div>
          )
        })}
      </dl>
    </section>
  )
}

export default function Players() {
  const [query, setQuery] = useState('')
  const [position, setPosition] = useState('All')
  const [regulars, setRegulars] = useState(true)
  const [picked, setPicked] = useState([])
  const panel = useRef(null)
  const rows = useMemo(() => players.filter(p =>
    nameMatches(p.Player, query) && (position === 'All' || p.Pos === position) && (!regulars || p.G >= summary.minimum_games)
  ), [query, position, regulars])
  const chosen = picked.map(key => players.find(p => p.Player_Key === key))
  const toggle = key => setPicked(list => (list.includes(key) ? list.filter(k => k !== key) : [...list, key]))

  return (
    <>
      <PageHead title="Players">Full-season 2024–25 averages for {players.length} players. Traded players have one combined row.</PageHead>
      <div className="wrap page">
        <div ref={panel}><Compare chosen={chosen} onRemove={toggle} /></div>
        <div className="filters">
          <label className="field">Search by name
            <input type="search" value={query} onChange={e => setQuery(e.target.value)} />
          </label>
          <PositionFilter value={position} onChange={setPosition} />
          <label className="check"><input type="checkbox" checked={regulars} onChange={e => setRegulars(e.target.checked)} />
            Only players with {summary.minimum_games} or more games</label>
        </div>
        <SortTable columns={COLUMNS} rows={rows} rowKey="Player_Key" initialSort="PTS" caption="2024–25 season averages"
          leading={{
            label: 'Compare',
            render: p => <input type="checkbox" className="pick" aria-label={`Compare ${p.Player}`} checked={picked.includes(p.Player_Key)}
              disabled={picked.length === 3 && !picked.includes(p.Player_Key)} onChange={() => toggle(p.Player_Key)} />,
          }} />
        {chosen.length > 0 && (
          <p className="compare-jump"><button type="button" className="button" onClick={() => panel.current.scrollIntoView()}>See comparison ({chosen.length})</button></p>
        )}
      </div>
    </>
  )
}
