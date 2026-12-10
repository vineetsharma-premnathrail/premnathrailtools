// Premnathrail Portal — Windows desktop shell.
// Loads the live production site, so every deploy to main reaches desktop
// users with no reinstall. The shell only decides where links open:
//   - portal pages + Microsoft sign-in stay in the app
//   - popups the portal opens (documents, PDFs, blobs) open as app windows
//   - Word Online / SharePoint and any other site open in the default browser
//     (the user is already signed into Microsoft 365 there)
//
// v1.1 (owner, 2026-11-26) — it behaves like an installed app, not a window:
//   - closing the window hides it to the tray; the portal page keeps running,
//     so the bell keeps polling and Windows popups keep coming (Quit from the
//     tray icon or File menu really closes it);
//   - starts with Windows, hidden in the tray (tray menu › Start with Windows);
//   - unread count on the taskbar icon and the tray tooltip;
//   - updates itself from the installer the portal admin uploads (updater.js).
const { app, BrowserWindow, Menu, Tray, shell, dialog, ipcMain, nativeImage, powerMonitor } = require('electron')
const fs = require('fs')
const path = require('path')
const { fileURLToPath } = require('url')
const { createUpdater } = require('./updater')

// Packaged builds always load the production site: the PORTAL_URL override is
// for developers running `electron .` only (security review INF-3).
const DEFAULT_APP_URL = 'https://erp.premnathrailtools.cloud'
const APP_URL = app.isPackaged ? DEFAULT_APP_URL : (process.env.PORTAL_URL || DEFAULT_APP_URL)
const APP_HOST = new URL(APP_URL).host
const LOGIN_HOSTS = ['login.microsoftonline.com', 'login.microsoft.com', 'login.live.com', 'aadcdn.msauth.net', 'aadcdn.msftauth.net']
const STATE_FILE = path.join(app.getPath('userData'), 'window-state.json')
const PREFS_FILE = path.join(app.getPath('userData'), 'app-prefs.json')
const ICON_PATH = path.join(__dirname, 'assets', 'icon.png')
// Windows start-up launches the app with this flag: load the portal, stay in the tray.
const HIDDEN_ARG = '--hidden'
const START_HIDDEN = process.argv.includes(HIDDEN_ARG)

app.setAppUserModelId('com.premnathrail.portal')

let mainWindow = null
let tray = null
let isQuitting = false
let unreadCount = 0
let overlayImage = null
// Windows is signing out / shutting down: quit at once, never start an installer.
let sessionEnding = false
// A window that was never shown has no real size: don't save it over the person's layout.
let everShown = false
let offlineRetry = null

function loadPrefs() {
  try { return JSON.parse(fs.readFileSync(PREFS_FILE, 'utf8')) || {} } catch { return {} }
}

function savePrefs(patch) {
  try { fs.writeFileSync(PREFS_FILE, JSON.stringify({ ...loadPrefs(), ...patch })) } catch { /* non-fatal */ }
}

const updater = createUpdater({
  appUrl: APP_URL,
  getSession: () => (mainWindow && !mainWindow.isDestroyed() ? mainWindow.webContents.session : require('electron').session.defaultSession),
  onStateChange: () => refreshTrayMenu(),
  beforeInstall: () => { isQuitting = true },
  installFailed: (message) => {
    isQuitting = false
    refreshTrayMenu()
    dialog.showMessageBox(mainWindow?.isVisible() ? mainWindow : undefined,
      { type: 'warning', title: 'Update not installed', message: 'The update was not installed.', detail: message })
  },
})

function hostOf(url) {
  try { return new URL(url).host } catch { return '' }
}

