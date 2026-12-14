type List = 'favorites' | 'exclusions'
export class Preferences {
  favorites = $state<string[]>([])
  exclusions = $state<string[]>([])
  error = $state('')
  load() {
    try {
      for (const list of ['favorites', 'exclusions'] as const) {
        const ids: unknown = JSON.parse(localStorage.getItem('sdr.' + list) ?? '[]')
        if (Array.isArray(ids))
          this[list] = ids.filter(
            (id) => typeof id === 'string' && /^[a-zA-Z0-9_.-]{1,100}$/.test(id),
          )
      }
    } catch {
      this.error = 'Receiver preferences are available only during this visit.'
    }
  }
  toggle(list: List, id?: string) {
    const ids = this[list]
    this[list] = !id ? [] : ids.includes(id) ? ids.filter((item) => item !== id) : [...ids, id]
    try {
      localStorage.setItem('sdr.' + list, JSON.stringify(this[list]))
    } catch {
      this.error = 'Receiver preferences are available only during this visit.'
    }
  }
}
