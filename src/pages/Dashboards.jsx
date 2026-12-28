import { useState } from 'react'
import PageHead from '../components/PageHead'

const VIEWS = [
  { name: 'Performance', src: 'https://public.tableau.com/views/Project1SDV/NBAPlayerPerformanceDashboard2024-25?:embed=y&:showVizHome=no&:display_count=no&:toolbar=yes', open: 'https://public.tableau.com/app/profile/abhijit.sappidi/viz/Project1SDV/NBAPlayerPerformanceDashboard2024-25' },
  { name: 'Salary', src: 'https://public.tableau.com/views/Project2-1_17762938665760/Dashboard1?:embed=y&:showVizHome=no&:display_count=no&:toolbar=yes', open: 'https://public.tableau.com/app/profile/abhijit.sappidi/viz/Project2-1_17762938665760/Dashboard1' },
]
const plotly = `${import.meta.env.BASE_URL}nba_salary_dashboard.html`

export default function Dashboards() {
  const [view, setView] = useState(VIEWS[0])
  return (
    <>
      <PageHead title="Dashboards">Tableau dashboards from the first version of this project, covering 2024–25 only.</PageHead>
      <div className="wrap page">
        <div className="filters">
          <fieldset className="positions">
            <legend>Dashboard</legend>
            <div>{VIEWS.map(v => (
              <label key={v.name}><input type="radio" name="dashboard" checked={v === view} onChange={() => setView(v)} /><span>{v.name}</span></label>
            ))}</div>
          </fieldset>
          <a className="button" href={view.open}>Open in Tableau</a>
        </div>
        <iframe key={view.name} className="tableau" src={view.src} title={`${view.name} dashboard`} />
        <p className="note">
          These use an earlier sample with looser rules, so some numbers differ from the rest of the site.
          More from that version: <a href={plotly}>Plotly salary chart</a>, <a href="https://colab.research.google.com/drive/120LIrDY7E4Rv74QtGQCaO8xlsG3Kqzvd">Colab notebook</a>.
        </p>
      </div>
    </>
  )
}