const isAppUrl = (url) => hostOf(url) === APP_HOST
const isLoginUrl = (url) => LOGIN_HOSTS.includes(hostOf(url))
// The only local page the shell may show is its own bundled offline.html
// (query string allowed: it carries the retry URL and the error text).
const OFFLINE_PAGE = path.resolve(__dirname, 'offline.html')
function isOfflinePage(url) {
  if (!url || !url.startsWith('file:')) return false
  try {
    const u = new URL(url)
    if (u.host && u.host !== 'localhost') return false
    return path.resolve(fileURLToPath(u)).toLowerCase() === OFFLINE_PAGE.toLowerCase()
  } catch { return false }
}
const isInternal = (url) => !url || url === 'about:blank' || url.startsWith('blob:') || url.startsWith('data:') || isOfflinePage(url)

function openExternal(url) {
  if (/^(https?|mailto|tel|ms-word|ms-excel|ms-powerpoint):/i.test(url)) shell.openExternal(url)
}

function loadState() {
  try { return JSON.parse(fs.readFileSync(STATE_FILE, 'utf8')) } catch { return { width: 1400, height: 900, maximized: true } }
}

function saveState(win) {
  if (win.isDestroyed() || !everShown) return
  const state = { ...(win.isMaximized() ? loadState() : win.getBounds()), maximized: win.isMaximized() }
  try { fs.writeFileSync(STATE_FILE, JSON.stringify(state)) } catch { /* non-fatal */ }
}

// Popups the portal opens: blank tabs it later points at a document,
// blob/PDF previews, or same-site pages → in-app window. Anything else → browser.
function attachPopupRules(win) {
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (isInternal(url) || isAppUrl(url) || isLoginUrl(url)) {
      return {
        action: 'allow',
        overrideBrowserWindowOptions: {
          width: 1100, height: 800, autoHideMenuBar: true,
          icon: path.join(__dirname, 'assets', 'icon.png'),
          webPreferences: { contextIsolation: true, sandbox: true, plugins: true },
        },
      }
    }
    openExternal(url)
    return { action: 'deny' }
  })

  win.webContents.on('did-create-window', (child) => {
    attachPopupRules(child)
    // A blank tab the portal redirects to Word Online / SharePoint: hand the
    // URL to the browser and close the empty in-app window.
    child.webContents.on('did-start-navigation', (details) => {
      if (!details.isMainFrame) return
      const url = details.url
      if (isInternal(url) || isAppUrl(url) || isLoginUrl(url)) return
      openExternal(url)
      if (!child.isDestroyed()) child.close()
    })
  })
}

