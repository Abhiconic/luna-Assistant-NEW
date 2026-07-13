import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export type ChatMessage = {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: number
  isStreaming?: boolean
}

export type ChatSession = {
  id: string
  title: string
  createdAt: number
  updatedAt: number
  messages: ChatMessage[]
  preview: string
}

type ChatStore = {
  sessions: ChatSession[]
  activeChatId: string | null
  pendingMessage: string | null

  // Actions
  createSession: () => string
  setActiveChat: (id: string | null) => void
  addMessage: (sessionId: string, msg: Omit<ChatMessage, 'id' | 'timestamp'>) => string
  appendToMessage: (sessionId: string, msgId: string, chunk: string) => void
  updateMessage: (sessionId: string, msgId: string, content: string) => void
  deleteMessage: (sessionId: string, msgId: string) => void
  finalizeMessage: (sessionId: string, msgId: string) => void
  updateSessionTitle: (sessionId: string, title: string) => void
  deleteSession: (sessionId: string) => void
  clearAllSessions: () => void
  setPendingMessage: (msg: string | null) => void
  clearPendingMessage: () => void
}

function generateId(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 9)}`
}

function generateTitle(firstMessage: string): string {
  const words = firstMessage.trim().split(' ').slice(0, 6).join(' ')
  return words.length < firstMessage.length ? `${words}...` : words
}

// ── Token batching for streaming performance ────────────────────────────────
// Accumulates tokens and flushes to Zustand state at ~15fps instead of per-token
const tokenBuffers: Record<string, { msgId: string; chunks: string[] }> = {}
let flushTimer: ReturnType<typeof setTimeout> | null = null

export const useChatStore = create<ChatStore>()(
  persist(
    (set, get) => ({
      sessions: [],
      activeChatId: null,
      pendingMessage: null,

      createSession: () => {
        const id = generateId()
        const now = Date.now()
        const session: ChatSession = {
          id,
          title: 'New Chat',
          createdAt: now,
          updatedAt: now,
          messages: [],
          preview: '',
        }
        set((state) => ({ sessions: [session, ...state.sessions], activeChatId: id }))
        return id
      },

      setActiveChat: (id) => set({ activeChatId: id }),

      addMessage: (sessionId, msg) => {
        const id = generateId()
        const message: ChatMessage = { ...msg, id, timestamp: Date.now() }

        set((state) => ({
          sessions: state.sessions.map((s) => {
            if (s.id !== sessionId) return s
            const messages = [...s.messages, message]
            // Auto-generate title from first user message
            const title =
              s.title === 'New Chat' && msg.role === 'user'
                ? generateTitle(msg.content)
                : s.title
            return {
              ...s,
              messages,
              title,
              preview: msg.content.slice(0, 80),
              updatedAt: Date.now(),
            }
          }),
        }))

        return id
      },

      appendToMessage: (sessionId, msgId, chunk) => {
        // Batch tokens into a buffer and flush at ~15fps to avoid
        // creating 50+ immutable state trees per second during streaming
        const key = sessionId
        if (!tokenBuffers[key]) {
          tokenBuffers[key] = { msgId, chunks: [] }
        }
        tokenBuffers[key].chunks.push(chunk)

        if (!flushTimer) {
          flushTimer = setTimeout(() => {
            flushTimer = null
            const buffersCopy = { ...tokenBuffers }
            for (const k of Object.keys(buffersCopy)) {
              delete tokenBuffers[k]
            }

            set((state) => {
              let sessions = state.sessions
              for (const [sid, { msgId: mid, chunks }] of Object.entries(buffersCopy)) {
                if (chunks.length === 0) continue
                const joined = chunks.join('')
                sessions = sessions.map((s) => {
                  if (s.id !== sid) return s
                  return {
                    ...s,
                    messages: s.messages.map((m) =>
                      m.id === mid
                        ? { ...m, content: m.content + joined, isStreaming: true }
                        : m
                    ),
                  }
                })
              }
              return { sessions }
            })
          }, 64) // ~15fps — smooth for text, massively reduces re-renders
        }
      },

      updateMessage: (sessionId, msgId, content) => {
        set((state) => ({
          sessions: state.sessions.map((s) => {
            if (s.id !== sessionId) return s
            return {
              ...s,
              messages: s.messages.map((m) =>
                m.id === msgId ? { ...m, content } : m
              ),
            }
          }),
        }))
      },

      deleteMessage: (sessionId, msgId) => {
        set((state) => ({
          sessions: state.sessions.map((s) => {
            if (s.id !== sessionId) return s
            return {
              ...s,
              messages: s.messages.filter((m) => m.id !== msgId),
            }
          }),
        }))
      },

      finalizeMessage: (sessionId, msgId) => {
        set((state) => ({
          sessions: state.sessions.map((s) => {
            if (s.id !== sessionId) return s
            return {
              ...s,
              messages: s.messages.map((m) =>
                m.id === msgId ? { ...m, isStreaming: false } : m
              ),
            }
          }),
        }))
      },

      updateSessionTitle: (sessionId, title) => {
        set((state) => ({
          sessions: state.sessions.map((s) =>
            s.id === sessionId ? { ...s, title } : s
          ),
        }))
      },

      deleteSession: (sessionId) => {
        const { sessions, activeChatId } = get()
        const filtered = sessions.filter((s) => s.id !== sessionId)
        set({
          sessions: filtered,
          activeChatId: activeChatId === sessionId
            ? filtered[0]?.id ?? null
            : activeChatId,
        })
      },

      clearAllSessions: () => set({ sessions: [], activeChatId: null }),
      setPendingMessage: (msg) => set({ pendingMessage: msg }),
      clearPendingMessage: () => set({ pendingMessage: null }),
    }),
    {
      name: 'luna-chat-store',
      // Only persist sessions, not streaming state
      partialize: (state) => ({ sessions: state.sessions }),
    }
  )
)
