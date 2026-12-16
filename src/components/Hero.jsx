import useInView from '../hooks/useInView'
import { referenceSummary } from './ReferenceSeason'

export default function Hero() {
  const [ref, isVisible] = useInView()

  return (
    <section className="hero" id="top">
      <div className="court-lines" />
      <div className="hero-ball" />
      <div className="hero-ball" />
      <div className="hero-ball" />

      <div ref={ref} className={`hero-content fade-in ${isVisible ? 'visible' : ''}`}>
        <div className="hero-badge">Data Analytics {'\u00B7'} Sports Intelligence {'\u00B7'} 2024-25 Season</div>

        <h1>
          NBA Player <span>Value</span>
          <br />
          Performance &amp; Salary Efficiency
        </h1>

        <p className="hero-sub">
          Do NBA teams get what they pay for? An analytical deep-dive into the
          2024-25 season, with full-season player comparisons and a salary valuation baseline.
        </p>

        <div className="hero-meta">
          <span>{'\uD83C\uDFC0'} 2024-25 NBA Season</span>
          <span>{'\u00B7'}</span>
          <span>{referenceSummary.player_seasons} Player Seasons</span>
          <span>{'\u00B7'}</span>
          <span>{referenceSummary.valuation_eligible} Eligible Valuations</span>
        </div>

        <a href="#reference" className="hero-cta" style={{ marginTop: '1rem' }}>
          Explore the Analysis
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
            <path d="M7 17L17 7M17 7H7M17 7v10" />
          </svg>
        </a>
      </div>
    </section>
  )
}
