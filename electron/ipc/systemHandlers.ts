import { ipcMain, shell, app } from 'electron'
import os from 'os'
import fs from 'fs'
import path from 'path'
import { exec, execSync } from 'child_process'
import util from 'util'

const execPromise = util.promisify(exec)

// ── Memory file paths (mirrors memory_manager.py) ─────────────────────────────
const MEMORY_DIR = path.join(os.homedir(), 'Luna_Memory')
const FACTS_FILE = path.join(MEMORY_DIR, 'user_facts.json')
const CHAT_FILE  = path.join(MEMORY_DIR, 'chat_history.json')

function ensureMemoryDir() {
  if (!fs.existsSync(MEMORY_DIR)) fs.mkdirSync(MEMORY_DIR, { recursive: true })
}

function readFacts(): Array<{ id: string; content: string; timestamp: number }> {
  ensureMemoryDir()
  try {
    const raw = fs.readFileSync(FACTS_FILE, 'utf-8')
    const data = JSON.parse(raw)
    if (Array.isArray(data)) {
      return data.map((item, i) => {
        if (typeof item === 'string') return { id: `fact-${i}`, content: item, timestamp: Date.now() }
        return item as { id: string; content: string; timestamp: number }
      })
    }
    return []
  } catch {
    return []
  }
}

function writeFacts(facts: Array<{ id: string; content: string; timestamp: number }>) {
  ensureMemoryDir()
  fs.writeFileSync(FACTS_FILE, JSON.stringify(facts, null, 2), 'utf-8')
}

// ── Voice config file (mirrors main.py's voice_config.txt reader) ─────────────
const VOICE_CONFIG = path.join(app.getPath('userData'), 'voice_config.txt')

// ═══════════════════════════════════════════════════════════════════════════════
//  ROBUST WINDOWS APP LAUNCHER ENGINE
//  Mirrors app_launcher.py — handles 200+ apps with fuzzy matching + deep search
// ═══════════════════════════════════════════════════════════════════════════════

