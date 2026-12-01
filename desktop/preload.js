// Bridge between the portal page and the Windows app (v1.1+). Loaded only into
// the main window; main.js also checks every message comes from the portal
// itself. The page uses it through frontend/src/components/erp/desktopNotifications.ts.
const { contextBridge, ipcRenderer } = require('electron')

// Red round badge with the count, drawn here because the page has a canvas and
// the main process doesn't. Windows shows it over the taskbar icon.
function badgeDataUrl(count) {
  const size = 32
  const canvas = document.createElement('canvas')
  canvas.width = size
  canvas.height = size
  const g = canvas.getContext('2d')
  g.fillStyle = '#DC2626'
  g.beginPath()
  g.arc(size / 2, size / 2, size / 2, 0, Math.PI * 2)
  g.fill()
  const label = count > 9 ? '9+' : String(count)
  g.fillStyle = '#FFFFFF'
  g.font = `bold ${label.length > 1 ? 17 : 21}px "Segoe UI", Arial, sans-serif`
  g.textAlign = 'center'
  g.textBaseline = 'middle'
  g.fillText(label, size / 2, size / 2 + 1)
  return canvas.toDataURL('image/png')
}

let lastCount = -1

contextBridge.exposeInMainWorld('premnathrailDesktop', {
  showWindow: () => ipcRenderer.send('pn:show-window'),
  setUnreadCount: (count) => {
    const n = Math.max(0, Math.min(9999, Math.floor(Number(count) || 0)))
    if (n === lastCount) return
    lastCount = n
    let badge = null
    try { badge = n > 0 ? badgeDataUrl(n) : null } catch { badge = null }
    ipcRenderer.send('pn:unread', n, badge)
  },
})