function createWindow() {
  const state = loadState()
  mainWindow = new BrowserWindow({
    width: state.width, height: state.height, x: state.x, y: state.y,
    minWidth: 900, minHeight: 600,
    title: 'Premnathrail Portal',
    icon: path.join(__dirname, 'assets', 'icon.png'),
    show: false,
    // Menu stays for its shortcuts (Alt+←, Alt+Home, F5, zoom); Alt reveals it.
    autoHideMenuBar: true,
    webPreferences: {
      contextIsolation: true, sandbox: true, plugins: true, spellcheck: true,
      preload: path.join(__dirname, 'preload.js'),
      // Hidden in the tray the page must keep its 30 s bell poll on time.
      backgroundThrottling: false,
    },
  })
  mainWindow.once('ready-to-show', () => {
    if (START_HIDDEN) return
    if (state.maximized) mainWindow.maximize()
    mainWindow.show()
  })
  mainWindow.on('show', () => {
    everShown = true
    // Windows can drop the taskbar overlay while the window was hidden.
    if (overlayImage) mainWindow.setOverlayIcon(overlayImage, `${unreadCount} unread notifications`)
  })
  // The X hides to the tray; only Quit (tray / File menu / Windows shutdown) closes.
  mainWindow.on('close', (event) => {
    saveState(mainWindow)
    if (isQuitting) return
    event.preventDefault()
    mainWindow.hide()
    showTrayHintOnce()
  })
  const endingSession = () => { sessionEnding = true; isQuitting = true }
  mainWindow.on('query-session-end', endingSession)
  mainWindow.on('session-end', () => { endingSession(); app.quit() })

  // The portal blocks leaving while a save/upload runs (beforeunload). X → just
  // hide (the work goes on in the tray). Quit → ask; Windows sign-out → don't block it.
  mainWindow.webContents.on('will-prevent-unload', (event) => {
    if (!isQuitting) { mainWindow.hide(); return }
    if (sessionEnding) { event.preventDefault(); return }
    showWindow() // the question must be visible even when quitting from the tray
    const choice = dialog.showMessageBoxSync(mainWindow, {
      type: 'warning', title: 'Still saving',
      message: 'The portal is still saving or uploading something.',
      detail: 'If you quit now, that change may be lost. Wait a moment and quit again, or quit anyway.',
      buttons: ['Stay', 'Quit anyway'], defaultId: 0, cancelId: 0,
    })
    if (choice === 1) event.preventDefault()
    else isQuitting = false
  })

  // Main window may move between the portal and Microsoft sign-in; any other
  // site goes to the browser so the portal page is never lost.
  mainWindow.webContents.on('will-navigate', (event, url) => {
    if (isAppUrl(url) || isLoginUrl(url) || isOfflinePage(url)) return
    event.preventDefault()
    openExternal(url)
  })

  mainWindow.webContents.on('did-fail-load', (_e, code, description, url, isMainFrame) => {
    // -3 = aborted (normal when a navigation is replaced); ignore it.
    if (!isMainFrame || code === -3) return
    mainWindow.loadFile(path.join(__dirname, 'offline.html'), {
      query: { url: url || APP_URL, error: `${description} (${code})` },
    })
    scheduleOfflineRetry()
  })
  mainWindow.webContents.on('did-finish-load', () => {
    if (!isOfflinePage(mainWindow.webContents.getURL())) { clearTimeout(offlineRetry); offlineRetry = null; offlineDelay = 15_000 }
  })

  attachPopupRules(mainWindow)
  mainWindow.loadURL(APP_URL)
}

// Started with Windows before the network was up (or Wi-Fi dropped): keep
// retrying in the background, or the tray app would sit on the offline page
// with no bell and no popups until someone clicks Retry.
let offlineDelay = 15_000
function retryIfOffline() {
  if (!mainWindow || mainWindow.isDestroyed()) return
  if (isOfflinePage(mainWindow.webContents.getURL())) mainWindow.loadURL(APP_URL)
}
function scheduleOfflineRetry() {
  clearTimeout(offlineRetry)
  offlineRetry = setTimeout(retryIfOffline, offlineDelay)
  offlineDelay = Math.min(offlineDelay * 2, 5 * 60_000)
}

function showWindow() {
  if (!mainWindow || mainWindow.isDestroyed()) return
  if (!mainWindow.isVisible()) {
    if (loadState().maximized) mainWindow.maximize()
    mainWindow.show()
  }
  if (mainWindow.isMinimized()) mainWindow.restore()
  mainWindow.focus()
}

function showTrayHintOnce() {
  if (!tray || loadPrefs().trayHintShown) return
  savePrefs({ trayHintShown: true })
  tray.displayBalloon({
    iconType: 'info',
    title: 'Premnathrail Portal is still running',
    content: 'Notifications keep coming here. To close it fully, right-click this icon and choose Quit.',
  })
}

// ---- Start with Windows ------------------------------------------------------
const loginItemQuery = () => ({ path: process.execPath, args: [HIDDEN_ARG] })

function startsWithWindows() {
  return app.getLoginItemSettings(loginItemQuery()).openAtLogin
}

function setStartWithWindows(on) {
  app.setLoginItemSettings({ ...loginItemQuery(), openAtLogin: on })
  savePrefs({ autoStartDecided: true })
  refreshTrayMenu()
}

// On by default (owner): set once on the first run; the person's own choice wins after that.
function applyDefaultAutoStart() {
  if (!app.isPackaged || loadPrefs().autoStartDecided) return
  setStartWithWindows(true)
}

