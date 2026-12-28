import { useEffect, useState } from 'react'

// Anchors used by the earlier single-page version.
const OLD_ANCHORS = { results: 'model', reference: 'players', archive: 'dashboards' }

function read() {
  const key = window.location.hash.replace(/^#\/?/, '')
  return OLD_ANCHORS[key] ?? key
}

export default function useRoute() {
  const [route, setRoute] = useState(read)
  useEffect(() => {
    const onChange = () => setRoute(read())
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return route
}