// Known apps dictionary: maps common names to launch commands or exe search targets
// "cmd" = direct launch command, "search" = search for .exe in common dirs
const KNOWN_APPS: Record<string, { cmd?: string | string[]; search?: string; uwp?: string }> = {
  // --- Windows built-ins ---
  'notepad':           { cmd: 'notepad.exe' },
  'calculator':        { cmd: 'calc.exe' },
  'calc':              { cmd: 'calc.exe' },
  'paint':             { cmd: 'mspaint.exe' },
  'ms paint':          { cmd: 'mspaint.exe' },
  'wordpad':           { cmd: 'write.exe' },
  'snipping tool':     { cmd: 'snippingtool.exe' },
  'file explorer':     { cmd: 'explorer.exe' },
  'explorer':          { cmd: 'explorer.exe' },
  'this pc':           { cmd: 'explorer.exe' },
  'my computer':       { cmd: 'explorer.exe' },
  'files':             { cmd: 'explorer.exe' },
  'control panel':     { cmd: 'control.exe' },
  'task manager':      { cmd: 'taskmgr.exe' },
  'cmd':               { cmd: 'cmd.exe' },
  'command prompt':    { cmd: 'cmd.exe' },
  'powershell':        { cmd: 'powershell.exe' },
  'terminal':          { cmd: 'wt.exe' },
  'windows terminal':  { cmd: 'wt.exe' },
  'registry editor':   { cmd: 'regedit.exe' },
  'device manager':    { cmd: 'devmgmt.msc' },
  'disk management':   { cmd: 'diskmgmt.msc' },
  'services':          { cmd: 'services.msc' },
  'magnifier':         { cmd: 'magnify.exe' },
  'character map':     { cmd: 'charmap.exe' },

  // --- UWP / Store apps ---
  'settings':          { uwp: 'ms-settings:' },
  'windows settings':  { uwp: 'ms-settings:' },
  'photos':            { uwp: 'Microsoft.Windows.Photos_8wekyb3d8bbwe!App' },
  'camera':            { uwp: 'Microsoft.WindowsCamera_8wekyb3d8bbwe!App' },
  'mail':              { uwp: 'microsoft.windowscommunicationsapps_8wekyb3d8bbwe!microsoft.windowslive.mail' },
  'calendar':          { uwp: 'microsoft.windowscommunicationsapps_8wekyb3d8bbwe!microsoft.windowslive.calendar' },
  'weather':           { uwp: 'Microsoft.BingWeather_8wekyb3d8bbwe!App' },
  'clock':             { uwp: 'Microsoft.WindowsAlarms_8wekyb3d8bbwe!App' },
  'alarms':            { uwp: 'Microsoft.WindowsAlarms_8wekyb3d8bbwe!App' },
  'xbox':              { uwp: 'Microsoft.GamingApp_8wekyb3d8bbwe!Microsoft.Xbox.App' },
  'microsoft store':   { uwp: 'ms-windows-store:' },
  'store':             { uwp: 'ms-windows-store:' },
  'sticky notes':      { uwp: 'Microsoft.MicrosoftStickyNotes_8wekyb3d8bbwe!App' },

  // --- Browsers ---
  'edge':              { cmd: 'msedge.exe' },
  'microsoft edge':    { cmd: 'msedge.exe' },
  'chrome':            { search: 'chrome.exe' },
  'google chrome':     { search: 'chrome.exe' },
  'firefox':           { search: 'firefox.exe' },
  'brave':             { search: 'brave.exe' },
  'opera':             { search: 'opera.exe' },

  // --- Microsoft Office ---
  'word':              { cmd: 'winword.exe' },
  'ms word':           { cmd: 'winword.exe' },
  'microsoft word':    { cmd: 'winword.exe' },
  'excel':             { cmd: 'excel.exe' },
  'ms excel':          { cmd: 'excel.exe' },
  'microsoft excel':   { cmd: 'excel.exe' },
  'powerpoint':        { cmd: 'powerpnt.exe' },
  'ms powerpoint':     { cmd: 'powerpnt.exe' },
  'ppt':               { cmd: 'powerpnt.exe' },
  'outlook':           { cmd: 'outlook.exe' },
  'onenote':           { cmd: 'onenote.exe' },
  'access':            { cmd: 'msaccess.exe' },
  'teams':             { uwp: 'ms-teams:' },
  'microsoft teams':   { uwp: 'ms-teams:' },

  // --- Communication / Social ---
  'spotify':           { search: 'Spotify.exe' },
  'discord':           { search: 'Discord.exe' },
  'whatsapp':          { search: 'WhatsApp.exe' },
  'telegram':          { search: 'Telegram.exe' },
  'slack':             { search: 'slack.exe' },
  'zoom':              { search: 'Zoom.exe' },

  // --- Media ---
  'vlc':               { search: 'vlc.exe' },
  'vlc media player':  { search: 'vlc.exe' },

  // --- Gaming ---
  'steam':             { search: 'Steam.exe' },
  'epic games':        { search: 'EpicGamesLauncher.exe' },
  'valorant':          { search: 'Valorant.exe' },

  // --- Dev / IDE ---
  'vs code':           { search: 'Code.exe' },
  'visual studio code': { search: 'Code.exe' },
  'vscode':            { search: 'Code.exe' },
  'code':              { search: 'Code.exe' },
  'visual studio':     { search: 'devenv.exe' },
  'android studio':    { search: 'studio64.exe' },
  'pycharm':           { search: 'pycharm64.exe' },
  'intellij':          { search: 'idea64.exe' },
  'sublime text':      { search: 'sublime_text.exe' },
  'notepad++':         { search: 'notepad++.exe' },
  'notepad plus plus': { search: 'notepad++.exe' },
  'git bash':          { search: 'git-bash.exe' },
  'docker':            { search: 'Docker Desktop.exe' },
  'postman':           { search: 'Postman.exe' },
  'figma':             { search: 'Figma.exe' },

  // --- OBS ---
  'obs':               { search: 'obs64.exe' },
  'obs studio':        { search: 'obs64.exe' },

  // --- Adobe suite ---
  'adobe photoshop':   { search: 'Photoshop.exe' },
  'photoshop':         { search: 'Photoshop.exe' },
  'adobe illustrator': { search: 'Illustrator.exe' },
  'illustrator':       { search: 'Illustrator.exe' },
  'premiere':          { search: 'Adobe Premiere Pro.exe' },
  'premiere pro':      { search: 'Adobe Premiere Pro.exe' },
  'adobe premiere':    { search: 'Adobe Premiere Pro.exe' },
  'after effects':     { search: 'AfterFX.exe' },
  'lightroom':         { search: 'Lightroom.exe' },
  'acrobat':           { search: 'Acrobat.exe' },

  // --- Misc tools ---
  'winrar':            { search: 'WinRAR.exe' },
  '7zip':              { search: '7zFM.exe' },
  '7-zip':             { search: '7zFM.exe' },
  'blender':           { search: 'blender.exe' },
  'unity':             { search: 'Unity.exe' },
  'unreal engine':     { search: 'UnrealEditor.exe' },
  'gimp':              { search: 'gimp-2.10.exe' },
}