// ---- Tray ----------------------------------------------------------------------
function trayImage() {
  const img = nativeImage.createFromPath(ICON_PATH)
  return img.isEmpty() ? img : img.resize({ width: 32, height: 32, quality: 'best' })
}

function trayTooltip() {
  if (unreadCount <= 0) return 'Premnathrail Portal'
  return `Premnathrail Portal — ${unreadCount} unread notification${unreadCount === 1 ? '' : 's'}`
}

async function checkForUpdatesManually() {
  const result = await updater.check({ manual: true })
  const box = (type, message, detail) => dialog.showMessageBox(mainWindow?.isVisible() ? mainWindow : undefined,
    { type, title: 'Check for updates', message, detail })
  if (result.kind === 'latest') return box('info', 'You have the latest version.', `Version ${result.version}`)
  if (result.kind === 'busy') return box('info', 'An update check is already running.', 'You will get a popup when the update is ready.')
  if (result.kind === 'error') return box('warning', 'The update could not be checked or downloaded.', result.message)
  if (result.kind === 'ready') {
    const { response } = await dialog.showMessageBox(mainWindow?.isVisible() ? mainWindow : undefined, {
      type: 'info', title: 'Update ready', message: `Version ${result.version} is ready to install.`,
      detail: 'The app closes, installs it and opens again (about half a minute).',
      buttons: ['Restart and update', 'Later'], defaultId: 0, cancelId: 1,
    })
    if (response === 0) updater.install()
  }
}

function refreshTrayMenu() {
  if (!tray) return
  const ready = updater.readyVersion()
  tray.setToolTip(trayTooltip())
  tray.setContextMenu(Menu.buildFromTemplate([
    { label: 'Open Premnathrail Portal', click: showWindow },
    { type: 'separator' },
    ready
      ? { label: `Restart to update (version ${ready})`, click: () => updater.install() }
      : { label: 'Check for updates', click: () => { void checkForUpdatesManually() } },
    {
      label: 'Start with Windows', type: 'checkbox', checked: startsWithWindows(),
      enabled: app.isPackaged, click: (item) => setStartWithWindows(item.checked),
    },
    { type: 'separator' },
    { label: `Version ${app.getVersion()}`, enabled: false },
    { label: 'Quit', click: () => { isQuitting = true; app.quit() } },
  ]))
}

function createTray() {
  tray = new Tray(trayImage())
  tray.on('click', showWindow)
  tray.on('double-click', showWindow)
  refreshTrayMenu()
}

// ---- Messages from the portal page (preload.js) --------------------------------
// Accepted only from the main window while it shows the portal itself.
function fromPortal(event) {
  return !!mainWindow && !mainWindow.isDestroyed() && event.sender === mainWindow.webContents
    && isAppUrl(event.senderFrame?.url || '')
}

ipcMain.on('pn:show-window', (event) => { if (fromPortal(event)) showWindow() })

ipcMain.on('pn:unread', (event, count, badge) => {
  if (!fromPortal(event)) return
  const n = Number.isInteger(count) && count >= 0 && count <= 9999 ? count : 0
  unreadCount = n
  let overlay = null
  if (n > 0 && typeof badge === 'string' && badge.startsWith('data:image/png;base64,') && badge.length < 50_000) {
    const img = nativeImage.createFromDataURL(badge)
    overlay = img.isEmpty() ? null : img
  }
  overlayImage = overlay
  mainWindow.setOverlayIcon(overlay, n > 0 ? `${n} unread notifications` : '')
  if (tray) tray.setToolTip(trayTooltip())
})

