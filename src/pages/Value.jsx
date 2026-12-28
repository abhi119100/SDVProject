import { useMemo, useState } from 'react'
import PageHead from '../components/PageHead'
import PositionFilter from '../components/PositionFilter'
import SortTable from '../components/SortTable'
import ValueChart from '../components/ValueChart'
import { money, signed } from '../lib'
import players from '../data/value-map.json'

const one = v => v.toFixed(1)
const COLUMNS = [
  { key: 'name', label: 'Player' },
  { key: 'surplus', label: 'Difference', numeric: true, format: v => signed(v) },
  { key: 'salary', label: 'Salary', numeric: true, format: money },
  { key: 'per', label: 'PER', numeric: true, format: one },
  { key: 'expected', label: 'Expected', numeric: true, format: one },
  { key: 'team', label: 'Team' }, { key: 'pos', label: 'Pos' },
]
const NAMES = players.map(p => p.name).sort()

export default function Value() {
  const [position, setPosition] = useState('All')
  const [selected, setSelected] = useState('')
  const shown = useMemo(() => players.filter(p => position === 'All' || p.pos === position), [position])
  const names = position === 'All' ? NAMES : NAMES.filter(n => shown.some(p => p.name === n))

  return (
    <>
      <PageHead title="Value map">Salary against performance for 200 players in 2024–25. Hover over or tap a dot to see the player.</PageHead>
      <div className="wrap page">
        <div className="filters">
          <PositionFilter value={position} onChange={v => { setPosition(v); setSelected('') }} />
          <label className="field">Find a player
            <select value={selected} onChange={e => setSelected(e.target.value)}>
              <option value="">Choose a name</option>
              {names.map(n => <option key={n}>{n}</option>)}
            </select>
          </label>
        </div>
        <ValueChart shown={shown} selected={selected} onSelect={setSelected} />

        <h2>What stands out</h2>
        <div className="findings">
          <p><strong>Centers lead.</strong> They averaged 3.3 PER above expected, the most of any position. PER tends to reward rebounding and close-range scoring, so part of this may come from the metric.</p>
          <p><strong>Young stars on small salaries.</strong> Wembanyama, Sengun and Mobley were 7.8 to 9.4 above expected while earning under $13M.</p>
          <p><strong>Top salaries split evenly.</strong> Of 50 players earning $25M or more, 24 were above expected.</p>
        </div>

        <h2>All players</h2>
        <SortTable columns={COLUMNS} rows={shown} rowKey="name" initialSort="surplus" caption="Salary, PER and expected PER by player" />
        <p className="note">
          This sample covers players with at least 40 games, 20 minutes per game and a $0.5M salary. Salary
          explains about 30% of the differences in PER here, measured on the same players used to draw the
          line. It describes one season and does not say what a player should earn.
        </p>
      </div>
    </>
  )
}