// Search roots for .exe discovery
const SEARCH_ROOTS = [
  process.env['ProgramFiles'] || 'C:\\Program Files',
  process.env['ProgramFiles(x86)'] || 'C:\\Program Files (x86)',
  path.join(os.homedir(), 'AppData', 'Local'),
  path.join(os.homedir(), 'AppData', 'Local', 'Programs'),
  path.join(os.homedir(), 'AppData', 'Roaming'),
].filter(d => fs.existsSync(d))

// Cache for found executables
const exeCache: Record<string, string> = {}

/**
 * Find an executable by name. Checks PATH first, then scans common install directories.
 * Depth-limited glob patterns prevent excessive filesystem traversal.
 */
function findExecutable(exeName: string): string | null {
  const key = exeName.toLowerCase()
  if (exeCache[key]) return exeCache[key]

  // 1) Check if it's directly available via PATH (e.g. `where chrome.exe`)
  try {
    const result = execSync(`where "${exeName}" 2>nul`, { timeout: 3000, encoding: 'utf-8' }).trim()
    if (result) {
      const firstLine = result.split('\n')[0].trim()
      if (firstLine && fs.existsSync(firstLine)) {
        exeCache[key] = firstLine
        return firstLine
      }
    }
  } catch { /* not in PATH */ }

  // 2) Scan common install directories with depth-limited search
  for (const root of SEARCH_ROOTS) {
    try {
      const found = deepFindExe(root, exeName, 0, 4) // max depth 4
      if (found) {
        exeCache[key] = found
        return found
      }
    } catch { /* skip unreadable dirs */ }
  }

  // 3) Scan Start Menu shortcuts for the exe name as a substring
  const startMenuDirs = [
    path.join(process.env['ProgramData'] || 'C:\\ProgramData', 'Microsoft', 'Windows', 'Start Menu', 'Programs'),
    path.join(os.homedir(), 'AppData', 'Roaming', 'Microsoft', 'Windows', 'Start Menu', 'Programs'),
  ]
  const targetStub = exeName.toLowerCase().replace('.exe', '')
  for (const dir of startMenuDirs) {
    if (!fs.existsSync(dir)) continue
    const lnk = findLnkByStub(dir, targetStub)
    if (lnk) {
      exeCache[key] = lnk
      return lnk
    }
  }

  return null
}

function deepFindExe(dir: string, exeName: string, depth: number, maxDepth: number): string | null {
  if (depth > maxDepth) return null
  try {
    const entries = fs.readdirSync(dir, { withFileTypes: true })
    // Check files in current dir first
    for (const entry of entries) {
      if (entry.isFile() && entry.name.toLowerCase() === exeName.toLowerCase()) {
        return path.join(dir, entry.name)
      }
    }
    // Then recurse into subdirectories
    for (const entry of entries) {
      if (entry.isDirectory()) {
        const found = deepFindExe(path.join(dir, entry.name), exeName, depth + 1, maxDepth)
        if (found) return found
      }
    }
  } catch { /* permission denied etc. */ }
  return null
}

function findLnkByStub(dir: string, stub: string): string | null {
  try {
    const entries = fs.readdirSync(dir, { withFileTypes: true })
    for (const entry of entries) {
      const fullPath = path.join(dir, entry.name)
      if (entry.isDirectory()) {
        const found = findLnkByStub(fullPath, stub)
        if (found) return found
      } else if (entry.name.endsWith('.lnk') && entry.name.toLowerCase().includes(stub)) {
        return fullPath
      }
    }
  } catch { /* permission denied */ }
  return null
}

/**
 * Fuzzy match a user phrase against KNOWN_APPS.
 * Priority: exact → startsWith → longest substring match → similarity score.
 * This prevents "photos" from matching when user meant "photoshop".
 */