function buildMenu() {
  const focused = () => BrowserWindow.getFocusedWindow()
  // Zoom level 0 = 100%; each 0.5 step ≈ 10%. Clamped to about 33%–300%.
  const setZoom = (next) => {
    const wc = focused()?.webContents
    if (!wc) return
    wc.setZoomLevel(Math.max(-6, Math.min(6, next(wc.getZoomLevel()))))
  }
  const template = [
    {
      label: 'File',
      submenu: [
        { label: 'Home', accelerator: 'Alt+Home', click: () => mainWindow?.loadURL(APP_URL) },
        { label: 'Open in Browser', click: () => { const w = focused(); if (w) openExternal(w.webContents.getURL()) } },
        { label: 'Check for Updates', click: () => { void checkForUpdatesManually() } },
        { type: 'separator' },
        // Main window → tray; a document popup → closed.
        { label: 'Close Window', accelerator: 'Ctrl+W', click: () => focused()?.close() },
        { label: 'Quit', accelerator: 'Ctrl+Q', click: () => { isQuitting = true; app.quit() } },
      ],
    },
    { role: 'editMenu' },
    {
      label: 'View',
      submenu: [
        { label: 'Back', accelerator: 'Alt+Left', click: () => focused()?.webContents.navigationHistory.goBack() },
        { label: 'Forward', accelerator: 'Alt+Right', click: () => focused()?.webContents.navigationHistory.goForward() },
        { role: 'reload' },
        { role: 'forceReload' },
        { type: 'separator' },
        // Explicit zoom items: the built-in zoomIn role listens only for
        // Ctrl+Plus (Shift+=), so plain Ctrl+= and the numpad + did nothing.
        { label: 'Actual Size', accelerator: 'CommandOrControl+0', click: () => setZoom(() => 0) },
        { label: 'Zoom In', accelerator: 'CommandOrControl+=', click: () => setZoom((z) => z + 0.5) },
        { label: 'Zoom Out', accelerator: 'CommandOrControl+-', click: () => setZoom((z) => z - 0.5) },
        // Same actions on the other keys people press; hidden, shortcut only.
        { label: 'Zoom In', accelerator: 'CommandOrControl+Plus', visible: false, acceleratorWorksWhenHidden: true, click: () => setZoom((z) => z + 0.5) },
        { label: 'Zoom In', accelerator: 'CommandOrControl+numadd', visible: false, acceleratorWorksWhenHidden: true, click: () => setZoom((z) => z + 0.5) },
        { label: 'Zoom Out', accelerator: 'CommandOrControl+numsub', visible: false, acceleratorWorksWhenHidden: true, click: () => setZoom((z) => z - 0.5) },
        { label: 'Actual Size', accelerator: 'CommandOrControl+num0', visible: false, acceleratorWorksWhenHidden: true, click: () => setZoom(() => 0) },
        { type: 'separator' },
        { role: 'togglefullscreen' },
        { role: 'toggleDevTools' },
      ],
    },
    {
      label: 'Help',
      submenu: [{
        label: 'About',
        click: () => dialog.showMessageBox({
          type: 'info', title: 'About',
          message: 'Premnathrail Portal',
          detail: `Version ${app.getVersion()}\nServer: ${APP_URL}`,
        }),
      }],
    },
  ]
  Menu.setApplicationMenu(Menu.buildFromTemplate(template))
}

// One copy only: launching again focuses the open window.
if (!app.requestSingleInstanceLock()) {
  app.quit()
} else {
  // Opening the app again (Start menu / desktop icon) brings back the tray window.
  app.on('second-instance', () => showWindow())
  app.whenReady().then(() => {
    buildMenu()
    createWindow()
    createTray()
    applyDefaultAutoStart()
    updater.start()
    // Back from sleep / screen unlocked: reconnect at once if we were offline.
    powerMonitor.on('resume', () => { offlineDelay = 15_000; retryIfOffline() })
    powerMonitor.on('unlock-screen', () => { offlineDelay = 15_000; retryIfOffline() })
  })
  app.on('before-quit', () => { isQuitting = true })
  // 'quit' = the point of no return (a 'Stay' above cancels before this).
  app.on('quit', () => {
    updater.stop()
    // A downloaded update installs quietly as the app closes — never during
    // Windows sign-out / shutdown, where it could be killed half-way.
    if (!sessionEnding) updater.installOnQuit()
  })
  app.on('window-all-closed', () => app.quit())
}
