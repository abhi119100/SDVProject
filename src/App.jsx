import AuthorSection from './components/AuthorSection'
import DashboardLinks from './components/DashboardLinks'
import DataSection from './components/DataSection'
import FindingsSection from './components/FindingsSection'
import Footer from './components/Footer'
import Hero from './components/Hero'
import LimitationsSection from './components/LimitationsSection'
import Navbar from './components/Navbar'
import PlayerComparison from './components/PlayerComparison'
import ProblemSection from './components/ProblemSection'
import Project1Section from './components/Project1Section'
import Project2Section from './components/Project2Section'
import ReferenceSeason from './components/ReferenceSeason'
import StealsSection from './components/StealsSection'
import ToolsSection from './components/ToolsSection'
import useScrollSpy from './hooks/useScrollSpy'

const SECTION_IDS = ['reference', 'archive']

export default function App() {
  const activeSection = useScrollSpy(SECTION_IDS)

  return (
    <>
      <Navbar activeSection={activeSection} />
      <Hero />
      <ReferenceSeason />

      <details id="archive" className="original-analysis">
        <summary className="container">Original analysis archive</summary>
        <p className="container reference-note">
          These charts, findings, Tableau embeds, and salary comparisons use the original
          2024–25 snapshot and its earlier eligibility rules.
        </p>
        <ProblemSection />

        <div className="divider" />
        <DataSection />

        <div className="divider" />
        <Project1Section />

        <div className="divider" />
        <Project2Section />

        <div className="divider" />
        <StealsSection />

        <div className="divider" />
        <FindingsSection />

        <div className="divider" />
        <PlayerComparison />

        <div className="divider" />
        <LimitationsSection />

        <div className="divider" />
        <ToolsSection />

        <div className="divider" />
        <DashboardLinks />
      </details>

      <div className="divider" />
      <AuthorSection />

      <Footer />
    </>
  )
}
