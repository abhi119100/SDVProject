import PageHead from '../components/PageHead'
import { signed } from '../lib'
import results from '../data/model-results.json'

const { split, models: { M1, M2 } } = results
const COMPARISONS = [
  ['Salary from performance', M2, 'cap points', `$${(M2.mae_usd / 1e6).toFixed(2)}M on average`],
  ['Performance from salary', M1, 'PER', 'Player efficiency rating'],
]
const TIERS = [
  ['under_5', 'Under 5%'], ['5_to_under_15', '5% to under 15%'],
  ['15_to_under_25', '15% to under 25%'], ['25_or_more', '25% or more'],
].map(([key, label]) => ({ label, ...M2.tiers[key], bias: M2.tiers[key].mean_actual_minus_prediction }))
const SPLIT = [
  ['Learn', '2021–22 to 2023–24', split.train],
  ['Choose and calibrate', '2024–25', split.selection + split.calibration],
  ['Final test', '2025–26', split.test],
]

export default function Model() {
  return (
    <>
      <PageHead title="Model results">Two models, both scored on the 2025–26 season after every choice was final.</PageHead>
      <div className="wrap page">
        <ol className="split">
          {SPLIT.map(([step, seasons, n]) => <li key={step}><strong>{step}</strong><span>{seasons}</span><span>{n} player seasons</span></li>)}
        </ol>

        <h2>Both models beat a simple guess</h2>
        <p className="lead">The simple guess gives every player the median value. Shorter bars mean smaller errors.</p>
        <div className="comparisons">
          {COMPARISONS.map(([title, m, unit, detail]) => (
            <div key={title}>
              <h3>{title}</h3>
              <p className="note">{detail}. R² {m.r2.toFixed(3)}.</p>
              {[['Model', m.mae, 'above'], ['Simple guess', m.baseline_mae, 'neutral']].map(([label, value, tone]) => (
                <p className="error-row" key={label}>
                  <span>{label}</span>
                  <span className="bar"><i className={tone} style={{ width: `${(value / m.baseline_mae) * 100}%` }} /></span>
                  <b>{value.toFixed(2)} {unit}</b>
                </p>
              ))}
            </div>
          ))}
        </div>
        <p className="note">One cap point is 1% of that season’s salary cap. R² is the share of differences between players that the model explains.</p>

        <h2>It underestimates the biggest contracts</h2>
        <p className="lead">Average gap between actual and estimated salary, by the player’s share of the cap.</p>
        <div className="table-scroll">
          <table className="tiers">
            <caption className="sr-only">Salary model error by share of the cap</caption>
            <thead><tr><th scope="col">Share of cap</th><th scope="col" className="num">Players</th><th scope="col" className="num">Average error</th><th scope="col">Actual minus estimate, in cap points</th></tr></thead>
            <tbody>
              {TIERS.map(t => (
                <tr key={t.label}>
                  <th scope="row">{t.label}</th><td className="num">{t.n}</td><td className="num">{t.mae.toFixed(2)}</td>
                  <td><span className="gap"><span className="track">
                    <i className={t.bias >= 0 ? 'below' : 'above'} style={t.bias >= 0
                      ? { left: '20%', width: `${(t.bias / 12) * 80}%` } : { right: '80%', width: `${(-t.bias / 3) * 20}%` }} />
                  </span><b>{signed(t.bias, 2)}</b></span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="findings">
          <p><strong>Do not use it to judge maximum contracts.</strong> For players at 25% of the cap or more, it falls about {TIERS[3].bias.toFixed(0)} points short.</p>
          <p><strong>It is not a contract forecast.</strong> It uses performance from the same season as the salary, not what was known at signing.</p>
          <p><strong>Full detail is public.</strong> <a href="https://github.com/abhi119100/SDVProject/blob/main/docs/phase-2-model-validation.md">Read the model report</a> for features, calibration and every candidate tested.</p>
        </div>
      </div>
    </>
  )
}
