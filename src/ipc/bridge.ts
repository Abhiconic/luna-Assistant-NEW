// Type declarations for the window.electronAPI context bridge
// These match exactly what's exposed in electron/preload.ts

export type BackendStatus = 'starting' | 'ready' | 'error'

export type MemoryItem = { id: string; content: string; timestamp: number }

declare global {
  interface Window {
    electronAPI: {
      // Window controls
      minimize: () => void
      maximize: () => void
      close: () => void
      hide: () => void
      isMaximized: () => Promise<boolean>

      // Chat
      sendMessage: (payload: { message: string; sessionId?: string }) => Promise<{ success: boolean; response?: string; error?: string }>
      getHistory: (sessionId: string) => Promise<{ success: boolean; data: any[] }>
      getSessionList: () => Promise<{ success: boolean; data: any[] }>
      deleteSession: (sessionId: string) => Promise<{ success: boolean }>

      // Memory (direct file access via IPC)
      getMemory:    () => Promise<{ success: boolean; data: MemoryItem[] }>
      addMemory?:   (content: string) => Promise<{ success: boolean; data?: MemoryItem }>
      deleteMemory: (id: string) => Promise<{ success: boolean }>
      clearMemory:  () => Promise<{ success: boolean }>

      // System
      notify: (title: string, body: string) => void
      openFile: () => Promise<string | null>
      getSystemStats: () => Promise<any>
      openApp:  (appName: string) => Promise<{ success: boolean; error?: string }>
      launchApp?: (appName: string) => Promise<{ success: boolean; error?: string }>
      openUrl?: (url: string) => Promise<{ success: boolean; error?: string }>
      scanStartMenu?: () => Promise<Array<{ name: string; path: string }>>
      openPath?: (targetPath: string) => Promise<{ success: boolean; error?: string }>
      browsePath?: (type: 'file' | 'folder' | 'all') => Promise<string | null>

      // Widget
      showWidget: () => void
      hideWidget: () => void

      // Settings (direct IPC — no dashboard.py HTTP)
      getStartup:        () => Promise<boolean>
      setStartup:        (enable: boolean) => Promise<boolean>
      getVoice?:         () => Promise<{ success: boolean; voice: string }>
      setVoice?:         (voice: string) => Promise<{ success: boolean }>
      setWidget?:        (show: boolean) => Promise<{ success: boolean }>
      setVoiceFeedback?: (enabled: boolean) => Promise<{ success: boolean }>
      setSTTEngine?:     (engine: string) => Promise<{ success: boolean }>
      getBackendUrl: () => Promise<string>

      // Luna AI lifecycle
      startLunaAI?: () => Promise<{ success: boolean; error?: string }>
      stopLunaAI?:  () => Promise<{ success: boolean }>

      // Event listeners
      onBackendStatus: (callback: (status: BackendStatus) => void) => void
      onStreamChunk:   (callback: (chunk: string) => void) => void
      onStreamEnd:     (callback: () => void) => void
      removeStreamListeners: () => void
      onWorkspaceLaunch?: (callback: (name: string) => void) => void
      removeWorkspaceLaunchListener?: () => void

      // Speech Recognition events
      onSttPartial?: (callback: (text: string) => void) => void
      onSttFinal?: (callback: (text: string) => void) => void
      removeSttListeners?: () => void

      // Platform
      platform: NodeJS.Platform
    }
  }
}

export {}
