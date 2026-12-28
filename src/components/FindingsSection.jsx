import useInView from '../hooks/useInView'

const insights = [
  {
    icon: '\uD83C\uDFC6',
    iconClass: 'steal',
    title: 'SGA \u2014 Largest Surplus',
    description:
      'Shai Gilgeous-Alexander delivers a PER of 30.7 on a $35.86M salary, producing a surplus of +12.01 over his expected output. The largest surplus among the 200 players in this sample.',
    img: 'https://cdn.nba.com/headshots/nba/latest/1040x760/1628983.png',
  },
  {
    icon: '\uD83C\uDF1F',
    iconClass: 'steal',
    title: 'Young Stars Below $13M',
    description:
      'Wembanyama, \u015Eeng\u00FCn and Mobley posted surpluses between +7.8 and +9.4 on salaries under $13M.',
    img: 'https://cdn.nba.com/headshots/nba/latest/1040x760/1641705.png',
  },
  {
    icon: '\u26A1',
    iconClass: 'team',
    title: 'OKC \u2014 Highest Average Surplus',
    description:
      'Oklahoma City\u2019s seven sampled players averaged a surplus of +2.22. This covers part of the roster, not the full payroll.',
    img: 'https://cdn.nba.com/logos/nba/1610612760/global/L/logo.svg',
  },
  {
    icon: '\uD83D\uDCC9',
    iconClass: 'overpaid',
    title: 'Washington \u2014 Lowest Average Surplus',
    description:
      'Washington\u2019s seven sampled players averaged \u22122.05, the lowest of any team in the sample.',
    img: 'https://cdn.nba.com/logos/nba/1610612764/global/L/logo.svg',
  },
  {
    icon: '\uD83C\uDFAF',
    iconClass: 'metric',
    title: 'Centers Lead on PER Surplus',
    description:
      'Centers averaged +3.33, the highest of any position, and held seven of the top ten places. PER tends to reward rebounding and close-range scoring, so part of this may reflect the metric.',
  },
  {
    icon: '\uD83D\uDCB0',
    iconClass: 'overpaid',
    title: 'Top Salaries Split Evenly',
    description:
      'Of the 50 players earning $25M or more, 24 (48%) had a positive surplus. That is close to what a fitted line produces by design, so it does not show that teams overpay stars.',
  },
]

export default function FindingsSection() {
  const [ref, isVisible] = useInView()
  const [ref2, isVisible2] = useInView()

  return (
    <section id="findings">
      <div className="section-court-bg" />

      <div ref={ref} className={`container fade-in ${isVisible ? 'visible' : ''}`}>
        <div className="section-label">Chapter 5</div>
        <h2 className="section-title">Key Discoveries</h2>
        <p className="section-subtitle">
          What the first, single-season analysis found among 200 players.
        </p>

        <div className="insights-grid">
          {insights.map((item) => (
            <div className="insight-card" key={item.title}>
              {item.img && (
                <img
                  className="insight-card-img"
                  src={item.img}
                  alt=""
                  loading="lazy"
                />
              )}
              <div className={`insight-icon ${item.iconClass}`}>{item.icon}</div>
              <h4>{item.title}</h4>
              <p>{item.description}</p>
            </div>
          ))}
        </div>
      </div>

      <div ref={ref2} className={`container fade-in ${isVisible2 ? 'visible' : ''}`} style={{ marginTop: '3rem' }}>
        <div className="story-block">
          <h3>The Bottom Line</h3>
          <p>
            Players with higher salaries tended to have a higher PER. In this sample, salary accounted for about 30% of the variation (R{"\u00B2"} = 0.30), leaving <strong>about 70% unexplained</strong>. This was measured on the same players used to fit the model.
          </p>
          <p>
            Players earning <strong>$3M{"\u2013"}$15M</strong> averaged a small positive surplus of +0.72, but only 49% of them were above zero.
          </p>
        </div>
      </div>
    </section>
  )
}
