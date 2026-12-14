export function destination(value: string) {
  try {
    const url = new URL(value)
    if (/^https?:$/.test(url.protocol) && !url.username && !url.password) return url.href
  } catch {
    return null
  }
  return null
}

export function receiverTab() {
  let tab: Window | null = null
  return (href: string) => {
    if (tab && !tab.closed) {
      try {
        tab.location.replace(href)
        tab.focus()
        return true
      } catch {
        tab = null
      }
    }
    tab = window.open('about:blank', '_blank')
    if (!tab) return false
    tab.opener = null
    tab.location.replace(href)
    return true
  }
}