function bestMatch(phrase: string): string | null {
  const p = phrase.toLowerCase().trim()
  
  // 1) Direct exact match — highest priority
  if (KNOWN_APPS[p]) return p

  // 2) StartsWith match (phrase starts with a KNOWN_APPS key or vice versa)
  //    Prefer the LONGEST matching key to avoid "photos" beating "photoshop"
  let startWithMatches: string[] = []
  for (const name of Object.keys(KNOWN_APPS)) {
    if (p.startsWith(name) || name.startsWith(p)) {
      startWithMatches.push(name)
    }
  }
  if (startWithMatches.length > 0) {
    // Return the longest matching key (e.g., "photoshop" beats "photos")
    startWithMatches.sort((a, b) => b.length - a.length)
    return startWithMatches[0]
  }

  // 3) Substring match — prefer LONGEST matching key
  let substringMatches: string[] = []
  for (const name of Object.keys(KNOWN_APPS)) {
    if (p.includes(name) || name.includes(p)) {
      substringMatches.push(name)
    }
  }
  if (substringMatches.length > 0) {
    // Return the longest matching key
    substringMatches.sort((a, b) => b.length - a.length)
    return substringMatches[0]
  }

  // 4) Levenshtein-like similarity: simple character overlap ratio
  let bestKey: string | null = null
  let bestScore = 0
  for (const name of Object.keys(KNOWN_APPS)) {
    const score = similarity(p, name)
    if (score > 0.72 && score > bestScore) {
      bestScore = score
      bestKey = name
    }
  }

  return bestKey
}

function similarity(a: string, b: string): number {
  if (a === b) return 1.0
  const longer = a.length > b.length ? a : b
  const shorter = a.length > b.length ? b : a
  if (longer.length === 0) return 1.0
  
  // Simple subsequence match ratio
  let matches = 0
  let bIdx = 0
  for (let i = 0; i < shorter.length && bIdx < longer.length; i++) {
    const found = longer.indexOf(shorter[i], bIdx)
    if (found !== -1) {
      matches++
      bIdx = found + 1
    }
  }
  return matches / longer.length
}

/**
 * Launch an app by name. This is the main entry point for workspace deployment.
 * Multi-fallback chain: KNOWN_APPS cmd → search exe → Start Menu .lnk → PowerShell
 */
async function launchAppByName(appName: string): Promise<{ success: boolean; error?: string }> {
  const p = appName.toLowerCase().trim()
  
  // --- Handle URLs first ---
  if (p.startsWith('http://') || p.startsWith('https://')) {
    try {
      await shell.openExternal(appName)
      return { success: true }
    } catch (e: any) {
      return { success: false, error: e.message }
    }
  }

  // --- If it's a full filesystem path (contains \ or / and exists) ---
  if ((appName.includes('\\') || appName.includes('/')) && fs.existsSync(appName)) {
    try {
      const err = await shell.openPath(appName)
      if (!err) return { success: true }
      // Fallback to shell exec
      exec(`start "" "${appName}"`)
      return { success: true }
    } catch (e: any) {
      return { success: false, error: e.message }
    }
  }

  // --- Shortcut name aliases for the 3 basic apps ---
  if (p === 'terminal') {
    exec('start cmd')
    return { success: true }
  }
  if (p === 'notepad') {
    exec('notepad')
    return { success: true }
  }
  if (p === 'calculator') {
    exec('calc')
    return { success: true }
  }

  // --- Try KNOWN_APPS match ---
  const match = bestMatch(p)
  if (match) {
    const entry = KNOWN_APPS[match]

    // UWP apps
    if (entry.uwp) {
      try {
        if (entry.uwp.includes(':') && !entry.uwp.includes('!')) {
          // Protocol URI like ms-settings:, ms-teams:, ms-windows-store:
          exec(`start "" "${entry.uwp}"`)
        } else {
          // AppUserModelId like Microsoft.Windows.Photos_8wekyb3d8bbwe!App
          exec(`start "" "explorer.exe" shell:AppsFolder\\${entry.uwp}`)
        }
        return { success: true }
      } catch (e: any) {
        return { success: false, error: `UWP launch failed: ${e.message}` }
      }
    }

    // Direct command
    if (entry.cmd) {
      try {
        if (Array.isArray(entry.cmd)) {
          exec(`start "" ${entry.cmd.map(c => `"${c}"`).join(' ')}`)
        } else {
          exec(`start "" "${entry.cmd}"`)
        }
        return { success: true }
      } catch (e: any) {
        return { success: false, error: `Direct launch failed: ${e.message}` }
      }
    }

    // Search for executable
    if (entry.search) {
      const exePath = findExecutable(entry.search)
      if (exePath) {
        try {
          // Use shell.openPath for .lnk files, exec for .exe files
          if (exePath.endsWith('.lnk')) {
            const err = await shell.openPath(exePath)
            if (!err) return { success: true }
            // Fallback
            exec(`start "" "${exePath}"`)
            return { success: true }
          } else {
            exec(`start "" "${exePath}"`)
            return { success: true }
          }
        } catch (e: any) {
          return { success: false, error: `Exe launch failed: ${e.message}` }
        }
      }
      return { success: false, error: `Could not find ${entry.search} on this system.` }
    }
  }

  // --- Fallback: Try to find a Start Menu shortcut that contains the app name ---
  const startMenuDirs = [
    path.join(process.env['ProgramData'] || 'C:\\ProgramData', 'Microsoft', 'Windows', 'Start Menu', 'Programs'),
    path.join(os.homedir(), 'AppData', 'Roaming', 'Microsoft', 'Windows', 'Start Menu', 'Programs'),
  ]
  for (const dir of startMenuDirs) {
    if (!fs.existsSync(dir)) continue
    const lnk = findLnkByStub(dir, p.replace('.exe', ''))
    if (lnk) {
      try {
        const err = await shell.openPath(lnk)
        if (!err) return { success: true }
        exec(`start "" "${lnk}"`)
        return { success: true }
      } catch (e: any) {
        return { success: false, error: e.message }
      }
    }
  }

  // --- Last resort: PowerShell Start-Process ---
  try {
    exec(`powershell -Command "Start-Process '${appName}'"`)
    return { success: true }
  } catch (e: any) {
    return { success: false, error: `All launch methods failed for "${appName}": ${e.message}` }
  }
}

