const OPTIONS = ['All', 'PG', 'SG', 'SF', 'PF', 'C']

export default function PositionFilter({ value, onChange }) {
  return (
    <fieldset className="positions">
      <legend>Position</legend>
      <div>
        {OPTIONS.map(option => (
          <label key={option}>
            <input type="radio" name="position" checked={value === option} onChange={() => onChange(option)} />
            <span>{option}</span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}
