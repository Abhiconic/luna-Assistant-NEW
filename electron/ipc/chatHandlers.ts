import { ipcMain, BrowserWindow } from 'electron'
import { lunaAPIRequest, lunaAPIStream } from './pythonBridge'

/**
 * Registers all IPC handlers for chat and history operations.
 * Memory handlers are in systemHandlers.ts (direct file access).
 */
export function registerIpcHandlers(): void {

  // ── Send a message and get a streaming/full response ─────────────────────
  ipcMain.handle('chat:sendMessage', async (event, payload: { message: string; sessionId?: string }) => {
    const win = BrowserWindow.fromWebContents(event.sender)
    try {
      const response = await lunaAPIStream(
        payload.message,
        payload.sessionId || 'default',
        (chunk: string) => {
          // Stream each token back to renderer
          win?.webContents.send('chat:streamChunk', chunk)
        }
      )
      win?.webContents.send('chat:streamEnd')
      return { success: true, response }
    } catch (error: any) {
      win?.webContents.send('chat:streamEnd')
      return { success: false, error: error.message || 'Failed to get response' }
    }
  })

  // ── Get chat history for a session ───────────────────────────────────────
  ipcMain.handle('chat:getHistory', async (_event, sessionId: string) => {
    try {
      const data = await lunaAPIRequest(`/history/${sessionId}`, 'GET')
      return { success: true, data }
    } catch {
      return { success: true, data: [] }
    }
  })

  // ── List all chat sessions ────────────────────────────────────────────────
  ipcMain.handle('chat:getSessionList', async () => {
    try {
      const data = await lunaAPIRequest('/sessions', 'GET')
      return { success: true, data }
    } catch {
      return { success: true, data: [] }
    }
  })

  // ── Delete a session ─────────────────────────────────────────────────────
  ipcMain.handle('chat:deleteSession', async (_event, sessionId: string) => {
    try {
      await lunaAPIRequest(`/sessions/${sessionId}`, 'DELETE')
      return { success: true }
    } catch {
      return { success: false }
    }
  })
}

