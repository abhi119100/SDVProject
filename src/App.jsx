import { useEffect, useRef } from 'react'
import useRoute from './hooks/useRoute'
import Header from './components/Header'
import Footer from './components/Footer'
import Home from './pages/Home'
import Value from './pages/Value'
import Players from './pages/Players'
import Model from './pages/Model'
import Data from './pages/Data'
import Dashboards from './pages/Dashboards'

const PAGES = {
  '': { title: 'NBA Player Value', Page: Home },
  value: { title: 'Value map', Page: Value },
  players: { title: 'Players', Page: Players },
  model: { title: 'Model', Page: Model },
  data: { title: 'Data', Page: Data },
  dashboards: { title: 'Dashboards', Page: Dashboards },
}

export default function App() {
  const requested = useRoute()
  const route = PAGES[requested] ? requested : ''
  const { title, Page } = PAGES[route]
  const main = useRef(null)
  const previous = useRef(route)

  useEffect(() => {
    document.title = route ? `${title} | NBA Player Value` : title
    if (previous.current !== route) {
      previous.current = route
      window.scrollTo(0, 0)
      main.current.focus({ preventScroll: true })
    }
  }, [route, title])

  return (
    <>
      <Header route={route} />
      <main ref={main} tabIndex={-1}><Page /></main>
      <Footer />
    </>
  )
}
