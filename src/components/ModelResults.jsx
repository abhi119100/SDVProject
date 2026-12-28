import results from '../data/model-results.json'

const { split, models } = results
const salary = models.M2
const performance = models.M1

const TIERS = [
  ['under_5', 'Under 5%'],
  ['5_to_under_15', '5% to under 15%'],
  ['15_to_under_25', '15% to under 25%'],
  ['25_or_more', '25% or more'],
]

const REPORT = 'https://github.com/abhi119100/SDVProject/blob/main/docs/phase-2-model-validation.md'

export default function ModelResults() {
  return (
    <section id="results" className="container reference-season">
      <h2 className="section-title">Results on an Unseen Season</h2>
      <p className="section-subtitle">
        The models learned from 2021–22 to 2023–24. The 2024–25 season was used to choose between
        them and set their error ranges. They were then frozen and scored on 2025–26.
      </p>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-number orange">{salary.r2.toFixed(3)}</div>
          <div className="stat-label">Salary model R²</div>
        </div>
        <div className="stat-card">
          <div className="stat-number orange">${(salary.mae_usd / 1e6).toFixed(2)}M</div>
          <div className="stat-label">Average salary error</div>
        </div>
        <div className="stat-card">
          <div className="stat-number orange">{split.test}</div>
          <div className="stat-label">Player seasons tested</div>
        </div>
      </div>

      <div className="reference-table">
        <table>
          <caption>Average error compared with always guessing the median</caption>
          <thead>
            <tr><th scope="col">Model</th><th scope="col">Model error</th><th scope="col">Median guess</th><th scope="col">R²</th></tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row">Salary from performance</th>
              <td>{salary.mae.toFixed(2)} cap points</td>
              <td>{salary.baseline_mae.toFixed(2)} cap points</td>
              <td>{salary.r2.toFixed(3)}</td>
            </tr>
            <tr>
              <th scope="row">Performance (PER) from salary</th>
              <td>{performance.mae.toFixed(2)} PER</td>
              <td>{performance.baseline_mae.toFixed(2)} PER</td>
              <td>{performance.r2.toFixed(3)}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p className="reference-note">
        A cap point is 1% of that season{'\u2019'}s salary cap, which makes salaries comparable across years.
      </p>

      <h3 className="results-heading">Where the salary model works, and where it does not</h3>
      <div className="reference-table">
        <table>
          <thead>
            <tr><th scope="col">Player{'\u2019'}s share of the cap</th><th scope="col">Players</th><th scope="col">Average error</th><th scope="col">Actual minus predicted</th></tr>
          </thead>
          <tbody>
            {TIERS.map(([key, label]) => {
              const { n, mae, mean_actual_minus_prediction: bias } = salary.tiers[key]
              return (
                <tr key={key}>
                  <th scope="row">{label}</th>
                  <td>{n}</td>
                  <td>{mae.toFixed(2)} points</td>
                  <td>{bias > 0 ? '+' : '\u2212'}{Math.abs(bias).toFixed(2)} points</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <p className="reference-note">
        The model is most accurate for lower salaries and underpredicts the most expensive contracts
        by about {salary.tiers['25_or_more'].mean_actual_minus_prediction.toFixed(0)} points, so it should not be used to judge maximum-salary deals. It also uses
        performance from the same season as the salary, so it does not forecast contracts at signing.{' '}
        <a href={REPORT}>Read the full model report</a>.
      </p>
    </section>
  )
}
