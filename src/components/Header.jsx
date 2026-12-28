const LINKS = [
  ['value', 'Value map'], ['players', 'Players'], ['model', 'Model'], ['data', 'Data'], ['dashboards', 'Dashboards'],
]

export default function Header({ route }) {
  return (
    <header className="site-header">
      <div className="wrap header-row">
        <a href="#/" className="brand" aria-current={route === '' ? 'page' : undefined}>NBA Player Value</a>
        <nav aria-label="Pages">
          {LINKS.map(([id, label]) => (
            <a key={id} href={`#/${id}`} aria-current={route === id ? 'page' : undefined}>{label}</a>
          ))}
        </nav>
      </div>
    </header>
  )
}
