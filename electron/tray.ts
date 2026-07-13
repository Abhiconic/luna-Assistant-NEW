import { BrowserWindow, Menu, Tray, nativeImage, app } from 'electron'
import path from 'path'

let tray: Tray | null = null

/**
 * Sets up the system tray icon and context menu for Luna AI.
 * Allows showing/hiding the app and quitting from the tray.
 */
export function setupTray(mainWindow: BrowserWindow): void {
  // Use a simple generated icon if custom icon missing
  const iconPath = path.join(__dirname, '../assets/tray-icon.png')
  let icon: Electron.NativeImage

  try {
    icon = nativeImage.createFromPath(iconPath)
    if (icon.isEmpty()) {
      // Fallback: create a 16x16 purple square icon
      icon = nativeImage.createFromDataURL(createFallbackIcon())
    }
  } catch {
    icon = nativeImage.createFromDataURL(createFallbackIcon())
  }

  tray = new Tray(icon.resize({ width: 16, height: 16 }))
  tray.setToolTip('Luna AI — Your AI Desktop Assistant')

  const contextMenu = Menu.buildFromTemplate([
    {
      label: 'Luna AI',
      enabled: false,
      icon: icon.resize({ width: 16, height: 16 }),
    },
    { type: 'separator' },
    {
      label: 'Show Luna',
      click: () => {
        mainWindow.show()
        mainWindow.focus()
      },
    },
    {
      label: 'Hide Luna',
      click: () => mainWindow.hide(),
    },
    { type: 'separator' },
    {
      label: 'New Chat',
      click: () => {
        mainWindow.show()
        mainWindow.webContents.send('tray:newChat')
      },
    },
    { type: 'separator' },
    {
      label: 'Quit Luna AI',
      click: () => {
        app.quit()
      },
    },
  ])

  tray.setContextMenu(contextMenu)

  // Left click shows/hides window
  tray.on('click', () => {
    if (mainWindow.isVisible()) {
      mainWindow.hide()
    } else {
      mainWindow.show()
      mainWindow.focus()
    }
  })

  // Update tray when window visibility changes
  mainWindow.on('show', () => updateTrayLabel(true))
  mainWindow.on('hide', () => updateTrayLabel(false))
}

function updateTrayLabel(visible: boolean): void {
  // Could update tooltip or icon state
  tray?.setToolTip(visible ? 'Luna AI — Running' : 'Luna AI — Hidden (click to show)')
}

/** Minimal SVG-based fallback icon as data URL */
function createFallbackIcon(): string {
  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">
      <circle cx="8" cy="8" r="8" fill="#7c3aed"/>
      <circle cx="8" cy="8" r="5" fill="#9f67ff" opacity="0.7"/>
      <circle cx="8" cy="8" r="2" fill="white"/>
    </svg>
  `
  return `data:image/svg+xml;base64,${Buffer.from(svg).toString('base64')}`
}
