import PageHead from '../components/PageHead'
import results from '../data/model-results.json'

const total = results.coverage.player_seasons
const FUNNEL = [
  ['Player seasons collected', total],
  ['With a matched salary', 2338],
  ['Played enough games to include', results.coverage.eligible],
]
const STEPS = [
  ['Collect', 'Download five seasons of player, team, playoff and salary data. Each file gets a fingerprint, so any change is noticed.'],
  ['Match', 'Join players across sources. A traded player gets one season row, and each team spell is stored separately.'],
  ['Check', 'List every unmatched or excluded player with the reason, instead of dropping them silently.'],
  ['Load', 'Replace the PostgreSQL tables in one transaction, after row counts are checked.'],
  ['Model', 'Compare candidates with a simple guess, choose one, then run the final test.'],
]
const SOURCES = [
  ['Basketball Reference data, via Kaggle', 'https://www.kaggle.com/datasets/sumitrodatta/nba-aba-baa-stats'],
  ['NBA Stats, via hoopR', 'https://github.com/sportsdataverse/hoopR-nba-stats-data'],
  ['ESPN salaries', 'https://www.espn.com/nba/salaries'],
  ['2024–25 salaries, via Kaggle', 'https://www.kaggle.com/datasets/ratin21/nba-player-salaries-2024-25'],
]

export default function Data() {
  return (
    <>
      <PageHead title="Data">Five seasons, 2021–22 to 2025–26, built from public sources and checked at every step.</PageHead>
      <div className="wrap page">
        <h2>From collected to usable</h2>
        <div className="funnel">
          {FUNNEL.map(([label, n]) => (
            <p key={label}><span>{label}</span><span className="bar"><i className="above" style={{ width: `${(n / total) * 100}%` }} /></span><b>{n.toLocaleString('en-US')}</b></p>
          ))}
        </div>
        <p className="note">A player must appear in at least 60% of the season’s games.</p>

        <h2>How it is built</h2>
        <ol className="steps">{STEPS.map(([name, text]) => <li key={name}><strong>{name}</strong><span>{text}</span></li>)}</ol>

        <h2>Sources</h2>
        <ul className="sources">{SOURCES.map(([name, url]) => <li key={url}><a href={url}>{name}</a></li>)}</ul>
        <p className="note">Downloaded files are not redistributed here. The <a href="https://github.com/abhi119100/SDVProject#run-it">README</a> has the commands to rebuild them.</p>

        <h2>Background</h2>
        <p className="lead">The original idea was proposed as a three-person course project at the University of North Texas. Abhijit Sappidi built the five-season pipeline, the models and this site.</p>
      </div>
    </>
  )
}
