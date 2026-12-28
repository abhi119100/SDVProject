export const signed = (value, digits = 1) => `${value < 0 ? '\u2212' : '+'}${Math.abs(value).toFixed(digits)}`
export const money = value => `$${value.toFixed(1)}M`
const fold = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase()
export const nameMatches = (name, query) => fold(name).includes(fold(query.trim()))
