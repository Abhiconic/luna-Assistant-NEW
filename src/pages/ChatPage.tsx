import { useEffect, useRef, useCallback, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useParams, useNavigate } from 'react-router-dom'
import { Mic, MicOff } from 'lucide-react'
import { useChatStore } from '../store/chatStore'
import { useUIStore } from '../store/uiStore'
import { useSettingsStore } from '../store/settingsStore'
import { useWorkspaceStore } from '../store/workspaceStore'
import ChatBubble from '../components/ChatBubble/ChatBubble'
import TypingIndicator from '../components/TypingIndicator/TypingIndicator'
import PromptBar from '../components/PromptBar/PromptBar'

// Quick website lookup — used by the frontend "open" command handler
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

function tryHandleOpenCommand(message: string): boolean {
  const lower = message.toLowerCase().trim()
  const openMatch = lower.match(/^open\s+(.+)$/) || lower.match(/^(.+?)\s+open$/)
  if (!openMatch) return false
  const target = openMatch[1].trim()
  if (QUICK_SITES[target]) { window.open(QUICK_SITES[target], '_blank'); return true }
  for (const [key, url] of Object.entries(QUICK_SITES)) {
    if (key.includes(target) || target.includes(key)) { window.open(url, '_blank'); return true }
  }
  return false
}

