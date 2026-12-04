// Photos for the exported file: read into data URLs so the picture can be drawn into it.

/** Reads each photo into a data URL so the picture can be drawn into the file. A photo the
 *  browser may not read (server does not allow it, or it is gone) maps to null = initials. */
export async function preparePhotos(items: { key: string; url: string }[]): Promise<Map<string, string | null>> {
  const out = new Map<string, string | null>()
  const one = async ({ key, url }: { key: string; url: string }) => {
    // Only our own origin (or an inline picture) is read: a photo on another site is never fetched with our cookies.
    if (!url.startsWith('data:')) {
      let same = false
      try { same = new URL(url, window.location.href).origin === window.location.origin } catch { same = false }
      if (!same) { out.set(key, null); return }
    }
    const ctl = new AbortController()
    const timer = setTimeout(() => ctl.abort(), 8000)
    try {
      const res = await fetch(url, { credentials: 'same-origin', signal: ctl.signal })
      if (!res.ok) throw new Error(String(res.status))
      const blob = await res.blob()
      const dataUrl = await new Promise<string>((resolve, reject) => {
        const r = new FileReader()
        r.onload = () => resolve(String(r.result))
        r.onerror = () => reject(r.error)
        r.readAsDataURL(blob)
      })
      out.set(key, dataUrl)
    } catch {
      out.set(key, null)
    } finally {
      clearTimeout(timer)
    }
  }
  for (let i = 0; i < items.length; i += 12) await Promise.all(items.slice(i, i + 12).map(one))
  return out
}
