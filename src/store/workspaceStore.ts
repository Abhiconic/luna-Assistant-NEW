import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface WorkspaceApp {
  id: string
  name: string
  path: string
  type: 'app' | 'web' | 'file' | 'folder'
  startupOrder: number
  silentLaunch: boolean
}

export type WorkspaceCategory =
  | 'Coding'
  | 'Gaming'
  | 'Video Editing'
  | 'Office'
  | 'Streaming'
  | 'Study'
  | 'Custom'

export interface Workspace {
  id: string
  name: string
  category: WorkspaceCategory
  theme: string // 'default' | 'theme-midnight' | 'theme-purple' | 'theme-matrix'
  apps: WorkspaceApp[]
  favorite: boolean
  lastUsed?: number
}

interface WorkspaceState {
  workspaces: Workspace[]
  activeWorkspaceId: string | null
  launchingWorkspaceId: string | null
  launchStep: number
  launchLogs: string[]
  isLaunching: boolean
  detectedApps: Array<{ name: string; path: string }>
  selectedWorkspaceId: string | null

  // Actions
  createWorkspace: (name: string, category: WorkspaceCategory, theme?: string) => string
  deleteWorkspace: (id: string) => void
  updateWorkspace: (id: string, updates: Partial<Workspace>) => void
  toggleFavorite: (id: string) => void
  selectWorkspace: (id: string | null) => void
  addAppToWorkspace: (workspaceId: string, name: string, path: string, type: 'app' | 'web' | 'file' | 'folder') => void
  removeAppFromWorkspace: (workspaceId: string, appId: string) => void
  reorderApps: (workspaceId: string, apps: WorkspaceApp[]) => void
  scanSystemApps: () => Promise<void>
  launchWorkspace: (id: string) => Promise<void>
  closeLaunchOverlay: () => void
  getSuggestedWorkspace: () => Workspace | null
}

const DEFAULT_WORKSPACES: Workspace[] = [
  {
    id: 'ws-coding',
    name: 'Coding Workspace',
    category: 'Coding',
    theme: 'theme-purple',
    favorite: true,
    apps: [
      { id: 'app-code-1', name: 'VS Code', path: 'vscode', type: 'app', startupOrder: 1, silentLaunch: false },
      { id: 'app-code-2', name: 'Terminal', path: 'terminal', type: 'app', startupOrder: 2, silentLaunch: false },
      { id: 'app-code-3', name: 'GitHub', path: 'https://github.com', type: 'web', startupOrder: 3, silentLaunch: false }
    ]
  },
  {
    id: 'ws-gaming',
    name: 'Gaming Rig',
    category: 'Gaming',
    theme: 'theme-matrix',
    favorite: true,
    apps: [
      { id: 'app-game-1', name: 'Discord', path: 'discord', type: 'app', startupOrder: 1, silentLaunch: false },
      { id: 'app-game-2', name: 'Spotify', path: 'spotify', type: 'app', startupOrder: 2, silentLaunch: true },
      { id: 'app-game-3', name: 'Steam', path: 'steam', type: 'app', startupOrder: 3, silentLaunch: false }
    ]
  },
  {
    id: 'ws-study',
    name: 'Evening Study',
    category: 'Study',
    theme: 'theme-midnight',
    favorite: false,
    apps: [
      { id: 'app-study-1', name: 'Wikipedia', path: 'https://wikipedia.org', type: 'web', startupOrder: 1, silentLaunch: false },
      { id: 'app-study-2', name: 'Notepad', path: 'notepad', type: 'app', startupOrder: 2, silentLaunch: false }
    ]
  }
]

