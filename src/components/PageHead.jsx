export default function PageHead({ title, children }) {
  return (
    <div className="page-head">
      <div className="wrap">
        <h1>{title}</h1>
        <p>{children}</p>
      </div>
    </div>
  )
}
