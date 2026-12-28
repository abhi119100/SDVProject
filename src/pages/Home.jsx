import ValueChart from '../components/ValueChart'
import { money, signed } from '../lib'
import players from '../data/value-map.json'
import results from '../data/model-results.json'

const LEADERS = [
  ['Furthest above expected', players.slice(0, 5)],
  ['Furthest below expected', players.slice(-5).reverse()],
]
const scale = Math.abs(players[0].surplus)
const { M2 } = results.models

export default function Home() {
  return (
    <>
      <section className="hero">
        <svg className="court" viewBox="0 0 600 560" aria-hidden="true">
          <path d="M0 2H600M210 2V200H390V2M30 2V95A270 270 0 0 0 570 95V2" />
          <circle cx="300" cy="200" r="90" /><circle cx="300" cy="60" r="12" /><path d="M260 42H340" />
        </svg>
        <div className="wrap hero-row">
          <div>
            <h1>Do NBA teams get what they pay for?</h1>
            <p>Each dot is a player. Dots above the line performed better than players at that salary usually do.</p>
            <p className="actions">
              <a className="button solid" href="#/value">Explore the value map</a>
              <a className="button" href="#/players">Compare players</a>
            </p>
          </div>
          <ValueChart maxHeight={440} />
        </div>
      </section>

      <section className="wrap leaders">
        {LEADERS.map(([title, rows]) => (
          <div key={title}>
            <h2>{title}</h2>
            <ol>
              {rows.map(p => (
                <li key={p.name}>
                  <span className="who">{p.name}<small>{p.team}, {money(p.salary)}</small></span>
                  <span className="bar"><i className={p.surplus >= 0 ? 'above' : 'below'} style={{ width: `${(Math.abs(p.surplus) / scale) * 100}%` }} /></span>
                  <b>{signed(p.surplus)}</b>
                </li>
              ))}
            </ol>
          </div>
        ))}
        <p className="note">PER compared with the expected PER at that salary. 200 players, 2024–25 season.</p>
      </section>

      <section className="band">
        <div className="wrap band-row">
          <p className="big">${(M2.mae_usd / 1e6).toFixed(1)}M</p>
          <div>
            <h2>Tested on a season the model never saw</h2>
            <p>
              A separate model estimates salary from performance. It learned from earlier seasons, then
              estimated {results.split.test} salaries from 2025–26 with an average error
              of ${(M2.mae_usd / 1e6).toFixed(1)}M. It misses most on the biggest contracts.
            </p>
            <p className="actions">
              <a className="button" href="#/model">See the model results</a>
              <a className="button" href="#/data">See how the data was built</a>
            </p>
          </div>
        </div>
      </section>
    </>
  )
}
