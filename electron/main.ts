import {
  app,
  BrowserWindow,
  ipcMain,
  shell,
  nativeTheme,
  dialog,
  Notification,
  screen
} from 'electron'
import path from 'path'
import { setupTray } from './tray'
import { registerIpcHandlers } from './ipc/chatHandlers'
import { spawnPythonBackend, killPythonBackend } from './ipc/pythonBridge'
import { WindowManager } from './services/windowManager'
import { registerSystemHandlers } from './ipc/systemHandlers'

// ─── Enable hardware acceleration ───────────────────────────────────────────
app.commandLine.appendSwitch('enable-gpu-rasterization')
app.commandLine.appendSwitch('enable-zero-copy')
app.commandLine.appendSwitch('ignore-gpu-blacklist')
app.commandLine.appendSwitch('disable-renderer-backgrounding')
app.commandLine.appendSwitch('enable-features', 'CanvasOopRasterization')

// ─── Keep ref to prevent GC ─────────────────────────────────────────────────
let mainWindow: BrowserWindow | null = null
let widgetWindow: BrowserWindow | null = null
const windowManager = new WindowManager()

const isDev = process.env.NODE_ENV === 'development'
const VITE_DEV_URL = 'http://localhost:5173'
const PROD_INDEX = path.join(__dirname, '../app-dist/index.html')

// ─── Create the main frameless window ────────────────────────────────────────
async function createMainWindow(): Promise<void> {
  nativeTheme.themeSource = 'dark'

  mainWindow = new BrowserWindow({
    width: 1280,
    height: 820,
    minWidth: 900,
    minHeight: 600,
    frame: false,           // Custom title bar
    transparent: false,
    backgroundColor: '#0a0a0a',
    titleBarStyle: 'hidden',
    hasShadow: true,
    show: false,            // Show after ready-to-show
    icon: path.join(__dirname, '../assets/icon.png'),
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,  // Security: no Node in renderer
      webSecurity: true,
      spellcheck: false,
    },
  })

  // ── Show window gracefully (registered BEFORE loading page to avoid race conditions) ──
  mainWindow.once('ready-to-show', () => {
    mainWindow?.show()
    mainWindow?.focus()
  })

  // ── Load the app ────────────────────────────────────────────────────────
  if (isDev) {
    await mainWindow.loadURL(VITE_DEV_URL)
    // mainWindow.webContents.openDevTools({ mode: 'detach' })
  } else {
    await mainWindow.loadFile(PROD_INDEX)
  }

  // ── Window state management ─────────────────────────────────────────────
  windowManager.track(mainWindow)

  // ── Handle external links in default browser ────────────────────────────
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url)
    return { action: 'deny' }
  })

  // ── Setup developer tools hotkey (Ctrl+Shift+I) ──────────────────────────
  mainWindow.webContents.on('before-input-event', (event, input) => {
    if (input.control && input.shift && input.key.toLowerCase() === 'i') {
      mainWindow?.webContents.toggleDevTools()
      event.preventDefault()
    }
  })

  // ── Setup system tray ───────────────────────────────────────────────────
  setupTray(mainWindow)

  mainWindow.on('closed', () => {
    mainWindow = null
  })
}



// ─── Window control IPC ───────────────────────────────────────────────────────
ipcMain.on('window:minimize', () => mainWindow?.minimize())
ipcMain.on('window:maximize', () => {
  if (mainWindow?.isMaximized()) {
    mainWindow.unmaximize()
  } else {
    mainWindow?.maximize()
  }
})
ipcMain.on('window:close', () => mainWindow?.close())
ipcMain.on('window:hide', () => mainWindow?.hide())

ipcMain.handle('window:isMaximized', () => mainWindow?.isMaximized() ?? false)



// ─── Notification IPC ─────────────────────────────────────────────────────────
ipcMain.on('notify', (_event, { title, body }: { title: string; body: string }) => {
  if (Notification.isSupported()) {
    new Notification({ title, body }).show()
  }
})

// ─── Dialog IPC ───────────────────────────────────────────────────────────────
ipcMain.handle('dialog:openFile', async () => {
  const result = await dialog.showOpenDialog({
    properties: ['openFile'],
    filters: [
      { name: 'All Files', extensions: ['*'] },
      { name: 'Text', extensions: ['txt', 'md', 'py', 'js', 'ts'] },
    ],
  })
  return result.canceled ? null : result.filePaths[0]
})

ipcMain.handle('dialog:openPath', async (_event, type: 'file' | 'folder' | 'all') => {
  const properties: Array<'openFile' | 'openDirectory' | 'multiSelections'> = []
  if (type === 'file') properties.push('openFile')
  else if (type === 'folder') properties.push('openDirectory')
  else properties.push('openFile', 'openDirectory')

  const result = await dialog.showOpenDialog({
    properties,
    filters: [
      { name: 'All Files', extensions: ['*'] }
    ]
  })
  return result.canceled ? null : result.filePaths[0]
})

// ─── App lifecycle ────────────────────────────────────────────────────────────
app.whenReady().then(async () => {
  // Start Python backend server (kept as fallback but not required for local features)
  await spawnPythonBackend()

  // Register all IPC handlers
  registerIpcHandlers()
  registerSystemHandlers()

  // Create main window
  await createMainWindow()
  
  // Widget window is created on demand via settings

  app.on('activate', async () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      await createMainWindow()
    }
  })
})

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    killPythonBackend()
    app.quit()
  }
})

app.on('before-quit', () => {
  killPythonBackend()
})

// ─── Auto startup (optional) ──────────────────────────────────────────────────
ipcMain.handle('startup:set', (_event, enable: boolean) => {
  app.setLoginItemSettings({
    openAtLogin: enable,
    openAsHidden: false,
  })
  return true
})

ipcMain.handle('startup:get', () => {
  return app.getLoginItemSettings().openAtLogin
})