// ═══════════════════════════════════════════════════════════════════════════════
//  START MENU SCANNER — Deep scan for ALL installed Windows apps
// ═══════════════════════════════════════════════════════════════════════════════

function scanStartMenuDir(dir: string, appList: Array<{ name: string; path: string }>): void {
  if (!fs.existsSync(dir)) return
  try {
    const files = fs.readdirSync(dir)
    for (const file of files) {
      const fullPath = path.join(dir, file)
      try {
        const stat = fs.statSync(fullPath)
        if (stat.isDirectory()) {
          scanStartMenuDir(fullPath, appList)
        } else if (file.endsWith('.lnk')) {
          const name = path.basename(file, '.lnk')
          const lowerName = name.toLowerCase()
          // Filter out uninstallers, settings, help links, etc.
          if (
            !lowerName.includes('uninstall') &&
            !lowerName.includes('setup') &&
            !lowerName.includes('readme') &&
            !lowerName.includes('help') &&
            !lowerName.includes('website') &&
            !lowerName.includes('documentation') &&
            !lowerName.includes('release notes') &&
            !lowerName.includes('license') &&
            !lowerName.includes('update') &&
            !lowerName.includes('repair') &&
            !lowerName.includes('remove') &&
            !lowerName.includes('changelog')
          ) {
            // Avoid duplicates by name
            if (!appList.some(app => app.name.toLowerCase() === name.toLowerCase())) {
              appList.push({ name, path: fullPath })
            }
          }
        }
      } catch { /* skip unreadable entries */ }
    }
  } catch { /* skip unreadable dirs */ }
}

/**
 * Scan common executable directories for standalone apps not in Start Menu
 */
