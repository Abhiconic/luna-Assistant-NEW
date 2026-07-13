import { contextBridge, ipcRenderer } from 'electron'

// ─── Expose safe Electron APIs to renderer via contextBridge ─────────────────
// This is the ONLY way the renderer can talk to the main process
// Never expose ipcRenderer directly — always wrap it here

export type MessagePayload = {
  message: string
  sessionId?: string
}

export type ChatMessage = {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: number
}

contextBridge.exposeInMainWorld('electronAPI', {
  // ── Window controls ────────────────────────────────────────────────────
  minimize: () => ipcRenderer.send('window:minimize'),
  maximize: () => ipcRenderer.send('window:maximize'),
  close:    () => ipcRenderer.send('window:close'),
  hide:     () => ipcRenderer.send('window:hide'),
  isMaximized: () => ipcRenderer.invoke('window:isMaximized'),

  // ── Chat IPC ───────────────────────────────────────────────────────────
  sendMessage: (payload: MessagePayload) =>
    ipcRenderer.invoke('chat:sendMessage', payload),

  getHistory: (sessionId: string) =>
    ipcRenderer.invoke('chat:getHistory', sessionId),

  getSessionList: () =>
    ipcRenderer.invoke('chat:getSessionList'),

  deleteSession: (sessionId: string) =>
    ipcRenderer.invoke('chat:deleteSession', sessionId),

  // ── Memory IPC (direct file access, no HTTP) ─────────────────────────
  getMemory:    ()            => ipcRenderer.invoke('memory:get'),
  addMemory:    (content: string) => ipcRenderer.invoke('memory:add', content),
  deleteMemory: (id: string)  => ipcRenderer.invoke('memory:delete', id),
  clearMemory:  ()            => ipcRenderer.invoke('memory:clear'),

  // ── System ────────────────────────────────────────────────────────────
  notify: (title: string, body: string) =>
    ipcRenderer.send('notify', { title, body }),

  openFile:       () => ipcRenderer.invoke('dialog:openFile'),
  getSystemStats: () => ipcRenderer.invoke('system:getStats'),
  openApp:  (appName: string) => ipcRenderer.invoke('system:openApp', appName),
  launchApp: (appName: string) => ipcRenderer.invoke('system:launchApp', appName),
  openUrl:  (url: string)     => ipcRenderer.invoke('system:openUrl', url),
  scanStartMenu: () => ipcRenderer.invoke('system:scanStartMenu'),
  openPath: (targetPath: string) => ipcRenderer.invoke('system:openPath', targetPath),
  browsePath: (type: 'file' | 'folder' | 'all') => ipcRenderer.invoke('dialog:openPath', type),

  // ── Widget ────────────────────────────────────────────────────────────
  showWidget: () => ipcRenderer.send('widget:show'),
  hideWidget: () => ipcRenderer.send('widget:hide'),

  // ── Settings (direct IPC — no dashboard.py HTTP needed) ───────────────
  getStartup:         ()               => ipcRenderer.invoke('startup:get'),
  setStartup:         (enable: boolean)=> ipcRenderer.invoke('startup:set', enable),
  getVoice:           ()               => ipcRenderer.invoke('settings:getVoice'),
  setVoice:           (voice: string)  => ipcRenderer.invoke('settings:setVoice', voice),
  setWidget:          (show: boolean)  => ipcRenderer.invoke('settings:setWidget', show),
  setVoiceFeedback:   (en: boolean)    => ipcRenderer.invoke('settings:setVoiceFeedback', en),
  setSTTEngine:       (engine: string) => ipcRenderer.invoke('settings:setSTTEngine', engine),

  // ── Luna AI lifecycle ──────────────────────────────────────────────────
  startLunaAI: () => ipcRenderer.invoke('luna:startAI'),
  stopLunaAI:  () => ipcRenderer.invoke('luna:stopAI'),

  getBackendUrl: () => ipcRenderer.invoke('backend:getUrl'),

  // ── Backend status ────────────────────────────────────────────────────
  onBackendStatus: (callback: (status: 'starting' | 'ready' | 'error') => void) => {
    ipcRenderer.on('backend:status', (_event, status) => callback(status))
  },

  // ── Stream response listener ──────────────────────────────────────────
  onStreamChunk: (callback: (chunk: string) => void) => {
    ipcRenderer.on('chat:streamChunk', (_event, chunk) => callback(chunk))
  },
  onStreamEnd: (callback: () => void) => {
    ipcRenderer.on('chat:streamEnd', () => callback())
  },
  removeStreamListeners: () => {
    ipcRenderer.removeAllListeners('chat:streamChunk')
    ipcRenderer.removeAllListeners('chat:streamEnd')
  },

  // ── Workspace voice launch listener ──────────────────────────────────
  onWorkspaceLaunch: (callback: (name: string) => void) => {
    ipcRenderer.on('workspace:launch', (_event, name) => callback(name))
  },
  removeWorkspaceLaunchListener: () => {
    ipcRenderer.removeAllListeners('workspace:launch')
  },

  // ── Speech Recognition listeners ──────────────────────────────────────
  onSttPartial: (callback: (text: string) => void) => {
    ipcRenderer.on('stt:partial', (_event, text) => callback(text))
  },
  onSttFinal: (callback: (text: string) => void) => {
    ipcRenderer.on('stt:final', (_event, text) => callback(text))
  },
  removeSttListeners: () => {
    ipcRenderer.removeAllListeners('stt:partial')
    ipcRenderer.removeAllListeners('stt:final')
  },

  // ── Platform info ─────────────────────────────────────────────────────
  platform: process.platform,
})

