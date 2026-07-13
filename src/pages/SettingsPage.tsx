import { motion } from 'framer-motion'
import { useEffect, useRef } from 'react'
import { ArrowLeft } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useSettingsStore } from '../store/settingsStore'

function SettingSection({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div style={{ marginBottom: 24 }}>
      <h3 style={{ fontSize: 11, fontWeight: 600, color: '#888', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 12 }}>
        {title}
      </h3>
      <div style={{ background: '#111', border: '1px solid #2a2a2a', borderRadius: 8, overflow: 'hidden' }}>
        {children}
      </div>
    </div>
  )
}

function SettingRow({ label, description, children, isLast }: { label: string; description?: string; children: React.ReactNode; isLast?: boolean }) {
  return (
    <div style={{
      display: 'flex', alignItems: 'center', justifyContent: 'space-between',
      padding: '12px 16px', gap: 16,
      borderBottom: isLast ? 'none' : '1px solid #2a2a2a'
    }}>
      <div style={{ minWidth: 0 }}>
        <div style={{ fontSize: 13, fontWeight: 500, color: '#eee' }}>{label}</div>
        {description && <div style={{ fontSize: 11, color: '#888', marginTop: 2 }}>{description}</div>}
      </div>
      <div style={{ flexShrink: 0 }}>{children}</div>
    </div>
  )
}

function Toggle({ value, onChange }: { value: boolean; onChange: (v: boolean) => void }) {
  return (
    <button
      onClick={() => onChange(!value)}
      style={{
        position: 'relative', width: 36, height: 20, borderRadius: 20,
        background: value ? '#fff' : '#333', border: 'none', cursor: 'pointer',
        transition: 'background 0.2s',
      }}
    >
      <motion.div
        animate={{ x: value ? 18 : 2 }}
        transition={{ type: 'spring', stiffness: 500, damping: 30 }}
        style={{
          position: 'absolute', top: 2, width: 16, height: 16,
          background: value ? '#000' : '#888', borderRadius: '50%'
        }}
      />
    </button>
  )
}

