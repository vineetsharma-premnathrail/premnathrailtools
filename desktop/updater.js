// Auto-update for the Windows app (v1.1+, owner 2026-11-26).
//
// No separate update server: the portal already keeps ONE installer that the
// portal admin uploads on the Windows app page (backend organization/
// services/desktop_app.py, which pins the exact checked file by its SharePoint
// eTag). This checks that page's details with the signed-in person's own
// session, downloads a newer installer in the background, and installs it
// silently on "Restart to update" or when the app is quit.
//
// Checks before an installer is ever run:
//   - version on the server is newer than this app's (and not one that was
//     already tried and didn't change the version — a mistyped upload);
//   - the download link is https on *.sharepoint.com;
//   - size matches what the server recorded and the file starts with "MZ";
//   - SHA-256 taken while downloading is re-checked right before it runs;
//   - when EXPECTED_SIGNER_THUMBPRINT is set (after the code-signing
//     certificate is bought), the installer must carry a valid Authenticode
//     signature from exactly that certificate, and any error refuses it.
const { app, net, Notification } = require('electron')
const { execFile, spawn } = require('child_process')
const crypto = require('crypto')
const fs = require('fs')
const path = require('path')

// Thumbprint (SHA-1, hex, no spaces) of the company's code-signing certificate.
// Empty until a certificate is bought; set it in the same release that is first signed.
const EXPECTED_SIGNER_THUMBPRINT = ''

