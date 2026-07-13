import { BrowserWindow, screen } from 'electron'

/**
 * Manages window state — size, position, and multi-window support.
 */
export class WindowManager {
  private windows = new Set<BrowserWindow>()

  track(win: BrowserWindow): void {
    this.windows.add(win)
    win.on('closed', () => this.windows.delete(win))
    this.restorePosition(win)
  }

  private restorePosition(win: BrowserWindow): void {
    const { width, height } = screen.getPrimaryDisplay().workAreaSize
    const [winW, winH] = win.getSize()

    // Center window on screen
    win.setPosition(
      Math.floor((width - winW) / 2),
      Math.floor((height - winH) / 2)
    )
  }

  getAll(): BrowserWindow[] {
    return [...this.windows]
  }
}
