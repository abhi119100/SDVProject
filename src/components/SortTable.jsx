import { useEffect, useState } from 'react'

const STEP = 25

// columns: { key, label, numeric, format }
export default function SortTable({ columns, rows, rowKey, initialSort, caption, leading }) {
  const [sort, setSort] = useState({ key: initialSort, down: true })
  const [limit, setLimit] = useState(STEP)
  useEffect(() => setLimit(STEP), [rows])

  const sorted = [...rows].sort((a, b) => {
    const order = typeof a[sort.key] === 'number' ? a[sort.key] - b[sort.key] : a[sort.key].localeCompare(b[sort.key])
    return sort.down ? -order : order
  })
  const choose = (key, numeric) =>
    setSort(s => (s.key === key ? { key, down: !s.down } : { key, down: Boolean(numeric) }))

  if (!rows.length) return <p className="empty">No players match. Try a shorter name or another position.</p>

  return (
    <>
      <div className="table-scroll">
        <table>
          <caption className="sr-only">{caption}</caption>
          <thead>
            <tr>
              {leading && <th scope="col">{leading.label}</th>}
              {columns.map(({ key, label, numeric }) => (
                <th key={key} scope="col" className={numeric ? 'num' : undefined}
                  aria-sort={sort.key === key ? (sort.down ? 'descending' : 'ascending') : undefined}>
                  <button type="button" onClick={() => choose(key, numeric)}>
                    {label}<span aria-hidden="true">{sort.key === key ? (sort.down ? ' ↓' : ' ↑') : ''}</span>
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {sorted.slice(0, limit).map(row => (
              <tr key={row[rowKey]}>
                {leading && <td>{leading.render(row)}</td>}
                {columns.map(({ key, numeric, format }, i) => {
                  const content = format ? format(row[key]) : row[key]
                  return i === 0
                    ? <th key={key} scope="row">{content}</th>
                    : <td key={key} className={numeric ? 'num' : undefined}>{content}</td>
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="table-foot">
        <span>Showing {Math.min(limit, rows.length)} of {rows.length} players</span>
        {limit < rows.length && <button type="button" className="button" onClick={() => setLimit(l => l + STEP)}>Show {Math.min(STEP, rows.length - limit)} more</button>}
      </p>
    </>
  )
}