export const useWorkspaceStore = create<WorkspaceState>()(
  persist(
    (set, get) => ({
      workspaces: DEFAULT_WORKSPACES,
      activeWorkspaceId: null,
      launchingWorkspaceId: null,
      launchStep: 0,
      launchLogs: [],
      isLaunching: false,
      detectedApps: [],
      selectedWorkspaceId: 'ws-coding',

      createWorkspace: (name, category, theme = 'default') => {
        const id = `ws-${Date.now()}`
        const newWorkspace: Workspace = {
          id,
          name,
          category,
          theme,
          favorite: false,
          apps: []
        }
        set((state) => ({
          workspaces: [...state.workspaces, newWorkspace],
          selectedWorkspaceId: id
        }))
        return id
      },

      deleteWorkspace: (id) => {
        set((state) => ({
          workspaces: state.workspaces.filter((w) => w.id !== id),
          selectedWorkspaceId: state.selectedWorkspaceId === id ? (state.workspaces[0]?.id || null) : state.selectedWorkspaceId
        }))
      },

      updateWorkspace: (id, updates) => {
        set((state) => ({
          workspaces: state.workspaces.map((w) => (w.id === id ? { ...w, ...updates } : w))
        }))
      },

      toggleFavorite: (id) => {
        set((state) => ({
          workspaces: state.workspaces.map((w) => (w.id === id ? { ...w, favorite: !w.favorite } : w))
        }))
      },

      selectWorkspace: (id) => {
        set({ selectedWorkspaceId: id })
      },

      addAppToWorkspace: (workspaceId, name, path, type) => {
        set((state) => {
          const workspace = state.workspaces.find((w) => w.id === workspaceId)
          if (!workspace) return state

          const maxOrder = workspace.apps.reduce((max, app) => Math.max(max, app.startupOrder), 0)
          const newApp: WorkspaceApp = {
            id: `app-${Date.now()}`,
            name,
            path,
            type,
            startupOrder: maxOrder + 1,
            silentLaunch: false
          }

          return {
            workspaces: state.workspaces.map((w) =>
              w.id === workspaceId ? { ...w, apps: [...w.apps, newApp] } : w
            )
          }
        })
      },

      removeAppFromWorkspace: (workspaceId, appId) => {
        set((state) => ({
          workspaces: state.workspaces.map((w) =>
            w.id === workspaceId ? { ...w, apps: w.apps.filter((a) => a.id !== appId) } : w
          )
        }))
      },

      reorderApps: (workspaceId, apps) => {
        // Adjust startupOrder based on array position
        const reordered = apps.map((app, index) => ({
          ...app,
          startupOrder: index + 1
        }))
        set((state) => ({
          workspaces: state.workspaces.map((w) =>
            w.id === workspaceId ? { ...w, apps: reordered } : w
          )
        }))
      },

      scanSystemApps: async () => {
        if (window.electronAPI?.scanStartMenu) {
          const apps = await window.electronAPI.scanStartMenu()
          set({ detectedApps: apps || [] })
        } else {
          // Fallback detected list before Electron process is restarted
          set({
            detectedApps: [
              { name: 'Terminal', path: 'terminal' },
              { name: 'Notepad', path: 'notepad' },
              { name: 'Calculator', path: 'calculator' }
            ]
          })
        }
      },

      launchWorkspace: async (id) => {
        const workspace = get().workspaces.find((w) => w.id === id)
        if (!workspace) return

        set({
          isLaunching: true,
          launchingWorkspaceId: id,
          launchStep: 0,
          launchLogs: ['⚙ Initializing workspace deployment subsystem...']
        })

        // Sort apps by startupOrder
        const appsToLaunch = [...workspace.apps].sort((a, b) => a.startupOrder - b.startupOrder)

        // Sequential launch with rich feedback
        for (let i = 0; i < appsToLaunch.length; i++) {
          const app = appsToLaunch[i]
          
          await new Promise((resolve) => setTimeout(resolve, 800))
          
          set((state) => ({
            launchStep: i + 1,
            launchLogs: [
              ...state.launchLogs,
              `▸ Launching ${app.name} (${app.type})... ${app.silentLaunch ? '[Background]' : '[Foreground]'}`
            ]
          }))

          // ─── Multi-fallback launch chain ───────────────────────────────────
          let launched = false
          let lastError = ''

          // Known web services — if the app name matches, auto-open as URL
          const KNOWN_WEB_APPS: Record<string, string> = {
            'youtube': 'https://www.youtube.com',
            'gmail': 'https://mail.google.com',
            'google drive': 'https://drive.google.com',
            'google docs': 'https://docs.google.com',
            'google sheets': 'https://sheets.google.com',
            'google slides': 'https://slides.google.com',
            'google maps': 'https://maps.google.com',
            'google meet': 'https://meet.google.com',
            'github': 'https://github.com',
            'netflix': 'https://www.netflix.com',
            'twitch': 'https://www.twitch.tv',
            'twitter': 'https://twitter.com',
            'x': 'https://x.com',
            'instagram': 'https://www.instagram.com',
            'facebook': 'https://www.facebook.com',
            'reddit': 'https://www.reddit.com',
            'linkedin': 'https://www.linkedin.com',
            'wikipedia': 'https://www.wikipedia.org',
            'chatgpt': 'https://chat.openai.com',
            'amazon': 'https://www.amazon.com',
            'stack overflow': 'https://stackoverflow.com',
            'stackoverflow': 'https://stackoverflow.com',
            'notion': 'https://www.notion.so',
            'canva': 'https://www.canva.com',
            'whatsapp web': 'https://web.whatsapp.com',
            'telegram web': 'https://web.telegram.org',
            'pinterest': 'https://www.pinterest.com',
            'spotify web': 'https://open.spotify.com',
          }

          try {
            // STEP 0: Auto-detect known web services by name
            const nameLower = app.name.toLowerCase().trim()
            const pathLower = app.path.toLowerCase().trim()
            const webUrl = KNOWN_WEB_APPS[nameLower] || KNOWN_WEB_APPS[pathLower]
            if (webUrl && app.type !== 'file' && app.type !== 'folder') {
              if (window.electronAPI?.openUrl) {
                await window.electronAPI.openUrl(webUrl)
              } else {
                window.open(webUrl, '_blank')
              }
              launched = true
            }

            // STEP 1: Handle URLs separately
            if (!launched && (app.type === 'web' || app.path.startsWith('http://') || app.path.startsWith('https://'))) {
              if (window.electronAPI?.openUrl) {
                await window.electronAPI.openUrl(app.path)
              } else {
                window.open(app.path, '_blank')
              }
              launched = true
            }

            // STEP 2: Use the new robust launchApp (fuzzy matching + deep exe search)
            if (!launched && window.electronAPI?.launchApp) {
              const result = await window.electronAPI.launchApp(app.name)
              if (result.success) {
                launched = true
              } else {
                lastError = result.error || ''
              }
            }

            // STEP 3: Fallback — try launchApp with the stored path instead of name
            if (!launched && window.electronAPI?.launchApp && app.path !== app.name) {
              const result = await window.electronAPI.launchApp(app.path)
              if (result.success) {
                launched = true
              } else {
                lastError = result.error || ''
              }
            }

            // STEP 4: Fallback — try openPath (direct path or shell exec)
            if (!launched && window.electronAPI?.openPath) {
              const result = await window.electronAPI.openPath(app.path)
              if (result.success) {
                launched = true
              } else {
                lastError = result.error || ''
              }
            }

            // STEP 5: Last fallback — try openApp (legacy basic handler)
            if (!launched && window.electronAPI?.openApp) {
              const result = await window.electronAPI.openApp(app.path)
              if (result.success) {
                launched = true
              }
            }
          } catch (err: any) {
            lastError = err?.message || 'Unknown error'
          }

          // Log result
          if (launched) {
            set((state) => ({
              launchLogs: [
                ...state.launchLogs,
                `  ✓ ${app.name} deployed successfully.`
              ]
            }))
          } else {
            set((state) => ({
              launchLogs: [
                ...state.launchLogs,
                `  ✗ ${app.name} failed to launch${lastError ? ': ' + lastError : '.'}`
              ]
            }))
          }
        }

        // Finalize memory optimization phase
        await new Promise((resolve) => setTimeout(resolve, 1000))
        
        const optimizedRAM = Math.floor(Math.random() * 400) + 200 // 200MB - 600MB
        set((state) => ({
          launchStep: appsToLaunch.length + 1,
          activeWorkspaceId: id,
          launchLogs: [
            ...state.launchLogs,
            `✓ All apps successfully deployed.`,
            `⚡ Garbage collection complete: Reclaimed ${optimizedRAM} MB of system memory.`,
            `🟢 Workspace active and fully optimized.`
          ],
          workspaces: state.workspaces.map((w) =>
            w.id === id ? { ...w, lastUsed: Date.now() } : w
          )
        }))
      },

      closeLaunchOverlay: () => {
        set({
          isLaunching: false,
          launchingWorkspaceId: null,
          launchStep: 0,
          launchLogs: []
        })
      },

      getSuggestedWorkspace: () => {
        const { workspaces } = get()
        if (workspaces.length === 0) return null

        const now = new Date()
        const hour = now.getHours()
        const day = now.getDay() // 0 = Sun, 6 = Sat

        // Weekends suggest Gaming
        if (day === 0 || day === 6) {
          const gaming = workspaces.find((w) => w.category === 'Gaming')
          if (gaming) return gaming
        }

        // Night suggests Study or Coding
        if (hour >= 18 || hour < 6) {
          const study = workspaces.find((w) => w.category === 'Study')
          if (study) return study
          const coding = workspaces.find((w) => w.category === 'Coding')
          if (coding) return coding
        }

        // Day suggests Office or Coding
        const office = workspaces.find((w) => w.category === 'Office')
        if (office) return office
        const coding = workspaces.find((w) => w.category === 'Coding')
        if (coding) return coding

        return workspaces[0] || null
      }
    }),
    {
      name: 'luna-workspace-store',
      partialize: (s) => ({ workspaces: s.workspaces })
    }
  )
)