export default function ChatPage() {
  const { chatId } = useParams<{ chatId: string }>()
  const navigate = useNavigate()
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const pendingProcessedRef = useRef(false)
  
  // Connect stores
  const { sessions, addMessage, appendToMessage, updateMessage, deleteMessage, finalizeMessage, pendingMessage, clearPendingMessage } = useChatStore()
  const { isThinking, setIsThinking } = useUIStore()
  const { voiceFeedback, voiceAssistantActive, setVoiceAssistantActive } = useSettingsStore()
  
  const [aiActive, setAiActive] = useState(voiceAssistantActive)
  const [backendStatus, setBackendStatus] = useState<'idle' | 'starting' | 'online' | 'offline'>('idle')

  const session = sessions.find((s) => s.id === chatId)

  // Sync backend status on mount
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
            if (!voiceAssistantActive) setVoiceAssistantActive(true)
          } else {
            setAiActive(false)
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

    if (window.electronAPI?.onBackendStatus) {
      window.electronAPI.onBackendStatus((status: string) => {
        if (status === 'ready') checkBackend()
        else if (status === 'error') {
          setBackendStatus('offline')
          setAiActive(false)
        }
      })
    }
  }, [voiceAssistantActive])

  const handleStartAi = async () => {
    setBackendStatus('starting')
    try {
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

  useEffect(() => {
    if (!session && chatId) {
      navigate('/', { replace: true })
    }
  }, [session, chatId, navigate])

  const scrollTimeoutRef = useRef<ReturnType<typeof setTimeout>>()
  useEffect(() => {
    clearTimeout(scrollTimeoutRef.current)
    scrollTimeoutRef.current = setTimeout(() => {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }, 80)
  }, [session?.messages.length, isThinking])

  // Removed speakText because main.py handles voice natively

  const handleResponse = useCallback(async (sessionId: string, userMessage: string) => {
    setIsThinking(true)
    const aiMsgId = addMessage(sessionId, { role: 'assistant', content: '' })
    
    // Clean up any stale listeners before registering new ones
    window.electronAPI?.removeStreamListeners?.()

    // Register chunk listener for this message
    window.electronAPI?.onStreamChunk((chunk: string) => {
      appendToMessage(sessionId, aiMsgId, chunk)
    })

    // Also listen for stream end to ensure cleanup
    let streamEnded = false
    window.electronAPI?.onStreamEnd(() => {
      streamEnded = true
    })

    try {
      const result = await window.electronAPI?.sendMessage({ message: userMessage, sessionId })
      
      // If sendMessage returned but we got no content, show a fallback
      if (result && !result.success && result.error) {
        appendToMessage(sessionId, aiMsgId, result.error)
      }
    } catch (err: any) {
      appendToMessage(sessionId, aiMsgId, `Something went wrong. Please try again.`)
    }

    // Safety timeout: if stream didn't end within 30s, force cleanup
    if (!streamEnded) {
      await new Promise<void>(resolve => {
        const timeout = setTimeout(resolve, 100)
        window.electronAPI?.onStreamEnd(() => {
          clearTimeout(timeout)
          resolve()
        })
      })
    }

    // Cleanup listeners when stream ends
    window.electronAPI?.removeStreamListeners?.()
    finalizeMessage(sessionId, aiMsgId)
    setIsThinking(false)
  }, [addMessage, appendToMessage, finalizeMessage, setIsThinking])

  // Auto-process pending message from WelcomePage quick actions
  useEffect(() => {
    if (!pendingMessage || !chatId || isThinking) return
    // Check if this session already has an assistant response — prevents StrictMode double-fire
    const currentSession = useChatStore.getState().sessions.find(s => s.id === chatId)
    if (currentSession && currentSession.messages.some(m => m.role === 'assistant')) {
      clearPendingMessage()
      return
    }
    pendingProcessedRef.current = true
    const msg = pendingMessage
    clearPendingMessage()
    handleResponse(chatId, msg)
    return () => { pendingProcessedRef.current = false }
  }, [chatId]) // Only run on mount/chatId change

  const handleSend = useCallback((message: string) => {
    if (!chatId || isThinking) return
    // Strip wake words from chat input (user might type "luna open coding workspace")
    let lower = message.toLowerCase().trim()
    for (const wake of ['hey luna', 'ok luna', 'okay luna', 'hello luna', 'luna']) {
      if (lower.startsWith(wake)) {
        lower = lower.slice(wake.length).trim()
        break
      }
    }

    // ── Workspace detection: if "workspace" appears anywhere in the message ──
    if (lower.includes('workspace')) {
      const store = useWorkspaceStore.getState()

      // 1. Try to extract workspace name from various patterns
      let wsName = ''

      // "open/launch/start/deploy [name] workspace"
      const p1 = lower.match(/(?:open|launch|start|deploy|activate|load)\s+(?:my\s+)?(.+?)\s+workspace/)
      // "open/launch/start/deploy workspace [name]"
      const p2 = lower.match(/(?:open|launch|start|deploy|activate|load)\s+workspace\s+(.+)/)
      // "switch to [name] workspace"
      const p3 = lower.match(/switch\s+to\s+(?:my\s+)?(.+?)\s+workspace/)
      // "switch to workspace [name]"
      const p4 = lower.match(/switch\s+to\s+workspace\s+(.+)/)
      // "create [name] workspace"
      const createP = lower.match(/create\s+(?:a\s+|new\s+)?(?:my\s+)?(.+?)\s+workspace/) ||
                       lower.match(/create\s+workspace\s+(.+)/)

      if (createP) {
        // Create workspace flow
        const name = createP[1].replace(/\b(please|can you|the|my|for me)\b/g, '').trim()
        const category = ['coding', 'gaming', 'video editing', 'office', 'streaming', 'study'].includes(name)
          ? (name.charAt(0).toUpperCase() + name.slice(1) as any)
          : 'Custom'
        const displayName = name.charAt(0).toUpperCase() + name.slice(1)
        const newId = store.createWorkspace(displayName, category)

        addMessage(chatId, { role: 'user', content: message })
        const aiMsgId = addMessage(chatId, { role: 'assistant', content: `✓ Created new ${category} workspace: **${displayName}**` })
        finalizeMessage(chatId, aiMsgId)

        setTimeout(() => { navigate('/workspaces'); store.selectWorkspace(newId) }, 800)
        return
      }

      // Extract name from open/launch/switch patterns
      const match = p1 || p2 || p3 || p4
      if (match) {
        wsName = match[1].replace(/\b(please|can you|the|my|for me)\b/g, '').trim()
      }

      // If no regex matched but workspace is in the text, try to extract name heuristically
      if (!wsName) {
        // Remove action words and "workspace" to get the name
        wsName = lower
          .replace(/\b(open|launch|start|deploy|activate|load|switch|to|my|the|a|please)\b/g, '')
          .replace(/workspace/g, '')
          .trim()
      }

      if (wsName) {
        // Fuzzy match against ALL saved workspaces
        const normalizedWsName = wsName.toLowerCase()
        let found = store.workspaces.find(w =>
          w.name.toLowerCase() === normalizedWsName ||
          w.name.toLowerCase().includes(normalizedWsName) ||
          normalizedWsName.includes(w.name.toLowerCase()) ||
          w.category.toLowerCase() === normalizedWsName
        )

        // Partial word match fallback
        if (!found) {
          const words = normalizedWsName.split(/\s+/)
          found = store.workspaces.find(w =>
            words.some(word => word.length > 2 &&
              (w.name.toLowerCase().includes(word) || w.category.toLowerCase().includes(word))
            )
          )
        }

        if (found) {
          addMessage(chatId, { role: 'user', content: message })
          const aiMsgId = addMessage(chatId, { role: 'assistant', content: `✓ Deploying your **${found.name}** workspace...` })
          finalizeMessage(chatId, aiMsgId)

          setTimeout(() => {
            navigate('/workspaces')
            store.selectWorkspace(found!.id)
            store.launchWorkspace(found!.id)
          }, 800)
          return
        } else {
          // No workspace found — let the user know
          addMessage(chatId, { role: 'user', content: message })
          const aiMsgId = addMessage(chatId, { role: 'assistant', content: `I couldn't find a workspace named "${wsName}". Check your Workspaces page to see available workspaces.` })
          finalizeMessage(chatId, aiMsgId)
          return
        }
      }
    }

    // 3. Add App to Workspace voice commands
    const addMatch = lower.match(/add\s+(.+?)\s+to\s+(.+?)(?:\s+workspace)?$/)
    if (addMatch) {
      const appName = addMatch[1].trim()
      const wsName = addMatch[2].trim()
      const store = useWorkspaceStore.getState()
      const found = store.workspaces.find(
        (w) => w.name.toLowerCase() === wsName || w.category.toLowerCase() === wsName ||
               w.name.toLowerCase().includes(wsName) || wsName.includes(w.name.toLowerCase())
      )
      if (found) {
        store.addAppToWorkspace(found.id, appName, appName.toLowerCase(), 'app')
        
        addMessage(chatId, { role: 'user', content: message })
        const aiMsgId = addMessage(chatId, { role: 'assistant', content: `✓ Added **${appName}** to your **${found.name}** workspace.` })
        finalizeMessage(chatId, aiMsgId)

        setTimeout(() => {
          navigate('/workspaces')
          store.selectWorkspace(found.id)
        }, 800)
        return
      }
    }

    // Handle "open [site]" commands directly — but NOT if message contains "workspace"
    if (!lower.includes('workspace') && tryHandleOpenCommand(message)) {
      addMessage(chatId, { role: 'user', content: message })
      const aiMsgId = addMessage(chatId, { role: 'assistant', content: '✓ Opening in your browser.' })
      finalizeMessage(chatId, aiMsgId)
      return
    }
    addMessage(chatId, { role: 'user', content: message })
    handleResponse(chatId, message)
  }, [chatId, isThinking, addMessage, finalizeMessage, handleResponse, navigate])

  // Listen for streaming STT events from the Python background voice assistant
  useEffect(() => {
    if (!chatId) return

    const handlePartial = (text: string) => {
      const activeSession = useChatStore.getState().sessions.find(s => s.id === chatId)
      if (!activeSession) return
      
      const streamingUserMsg = activeSession.messages.find(m => m.role === 'user' && m.isStreaming)
      if (streamingUserMsg) {
        updateMessage(chatId, streamingUserMsg.id, text)
      } else {
        addMessage(chatId, { role: 'user', content: text, isStreaming: true })
      }
    }

    const handleFinal = (text: string) => {
      const activeSession = useChatStore.getState().sessions.find(s => s.id === chatId)
      if (!activeSession) return

      const streamingUserMsg = activeSession.messages.find(m => m.role === 'user' && m.isStreaming)
      if (streamingUserMsg) {
        deleteMessage(chatId, streamingUserMsg.id)
      }
      
      // Let handleSend process command and add clean user message
      handleSend(text)
    }

    window.electronAPI?.onSttPartial?.(handlePartial)
    window.electronAPI?.onSttFinal?.(handleFinal)

    return () => {
      window.electronAPI?.removeSttListeners?.()
    }
  }, [chatId, handleSend, addMessage, updateMessage, deleteMessage])

  if (!session) return null

  return (
    <motion.div key={chatId} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      
      <div style={{ padding: '12px 24px', borderBottom: '1px solid #1e1e1e', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexShrink: 0 }}>
        <h2 style={{ fontSize: 14, fontWeight: 600, color: '#e0e0e0' }}>{session.title}</h2>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <button
            onClick={aiActive ? handleStopAi : handleStartAi}
            disabled={backendStatus === 'starting'}
            style={{
              background: aiActive ? 'rgba(34, 197, 94, 0.12)' : backendStatus === 'offline' ? 'rgba(239, 68, 68, 0.12)' : '#1a1a1a',
              color: aiActive ? '#4ade80' : backendStatus === 'offline' ? '#f87171' : '#ccc',
              border: aiActive ? '1px solid rgba(34, 197, 94, 0.4)' : backendStatus === 'offline' ? '1px solid rgba(239, 68, 68, 0.4)' : '1px solid #2a2a2a',
              padding: '5px 12px',
              borderRadius: 16,
              fontSize: 12,
              fontWeight: 500,
              cursor: backendStatus === 'starting' ? 'default' : 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: 6,
              transition: 'all 0.15s'
            }}
            title={aiActive ? 'Click to turn off voice assistant' : 'Click to turn on voice assistant'}
          >
            {aiActive ? <Mic size={13} color="#4ade80" /> : <MicOff size={13} />}
            <span>
              {backendStatus === 'starting' ? 'Starting Voice…' : aiActive ? 'Voice Active' : backendStatus === 'offline' ? 'Backend Offline' : 'Turn On Voice'}
            </span>
          </button>
          <span style={{ fontSize: 11, color: '#666' }}>{session.messages.length} messages</span>
        </div>
      </div>

      <div className="gpu-scroll" style={{ flex: 1, overflowY: 'auto' }}>
        {session.messages.length === 0 ? (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
            <p style={{ color: '#555', fontSize: 13 }}>Ready for commands</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column' }}>
            {session.messages.map((msg) => (
              <ChatBubble key={msg.id} message={msg} />
            ))}
          </div>
        )}
        <AnimatePresence>{isThinking && <TypingIndicator />}</AnimatePresence>
        <div ref={messagesEndRef} style={{ height: 1 }} />
      </div>

      <PromptBar onSend={handleSend} disabled={isThinking} />
    </motion.div>
  )
}
