export type Theme = 'system' | 'light' | 'dark'

export const theme = {
  get: () => (localStorage.getItem('lsport_theme') as Theme) || 'system',
  set(value: Theme) {
    localStorage.setItem('lsport_theme', value)
    document.documentElement.dataset.theme = value
  },
}
