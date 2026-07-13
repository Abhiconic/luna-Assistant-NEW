import { Routes, Route, Navigate, useNavigate } from 'react-router-dom'
import { AnimatePresence } from 'framer-motion'
import { useEffect } from 'react'
import TitleBar from './components/TitleBar/TitleBar'
import Sidebar from './components/Sidebar/Sidebar'
import WelcomePage from './pages/WelcomePage'
import ChatPage from './pages/ChatPage'
import SettingsPage from './pages/SettingsPage'
import WidgetPage from './pages/WidgetPage'
import WorkspacesPage from './pages/WorkspacesPage'
import { useUIStore } from './store/uiStore'
import { useChatStore } from './store/chatStore'
import { useSettingsStore } from './store/settingsStore'
import { useWorkspaceStore } from './store/workspaceStore'

function App() {
  const { sidebarOpen } = useUIStore()
  const { activeChatId } = useChatStore()
  const { theme } = useSettingsStore()
  const sideW = sidebarOpen ? 240 : 52
  const navigate = useNavigate()
  const { workspaces, selectWorkspace, launchWorkspace } = useWorkspaceStore()

  // Global listener: navigate to /workspaces + auto-launch when voice command fires
  useEffect(() => {
    if (!window.electronAPI?.onWorkspaceLaunch) return

    window.electronAPI.onWorkspaceLaunch((name: string) => {
      console.log('[App] Voice workspace launch for:', name)
      const normalizedName = name.toLowerCase().trim()

      // Fuzzy match: exact name → category → partial
      let match = workspaces.find(w =>
        w.name.toLowerCase() === normalizedName ||
        w.name.toLowerCase().includes(normalizedName) ||
        normalizedName.includes(w.name.toLowerCase())
      )
      if (!match) {
        match = workspaces.find(w =>
          w.category.toLowerCase() === normalizedName ||
          normalizedName.includes(w.category.toLowerCase())
        )
      }
      if (!match) {
        const words = normalizedName.split(/\s+/)
        match = workspaces.find(w =>
          words.some(word => w.name.toLowerCase().includes(word) || w.category.toLowerCase().includes(word))
        )
      }

      if (match) {
        console.log('[App] Matched workspace:', match.name, '→ launching')
        navigate('/workspaces')
        // Give the page time to mount before launching
        setTimeout(() => {
          selectWorkspace(match!.id)
          launchWorkspace(match!.id)
        }, 300)
      } else {
        console.warn('[App] No workspace matched for:', name)
        navigate('/workspaces')
      }
    })

    return () => {
      window.electronAPI?.removeWorkspaceLaunchListener?.()
    }
  }, [navigate, workspaces, selectWorkspace, launchWorkspace])

  // If it's the widget window, render only the widget
  if (window.location.hash.includes('widget')) {
    return <WidgetPage />
  }

  return (
    <div
      className={theme === 'dark' ? '' : `theme-${theme}`}
      style={{ display: 'flex', flexDirection: 'column', height: '100vh', width: '100vw', overflow: 'hidden', background: 'var(--bg)', position: 'relative' }}
    >
      <div style={{ position: 'relative', zIndex: 1, display: 'flex', flexDirection: 'column', height: '100%', width: '100%' }}>
        <TitleBar />

      <div style={{ display: 'flex', flex: 1, overflow: 'hidden', position: 'relative' }}>
        {/* Sidebar — fixed width */}
        <div style={{ width: sideW, flexShrink: 0, transition: 'width 0.22s ease', overflow: 'hidden' }}>
          <Sidebar />
        </div>

        {/* Main content */}
        <main style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column', minWidth: 0 }}>
          <AnimatePresence mode="wait">
            <Routes>
              <Route
                path="/"
                element={<WelcomePage />}
              />
              <Route path="/chat/:chatId" element={<ChatPage />} />
              <Route path="/settings" element={<SettingsPage />} />
              <Route path="/workspaces" element={<WorkspacesPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </AnimatePresence>
        </main>
      </div>
      </div>
    </div>
  )
}

export default App
