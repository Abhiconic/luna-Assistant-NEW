import { create } from 'zustand'
import { persist } from 'zustand/middleware'

type Theme = 'dark' | 'midnight' | 'purple' | 'matrix'
type STTEngine = 'google' | 'whisper_local' | 'groq' | 'elevenlabs'

type SettingsStore = {
  theme: Theme
  autoStartup: boolean
  sendOnEnter: boolean
  fontSize: 'sm' | 'md' | 'lg'
  voiceFeedback: boolean
  showWidget: boolean
  voice: string
  sttEngine: STTEngine
  voiceAssistantActive: boolean

  // Actions
  setTheme: (t: Theme) => void
  setAutoStartup: (v: boolean) => void
  setSendOnEnter: (v: boolean) => void
  setFontSize: (v: 'sm' | 'md' | 'lg') => void
  setVoiceFeedback: (v: boolean) => void
  setShowWidget: (v: boolean) => void
  setVoice: (v: string) => void
  setSTTEngine: (v: STTEngine) => void
  setVoiceAssistantActive: (v: boolean) => void
}

export const useSettingsStore = create<SettingsStore>()(
  persist(
    (set) => ({
      theme: 'dark',
      autoStartup: false,
      sendOnEnter: true,
      fontSize: 'md',
      voiceFeedback: true,
      showWidget: false,
      voice: 'en-GB-SoniaNeural',
      sttEngine: 'whisper_local',
      voiceAssistantActive: false,

      setTheme: (t) => set({ theme: t }),
      setAutoStartup: (v) => set({ autoStartup: v }),
      setSendOnEnter: (v) => set({ sendOnEnter: v }),
      setFontSize: (v) => set({ fontSize: v }),
      setVoiceFeedback: (v) => set({ voiceFeedback: v }),
      setShowWidget: (v) => set({ showWidget: v }),
      setVoice: (v) => set({ voice: v }),
      setSTTEngine: (v) => set({ sttEngine: v }),
      setVoiceAssistantActive: (v) => set({ voiceAssistantActive: v }),
    }),
    { name: 'luna-settings-store' }
  )
)
