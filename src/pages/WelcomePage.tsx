import { motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'
import { Terminal, HardDrive, PlayCircle, Clock, Layers } from 'lucide-react'
import LunaOrb from '../components/LunaOrb/LunaOrb'
import PromptBar from '../components/PromptBar/PromptBar'
import { useChatStore } from '../store/chatStore'
import { useWorkspaceStore } from '../store/workspaceStore'
import { useSettingsStore } from '../store/settingsStore'
import { useState, useEffect } from 'react'

// Quick website mapping — used to open sites directly when Python backend is unavailable
const QUICK_SITES: Record<string, string> = {
  youtube: 'https://youtube.com', yt: 'https://youtube.com',
  google: 'https://google.com',
  gmail: 'https://mail.google.com', mail: 'https://mail.google.com',
  maps: 'https://maps.google.com', 'google maps': 'https://maps.google.com',
  whatsapp: 'https://web.whatsapp.com',
  instagram: 'https://instagram.com', insta: 'https://instagram.com',
  facebook: 'https://facebook.com', fb: 'https://facebook.com',
  twitter: 'https://x.com', x: 'https://x.com',
  github: 'https://github.com',
  chatgpt: 'https://chat.openai.com', gpt: 'https://chat.openai.com',
  gemini: 'https://gemini.google.com',
  netflix: 'https://netflix.com',
  amazon: 'https://amazon.in',
  flipkart: 'https://flipkart.com',
  spotify: 'https://open.spotify.com',
  linkedin: 'https://linkedin.com',
  reddit: 'https://reddit.com',
  wikipedia: 'https://wikipedia.org',
}

/**
 * Try to handle an "open [site]" or "open [app]" command directly in the
 * renderer/Electron layer, without needing the Python backend.
 * Returns true if the command was handled.
 */
function tryHandleOpenCommand(message: string): boolean {
  const lower = message.toLowerCase().trim()

  // Match "open <target>" or "<target> open"
  const openMatch =
    lower.match(/^open\s+(.+)$/) ||
    lower.match(/^(.+?)\s+open$/)
  if (!openMatch) return false

  const target = openMatch[1].trim()

  // Check exact match
  if (QUICK_SITES[target]) {
    window.open(QUICK_SITES[target], '_blank')
    return true
  }

  // Partial match
  for (const [key, url] of Object.entries(QUICK_SITES)) {
    if (key.includes(target) || target.includes(key)) {
      window.open(url, '_blank')
      return true
    }
  }

  return false
}

const QUICK_ACTIONS = [
  { icon: <HardDrive size={16} />, title: 'System Status', action: 'system-status' },
  { icon: <Terminal size={16} />, title: 'Terminal', action: 'terminal' },
  { icon: <Layers size={16} />, title: 'Workspaces', action: 'workspaces' },
  { icon: <PlayCircle size={16} />, title: 'Media Controls', action: 'media-controls' },
  { icon: <Clock size={16} />, title: 'Reminders', action: 'reminders' },
]

export default function WelcomePage() {
  const navigate = useNavigate()
  const { createSession, addMessage, setActiveChat } = useChatStore()
  const { voiceAssistantActive, setVoiceAssistantActive } = useSettingsStore()
  const [aiActive, setAiActive] = useState(voiceAssistantActive)
  const [backendStatus, setBackendStatus] = useState<'idle' | 'starting' | 'online' | 'offline'>('idle')

  // Auto-detect backend status on mount — if backend is reachable, sync status
  useEffect(() => {
    const checkBackend = async () => {
      try {
        const ctrl = new AbortController()
        setTimeout(() => ctrl.abort(), 2000)
        const res = await fetch('http://127.0.0.1:5000/api/data', { signal: ctrl.signal })
        if (res.ok) {
          const data = await res.json()
          setBackendStatus('online')
          if (data.ai_active) {
            setAiActive(true)
            if (!voiceAssistantActive) {
              setVoiceAssistantActive(true)
            }
          } else {
            // Auto-restart backend voice loop if frontend state says it should be active
            if (voiceAssistantActive) {
              try {
                await fetch('http://127.0.0.1:5000/api/start_ai', { method: 'POST', signal: ctrl.signal })
                setAiActive(true)
              } catch {
                setAiActive(false)
              }
            } else {
              setAiActive(false)
            }
          }
        } else {
          setBackendStatus('offline')
          setAiActive(false)
        }
      } catch {
        setBackendStatus('offline')
        setAiActive(false)
      }
    }
    checkBackend()

    // Also listen for Electron backend status events
    if (window.electronAPI?.onBackendStatus) {
      window.electronAPI.onBackendStatus((status: string) => {
        if (status === 'ready') {
          checkBackend()
        } else if (status === 'error') {
          setBackendStatus('offline')
          setAiActive(false)
        }
      })
    }
  }, [voiceAssistantActive])

  // Format seconds to human readable uptime
  const formatUptime = (seconds: number) => {
    const d = Math.floor(seconds / 86400)
    const h = Math.floor((seconds % 86400) / 3600)
    const m = Math.floor((seconds % 3600) / 60)
    return d > 0 ? `${d}d ${h}h ${m}m` : h > 0 ? `${h}h ${m}m` : `${m}m`
  }

  // Handle quick action buttons directly — no AI backend needed
  const handleQuickAction = async (action: string) => {
    switch (action) {
      case 'system-status': {
        const prompt = 'Show me system stats'
        const sessionId = createSession()
        addMessage(sessionId, { role: 'user', content: prompt })
        setActiveChat(sessionId)
        useChatStore.getState().setPendingMessage(prompt)
        navigate(`/chat/${sessionId}`)
        return
      }
      case 'terminal': {
        try {
          if (window.electronAPI?.launchApp) {
            await window.electronAPI.launchApp('terminal')
          } else if (window.electronAPI?.openApp) {
            await window.electronAPI.openApp('terminal')
          } else {
            // Browser fallback — nothing we can do
          }
        } catch { /* ignore */ }
        const sessionId = createSession()
        addMessage(sessionId, { role: 'user', content: 'Open terminal' })
        setActiveChat(sessionId)
        const aiMsgId = addMessage(sessionId, { role: 'assistant', content: '✓ Terminal opened.' })
        useChatStore.getState().finalizeMessage(sessionId, aiMsgId)
        navigate(`/chat/${sessionId}`)
        return
      }
      case 'workspaces': {
        navigate('/workspaces')
        return
      }
      case 'media-controls':
      case 'reminders': {
        // These go through the AI backend
        const prompt = action === 'media-controls' ? 'Pause media playback' : 'Set a reminder for 5 minutes'
        const sessionId = createSession()
        addMessage(sessionId, { role: 'user', content: prompt })
        setActiveChat(sessionId)
        useChatStore.getState().setPendingMessage(prompt)
        navigate(`/chat/${sessionId}`)
        return
      }
    }
  }

  const handleStartAi = async () => {
    setBackendStatus('starting')
    try {
      // Try Electron IPC first (works in Electron mode)
      if (window.electronAPI?.startLunaAI) {
        const result = await window.electronAPI.startLunaAI()
        if (result?.success) {
          setAiActive(true)
          setVoiceAssistantActive(true)
          setBackendStatus('online')
          return
        }
        setBackendStatus('offline')
        return
      }
      // Fallback: direct HTTP (browser dev mode)
      const ctrl = new AbortController()
      setTimeout(() => ctrl.abort(), 3000)
      await fetch('http://127.0.0.1:5000/api/start_ai', { method: 'POST', signal: ctrl.signal })
      setAiActive(true)
      setVoiceAssistantActive(true)
      setBackendStatus('online')
    } catch {
      setBackendStatus('offline')
      setAiActive(false)
    }
  }

  const handleStopAi = async () => {
    if (window.electronAPI?.stopLunaAI) {
      await window.electronAPI.stopLunaAI()
    } else {
      fetch('http://127.0.0.1:5000/api/stop_ai', { method: 'POST' }).catch(() => {})
    }
    setAiActive(false)
    setVoiceAssistantActive(false)
    setBackendStatus('idle')
  }

  const handleSend = (message: string) => {
    const lower = message.toLowerCase().trim()

    // 1. Direct HUD navigation
    if (message === 'Go to Workspaces HUD' || lower === 'workspaces' || lower === 'open workspaces') {
      navigate('/workspaces')
      return
    }

    // 2. Open / Switch Workspace voice commands
    const openMatch = 
      lower.match(/^open\s+workspace\s+(.+)$/) || 
      lower.match(/^launch\s+workspace\s+(.+)$/) || 
      lower.match(/^open\s+(.+?)\s+workspace$/) || 
      lower.match(/^launch\s+(.+?)\s+workspace$/)

    const switchMatch =
      lower.match(/^switch\s+to\s+workspace\s+(.+)$/) ||
      lower.match(/^switch\s+to\s+(.+?)\s+workspace$/)

    if (openMatch || switchMatch) {
      const name = (openMatch ? openMatch[1] : switchMatch![1]).trim()
      const store = useWorkspaceStore.getState()
      const found = store.workspaces.find(
        (w) => w.name.toLowerCase() === name || w.category.toLowerCase() === name
      )
      if (found) {
        navigate('/workspaces')
        store.launchWorkspace(found.id)
        return
      }
    }

    // 3. Create Workspace voice commands
    const createMatch =
      lower.match(/^create\s+workspace\s+(.+)$/) ||
      lower.match(/^create\s+(.+?)\s+workspace$/)

    if (createMatch) {
      const name = createMatch[1].trim()
      const category = ['coding', 'gaming', 'video editing', 'office', 'streaming', 'study'].includes(name)
        ? (name.charAt(0).toUpperCase() + name.slice(1) as any)
        : 'Custom'
      const store = useWorkspaceStore.getState()
      const newId = store.createWorkspace(
        name.charAt(0).toUpperCase() + name.slice(1),
        category
      )
      navigate('/workspaces')
      store.selectWorkspace(newId)
      return
    }

    // 4. Add App to Workspace voice commands
    const addMatch = lower.match(/^add\s+(.+?)\s+to\s+(.+?)(?:\s+workspace)?$/)
    if (addMatch) {
      const appName = addMatch[1].trim()
      const wsName = addMatch[2].trim()
      const store = useWorkspaceStore.getState()
      const found = store.workspaces.find(
        (w) => w.name.toLowerCase() === wsName || w.category.toLowerCase() === wsName
      )
      if (found) {
        store.addAppToWorkspace(found.id, appName, appName.toLowerCase(), 'app')
        navigate('/workspaces')
        store.selectWorkspace(found.id)
        return
      }
    }

    // Try to handle open-site commands directly (works even without Python backend)
    if (tryHandleOpenCommand(message)) return

    const sessionId = createSession()
    addMessage(sessionId, { role: 'user', content: message })
    setActiveChat(sessionId)
    // Mark this message as pending so ChatPage auto-sends it to the backend
    useChatStore.getState().setPendingMessage(message)
    navigate(`/chat/${sessionId}`)
  }

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '32px 24px' }}>
        <div style={{ width: '100%', maxWidth: 640 }}>
          
          <div style={{ display: 'flex', justifyContent: 'center', marginBottom: 24, position: 'relative', width: 160, height: 160, margin: '0 auto 24px auto' }}>
            {/* CSS-only glow layers — GPU composited, zero JS overhead */}
            <div className="glow-layer glow-core" />
            <div className="glow-layer glow-orbit" />
            <div className="glow-layer glow-flare" />

            <img 
              src="./LunaAI.png" 
              alt="Luna AI Logo" 
              draggable={false}
              style={{
                width: 160, 
                height: 160, 
                objectFit: 'contain',
                display: 'block',
                userSelect: 'none',
                WebkitUserDrag: 'none',
                position: 'relative',
                zIndex: 1
              } as any}
            />
          </div>

          <div style={{ textAlign: 'center', marginBottom: 32 }}>
            <h1 style={{ fontSize: 24, fontWeight: 600, color: '#fff', marginBottom: 8 }}>Ready.</h1>
            <p style={{ color: '#888', fontSize: 13, marginBottom: 16 }}>Simple local controls. What do you need?</p>
            
            <div style={{ display: 'flex', gap: 12, justifyContent: 'center', flexWrap: 'wrap', alignItems: 'center' }}>
              <button 
                onClick={handleStartAi}
                disabled={aiActive || backendStatus === 'starting'}
                style={{
                  background: aiActive ? '#1a3a1a' : backendStatus === 'offline' ? '#2a1a1a' : '#2a2a2a',
                  color: aiActive ? '#4ade80' : backendStatus === 'offline' ? '#ff8888' : '#fff',
                  border: aiActive ? '1px solid #22c55e' : backendStatus === 'offline' ? '1px solid #ff4444' : '1px solid #444',
                  padding: '10px 20px',
                  borderRadius: 20,
                  fontSize: 14,
                  fontWeight: 500,
                  cursor: (aiActive || backendStatus === 'starting') ? 'default' : 'pointer',
                  transition: 'all 0.2s',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 8
                }}
              >
                {backendStatus === 'starting'
                  ? 'Starting…'
                  : aiActive
                    ? '✓ Luna AI Active'
                    : backendStatus === 'offline'
                      ? '⚠ Backend Offline'
                      : 'Start Luna AI'}
              </button>
              
              {aiActive && (
                <button 
                  onClick={handleStopAi}
                  style={{
                    background: '#3a1a1a',
                    color: '#ff6b6b',
                    border: '1px solid #ff4444',
                    padding: '10px 20px',
                    borderRadius: 20,
                    fontSize: 14,
                    fontWeight: 500,
                    cursor: 'pointer',
                    transition: 'all 0.2s',
                    display: 'inline-flex',
                    alignItems: 'center',
                  }}
                >
                  Turn Off
                </button>
              )}
              
              {backendStatus === 'offline' && (
                <div style={{ fontSize: 11, color: '#888', textAlign: 'center', marginTop: 4, width: '100%' }}>
                  Run <code style={{ background: '#222', padding: '1px 4px', borderRadius: 3 }}>python main.py</code> to enable voice commands
                </div>
              )}
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 12, marginBottom: 32 }}>
            {QUICK_ACTIONS.map((action) => {
              const isWorkspaces = action.title === 'Workspaces'
              return (
                <button
                  key={action.title}
                  onClick={() => handleQuickAction(action.action)}
                  style={{
                    background: isWorkspaces ? 'linear-gradient(135deg, #111 0%, #1a1525 100%)' : '#111', 
                    border: isWorkspaces ? '1px solid #8b5cf6' : '1px solid #2a2a2a', 
                    borderRadius: 8, padding: 12,
                    display: 'flex', alignItems: 'center', gap: 12, textAlign: 'left', cursor: 'pointer',
                    color: '#ccc', transition: 'all 0.15s',
                    boxShadow: isWorkspaces ? '0 0 12px rgba(139, 92, 246, 0.15)' : 'none'
                  }}
                  onMouseEnter={e => { 
                    e.currentTarget.style.background = isWorkspaces ? 'linear-gradient(135deg, #181818 0%, #251b3b 100%)' : '#1a1a1a'; 
                    e.currentTarget.style.borderColor = isWorkspaces ? '#c084fc' : '#444';
                    if (isWorkspaces) e.currentTarget.style.boxShadow = '0 0 16px rgba(139, 92, 246, 0.3)'
                  }}
                  onMouseLeave={e => { 
                    e.currentTarget.style.background = isWorkspaces ? 'linear-gradient(135deg, #111 0%, #1a1525 100%)' : '#111'; 
                    e.currentTarget.style.borderColor = isWorkspaces ? '#8b5cf6' : '#2a2a2a';
                    if (isWorkspaces) e.currentTarget.style.boxShadow = '0 0 12px rgba(139, 92, 246, 0.15)'
                  }}
                >
                  <div style={{ color: isWorkspaces ? '#a78bfa' : '#888', display: 'flex' }}>{action.icon}</div>
                  <span style={{ fontSize: 13, fontWeight: 500, color: isWorkspaces ? '#e9d5ff' : '#ccc' }}>{action.title}</span>
                </button>
              )
            })}
          </div>

        </div>
      </div>

      <PromptBar onSend={handleSend} showSuggestions />
    </motion.div>
  )
}
