import { useState } from 'react'
import reference from '../data/reference-season.json'

export const referenceSummary = reference.summary

const metrics = [
  ['G', 'Games'], ['MP', 'Minutes per game'], ['PTS', 'Points per game'],
  ['TRB', 'Rebounds per game'], ['AST', 'Assists per game'], ['PER', 'PER'],
]

const searchable = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase()

export default function ReferenceSeason() {
  const [query, setQuery] = useState('')
  const [first, setFirst] = useState('')
  const [second, setSecond] = useState('')
  const { summary, players } = reference
  const matches = players.filter(player =>
    searchable(player.Player).includes(searchable(query.trim())) ||
    player.Player_Key === first || player.Player_Key === second,
  )
  const selected = [first, second].filter(Boolean).map(key => players.find(p => p.Player_Key === key))

  return (
    <section id="reference" className="container reference-season">
      <h2 className="section-title">2024–25 Reference Season</h2>
      <p className="section-subtitle">Explore full-season performance and see how many players qualified for the salary valuation baseline.</p>
      <div className="stats-grid">
        {[
          [summary.player_seasons, 'Player seasons'],
          [summary.valuation_eligible, 'Eligible valuations'],
          [summary.eligible_traded_players, 'Eligible traded players'],
        ].map(([value, label]) => (
          <div className="stat-card" key={label}>
            <div className="stat-number orange">{value}</div>
            <div className="stat-label">{label}</div>
          </div>
        ))}
      </div>
      <p className="reference-note">
        Valuation requires at least {summary.minimum_games} of {summary.scheduled_games} games
        and a matched salary. The salary-to-PER baseline has an in-sample R² of {summary.training_r_squared.toFixed(3)}.
        The source join found {summary.unmatched_by_direction.stats_without_salary} players with stats but no salary
        and {summary.unmatched_by_direction.salary_without_stats} with salary but no stats.
      </p>

      <h3>Compare player performance</h3>
      <div className="reference-controls">
        <label>Filter players
          <input className="compare-input" value={query} onChange={e => setQuery(e.target.value)}
            placeholder="Search by name" />
        </label>
        {[[first, setFirst], [second, setSecond]].map(([value, setter], index) => (
          <label key={index}>Player {index + 1}
            <select className="compare-input" value={value} onChange={e => setter(e.target.value)}>
              <option value="">Choose a player</option>
              {matches.map(p => <option value={p.Player_Key} key={p.Player_Key}>{p.Player}</option>)}
            </select>
          </label>
        ))}
      </div>
      {selected.length > 0 && (
        <div className="reference-table">
          <table>
            <thead><tr><th scope="col">Season metric</th>{selected.map((p, i) =>
              <th scope="col" key={i}>{p.Player}</th>)}</tr></thead>
            <tbody>
              <tr><th scope="row">Teams</th>{selected.map((p, i) =>
                <td key={i}>{p.Stint_Teams.split('|').join(' / ')}</td>)}</tr>
              {metrics.map(([field, label]) => (
                <tr key={field}><th scope="row">{label}</th>{selected.map((p, i) =>
                  <td key={i}>{p[field] ?? '—'}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