const CHECK_EVERY_MS = 3 * 60 * 60 * 1000
const RETRY_AFTER_SKIP_MS = 20 * 60 * 1000
const FIRST_CHECK_MS = 2 * 60 * 1000
const API_TIMEOUT_MS = 30 * 1000
const STALL_TIMEOUT_MS = 60 * 1000
const UPDATES_DIR = path.join(app.getPath('userData'), 'updates')
const ATTEMPT_FILE = path.join(app.getPath('userData'), 'update-attempt.json')
const POWERSHELL = path.join(process.env.SystemRoot || 'C:\\Windows', 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe')

function parseVersion(v) {
  const m = /^(\d+)\.(\d+)\.(\d+)/.exec(String(v || '').trim())
  return m ? [Number(m[1]), Number(m[2]), Number(m[3])] : null
}

function isNewer(remote, local) {
  const a = parseVersion(remote)
  const b = parseVersion(local)
  if (!a || !b) return false
  for (let i = 0; i < 3; i++) if (a[i] !== b[i]) return a[i] > b[i]
  return false
}

class UpdateError extends Error {
  constructor(message, { quiet = false } = {}) { super(message); this.quiet = quiet }
}

/** GET a portal API with the app's sign-in cookies; JSON back. */
function portalJson(ses, url) {
  return new Promise((resolve, reject) => {
    const req = net.request({ url, session: ses, useSessionCookies: true, redirect: 'error' })
    const timer = setTimeout(() => {
      req.abort()
      reject(new UpdateError('The portal did not answer in time. It will try again later.', { quiet: true }))
    }, API_TIMEOUT_MS)
    req.setHeader('Accept', 'application/json')
    let body = ''
    req.on('response', (res) => {
      res.on('data', (chunk) => { if (body.length < 100_000) body += chunk.toString('utf8') })
      res.on('end', () => {
        clearTimeout(timer)
        if (res.statusCode === 401) return reject(new UpdateError('You are signed out. Open the portal, sign in, then check again.', { quiet: true }))
        if (res.statusCode === 423) return reject(new UpdateError('The portal is locked. Unlock it with your app password, then check again.', { quiet: true }))
        if (res.statusCode !== 200) {
          let detail = ''
          try { detail = JSON.parse(body).detail || '' } catch { /* not JSON */ }
          return reject(new UpdateError(`The portal answered ${res.statusCode}${detail ? `: ${detail}` : ''}. Try again later.`))
        }
        try { resolve(JSON.parse(body)) } catch { reject(new UpdateError('The portal sent an unreadable answer. Try again later.')) }
      })
    })
    req.on('error', (e) => {
      clearTimeout(timer)
      reject(new UpdateError(`Could not reach the portal (${e.message}). Check the internet connection and try again.`, { quiet: true }))
    })
    req.end()
  })
}

function isSharePointUrl(url) {
  try {
    const u = new URL(url)
    return u.protocol === 'https:' && (u.hostname === 'sharepoint.com' || u.hostname.endsWith('.sharepoint.com'))
  } catch { return false }
}

/** Stream the installer to disk (no cookies: a pre-signed SharePoint link). Resolves { size, sha256 }. */
function download(url, file, expectedSize) {
  return new Promise((resolve, reject) => {
    let settled = false
    let out = null
    let stall = null
    const fail = (err) => {
      if (settled) return
      settled = true
      clearTimeout(stall)
      try { req.abort() } catch { /* already done */ }
      if (out) out.destroy()
      fs.rmSync(file, { force: true })
      reject(err)
    }
    const armStall = () => {
      clearTimeout(stall)
      stall = setTimeout(() => fail(new UpdateError('The installer download stalled. It will try again later.', { quiet: true })), STALL_TIMEOUT_MS)
    }
    const req = net.request({ url, redirect: 'manual' })
    armStall()
    req.on('redirect', (_status, _method, redirectUrl) => {
      if (isSharePointUrl(redirectUrl)) req.followRedirect()
      else fail(new UpdateError('The installer link pointed outside SharePoint, so it was not downloaded. Tell the portal admin.'))
    })
    req.on('response', (res) => {
      if (res.statusCode !== 200) return fail(new UpdateError(`The installer download failed (${res.statusCode}). Try again later.`))
      out = fs.createWriteStream(file)
      out.on('error', (e) => fail(new UpdateError(`Could not save the installer (${e.message}). Free some disk space or check the antivirus, then check for updates again.`)))
      const hash = crypto.createHash('sha256')
      let size = 0
      res.on('data', (chunk) => {
        if (settled) return
        armStall()
        size += chunk.length
        if (expectedSize && size > expectedSize) {
          return fail(new UpdateError('The downloaded installer is bigger than the one on the portal. Ask the portal admin to upload it again.'))
        }
        hash.update(chunk)
        // Backpressure: hold the network while the disk catches up.
        if (!out.write(chunk)) { res.pause(); out.once('drain', () => res.resume()) }
      })
      res.on('end', () => {
        if (settled) return
        clearTimeout(stall)
        out.end((err) => {
          if (err) return fail(new UpdateError(`Could not save the installer (${err.message}). Free some disk space, then check for updates again.`))
          if (settled) return
          settled = true
          resolve({ size, sha256: hash.digest('hex') })
        })
      })
      res.on('error', (e) => fail(new UpdateError(`The installer download stopped (${e.message}). It will try again later.`, { quiet: true })))
    })
    req.on('error', (e) => fail(new UpdateError(`The installer download failed (${e.message}). It will try again later.`, { quiet: true })))
    req.end()
  })
}

function sha256Of(file) {
  return new Promise((resolve, reject) => {
    const hash = crypto.createHash('sha256')
    fs.createReadStream(file)
      .on('data', (c) => hash.update(c))
      .on('end', () => resolve(hash.digest('hex')))
      .on('error', reject)
  })
}

function readHead(file, n) {
  const fd = fs.openSync(file, 'r')
  try { const buf = Buffer.alloc(n); fs.readSync(fd, buf, 0, n, 0); return buf } finally { fs.closeSync(fd) }
}

/** Authenticode status + certificate thumbprint (path passed via env, never in the command). */
function signatureOf(file) {
  return new Promise((resolve) => {
    const cmd = '$s = Get-AuthenticodeSignature -LiteralPath $env:PN_SIG_FILE; ' +
      'Write-Output ("{0}|{1}" -f $s.Status, $(if ($s.SignerCertificate) { $s.SignerCertificate.Thumbprint } else { "" }))'
    execFile(POWERSHELL, ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-Command', cmd],
      { env: { ...process.env, PN_SIG_FILE: file }, windowsHide: true, timeout: 60_000 },
      (err, stdout) => {
        if (err) return resolve({ status: 'Error', thumbprint: '' })
        const [status = 'Error', thumbprint = ''] = String(stdout).trim().split('|')
        resolve({ status, thumbprint: thumbprint.trim().toUpperCase() })
      })
  })
}

/** Fail-closed once a certificate is configured; unsigned releases (today) skip it. */
async function checkSignature(installer) {
  if (!EXPECTED_SIGNER_THUMBPRINT) return
  const sig = await signatureOf(installer)
  if (sig.status !== 'Valid' || sig.thumbprint !== EXPECTED_SIGNER_THUMBPRINT.toUpperCase()) {
    throw new UpdateError('The new installer is not signed with the Premnath Rail Tools certificate, so it was not installed. Tell the portal admin to upload the signed Setup file.')
  }
}

function cleanUpdatesDir() {
  try { for (const f of fs.readdirSync(UPDATES_DIR)) fs.rmSync(path.join(UPDATES_DIR, f), { force: true }) } catch { /* not there yet */ }
}

function readAttempt() {
  try { return JSON.parse(fs.readFileSync(ATTEMPT_FILE, 'utf8')) || {} } catch { return {} }
}

function writeAttempt(data) {
  try { fs.writeFileSync(ATTEMPT_FILE, JSON.stringify(data)) } catch { /* non-fatal */ }
}

/**
 * @param {{ appUrl: string, getSession: () => Electron.Session, onStateChange: () => void,
 *           beforeInstall: () => void, installFailed: (message: string) => void }} opts
 */
function createUpdater({ appUrl, getSession, onStateChange, beforeInstall, installFailed }) {
  let busy = false
  let ready = null // { version, file, sha256 }
  let timer = null
  let firstTimer = null
  let retryTimer = null
  let readyNote = null // keep a reference, or the click handler can be garbage-collected

  // Installed version X but still running an older one: that upload's version
  // label is wrong. Don't retry it on every quit; wait for a different version.
  function triedAndFailed(version) {
    const a = readAttempt()
    return a.version === version && a.from === app.getVersion()
  }

  async function check({ manual = false } = {}) {
    if (busy) return { kind: 'busy' }
    if (ready) return { kind: 'ready', version: ready.version }
    busy = true
    try {
      const info = await portalJson(getSession(), `${appUrl}/api/v1/desktop-app`)
      if (!info || !info.available || !isNewer(info.version, app.getVersion())) {
        return { kind: 'latest', version: app.getVersion() }
      }
      const version = String(info.version)
      if (triedAndFailed(version)) {
        return {
          kind: 'error',
          message: `Version ${version} was installed but the app still reports ${app.getVersion()}. The uploaded file may carry the wrong version number; ask the portal admin to check it and upload it again.`,
        }
      }
      const { url } = await portalJson(getSession(), `${appUrl}/api/v1/desktop-app/download-link`)
      if (!isSharePointUrl(url)) throw new UpdateError('The installer link is not a SharePoint link, so it was not downloaded. Tell the portal admin.')

      fs.mkdirSync(UPDATES_DIR, { recursive: true })
      cleanUpdatesDir()
      const file = path.join(UPDATES_DIR, `PremnathrailPortal-Setup-${version.replace(/[^0-9A-Za-z.+-]/g, '_')}.exe`)
      const part = `${file}.part`
      const { size, sha256 } = await download(url, part, Number(info.file_size) || 0)
      if (info.file_size && size !== Number(info.file_size)) {
        fs.rmSync(part, { force: true })
        throw new UpdateError('The installer download was incomplete. It will try again later.')
      }
      if (!readHead(part, 2).equals(Buffer.from('MZ'))) {
        fs.rmSync(part, { force: true })
        throw new UpdateError('The downloaded file is not a Windows installer. Tell the portal admin to upload the Setup .exe again.')
      }
      fs.renameSync(part, file)
      try { await checkSignature(file) } catch (e) { fs.rmSync(file, { force: true }); throw e }

      ready = { version, file, sha256 }
      onStateChange()
      if (Notification.isSupported()) {
        readyNote = new Notification({
          title: `Update ready: version ${version}`,
          body: 'Click to restart the app and install it now, or it installs the next time you quit.',
        })
        readyNote.on('click', () => { void install() })
        readyNote.show()
      }
      return { kind: 'ready', version }
    } catch (e) {
      if (!manual && e instanceof UpdateError && e.quiet) {
        // Locked / signed out / offline: try again sooner than the 3-hour cycle.
        clearTimeout(retryTimer)
        retryTimer = setTimeout(() => { void check() }, RETRY_AFTER_SKIP_MS)
        return { kind: 'skipped' }
      }
      return { kind: 'error', message: e instanceof UpdateError ? e.message : `The update check failed (${e.message}). Try again later.` }
    } finally {
      busy = false
    }
  }

  /** The downloaded file is still the one that was checked (it sat in a user-writable folder). */
  async function stillIntact() {
    if (!ready || !fs.existsSync(ready.file)) return false
    try {
      if ((await sha256Of(ready.file)) !== ready.sha256) return false
      await checkSignature(ready.file)
      return true
    } catch { return false }
  }

  function dropReady() {
    if (ready) fs.rmSync(ready.file, { force: true })
    ready = null
    onStateChange()
  }

  function spawnInstaller(file, relaunch) {
    return new Promise((resolve) => {
      const args = ['/S', '--updated']
      if (relaunch) args.push('--force-run')
      let child
      try {
        child = spawn(file, args, { detached: true, stdio: 'ignore', windowsHide: true })
      } catch (e) { return resolve(e) }
      child.once('error', (e) => resolve(e))
      child.once('spawn', () => { child.unref(); resolve(null) })
    })
  }

  /** "Restart to update": install silently, the installer starts the app again. */
  async function install() {
    if (!ready || busy) return
    busy = true
    try {
      const target = ready
      if (!(await stillIntact())) {
        dropReady()
        installFailed('The downloaded update file was changed or removed (an antivirus may have taken it), so it was not installed. Use Check for updates to download it again.')
        return
      }
      writeAttempt({ version: target.version, from: app.getVersion() })
      beforeInstall()
      const err = await spawnInstaller(target.file, true)
      if (err) {
        installFailed(`The update installer could not start (${err.message}). Your antivirus or Windows may have blocked it; try again later or install it from the Windows app page.`)
        return
      }
      ready = null
      app.quit()
    } finally {
      busy = false
    }
  }

  return {
    start() {
      cleanUpdatesDir()
      if (!app.isPackaged) return // `npm start` never updates itself
      firstTimer = setTimeout(() => { void check() }, FIRST_CHECK_MS)
      timer = setInterval(() => { void check() }, CHECK_EVERY_MS)
    },
    stop() {
      clearTimeout(firstTimer)
      clearTimeout(retryTimer)
      clearInterval(timer)
    },
    check,
    install,
    /**
     * Called from app 'quit' (the point of no return), never during Windows
     * shutdown / sign-out: a silent install there could be killed half-way.
     * Synchronous hash check, no relaunch.
     */
    installOnQuit() {
      if (!ready || !fs.existsSync(ready.file)) return
      try {
        const sum = crypto.createHash('sha256').update(fs.readFileSync(ready.file)).digest('hex')
        // Same bytes as the file that passed every check (incl. the signature) at download.
        if (sum !== ready.sha256) return
      } catch { return }
      writeAttempt({ version: ready.version, from: app.getVersion() })
      try {
        spawn(ready.file, ['/S', '--updated'], { detached: true, stdio: 'ignore', windowsHide: true })
          .on('error', () => { /* app is exiting; the next start downloads it again */ })
          .unref()
      } catch { /* same */ }
      ready = null
    },
    readyVersion() { return ready ? ready.version : null },
  }
}

module.exports = { createUpdater, isNewer }
