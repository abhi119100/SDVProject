import useInView from '../hooks/useInView'
import results from '../data/model-results.json'

export default function Hero() {
  const [ref, isVisible] = useInView()

  return (
    <section className="hero" id="top">
      <div className="court-lines" />
      <div className="hero-ball" />
      <div className="hero-ball" />
      <div className="hero-ball" />

      <div ref={ref} className={`hero-content fade-in ${isVisible ? 'visible' : ''}`}>
        <div className="hero-badge">Five seasons {'\u00B7'} 2021–22 to 2025–26</div>

        <h1>
          NBA Player <span>Value</span>
          <br />
          Performance &amp; Salary Efficiency
        </h1>

        <p className="hero-sub">
          Do NBA teams get what they pay for? Two models trained on past seasons,
          then tested on a full season they never saw.
        </p>

        <div className="hero-meta">
          <span>{results.coverage.player_seasons.toLocaleString()} player seasons</span>
          <span>{'\u00B7'}</span>
          <span>{results.coverage.eligible.toLocaleString()} eligible valuations</span>
          <span>{'\u00B7'}</span>
          <span>{results.split.test} held-out test cases</span>
        </div>

        <a href="#results" className="hero-cta" style={{ marginTop: '1rem' }}>
          See the results
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
            <path d="M7 17L17 7M17 7H7M17 7v10" />
          </svg>
        </a>
      </div>
    </section>
  )
}