function scanExeDirectories(appList: Array<{ name: string; path: string }>): void {
  // VS Code special case — it's very commonly in AppData\Local\Programs
  const vsCodePaths = [
    path.join(os.homedir(), 'AppData', 'Local', 'Programs', 'Microsoft VS Code', 'Code.exe'),
    'C:\\Program Files\\Microsoft VS Code\\Code.exe',
    'C:\\Program Files (x86)\\Microsoft VS Code\\Code.exe',
  ]
  for (const vsPath of vsCodePaths) {
    if (fs.existsSync(vsPath) && !appList.some(a => a.name.toLowerCase() === 'visual studio code')) {
      appList.push({ name: 'Visual Studio Code', path: vsPath })
      break
    }
  }

  // Common standalone apps directory scan patterns
  const knownExes: Array<{ name: string; paths: string[] }> = [
    { name: 'Git Bash', paths: ['C:\\Program Files\\Git\\git-bash.exe', 'C:\\Program Files (x86)\\Git\\git-bash.exe'] },
    { name: 'Notepad++', paths: ['C:\\Program Files\\Notepad++\\notepad++.exe', 'C:\\Program Files (x86)\\Notepad++\\notepad++.exe'] },
    { name: 'VLC media player', paths: ['C:\\Program Files\\VideoLAN\\VLC\\vlc.exe', 'C:\\Program Files (x86)\\VideoLAN\\VLC\\vlc.exe'] },
    { name: 'WinRAR', paths: ['C:\\Program Files\\WinRAR\\WinRAR.exe', 'C:\\Program Files (x86)\\WinRAR\\WinRAR.exe'] },
    { name: '7-Zip', paths: ['C:\\Program Files\\7-Zip\\7zFM.exe', 'C:\\Program Files (x86)\\7-Zip\\7zFM.exe'] },
    { name: 'Blender', paths: ['C:\\Program Files\\Blender Foundation\\Blender 3.6\\blender.exe', 'C:\\Program Files\\Blender Foundation\\Blender 4.0\\blender.exe'] },
    { name: 'Docker Desktop', paths: [path.join(os.homedir(), 'AppData', 'Local', 'Docker', 'Docker Desktop.exe'), 'C:\\Program Files\\Docker\\Docker\\Docker Desktop.exe'] },
    { name: 'Postman', paths: [path.join(os.homedir(), 'AppData', 'Local', 'Postman', 'Postman.exe')] },
    { name: 'Discord', paths: [path.join(os.homedir(), 'AppData', 'Local', 'Discord', 'Update.exe')] },
    { name: 'Spotify', paths: [path.join(os.homedir(), 'AppData', 'Roaming', 'Spotify', 'Spotify.exe')] },
    { name: 'Figma', paths: [path.join(os.homedir(), 'AppData', 'Local', 'Figma', 'Figma.exe')] },
    { name: 'Slack', paths: [path.join(os.homedir(), 'AppData', 'Local', 'slack', 'slack.exe')] },
  ]

  for (const app of knownExes) {
    if (appList.some(a => a.name.toLowerCase() === app.name.toLowerCase())) continue
    for (const exePath of app.paths) {
      if (fs.existsSync(exePath)) {
        appList.push({ name: app.name, path: exePath })
        break
      }
    }
  }
}

// ═══════════════════════════════════════════════════════════════════════════════
//  REGISTER ALL IPC HANDLERS
// ═══════════════════════════════════════════════════════════════════════════════

async function getCPUUsage(): Promise<number> {
  const cpus1 = os.cpus()
  let idle1 = 0, total1 = 0
  for (const cpu of cpus1) {
    idle1 += cpu.times.idle
    total1 += cpu.times.user + cpu.times.nice + cpu.times.sys + cpu.times.idle + cpu.times.irq
  }
  return new Promise((resolve) => {
    setTimeout(() => {
      const cpus2 = os.cpus()
      let idle2 = 0, total2 = 0
      for (const cpu of cpus2) {
        idle2 += cpu.times.idle
        total2 += cpu.times.user + cpu.times.nice + cpu.times.sys + cpu.times.idle + cpu.times.irq
      }
      const idleDiff = idle2 - idle1
      const totalDiff = total2 - total1
      if (totalDiff === 0) resolve(0)
      else resolve(Math.round((1 - idleDiff / totalDiff) * 100))
    }, 100)
  })
}

async function getBatteryInfo(): Promise<{ percent: number; plugged: boolean } | null> {
  if (os.platform() !== 'win32') return null
  try {
    const { stdout } = await execPromise(
      'wmic path Win32_Battery get EstimatedChargeRemaining,BatteryStatus /format:csv',
      { timeout: 3000 }
    )
    const lines = stdout.trim().split('\n').filter(l => l.trim() && !l.startsWith('Node'))
    if (lines.length > 0) {
      const parts = lines[0].trim().split(',')
      if (parts.length >= 3) {
        const status = parseInt(parts[1])
        const percent = parseInt(parts[2])
        if (!isNaN(percent)) {
          const plugged = status === 2 || status === 6 || status === 7 || status === 8
          return { percent, plugged }
        }
      }
    }
  } catch {}
  return null
}

