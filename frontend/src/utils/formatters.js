/**
 * Formata nome próprio em Title Case respeitando preposições em português
 * e preservando numerais romanos e apóstrofos (ex: D'Ávila).
 */
export function toTitleCase(name) {
  if (!name) return ''
  const preps = new Set(['de', 'da', 'do', 'das', 'dos', 'e'])
  const romans = new Set(['ii', 'iii', 'iv', 'v', 'vi'])
  return String(name)
    .trim()
    .split(/\s+/)
    .map((word, index) => {
      const lower = word.toLowerCase()
      if (index > 0 && preps.has(lower)) {
        return lower
      }
      if (romans.has(lower)) {
        return word.toUpperCase()
      }
      if (word.includes("'")) {
        return word
          .split("'")
          .map(p => (p ? p.charAt(0).toUpperCase() + p.slice(1).toLowerCase() : ''))
          .join("'")
      }
      return lower.charAt(0).toUpperCase() + lower.slice(1)
    })
    .join(' ')
}

/**
 * Remove acentos/diacríticos e converte para minúsculas para buscas insensíveis a acentos.
 */
export function normalizarTexto(str) {
  return String(str || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
}