export default function SettingsPage() {
  const store = useSettingsStore()
  const navigate = useNavigate()
  const isMountedVoice = useRef(false)
  const isMountedWidget = useRef(false)
  const isMountedFeedback = useRef(false)

  // Auto-sync Voice via Electron IPC (writes voice_config.txt directly)
  useEffect(() => {
    if (!isMountedVoice.current) { isMountedVoice.current = true; return }
    if (store.voice) {
      window.electronAPI?.setVoice?.(store.voice)
    }
  }, [store.voice])

  // Auto-sync Python Widget via Electron IPC
  useEffect(() => {
    if (!isMountedWidget.current) { isMountedWidget.current = true; return }
    window.electronAPI?.setWidget?.(store.showWidget)
  }, [store.showWidget])
  
  // Auto-sync Voice Feedback via Electron IPC
  useEffect(() => {
    if (!isMountedFeedback.current) { isMountedFeedback.current = true; return }
    window.electronAPI?.setVoiceFeedback?.(store.voiceFeedback)
  }, [store.voiceFeedback])

  const isMountedSTTEngine = useRef(false)

  // Auto-sync STT Engine via Electron IPC
  useEffect(() => {
    if (!isMountedSTTEngine.current) { isMountedSTTEngine.current = true; return }
    if (store.sttEngine) {
      window.electronAPI?.setSTTEngine?.(store.sttEngine)
    }
  }, [store.sttEngine])

  const isMountedStartup = useRef(false)

  // Auto-sync Startup
  useEffect(() => {
    if (!isMountedStartup.current) { isMountedStartup.current = true; return }
    if (window.electronAPI?.setStartup) {
      window.electronAPI.setStartup(store.autoStartup)
    }
  }, [store.autoStartup])

  return (
    <motion.div key="settings" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
      style={{ height: '100%', overflowY: 'auto', padding: '24px 32px' }}>
      <div style={{ maxWidth: 600, margin: '0 auto' }}>
        
        {/* Back Button */}
        <button
          onClick={() => navigate('/')}
          style={{
            display: 'flex', alignItems: 'center', gap: 6,
            background: 'transparent', color: '#888', border: 'none',
            padding: 0, marginBottom: 24, fontSize: 13, fontWeight: 500, cursor: 'pointer',
            transition: 'color 0.2s'
          }}
          onMouseEnter={(e) => e.currentTarget.style.color = '#fff'}
          onMouseLeave={(e) => e.currentTarget.style.color = '#888'}
        >
          <ArrowLeft size={16} /> Back to Dashboard
        </button>

        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 24 }}>
          <div>
            <h1 style={{ fontSize: 20, fontWeight: 600, color: '#fff' }}>Settings</h1>
            <p style={{ color: '#888', fontSize: 12, marginTop: 4 }}>Configure preferences and basic system controls</p>
          </div>
        </div>

        <SettingSection title="Appearance">
          <SettingRow label="Theme" description="App color mode">
            <select
              value={store.theme}
              onChange={(e) => store.setTheme(e.target.value as any)}
              style={{ background: '#222', color: '#fff', border: '1px solid #333', borderRadius: 6, padding: '4px 8px', fontSize: 12, outline: 'none' }}
            >
              <option value="dark">Dark (Default)</option>
              <option value="midnight">Midnight Blue</option>
              <option value="purple">Amethyst Purple</option>
              <option value="matrix">Matrix Green</option>
            </select>
          </SettingRow>
          <SettingRow label="Font Size" isLast>
            <select
              value={store.fontSize}
              onChange={(e) => store.setFontSize(e.target.value as any)}
              style={{ background: '#222', color: '#fff', border: '1px solid #333', borderRadius: 6, padding: '4px 8px', fontSize: 12, outline: 'none' }}
            >
              <option value="sm">Small</option>
              <option value="md">Medium</option>
              <option value="lg">Large</option>
            </select>
          </SettingRow>
          <SettingRow label="Voice Selection" description="Select Luna's spoken voice" isLast>
            <select
              value={store.voice}
              onChange={(e) => store.setVoice(e.target.value)}
              style={{ background: '#222', color: '#fff', border: '1px solid #333', borderRadius: 6, padding: '4px 8px', fontSize: 12, outline: 'none' }}
            >
              <option value="en-IN-NeerjaNeural">Bilingual Indian Neerja (Female - India)</option>
              <option value="en-IN-PrabhatNeural">Bilingual Indian Prabhat (Male - India)</option>
              <option value="hi-IN-SwaraNeural">Indian Swara (Hindi Female - India)</option>
              <option value="hi-IN-MadhurNeural">Indian Madhur (Hindi Male - India)</option>
              <option value="en-GB-SoniaNeural">Sonia (UK Female)</option>
              <option value="en-US-AriaNeural">Aria (US Female)</option>
              <option value="en-US-JennyNeural">Jenny (US Female)</option>
              <option value="en-US-GuyNeural">Guy (US Male)</option>
            </select>
          </SettingRow>
        </SettingSection>

        <SettingSection title="Behavior">
          <SettingRow label="Send on Enter" description="Press Enter to send message, Shift+Enter for new line">
            <Toggle value={store.sendOnEnter} onChange={store.setSendOnEnter} />
          </SettingRow>
          <SettingRow label="Voice Feedback" description="Luna speaks responses out loud">
            <Toggle value={store.voiceFeedback} onChange={store.setVoiceFeedback} />
          </SettingRow>
          <SettingRow label="Python Voice Widget" description="Show Luna's original circular mic widget on the screen">
            <Toggle value={store.showWidget} onChange={store.setShowWidget} />
          </SettingRow>
          <SettingRow label="Speech Recognition (STT)" description="Choose the backend engine for transcribing voice commands">
            <select
              value={store.sttEngine}
              onChange={(e) => store.setSTTEngine(e.target.value as any)}
              style={{ background: '#222', color: '#fff', border: '1px solid #333', borderRadius: 6, padding: '4px 8px', fontSize: 12, outline: 'none' }}
            >
              <option value="whisper_local">Faster Whisper (Local - Offline & Private)</option>
              <option value="google">Google Web Speech (Online - Free & Fast)</option>
              <option value="groq">Groq Cloud Whisper (Online - API Key Required)</option>
              <option value="elevenlabs">ElevenLabs Scribe (Online - API Key Required)</option>
            </select>
          </SettingRow>
          <SettingRow label="Launch at Startup" description="Start application automatically when Windows boots" isLast>
            <Toggle value={store.autoStartup} onChange={store.setAutoStartup} />
          </SettingRow>
        </SettingSection>
      </div>
    </motion.div>
  )
}