export function registerSystemHandlers() {
  // ── System Stats ───────────────────────────────────────────────────────────
  ipcMain.handle('system:getStats', async () => {
    const freeMem = os.freemem()
    const totalMem = os.totalmem()
    const usedMem = totalMem - freeMem
    const memPercent = Math.round((usedMem / totalMem) * 100)
    const cpus = os.cpus()

    // Calculate CPU usage % properly using delta over time
    const cpuPercent = await getCPUUsage()

    // Get battery percentage if available
    const battery = await getBatteryInfo()

    // Get disk info (Windows)
    let disks: Array<{ drive: string; total: number; free: number; percent: number }> = []
    try {
      const { stdout } = await execPromise(
        'wmic logicaldisk where drivetype=3 get caption,freespace,size /format:csv',
        { timeout: 5000 }
      )
      const lines = stdout.trim().split('\n').filter(l => l.trim() && !l.startsWith('Node'))
      for (const line of lines) {
        const parts = line.trim().split(',')
        if (parts.length >= 4) {
          const drive = parts[1]
          const freeSpace = parseInt(parts[2]) || 0
          const totalSize = parseInt(parts[3]) || 0
          if (totalSize > 0) {
            disks.push({
              drive,
              total: Math.round(totalSize / (1024 * 1024 * 1024)),
              free: Math.round(freeSpace / (1024 * 1024 * 1024)),
              percent: Math.round(((totalSize - freeSpace) / totalSize) * 100)
            })
          }
        }
      }
    } catch { /* disk info unavailable */ }

    return {
      memory: {
        total: parseFloat((totalMem / (1024 * 1024 * 1024)).toFixed(1)),
        used:  parseFloat((usedMem  / (1024 * 1024 * 1024)).toFixed(1)),
        free:  parseFloat((freeMem  / (1024 * 1024 * 1024)).toFixed(1)),
        percent: memPercent
      },
      cpu: {
        model: cpus[0].model.trim(),
        cores: cpus.length,
        speed: cpus[0].speed,
        percent: cpuPercent
      },
      battery,
      disks,
      hostname: os.hostname(),
      platform: os.platform(),
      release: os.release(),
      uptime: os.uptime()
    }
  })

  // ── App launcher (legacy — used by voice commands) ─────────────────────────
  ipcMain.handle('system:openApp', async (_event, appName: string) => {
    return launchAppByName(appName)
  })

  // ── Robust App Launcher (used by workspace deploy) ─────────────────────────
  ipcMain.handle('system:launchApp', async (_event, appName: string) => {
    return launchAppByName(appName)
  })

  // ── Open URL in system browser (used for "open chatgpt" etc.) ─────────────
  ipcMain.handle('system:openUrl', async (_event, url: string) => {
    try { await shell.openExternal(url); return { success: true } }
    catch (e: any) { return { success: false, error: e.message } }
  })

  // ── Memory: Read all facts ────────────────────────────────────────────────
  ipcMain.handle('memory:get', () => {
    try {
      const facts = readFacts()
      return { success: true, data: facts }
    } catch {
      return { success: true, data: [] }
    }
  })

  // ── Memory: Delete one fact ───────────────────────────────────────────────
  ipcMain.handle('memory:delete', (_event, id: string) => {
    try {
      const facts = readFacts().filter(f => f.id !== id)
      writeFacts(facts)
      return { success: true }
    } catch {
      return { success: false }
    }
  })

  // ── Memory: Add a new fact ────────────────────────────────────────────────
  ipcMain.handle('memory:add', (_event, content: string) => {
    try {
      const facts = readFacts()
      const newFact = { id: `fact-${Date.now()}`, content: content.trim(), timestamp: Date.now() }
      facts.push(newFact)
      writeFacts(facts)
      return { success: true, data: newFact }
    } catch {
      return { success: false }
    }
  })

  // ── Memory: Clear all facts ───────────────────────────────────────────────
  ipcMain.handle('memory:clear', () => {
    try {
      writeFacts([])
      return { success: true }
    } catch {
      return { success: false }
    }
  })

  // ── Voice config: read current voice ─────────────────────────────────────
  ipcMain.handle('settings:getVoice', () => {
    try {
      if (fs.existsSync(VOICE_CONFIG)) {
        const v = fs.readFileSync(VOICE_CONFIG, 'utf-8').trim()
        return { success: true, voice: v || 'en-IN-NeerjaExpressiveNeural' }
      }
      return { success: true, voice: 'en-IN-NeerjaExpressiveNeural' }
    } catch {
      return { success: true, voice: 'en-IN-NeerjaExpressiveNeural' }
    }
  })

  // ── Voice config: set voice (writes file, Python picks it up on next call) ─
  ipcMain.handle('settings:setVoice', (_event, voice: string) => {
    try {
      fs.writeFileSync(VOICE_CONFIG, voice, 'utf-8')
      // Also try to hot-update via dashboard.py if running (best-effort, no error if down)
      fetch('http://127.0.0.1:5000/api/voice', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ voice }),
        signal: AbortSignal.timeout(1000),
      }).catch(() => {})
      return { success: true }
    } catch {
      return { success: false }
    }
  })

  // ── Widget: toggle (best-effort dashboard call) ───────────────────────────
  ipcMain.handle('settings:setWidget', (_event, show: boolean) => {
    fetch('http://127.0.0.1:5000/api/widget', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ show }),
      signal: AbortSignal.timeout(1000),
    }).catch(() => {})
    return { success: true }
  })

  // ── Voice feedback: toggle (best-effort dashboard call) ──────────────────
  ipcMain.handle('settings:setVoiceFeedback', (_event, enabled: boolean) => {
    fetch('http://127.0.0.1:5000/api/voice_feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled }),
      signal: AbortSignal.timeout(1000),
    }).catch(() => {})
    return { success: true }
  })

  // ── STT Engine selection (best-effort dashboard call) ───────────────────
  ipcMain.handle('settings:setSTTEngine', (_event, engine: string) => {
    fetch('http://127.0.0.1:5000/api/stt_engine', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ engine }),
      signal: AbortSignal.timeout(1000),
    }).catch(() => {})
    return { success: true }
  })

  // ── Luna AI: start / stop via dashboard.py (best-effort) ─────────────────
  ipcMain.handle('luna:startAI', async () => {
    try {
      await fetch('http://127.0.0.1:5000/api/start_ai', {
        method: 'POST',
        signal: AbortSignal.timeout(3000),
      })
      return { success: true }
    } catch {
      return { success: false, error: 'Backend not running' }
    }
  })

  ipcMain.handle('luna:stopAI', async () => {
    try {
      await fetch('http://127.0.0.1:5000/api/stop_ai', {
        method: 'POST',
        signal: AbortSignal.timeout(3000),
      })
      return { success: true }
    } catch {
      return { success: false }
    }
  })

  // ── Start Menu scanner (Windows only) — comprehensive deep scan ────────────
  ipcMain.handle('system:scanStartMenu', async () => {
    if (os.platform() !== 'win32') {
      return [
        { name: 'Terminal', path: 'terminal' },
        { name: 'Notepad', path: 'notepad' },
        { name: 'Calculator', path: 'calculator' },
      ]
    }

    try {
      // Start with known Windows built-ins
      const appList: Array<{ name: string; path: string }> = [
        { name: 'Terminal', path: 'terminal' },
        { name: 'Notepad', path: 'notepad' },
        { name: 'Calculator', path: 'calculator' },
        { name: 'File Explorer', path: 'explorer' },
        { name: 'Task Manager', path: 'taskmgr.exe' },
        { name: 'Control Panel', path: 'control.exe' },
        { name: 'Paint', path: 'mspaint.exe' },
        { name: 'Settings', path: 'settings' },
      ]

      // 1) Scan Start Menu shortcuts
      const systemPrograms = path.join(process.env['ProgramData'] || 'C:\\ProgramData', 'Microsoft', 'Windows', 'Start Menu', 'Programs')
      const userPrograms = path.join(os.homedir(), 'AppData', 'Roaming', 'Microsoft', 'Windows', 'Start Menu', 'Programs')
      scanStartMenuDir(systemPrograms, appList)
      scanStartMenuDir(userPrograms, appList)

      // 2) Scan common install directories for known standalone apps
      scanExeDirectories(appList)

      // 3) Sort alphabetically by name
      appList.sort((a, b) => a.name.localeCompare(b.name))
      return appList
    } catch (e: any) {
      console.error('[scanStartMenu] Error:', e.message)
      return []
    }
  })

  // ── Generic path and URL launcher ──────────────────────────────────────────
  ipcMain.handle('system:openPath', async (_event, targetPath: string) => {
    return launchAppByName(targetPath)
  })
}
