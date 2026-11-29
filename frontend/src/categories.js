
export const CATEGORIES = ['General', 'Homework', 'Course', 'Personal']
export const DEFAULT_CATEGORY = 'General'

export function categoryClass(category) {
  return `category-${(category || DEFAULT_CATEGORY).toLowerCase()}`
}
