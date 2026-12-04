
export const CATEGORIES = [
  { name: 'General', color: '#94a3b8' },
  { name: 'Homework', color: '#fb923c' },
  { name: 'Course', color: '#60a5fa' },
  { name: 'Personal', color: '#f472b6' },
]
export const DEFAULT_CATEGORY = 'General'
export const MAX_CATEGORY_LENGTH = 30
export const ADD_CATEGORY_VALUE = Symbol('add-category')

export function categoryClass(category) {
  return `category-${(category || DEFAULT_CATEGORY).toLowerCase()}`
}
